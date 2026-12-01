"""Read GGUF metadata from the downloaded prefix before acquiring more tensors."""

import json
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verification_workspace import configure, destination, fetch_json, write_report


def read_architecture(path):
    with path.open('rb') as stream:
        magic, version, tensors, fields = struct.unpack('<4sIQQ', stream.read(24))
        assert magic == b'GGUF' and version in (2, 3)

        def string():
            size, = struct.unpack('<Q', stream.read(8))
            assert size < 1024 ** 2
            return stream.read(size).decode('utf-8')

        def value(kind):
            if kind == 8:
                return string()
            if kind == 9:
                element, count = struct.unpack('<IQ', stream.read(12))
                assert count < 1024 ** 2
                return [value(element) for _ in range(count)]
            formats = {0: 'B', 1: 'b', 2: 'H', 3: 'h', 4: 'I', 5: 'i', 6: 'f', 7: '?', 10: 'Q', 11: 'q', 12: 'd'}
            fmt = '<' + formats[kind]
            return struct.unpack(fmt, stream.read(struct.calcsize(fmt)))[0]

        first = {}
        for _ in range(min(fields, 32)):
            key = string()
            kind, = struct.unpack('<I', stream.read(4))
            first[key] = value(kind)
            if key == 'general.architecture':
                return {'architecture': first[key], 'ggufVersion': version,
                        'tensorCount': tensors, 'fieldCount': fields, 'bytesRead': stream.tell()}
        raise ValueError('Architecture not found in bounded prefix metadata inspection')


configure()
prefix = destination('native-capabilities/models/dflash2/Inkling-2-Mini-IQ4_NL.gguf.partial')
metadata = read_architecture(prefix)
registry = destination('native-capabilities/source/vendor/llama.cpp/src/llama-arch.cpp').read_text(encoding='utf-8')
known = set(re.findall(r'\{\s*LLM_ARCH_\w+,\s*"([^"]+)"', registry))
config = json.loads(destination('native-capabilities/models/dflash2/target-hf/config.json').read_text(encoding='utf-8'))
search = fetch_json('https://huggingface.co/api/models?search=DFlash2&limit=100')
result = {'targetRevision': 'ggml-org/Inkling-2-Mini-GGUF@0bdc580634ceac4c4d921f452777bf44228de9af',
          'draftRevision': 'incoai/Inkling-2-Mini-DFlash2@4f9088ea66c21f2b99ed657d1941c306b03e84d2',
          'targetHeader': metadata, 'targetArchitectureInNativeRegistry': metadata['architecture'] in known,
          'hfTargetArchitecture': config['architectures'], 'loopConfig': config.get('text_config', {}).get('loop_config'),
          'currentPublicSearchResults': [entry['id'] for entry in search],
          'conversionFailureEvidence': 'native-capabilities/final-20261201/dflash2-conversion.err',
          'scope': 'Compatibility inspection and conversion attempt, not a successful inference test'}
print(write_report('dflash2-compatibility-inspection-20261201.json', result), flush=True)
print(json.dumps(result, indent=2))
