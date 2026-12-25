import asyncio
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from llama_cpp.server import server


def configuration():
    return server.ConfigFile(models=[
        server.ConfigFile.ModelOptions(alias="chat", path="chat.gguf"),
        server.ConfigFile.ModelOptions(alias="embeddings", path="embedding.gguf"),
        server.ConfigFile.ModelOptions(alias="broken", path="missing.gguf"),
    ])


def test_model_queue_drains_streams_and_prevents_switch_starvation():
    events = []
    resident = set()

    class Service:
        def __init__(self, options):
            assert not resident
            resident.add(options.alias)
            self.alias = options.alias
            events.append("load " + self.alias)

        def close(self):
            resident.remove(self.alias)
            events.append("close " + self.alias)

        def render_prometheus_metrics(self):
            return "# TYPE requests counter\nrequests 1\n"

    async def exercise():
        # Construct without an event loop, then exercise contention on the
        # serving loop. This must also work when this test runs in isolation.
        manager = await asyncio.to_thread(
            server.ModelServiceManager, configuration(), Service
        )
        entered = asyncio.Event()
        release = asyncio.Event()

        async def initial():
            async with manager.lease("chat"):
                entered.set()
                await release.wait()
                events.append("stream finished")

        async def queued(alias):
            async with manager.lease(alias) as service:
                events.append("request " + service.alias)

        first = asyncio.create_task(initial())
        await entered.wait()
        second = asyncio.create_task(queued("embeddings"))
        await asyncio.sleep(0)
        third = asyncio.create_task(queued("chat"))
        await asyncio.sleep(0)
        assert events == ["load chat"]
        release.set()
        await asyncio.gather(first, second, third)
        assert events.index("stream finished") < events.index("close chat")
        assert events.index("request embeddings") < events.index("request chat")
        assert manager.active == 0
        assert 'requests{model="chat"}' in manager.render_metrics()
        await manager.close()
        assert not resident

    asyncio.run(exercise())


def test_cancelled_waiter_and_failed_load_leave_manager_usable():
    resident = []

    class Service:
        def __init__(self, options):
            assert not resident
            if options.alias == "broken":
                raise RuntimeError("missing model")
            resident.append(options.alias)

        def close(self):
            resident.clear()

        def render_prometheus_metrics(self):
            return ""

    async def exercise():
        manager = server.ModelServiceManager(configuration(), Service)

        async def wait():
            async with manager.lease("embeddings"):
                pass

        async with manager.lease(None):
            waiter = asyncio.create_task(wait())
            await asyncio.sleep(0)
            waiter.cancel()
            with pytest.raises(asyncio.CancelledError):
                await waiter
        with pytest.raises(server.CompletionRequestValidationError, match="failed to load"):
            async with manager.lease("broken"):
                pass
        async with manager.lease("unknown"):
            assert resident == ["chat"]
        assert not manager.waiters
        await manager.close()

    asyncio.run(exercise())


def test_disconnected_http_request_does_not_load_a_queued_model():
    loads = []

    class Service:
        def __init__(self, options):
            loads.append(options.alias)

        def render_prometheus_metrics(self):
            return ""

        def close(self):
            pass

    async def exercise():
        manager = server.ModelServiceManager(configuration(), Service)

        async def application(scope, receive, send):
            pytest.fail("disconnected queued request reached inference")

        messages = iter([
            {"type": "http.request", "body": b'{"model":"embeddings"}'},
            {"type": "http.disconnect"},
        ])

        async def receive():
            return next(messages)

        middleware = server.ModelRoutingMiddleware(
            application, SimpleNamespace(model_manager=manager, api_key=None),
        )
        async with manager.lease("chat"):
            await middleware(
                {"type": "http", "method": "POST", "path": "/v1/completions"},
                receive, None,
            )
            assert loads == ["chat"]
            assert not manager.waiters
        await manager.close()

    asyncio.run(exercise())


def test_metrics_refresh_resident_service_and_remain_available_during_load():
    async def exercise():
        manager = server.ModelServiceManager(configuration())
        calls = []

        def snapshot():
            calls.append("read")
            return "# TYPE requests counter\nrequests 7\n"

        manager.service = SimpleNamespace(render_prometheus_metrics=snapshot)
        manager.model_id = "chat"
        assert 'requests{model="chat"} 7' in await manager.metrics()
        manager.switching = True
        assert 'requests{model="chat"} 7' in await manager.metrics()
        assert calls == ["read"]
        manager.snapshots['café"\\\n'] = "requests 1\n"
        assert 'model="café\\"\\\\\\n"' in manager.render_metrics()

    asyncio.run(exercise())


def test_configuration_preserves_single_model_and_rejects_ambiguous_aliases(tmp_path):
    path = tmp_path / "server.yaml"
    path.write_text("model:\n  path: chat.gguf\n", encoding="utf-8")
    assert server.ConfigFile.load(str(path)).model.path == "chat.gguf"
    for payload in [
        {},
        {"model": {"path": "a"}, "models": [{"path": "b", "alias": "b"}]},
        {"models": [{"path": "a"}]},
        {"models": [{"path": "a", "alias": "x"}, {"path": "b", "alias": "x"}]},
    ]:
        with pytest.raises(ValueError):
            server.ConfigFile.model_validate(payload)


def test_single_from_pretrained_model_gets_a_stable_default_id():
    config = server.ConfigFile.model_validate({
        "model": {
            "from_pretrained": {
                "repo_id": "example/model",
                "filename": "model.gguf",
            },
        },
    })
    manager = server.ModelServiceManager(config, lambda options: object())
    assert list(manager.options) == ["model.gguf"]
    assert manager.default_id == "model.gguf"


def test_responses_native_and_nested_formats_keep_strict_validation():
    schema = {"type": "object", "properties": {"answer": {"type": "string"}},
              "required": ["answer"], "additionalProperties": False}
    flat = server.ResponsesTextFormat.model_validate({
        "type": "json_schema", "name": "answer", "schema": schema, "strict": True,
    })
    nested = server.ResponsesTextFormat.model_validate({
        "type": "json_schema",
        "json_schema": {"name": "answer", "schema": schema, "strict": True},
    })
    assert flat.to_chat_response_format() == nested.to_chat_response_format()
    prepared = server.prepare_response_format(flat.to_chat_response_format())
    assert prepared is not None
    assert server.prepare_response_format(
        server.ResponsesTextFormat(type="text").to_chat_response_format()
    ) is None


def test_websocket_history_normalizes_string_inputs_to_messages():
    assert server.OpenAIFormatter._clone_response_input_items("hello") == [
        {"type": "message", "role": "user", "content": "hello"},
    ]


def test_models_and_authentication_do_not_load_other_models():
    app = server.create_app(config=configuration())
    app.state.api_key = "secret"
    manager = app.state.model_manager
    loads = []

    class Service:
        def __init__(self, options):
            loads.append(options.alias)

        def render_prometheus_metrics(self):
            return ""

        def close(self):
            pass

    manager.service_factory = Service
    with TestClient(app) as client:
        assert client.get("/v1/models").status_code == 401
        assert client.post("/extras/tokenize", json={"input": "x"}).status_code == 401
        response = client.get("/v1/models", headers={"Authorization": "Bearer secret"})
        assert [entry["id"] for entry in response.json()["data"]] == [
            "chat", "embeddings", "broken",
        ]
        assert client.get("/healthz").status_code == 200
        assert loads == ["chat"]


def test_configured_cors_preflight():
    options = server.ConfigFile.ServerOptions(
        cors_allow_origins=["https://allowed.example"],
    )
    with TestClient(server.create_app(options)) as client:
        for origin, status in [("https://allowed.example", 200), ("https://other.example", 400)]:
            response = client.options("/v1/chat/completions", headers={
                "Origin": origin, "Access-Control-Request-Method": "POST",
            })
            assert response.status_code == status


@pytest.mark.parametrize("content,valid", [('{"answer":"yes"}', True), ('{"answer":"no"}', False)])
def test_native_structured_output_reports_failure_before_success(content, valid):
    class Formatter:
        next_stream_output = staticmethod(server.OpenAIFormatter.next_stream_output)
        encode_sse_payload = staticmethod(server.OpenAIFormatter.encode_sse_payload)

        def response_request_to_chat_parts(self, body):
            return SimpleNamespace(tools=None)

        def completion_request_from_response_chat_parts(self, parts):
            return SimpleNamespace(payload={}, prompt_text="", prompt_plan=None,
                                   grammar_text=None, tool_name=None, generation_prompt="")

        def convert_completion_chunk_to_chat_chunks(self, chunk, *args, **kwargs):
            return [chunk]

        def start_response_stream(self, state):
            return []

        def convert_chat_chunk_to_response_events(self, chunk, state):
            return [{"type": "response.output_text.delta", "delta": content}]

        def response_stream_terminal_events(self, state, completion):
            return [{"type": "response.completed"}]

    class Service:
        formatter = Formatter()
        scheduler = SimpleNamespace(model=SimpleNamespace(model_path="test", model_alias="test"))

        def request_from_prepared(self, **kwargs):
            return SimpleNamespace(id="test", created=0)

        def submit_request(self, request):
            def stream():
                yield {"choices": [{"index": 0, "delta": {"content": content}, "finish_reason": None}]}
                yield {"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]}
                return None
            return stream(), lambda: None

    schema = {"type": "object", "properties": {"answer": {"const": "yes"}},
              "required": ["answer"], "additionalProperties": False}
    request = {"model": "test", "stream": True, "input": "Return JSON",
               "text": {"format": {"type": "json_schema", "schema": schema, "strict": True}}}
    app = server.create_app()
    app.state.service = Service()
    with TestClient(app) as client:
        result = client.post("/v1/responses", json=request)
        assert ("response.completed" in result.text) == valid
        assert ("[DONE]" in result.text) == valid
        if not valid:
            assert "structured_output_validation_failed" in result.text
        with client.websocket_connect("/v1/responses") as ws:
            ws.send_json({**request, "type": "response.create"})
            while True:
                event = ws.receive_json()
                if event["type"] in {"error", "response.completed"}:
                    assert (event["type"] == "response.completed") == valid
                    break
