"""Convert a DFlash checkpoint in the PC 50.2 validation workspace."""

import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verification_workspace import configure
configure()

ROOT = Path(r"C:\Users\AJ\Desktop\WorkSpace_1") / "native-capabilities"
SOURCE = ROOT / "source/vendor/llama.cpp"
sys.path[:0] = [str(ROOT / "conversion-deps"), str(SOURCE), str(SOURCE / "gguf-py")]
from conversion.qwen import DFlashModel
from speculative_fixture_vocab import install_target_vocab_bridge
install_target_vocab_bridge(DFlashModel, 'dflash')
sys.argv = [
    "convert_hf_to_gguf.py",
    str(ROOT / "models/dflash/draft-hf"),
    "--target-model-dir", str(ROOT / "models/dflash/target-hf"),
    "--outtype", "bf16",
    "--outfile", str(ROOT / "models/dflash/Qwen3-4B-DFlash-bf16-converted.gguf"),
]
runpy.run_path(str(SOURCE / "convert_hf_to_gguf.py"), run_name="__main__")
