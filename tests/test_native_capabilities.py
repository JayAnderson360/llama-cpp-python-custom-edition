import ctypes
import io
import os
import wave
from contextlib import closing
from pathlib import Path

import pytest

from llama_cpp import Llama, _ggml, llama_cpp, mtmd_cpp


def test_native_capability_exports_are_available():
    for function in (
        _ggml.ggml_sleep,
        mtmd_cpp.mtmd_gen_audio_g2p,
        mtmd_cpp.mtmd_gen_state_get_ref_codes,
    ):
        assert getattr(function, "__ctypes_symbol_name__", None) == function.__name__
        assert not getattr(function, "__ctypes_optional__", False)
    assert _ggml.GGML_OP.GGML_OP_COUNT == 100


@pytest.fixture
def tiny_voca_context():
    model_path = os.environ.get("LLAMA_TEST_TINY_VOCA_MODEL")
    projector_path = os.environ.get("LLAMA_TEST_TINY_VOCA_MMPROJ")
    if not model_path or not projector_path:
        pytest.skip("Set the Tiny Voca model and projector paths for pronunciation tests")
    assert Path(model_path).is_file()
    assert Path(projector_path).is_file()
    llama_cpp.llama_backend_init()
    model = None
    context = None
    try:
        model_params = llama_cpp.llama_model_default_params()
        model_params.vocab_only = True
        model_params.n_gpu_layers = 0
        model = llama_cpp.llama_model_load_from_file(os.fsencode(model_path), model_params)
        assert model
        params = mtmd_cpp.mtmd_context_params_default()
        params.use_gpu = False
        params.warmup = False
        params.n_threads = 4
        context = mtmd_cpp.mtmd_init_from_file(os.fsencode(projector_path), model, params)
        assert context
        yield context
    finally:
        if context:
            mtmd_cpp.mtmd_free(context)
        if model:
            llama_cpp.llama_model_free(model)
        llama_cpp.llama_backend_free()


def test_tiny_voca_pronunciation_and_buffer_bounds(tiny_voca_context):
    context = tiny_voca_context
    assert mtmd_cpp.mtmd_gen_inp_default(context).speed == 1.0
    pronunciations = {}
    for word in (b"hello", b"world", b"computer", b"customedition"):
        output = ctypes.create_string_buffer(512)
        size = mtmd_cpp.mtmd_gen_audio_g2p(context, word, output, len(output))
        assert 0 < size < len(output)
        assert len(output.value) == size
        assert output.raw[size] == 0
        pronunciations[word] = output.value
        repeated = ctypes.create_string_buffer(512)
        assert mtmd_cpp.mtmd_gen_audio_g2p(
            context, word.upper(), repeated, len(repeated)
        ) == size
        assert repeated.value == output.value

        small = ctypes.create_string_buffer(b"X", 1)
        assert mtmd_cpp.mtmd_gen_audio_g2p(context, word, small, 1) == -1
        assert small.raw == b"X"
    assert len(set(pronunciations.values())) == len(pronunciations)
    output = ctypes.create_string_buffer(16)
    assert mtmd_cpp.mtmd_gen_audio_g2p(context, b"", output, len(output)) == 0
    assert mtmd_cpp.mtmd_gen_audio_g2p(None, b"hello", output, len(output)) == 0
    assert mtmd_cpp.mtmd_gen_audio_g2p(context, b"hello", output, 0) == 0


def test_tiny_voca_audio_synthesis():
    model_path = os.environ.get("LLAMA_TEST_TINY_VOCA_MODEL")
    projector_path = os.environ.get("LLAMA_TEST_TINY_VOCA_MMPROJ")
    if not model_path or not projector_path:
        pytest.skip("Set the Tiny Voca model and projector paths for audio synthesis")
    from llama_cpp.llama_multimodal import MTMDAudioGenerator

    with MTMDAudioGenerator(mmproj_path=projector_path, use_gpu=False, verbose=False) as generator:
        with closing(Llama(
            model_path=model_path,
            n_ctx=1024,
            n_batch=128,
            n_ubatch=128,
            n_threads=4,
            n_threads_batch=4,
            embeddings=True,
            pooling_type=llama_cpp.LLAMA_POOLING_TYPE_NONE,
            n_gpu_layers=0,
            verbose=False,
        )) as model:
            audio = generator.create_speech(
                llama=model,
                text="Hello world.",
                max_frames=16,
                response_format="pcm_f32",
                seed=42,
                speed=1.0,
            )

    assert audio.sample_rate > 0
    assert audio.n_samples > 0
    assert len(audio.data) == audio.n_samples * 4
    assert audio.duration > 0
    assert audio.finish_reason in {"stop", "length"}


def test_qwen3tts_reference_audio_synthesis():
    model_path = os.environ.get("LLAMA_TEST_QWEN_TTS_MODEL")
    projector_path = os.environ.get("LLAMA_TEST_QWEN_TTS_MMPROJ")
    reference_path = os.environ.get("LLAMA_TEST_QWEN_TTS_REFERENCE")
    if not model_path or not projector_path or not reference_path:
        pytest.skip("Set the Qwen TTS model, projector, and reference paths")
    from llama_cpp.llama_multimodal import MTMDAudioGenerator

    with MTMDAudioGenerator(mmproj_path=projector_path, use_gpu=True, verbose=False) as generator:
        with closing(Llama(
            model_path=model_path,
            n_ctx=2048,
            n_batch=256,
            n_ubatch=256,
            n_threads=4,
            n_threads_batch=4,
            embeddings=True,
            pooling_type=llama_cpp.LLAMA_POOLING_TYPE_NONE,
            n_gpu_layers=-1,
            verbose=False,
        )) as model:
            audio = generator.create_speech(
                llama=model,
                text="This is a reference voice test.",
                speaker_reference=reference_path,
                speaker_ref_text="Reference voice sample.",
                max_frames=8,
                response_format="wav",
                seed=42,
            )

    assert audio.sample_rate > 0
    assert audio.n_samples > 0
    assert audio.data[:4] == b"RIFF"
    assert audio.finish_reason in {"stop", "length"}


def test_kokoro_audio_synthesis():
    model_path = os.environ.get("LLAMA_TEST_KOKORO_MODEL")
    projector_path = os.environ.get("LLAMA_TEST_KOKORO_MMPROJ")
    if not model_path or not projector_path:
        pytest.skip("Set the Kokoro model and projector paths")
    from llama_cpp.llama_multimodal import MTMDAudioGenerator

    with MTMDAudioGenerator(mmproj_path=projector_path, use_gpu=False, verbose=False) as generator:
        with closing(Llama(
            model_path=model_path,
            n_ctx=2048,
            n_batch=256,
            n_ubatch=256,
            n_threads=4,
            n_threads_batch=4,
            embeddings=True,
            pooling_type=llama_cpp.LLAMA_POOLING_TYPE_NONE,
            n_gpu_layers=0,
            verbose=False,
        )) as model:
            audio = generator.create_speech(
                llama=model,
                text="Hello from Kokoro.",
                voice="af_heart",
                max_frames=48,
                response_format="wav",
                speed=1.0,
            )

    assert audio.sample_rate > 0
    assert audio.n_samples > 0
    assert audio.data[:4] == b"RIFF"
    assert audio.finish_reason in {"stop", "length"}


def test_reference_codes_handle_null_and_initialized_empty_state(tiny_voca_context):
    count = ctypes.c_size_t(17)
    assert not mtmd_cpp.mtmd_gen_state_get_ref_codes(None, ctypes.byref(count))
    assert count.value == 0
    assert not mtmd_cpp.mtmd_gen_state_get_ref_codes(None, None)
    params = mtmd_cpp.mtmd_gen_state_params_default()
    state = mtmd_cpp.mtmd_gen_state_init(tiny_voca_context, params)
    assert state
    try:
        for reset in (False, True):
            if reset:
                mtmd_cpp.mtmd_gen_state_reset(state)
            count.value = 17
            assert not mtmd_cpp.mtmd_gen_state_get_ref_codes(state, ctypes.byref(count))
            assert count.value == 0
    finally:
        mtmd_cpp.mtmd_gen_state_free(state)


def test_qwen3tts_reference_codes_repeated_access_reset_and_replacement():
    model_path = os.environ.get("LLAMA_TEST_QWEN_TTS_MODEL")
    projector_path = os.environ.get("LLAMA_TEST_QWEN_TTS_REF_MMPROJ")
    reference_path = os.environ.get("LLAMA_TEST_QWEN_TTS_REFERENCE")
    if not all((model_path, projector_path, reference_path)):
        pytest.skip("Set Qwen TTS model, reference-encoder projector, and audio paths")
    for path in (model_path, projector_path, reference_path):
        assert Path(path).is_file()
    from llama_cpp.llama_multimodal import MTMDAudioGenerator

    reference = Path(reference_path).read_bytes()
    with wave.open(io.BytesIO(reference), "rb") as reader:
        params = reader.getparams()
        half_frames = reader.readframes(max(1, reader.getnframes() // 2))
    shortened = io.BytesIO()
    with wave.open(shortened, "wb") as writer:
        writer.setparams(params)
        writer.writeframes(half_frames)

    with MTMDAudioGenerator(mmproj_path=projector_path, use_gpu=True, verbose=False) as generator:
        with closing(Llama(
            model_path=model_path, n_ctx=2048, n_batch=256, n_ubatch=256,
            n_threads=4, n_threads_batch=4, embeddings=True,
            pooling_type=llama_cpp.LLAMA_POOLING_TYPE_NONE,
            n_gpu_layers=int(os.environ.get("LLAMA_TEST_N_GPU_LAYERS", "0")),
            verbose=False,
        )) as model:
            generator._init_mtmd_context(model)
            context = generator.mtmd_ctx
            state = mtmd_cpp.mtmd_gen_state_init(context, mtmd_cpp.mtmd_gen_state_params_default())
            assert state

            def read_codes():
                count = ctypes.c_size_t(17)
                pointer = mtmd_cpp.mtmd_gen_state_get_ref_codes(state, ctypes.byref(count))
                return pointer, tuple(pointer[i] for i in range(count.value))

            def encode_reference(payload):
                bitmap, video = generator._create_bitmap_from_bytes(payload)
                chunks = None
                try:
                    assert not video and mtmd_cpp.mtmd_bitmap_is_audio(bitmap)
                    mtmd_cpp.mtmd_bitmap_set_transcript(bitmap, b"Reference voice sample.")
                    chunks = mtmd_cpp.mtmd_input_chunks_init()
                    assert chunks
                    part = mtmd_cpp.mtmd_input_part(text=None, bitmap=bitmap)
                    parts = (mtmd_cpp.mtmd_input_part_p_ctypes * 1)(ctypes.pointer(part))
                    assert mtmd_cpp.mtmd_tokenize_from_parts(context, chunks, parts, 1, True) == 0
                    assert mtmd_cpp.mtmd_input_chunks_size(chunks) == 1
                    assert mtmd_cpp.mtmd_encode_chunk(context, mtmd_cpp.mtmd_input_chunks_get(chunks, 0)) == 0
                    assert mtmd_cpp.mtmd_gen_state_set_ref(context, state) == 0
                finally:
                    if chunks:
                        mtmd_cpp.mtmd_input_chunks_free(chunks)
                    mtmd_cpp.mtmd_bitmap_free(bitmap)
                    if video:
                        mtmd_cpp.mtmd_helper_video_free(video)

            try:
                pointer, codes = read_codes()
                assert not pointer and not codes
                assert mtmd_cpp.mtmd_gen_state_set_ref(context, None) != 0
                assert mtmd_cpp.mtmd_gen_state_set_ref(context, state) != 0
                for payload in (b"", b"not a supported audio file"):
                    with pytest.raises(ValueError):
                        generator._create_bitmap_from_bytes(payload)
                encode_reference(reference)
                pointer, codes = read_codes()
                assert pointer and codes
                address = ctypes.cast(pointer, ctypes.c_void_p).value
                repeated, repeated_codes = read_codes()
                assert repeated_codes == codes
                assert ctypes.cast(repeated, ctypes.c_void_p).value == address
                without_count = mtmd_cpp.mtmd_gen_state_get_ref_codes(state, None)
                assert ctypes.cast(without_count, ctypes.c_void_p).value == address
                mtmd_cpp.mtmd_gen_state_reset(state)
                assert read_codes()[1] == codes  # Decoder reset retains speaker conditioning.
                encode_reference(shortened.getvalue())
                replacement = read_codes()[1]
                assert replacement and len(replacement) < len(codes)
                assert read_codes()[1] == replacement
                # The old borrowed pointer is intentionally never used after replacement.
                encode_reference(reference)
                assert read_codes()[1] == codes
            finally:
                mtmd_cpp.mtmd_gen_state_free(state)
