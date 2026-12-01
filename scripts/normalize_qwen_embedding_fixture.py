"""Preserve Qwen3-VL fixture tensors while recording its official NFC normalizer."""

import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verification_workspace import configure, destination, write_report

configure()
root = destination('native-capabilities')
sys.path[:0] = [str(root / 'conversion-deps'), str(root / 'source/vendor/llama.cpp/gguf-py')]
import gguf

source = root / 'models/qwen3-vl-embedding-8b-Q8_0.gguf'
output = root / 'models/qwen3-vl-embedding-8b-Q8_0-nfc.gguf'
hf_path = root / 'models/qwen3-vl-embedding-8b-hf/tokenizer.json'
hf = json.loads(hf_path.read_text(encoding='utf-8'))
assert hf['normalizer'] == {'type': 'NFC'}
expected = json.loads(destination('incorporation/reports/qwen3vl-tokenizer-hf-20261201.json').read_text(encoding='utf-8'))
assert expected['tokenizerClass'] == 'Qwen2Tokenizer'
assert expected['converterFingerprint'] == 'd4540891389ea895b53b399da6ac824becc30f2fba0e9ddbb98f92e55ca0e97c'
assert hashlib.sha256(hf_path.read_bytes()).hexdigest() == expected['tokenizerFiles']['tokenizer.json']
with source.open('rb') as stream:
    original_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
prior_evidence = json.loads((root / 'reports/qwen3vl-embedding-evidence.json').read_text(encoding='utf-8'))
expected_hash = prior_evidence['files']['models\\qwen3-vl-embedding-8b-Q8_0.gguf']['sha256']
assert original_hash == expected_hash, (original_hash, expected_hash)
assert not output.exists(), 'Preserve the prior output rather than overwriting evidence'
reader = gguf.GGUFReader(source, 'r')
arch = reader.get_field(gguf.Keys.General.ARCHITECTURE).contents()
assert reader.get_field(gguf.Keys.Tokenizer.PRE).contents() == 'qwen2'
writer = gguf.GGUFWriter(output, arch=arch, endianess=reader.endianess)
alignment = reader.get_field(gguf.Keys.General.ALIGNMENT)
if alignment is not None:
    writer.data_alignment = alignment.contents()
for field in reader.fields.values():
    if field.name == gguf.Keys.General.ARCHITECTURE or field.name.startswith('GGUF.') or field.name == gguf.Keys.Tokenizer.NORMALIZER_NFC:
        continue
    subtype = field.types[-1] if field.types[0] == gguf.GGUFValueType.ARRAY else None
    writer.add_key_value(field.name, field.contents(), field.types[0], sub_type=subtype)
writer.add_normalizer_nfc(True)
for tensor in reader.tensors:
    writer.add_tensor_info(tensor.name, tensor.data.shape, tensor.data.dtype, tensor.data.nbytes, tensor.tensor_type)
writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_ti_data_to_file()
for tensor in reader.tensors:
    writer.write_tensor_data(tensor.data, tensor_endianess=reader.endianess)
writer.close()
updated = gguf.GGUFReader(output, 'r')
assert bool(updated.get_field(gguf.Keys.Tokenizer.NORMALIZER_NFC).contents())
assert len(updated.tensors) == len(reader.tensors)
tensor_hashes_match = all(
    a.name == b.name and a.tensor_type == b.tensor_type and a.data.shape == b.data.shape
    and hashlib.sha256(a.data).digest() == hashlib.sha256(b.data).digest()
    for a, b in zip(reader.tensors, updated.tensors)
)
assert tensor_hashes_match
with output.open('rb') as stream:
    output_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
print(write_report('qwen3vl-nfc-fixture-20261201.json', {
    'input': str(source), 'inputSha256': original_hash, 'output': str(output), 'outputSha256': output_hash,
    'tensorBytesPreserved': tensor_hashes_match, 'tensorCount': len(reader.tensors),
    'metadataChange': {'tokenizer.ggml.normalizer.nfc': True},
    'officialTokenizerSha256': expected['tokenizerFiles']['tokenizer.json'],
    'mappingScope': 'Exact staged official tokenizer and fingerprint only; no catch-all converter override remains.',
}), flush=True)
