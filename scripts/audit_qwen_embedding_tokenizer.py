"""Audit the earlier Qwen3-VL fixture tokenizer adaptation without network access."""

import argparse
import ast
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verification_workspace import configure, destination, write_report


def main(mode):
    configure()
    root = destination('native-capabilities')
    hf_dir = root / 'models/qwen3-vl-embedding-8b-hf'
    report = destination('incorporation/reports/qwen3vl-tokenizer-hf-20261201.json')
    if mode == 'hf':
        sys.path.insert(0, str(root / 'conversion-deps'))
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(hf_dir, local_files_only=True, trust_remote_code=False)
        converter = root / 'source/vendor/llama.cpp/conversion/base.py'
        tree = ast.parse(converter.read_text(encoding='utf-8'))
        function = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'get_vocab_base_pre')
        assignment = next(n for n in function.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'chktxt' for t in n.targets))
        probe = ast.literal_eval(assignment.value)
        texts = [probe, '', 'Hello world.', 'query: A cat on a sofa.', 'passage: Hello.',
            '中文与日本語と한국어', 'مرحبا بالعالم', 'café naïve e\u0301', '🚀😶\u200d🌫️✅🦙',
            '  leading and trailing  ', '\t\tline\nnext\r\n', '123456789 3.1415926',
            "I've been told he's there; we're ready.", '<|im_start|>user\nhello<|im_end|>']
        result = {'python': sys.version, 'tool': 'transformers.AutoTokenizer(local_files_only=True, trust_remote_code=False)',
            'tokenizerClass': type(tokenizer).__name__,
            'tokenizerFiles': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in hf_dir.glob('*token*.json') if p.is_file()},
            'converterFingerprint': hashlib.sha256(str(tokenizer.encode(probe)).encode()).hexdigest(),
            'cases': [{'text': t, 'ids': tokenizer.encode(t, add_special_tokens=False)} for t in texts]}
        print(write_report(report.name, result), flush=True)
        print(json.dumps({k: result[k] for k in ('tokenizerClass', 'converterFingerprint')}, indent=2))
        return
    sys.path[:0] = [str(root / 'final-20261201/install'), str(destination('incorporation/install'))]
    cuda = destination('gpu-env/Library/bin')
    handle = os.add_dll_directory(str(cuda))
    os.environ['PATH'] = str(cuda) + os.pathsep + os.environ['PATH']
    for key in ('LLAMA_CPP_LIB', 'MTMD_CPP_LIB'):
        os.environ.pop(key, None)
    from llama_cpp import Llama
    expected = json.loads(report.read_text(encoding='utf-8'))
    mismatches = []
    with closing(Llama(model_path=str(root / 'models/qwen3-vl-embedding-8b-Q8_0-nfc.gguf'),
                       vocab_only=True, n_ctx=512, n_gpu_layers=0, verbose=False)) as model:
        for case in expected['cases']:
            actual = model.tokenize(case['text'].encode(), add_bos=False, special=True)
            if actual != case['ids']:
                mismatches.append({'text': case['text'], 'expected': case['ids'], 'actual': actual})
    result = {'python': sys.version, 'cases': len(expected['cases']), 'mismatches': mismatches,
              'converterFingerprint': expected['converterFingerprint'], 'fixtureMapping': 'qwen2',
              'priorAdaptation': 'Earlier validation snapshot broadly mapped unknown tokenizer fingerprints to qwen2; that snapshot override has been removed.',
              'scope': 'Tokenizer parity on the converter fingerprint corpus and representative text; separate from embedding quality or universal tokenizer equivalence.'}
    previous = destination('incorporation/reports/qwen3vl-tokenizer-parity-20261201.json')
    saved = previous.with_name('qwen3vl-tokenizer-parity-before-nfc-20261201.json')
    if previous.exists() and not saved.exists():
        from shutil import copy2
        copy2(previous, saved)
    print(write_report('qwen3vl-tokenizer-parity-20261201.json', result), flush=True)
    assert not mismatches, mismatches


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('hf', 'native'))
    main(parser.parse_args().mode)
