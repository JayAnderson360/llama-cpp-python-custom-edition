import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from llama_cpp import Llama
from llama_cpp import _utils, llama_chat_format


@pytest.mark.parametrize("auxiliary", ["extra.gguf", "weights/extra.gguf", "projectors/extra.gguf"])
def test_auxiliary_download_uses_its_own_subfolder(monkeypatch, tmp_path, auxiliary):
    import huggingface_hub

    repo = "example/model"
    main = str(Path("weights/main.gguf"))
    auxiliary = str(Path(auxiliary))
    filesystem = Mock()
    filesystem.ls.return_value = [f"{repo}/{main}", f"{repo}/{auxiliary}"]
    download = Mock(return_value=str(tmp_path / "main.gguf"))
    monkeypatch.setattr(huggingface_hub, "HfFileSystem", lambda: filesystem)
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", download)
    constructor = Mock()
    Llama.from_pretrained.__func__(
        constructor, repo_id=repo, filename=main, additional_files=[auxiliary],
        local_dir=str(tmp_path), cache_dir=str(tmp_path / "cache"),
    )
    assert len(download.call_args_list) == 2
    additional = download.call_args_list[1].kwargs
    assert additional["filename"] == Path(auxiliary).name
    assert additional["subfolder"] == str(Path(auxiliary).parent)
    assert additional["cache_dir"] == str(tmp_path / "cache")
    assert constructor.call_args.kwargs["model_path"] == str(tmp_path / main)


@pytest.mark.parametrize("notebook", [False, True])
@pytest.mark.parametrize("fail", [False, True])
def test_output_suppression_restores_streams_and_notebook_descriptors(monkeypatch, notebook, fail):
    stdout, stderr = SimpleNamespace(), SimpleNamespace()
    if notebook:
        stdout._original_stdstream_copy = 21
        stderr._original_stdstream_copy = 22
    fake_sys = SimpleNamespace(stdout=stdout, stderr=stderr)
    fake_os = SimpleNamespace(dup=Mock(side_effect=[31, 32]), dup2=Mock(), close=Mock())
    monkeypatch.setattr(_utils.suppress_stdout_stderr, "sys", fake_sys)
    monkeypatch.setattr(_utils.suppress_stdout_stderr, "os", fake_os)
    try:
        with _utils.suppress_stdout_stderr(disable=False):
            assert fake_sys.stdout is _utils.outnull_file
            assert fake_sys.stderr is _utils.errnull_file
            if notebook:
                assert stdout._original_stdstream_copy == 1
                assert stderr._original_stdstream_copy == 2
            if fail:
                raise RuntimeError("request failed")
    except RuntimeError:
        assert fail
    assert fake_sys.stdout is stdout and fake_sys.stderr is stderr
    assert fake_os.dup2.call_args_list[-2].args == (31, 1)
    assert fake_os.dup2.call_args_list[-1].args == (32, 2)
    assert [call.args for call in fake_os.close.call_args_list] == [(31,), (32,)]
    if notebook:
        assert stdout._original_stdstream_copy == 21
        assert stderr._original_stdstream_copy == 22


def test_disabled_output_suppression_leaves_streams_untouched(monkeypatch):
    fake_sys = SimpleNamespace(stdout=SimpleNamespace(_original_stdstream_copy=21))
    fake_os = SimpleNamespace(dup=Mock(side_effect=AssertionError("unexpected redirect")))
    monkeypatch.setattr(_utils.suppress_stdout_stderr, "sys", fake_sys)
    monkeypatch.setattr(_utils.suppress_stdout_stderr, "os", fake_os)
    with _utils.suppress_stdout_stderr(disable=True):
        assert fake_sys.stdout._original_stdstream_copy == 21


def test_tokenizer_config_formatter_receives_template_options():
    formatter = llama_chat_format.hf_tokenizer_config_to_chat_formatter({
        "chat_template": "{{ mode }}", "bos_token": "<s>", "eos_token": "</s>",
    })
    assert formatter(messages=[], mode="direct").prompt == "direct"


def test_autotokenizer_formatter_receives_template_options(monkeypatch):
    tokenizer = SimpleNamespace(eos_token="</s>", apply_chat_template=Mock(return_value="direct"))
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(
        AutoTokenizer=SimpleNamespace(from_pretrained=lambda name: tokenizer),
    ))
    formatter = llama_chat_format.hf_autotokenizer_to_chat_formatter("test")
    assert formatter(messages=[], mode="direct").prompt == "direct"
    assert tokenizer.apply_chat_template.call_args.kwargs["mode"] == "direct"
