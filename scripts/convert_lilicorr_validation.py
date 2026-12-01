"""Convert a LiliCorr checkpoint in the PC 50.2 validation workspace."""

import runpy
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verification_workspace import configure, destination, write_report

configure()

ROOT = Path(r"C:\Users\AJ\Desktop\WorkSpace_1") / "native-capabilities"
SOURCE = ROOT / "source/vendor/llama.cpp"
original = ROOT / 'models/lilicorr/draft-hf/config.original.json'
config = json.loads(original.read_text(encoding='utf-8'))
adapted = {**config, **config['transformer_layer_config']}
# aux_hidden_state_layer_ids indexes the hidden-state tuple, whose entry zero
# is the embedding output. DFlash's converter takes zero-based decoder-layer
# IDs and adds one when writing target_layers; mirror DSpark's normalization.
layers = [int(index) - 1 for index in config['aux_hidden_state_layer_ids']]
assert all(index >= 0 for index in layers)
adapted['dflash_config'] = {
    'block_size': config['block_size'], 'mask_token_id': config['mask_token_id'],
    'target_layer_ids': layers,
    **{key: value for key, value in config.items() if key.startswith('lilicorr_')},
}
stage = destination('native-capabilities/models/lilicorr/draft-hf-audited')
stage.mkdir(parents=True, exist_ok=True)
(stage / 'config.json').write_text(json.dumps(adapted, indent=2) + '\n', encoding='utf-8')
weights = ROOT / 'models/lilicorr/draft-hf/model.safetensors'
staged_weights = stage / weights.name
if not staged_weights.exists():
    os.link(weights, staged_weights)
assert os.path.samefile(weights, staged_weights)
write_report('lilicorr-layer-normalization-20261201.json', {
    'originalConfig': str(original),
    'originalConfigSha256': hashlib.sha256(original.read_bytes()).hexdigest(),
    'adaptedConfig': str(stage / 'config.json'),
    'adaptedConfigSha256': hashlib.sha256((stage / 'config.json').read_bytes()).hexdigest(),
    'auxHiddenStateIds': config['aux_hidden_state_layer_ids'],
    'converterInputDecoderLayerIds': layers,
    'expectedGgufTargetLayers': [index + 1 for index in layers],
    'normalizationReference': 'vendor/llama.cpp/conversion/qwen.py:DSparkModel.__init__',
    'priorConversion': 'Prior selected parity test used target_layers shifted by one; superseded by audited conversion and rerun.',
})
sys.path[:0] = [str(ROOT / "conversion-deps"), str(SOURCE), str(SOURCE / "gguf-py")]
from conversion.nemotron import LiLiCorrDraftModel
from speculative_fixture_vocab import install_target_vocab_bridge
install_target_vocab_bridge(LiLiCorrDraftModel, 'lilicorr')
sys.argv = [
    "convert_hf_to_gguf.py",
    str(stage),
    "--target-model-dir", str(ROOT / "models/dflash/target-hf"),
    "--outtype", "bf16",
    "--outfile", str(ROOT / "models/lilicorr/Qwen3-4B-LiliCorr-bf16-vocab-audited.gguf"),
]
runpy.run_path(str(SOURCE / "convert_hf_to_gguf.py"), run_name="__main__")
