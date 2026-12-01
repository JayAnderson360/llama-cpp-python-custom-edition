# Advanced server

The package's only serving entry point is the Advanced server. It preserves the
OpenAI-compatible Chat Completions and legacy Completions routes and adds
Responses over HTTP and WebSockets, scheduling, batching, multimodal inputs,
embeddings, caching, metrics, authentication, and runtime controls.

Start it with a YAML or JSON configuration file:

```bash
python -m llama_cpp.server -C path/to/config.yaml
```

The configuration models and implementation live in
[`llama_cpp/server/server.py`](../llama_cpp/server/server.py); the
`llama_cpp.server` module delegates to it.

## Compatibility routes

The Advanced server keeps its native Responses HTTP and WebSocket APIs. The
OpenAI-compatible surface also includes the legacy completion, chat,
embedding, and model routes. The additive compatibility routes are

* `/v1/engines/copilot-codex/completions`
* `/extras/tokenize`
* `/extras/tokenize/count`
* `/extras/detokenize`

Structured output is opt-in. Requests without a response format continue to
use ordinary unstructured generation. When a response format is requested,
the shared validator applies to compatibility-shaped routes and to the native
Responses HTTP and WebSocket transports.

## Configuration

The server settings can configure CORS explicitly. The default preserves the
existing permissive behavior, while deployments can provide a restricted
origin list.

```yaml
server:
  host: 127.0.0.1
  port: 8000
  cors_allow_origins:
    - https://example.com
  cors_allow_credentials: true
  cors_allow_methods: [GET, POST, OPTIONS]
  cors_allow_headers: [Authorization, Content-Type]
model:
  path: /models/model.gguf
```

Multi-model serving uses an ordered `models` list in place of `model`. Each
entry requires a unique `alias` and accepts the Advanced model options.
The first entry is the default. An omitted or unknown request model selects
that default, matching the earlier model routing behavior.

```yaml
server:
  host: 127.0.0.1
models:
  - alias: chat
    path: /models/chat.gguf
  - alias: embeddings
    path: /models/embedding.gguf
    embedding: true
```

The server loads one model at a time. A queued request for another alias waits
for active generations and streams to finish, then switches the resident
model. Requests waiting for a switch retain their place in the queue.
Listing `/v1/models` returns configured aliases without loading additional
models. WebSocket continuations inherit their previous response's model.
An explicit conflicting model produces a request error.

The Copilot completion URL selects the `copilot-codex` alias when configured.
Tokenization routes use the selected model vocabulary. Persistent sequence
caches use separate directories for each model identity.

The selected engine baseline now has targeted backports for `ggml_sleep`,
`mtmd_gen_audio_g2p`, and `mtmd_gen_state_get_ref_codes`. Sleep supports CPU and
CUDA, and pronunciation uses the Tiny Voca model's dictionary and letter-to-sound
data. The audio input structure follows the selected native layout, including
the `speed` field. See [native engine backports](native-engine.md) for source
provenance, backend limits, and validation details.

JSON configuration examples are available in
[`examples/server-configs`](../examples/server-configs).

## Containers

Build each image from the repository root after initializing its submodule.
Supply a configuration file and mount your model directory. Configure
`server.host` as `0.0.0.0` for container network access.

```bash
docker build -f docker/simple/Dockerfile -t custom-edition .
docker run --rm -p 8000:8000 \
  -v /path/to/config.json:/app/config.json:ro \
  -v /path/to/models:/models:ro custom-edition
```

`CONFIG_FILE` selects the configuration path inside the container and defaults
to `/app/config.json`. The CUDA image accepts `CUDA_DOCKER_ARCH` at build time.

## Reference sources

For historical behavior and compatibility research, see the
[reference-source list](reference-sources.md), including JamePeng's project and
wiki and the Original CPP repository and documentation.
