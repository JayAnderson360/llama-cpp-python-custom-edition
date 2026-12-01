# Native engine backports

Custom Edition uses [JayAnderson360/llama.cpp](https://github.com/JayAnderson360/llama.cpp)
at published revision `e44d95f3d0be61519d02da2761d1763d7a5ffb44`, based on
`8c16babba5d4c66e28a19d86e572e4b04f522d52`. Targeted backports in
`vendor/llama.cpp` provide the three native functions already declared by the
Python bindings.

| Function | Native behavior | Upstream source |
| --- | --- | --- |
| `ggml_sleep` | Aliases the input tensor and delays graph execution by a nonnegative number of microseconds. CPU and CUDA implementations preserve the tensor data. | CPU/CUDA, core, RPC version, and test portions of [`ac830a9cbbfad748384a2e2268395b26e7d74e12`](https://github.com/ggml-org/llama.cpp/commit/ac830a9cbbfad748384a2e2268395b26e7d74e12), adapted to this baseline. |
| `mtmd_gen_audio_g2p` | Writes NUL-terminated Tiny Voca phonemes from the loaded model's dictionary or letter-to-sound data. Returns the byte count, zero when no pronunciation is available, or minus one for an insufficient buffer. | Tiny Voca support from [`3574df84b776611928d9b227bf614be71fbb9849`](https://github.com/ggml-org/llama.cpp/commit/3574df84b776611928d9b227bf614be71fbb9849), with its preceding Kokoro dependency [`307e3f1551c2c3c6c0560c454ab46bb64baeb2df`](https://github.com/ggml-org/llama.cpp/commit/307e3f1551c2c3c6c0560c454ab46bb64baeb2df). |
| `mtmd_gen_state_get_ref_codes` | Returns a borrowed pointer to the state's existing reference tokens and their count. Null states and states without reference tokens return null and count zero. The pointer remains valid until the next reference replacement or state destruction. | Getter declaration and implementation from [`34ff2e047ce520b1d83bd274bf3ff0bfbc72a69b`](https://github.com/ggml-org/llama.cpp/commit/34ff2e047ce520b1d83bd274bf3ff0bfbc72a69b). |

The audio backport includes the actual model implementations, conversion support,
templates, and pronunciation data loading. Kokoro adds `mtmd_gen_inp.speed`,
which the Python structure includes when the new pronunciation export is present.
GGML's operation count increases from 99 to 100. The RPC patch protocol increases
from 10.0.0 to 10.0.1 alongside that operation change.

The Vulkan sleep implementation is outside this backport. HIP and MUSA report
sleep as unsupported. Their existing operations remain separate from the CPU/CUDA
sleep implementation. Only Windows CPU and CUDA have been validated for these
changes.

## Verification

PC 50.2 built and installed a fresh Custom Edition `0.1.0` CUDA wheel from the
backported source. The new tests in
[`tests/test_native_capabilities.py`](../tests/test_native_capabilities.py) verify
all three exports and exercise real Tiny Voca pronunciation, case handling,
buffer bounds, and null/empty reference-state handling. Set
`LLAMA_TEST_TINY_VOCA_MODEL` and `LLAMA_TEST_TINY_VOCA_MMPROJ` to run Tiny Voca,
and set the three `LLAMA_TEST_QWEN_TTS_*` variables to run reference-audio
synthesis. Without those fixture paths the corresponding model cases skip.

Native `test-sleep` passed eight CPU/CUDA cases covering timing, chained sleeps,
aliasing, and byte-for-byte data preservation. Native `test-backend-sched` passed.
The earlier Custom suite passed 1,041 tests and 38 subtests, with nine optional-model
skips. The final 2026-12-01 packaged suite passed 1,052 tests and 38 subtests,
with two intentionally inapplicable LiliCorr parity combinations skipped and no
missing-fixture skips. Evidence: `native-capabilities/final-20261201/final.xml`
under PC 50.2 WorkSpace_1. The focused native capability suite passes Tiny Voca, Kokoro, and
Qwen3-TTS reference-audio synthesis. The original GGUF Qwen3-TTS fixture does
not contain the reference-encoder tensors, so it correctly produced zero codes.
For the populated-code check, PC 50.2 converted the official Qwen3-TTS source
model and its speech-tokenizer weights, then paired the talker GGUF with the
converted speaker-encoder projector. `mtmd_gen_state_set_ref` succeeded and
`mtmd_gen_state_get_ref_codes` returned 288 codes. The reproducible evidence is
in `WorkSpace_1\native-capabilities\reports\qwen3tts-ref-codes-evidence.json`.

The fixture source is [`ggml-org/tiny-voca-GGUF`](https://huggingface.co/ggml-org/tiny-voca-GGUF/tree/cd50a37f77b8b75923624e1d70f9ea202fe4e969)
at revision `cd50a37f77b8b75923624e1d70f9ea202fe4e969`:

| File | SHA256 |
| --- | --- |
| `tiny-voca-F32.gguf` | `6cc38fe1a32ac312d906da6549a142de8cb6a2d0d1f10e63966a8f7c49be72cc` |
| `mmproj-tiny-voca-F32.gguf` | `c70b6ba351335bb72bdd1ae42412f64490816c3accaec2a2c2990fbcfc33c48c` |
| `Qwen3-TTS-12Hz-1.7B-Base-Q4_K_M.gguf` | `8d18c94acb2addd042f97da63c98be144eafa76d0d9495177eab65130cf85129` |
| `mmproj-Qwen3-TTS-12Hz-1.7B-Base-Q8_0.gguf` | `6fd65188839bcd6ecc91b277ad471e22a0edfada4699a0fe82f1165c18cfcce2` |
| `tiny-voca-reference.wav` | `4e15b3dd9d811ee664f5236e76be7bd2f46c3fd60d160e1c8923676597bea924` |
| `Kokoro-82M-F32.gguf` | `be19298184f1a2577eb20e4689f1e2b315cbf474c39e113f192991fef3c85c6e` |
| `mmproj-Kokoro-82M-F16.gguf` | `071d20f53b7c5d64b08a24bff5dfb77c2ea0df843a7c6c2356998a735ec6929d` |

The Qwen3-TTS model and projector came from
[`ggml-org/Qwen3-TTS-12Hz-1.7B-Base-GGUF`](https://huggingface.co/ggml-org/Qwen3-TTS-12Hz-1.7B-Base-GGUF).
The reference WAV is generated by the Tiny Voca fixture and is stored only in
the PC 50.2 validation workspace.

## Repository state

The 2026-12-01 fixture audit additionally demonstrated that BPE ignored the
existing `tokenizer.ggml.normalizer.nfc` metadata. The official Qwen3-VL
embedding tokenizer requests NFC, and decomposed accents differed from its
Hugging Face token IDs. A local Custom Edition correction now honors that
opt-in metadata in the BPE path. It is separate from the four upstream backports.
The focused regression fails before the correction and passes after rebuilding;
it also verifies that disabling NFC preserves raw text and that ASCII token IDs
are unchanged. The corrected validation fixture records NFC metadata while
preserving every tensor byte. Final corpus parity and full-suite evidence are
recorded separately under WorkSpace_1.

After verification, the user approved committing and pushing these changes.
The engine changes are published on the fork's existing `master` branch as
`e44d95f3d0be61519d02da2761d1763d7a5ffb44`; Custom Edition records that exact
revision in its submodule reference. A recursive checkout of this parent
snapshot therefore includes the tested backports and the NFC correction.
Earlier validation reports describe the pre-commit working tree and remain
historical evidence. Publishing Python packages or releases is separate work.
