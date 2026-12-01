"""Convert the pinned DFlash2 fixture using matching official target metadata."""

import runpy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verification_workspace import configure, destination, write_report

configure()
root = destination('native-capabilities')
source = root / 'source/vendor/llama.cpp'
sys.path[:0] = [str(root / 'conversion-deps'), str(source), str(source / 'gguf-py')]
draft = root / 'models/dflash2-qwen3/draft-hf'
assert (draft / 'model.safetensors').is_file()
config = json.loads((draft / 'config.original.json').read_text(encoding='utf-8'))
assert config['architectures'] == ['DFlash2DraftModel']
assert config['speculators_config']['verifier']['name_or_path'] == 'Qwen/Qwen3-4B'
adapted = {**config, **config['transformer_layer_config']}
adapted['is_causal'] = not config['sliding_window_non_causal']
adapted['dflash_config'] = {key: config[key] for key in (
    'block_size', 'mask_token_id', 'conv_group_size', 'conv_kernel_size', 'selector_rank', 'selector_top_k')}
adapted['dflash_config']['target_layer_ids'] = [index - 1 for index in config['aux_hidden_state_layer_ids']]
(draft / 'config.json').write_text(json.dumps(adapted, indent=2) + '\n', encoding='utf-8')
write_report('dflash2-qwen3-config-adaptation-20261201.json', {
    'revision': 'RedHatAI/Qwen3-4B-speculator.dflash2@27aa911ddb040c61adeeade08e92949e24c9e17b',
    'original': str(draft / 'config.original.json'), 'normalized': str(draft / 'config.json'),
    'auxHiddenStateIds': config['aux_hidden_state_layer_ids'],
    'converterDecoderLayerIds': adapted['dflash_config']['target_layer_ids'],
    'ggufTargetLayers': config['aux_hidden_state_layer_ids'],
    'flattenedTransformerConfig': True, 'causalAttention': adapted['is_causal'],
    'sampleFromAnchor': config['sample_from_anchor'],
    'reason': 'Normalize the published speculators schema to the vendored DFlash2 converter schema, preserving original config and exact target vocabulary.',
})
from conversion.qwen import DFlashModel
from speculative_fixture_vocab import install_target_vocab_bridge
install_target_vocab_bridge(DFlashModel, 'dflash2-qwen3')
original_parameters = DFlashModel.set_gguf_parameters


def set_parameters(self):
    original_parameters(self)
    self.gguf_writer.add_sample_from_anchor(config['sample_from_anchor'])


DFlashModel.set_gguf_parameters = set_parameters
output = root / 'models/dflash2-qwen3/Qwen3-4B-DFlash2-bf16.gguf'
assert not output.exists(), 'Preserve prior conversion outputs'
sys.argv = [str(source / 'convert_hf_to_gguf.py'), str(draft),
            '--target-model-dir', str(root / 'models/dflash/target-hf'), '--outtype', 'bf16',
            '--outfile', str(output)]
runpy.run_path(str(source / 'convert_hf_to_gguf.py'), run_name='__main__')
