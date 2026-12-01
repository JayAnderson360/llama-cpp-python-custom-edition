"""Reconcile the existing decision CSV without changing its historical fields."""

import argparse
import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verification_workspace import configure, destination, write_report


def load(relative):
    return json.loads(destination(relative).read_text(encoding='utf-8-sig'))


def suite(name):
    base = destination('native-capabilities/final-20261201')
    result = load(f'incorporation/reports/regression-result-{name}-20261201.json')
    xml = ET.parse(base / (name + '.xml'))
    suites = list(xml.getroot().iter('testsuite'))
    totals = {key: sum(int(s.get(key, 0)) for s in suites) for key in ('tests', 'failures', 'errors', 'skipped')}
    text = (base / (name + '.log')).read_text(encoding='utf-8', errors='replace')
    counts = re.search(r'(\d+) passed(?:, (\d+) skipped)?(?:, (\d+) subtests passed)?(?:, \d+ deselected)? in ', text)
    assert counts, 'Missing authoritative pytest summary'
    passed, skipped, subtests = (int(x or 0) for x in counts.groups())
    assert result['exitCode'] == 0 and totals['errors'] == totals['failures'] == 0
    assert passed + subtests + skipped == totals['tests'], (totals, counts.groups())
    return {'passed': passed, 'skipped': skipped, 'subtests': subtests, 'junit': str(base / (name + '.xml')),
            'command': load(f'incorporation/reports/regression-inputs-{name}-20261201.json')['pytestArgs'],
            'skips': [{'test': t.get('name'), 'reason': t.find('skipped').get('message')}
                      for t in xml.getroot().iter('testcase') if t.find('skipped') is not None]}


def reconcile(apply):
    csv_path = destination('custom-edition-vs-original-cpp-differences.csv')
    before = csv_path.read_bytes()
    encoding = 'utf-8-sig' if before.startswith(b'\xef\xbb\xbf') else 'utf-8'
    rows = list(csv.DictReader(io.StringIO(before.decode(encoding))))
    assert len(rows) == 89 and len(rows[0]) == 7
    original = copy.deepcopy(rows)
    headers = list(rows[0])
    status = 'Current Checklist Status'
    assert all(row['Decision / Incorporation Plan'].strip() and row[status].strip() for row in rows)
    final = destination('native-capabilities/final-20261201/final.xml').exists()
    latest = suite('final' if final else 'full')
    provenance = load('incorporation/reports/isolated-runtime-provenance-20261201.json')
    comparison = load('incorporation/reports/source-snapshot-comparison-20261201.json')
    assert comparison['matches'] and not provenance['wheelVsSnapshotPythonMismatches']
    env = load('incorporation/reports/environment-dispositions-20261201.json')
    assert len(env['python']) == 7 and len(env['backends']) == 7
    dflash2 = 'in progress: compatible Inkling target and draft acquisition/conversion/runtime verification'
    dflash2_pass = False
    dflash2_result = destination('incorporation/reports/regression-result-dflash2-20261201.json')
    if dflash2_result.exists() and load(str(dflash2_result))['exitCode'] == 0:
        dflash2_suite = suite('dflash2')
        assert dflash2_suite['passed'] >= 1
        dflash2_pass = True
        dflash2 = 'real Qwen3-4B / RedHatAI DFlash2 selected runtime verification passed on PC 50.2'
    counts = f"{latest['passed']} passed, {latest['subtests']} subtests passed, {latest['skipped']} skipped"
    fresh = 'incorporation/reports/isolated-runtime-provenance-20261201.json'
    regression = 'native-capabilities/final-20261201/' + ('final.xml' if final else 'full.xml')
    evidence = {
        'baseline': ['incorporation/reports/upstream-review.json', 'incorporation/reports/source-snapshot-comparison-20261201.json'],
        'package': [fresh, 'incorporation/reports/fresh-wheel-current-20261201.json'],
        'server': [regression, 'incorporation/reports/native-matrix.json', 'incorporation/reports/network-matrix.json'],
        'models': [regression, 'incorporation/reports/lilicorr-layer-normalization-20261201.json'],
        'environment': ['incorporation/reports/environment-dispositions-20261201.json'],
        'docker': ['incorporation/reports/docker-local-20261125-docker-summary.json', 'incorporation/reports/resumed-provenance-inventory-20261201.json'],
    }
    if final:
        assert dflash2_pass, 'Final ledger needs the selected real DFlash2 result'
        parity = load('incorporation/reports/qwen3vl-tokenizer-parity-20261201.json')
        assert not parity['mismatches'] and parity['cases'] == 14
        assert load('incorporation/reports/regression-result-bpe-nfc-20261201.json')['exitCode'] == 0
        evidence['models'] += ['incorporation/reports/qwen3vl-tokenizer-parity-20261201.json',
                               'incorporation/reports/qwen3vl-nfc-fixture-20261201.json',
                               'incorporation/reports/dflash2-qwen3-target-vocab-20261201.json']
    groups = {
        'baseline': [1, 15, 16, 17, 18, 21, 22, 35, 46, 47, 49, 54, 55, 71, 76, 86],
        'package': [3, 4, 5, 6, 7, 9, 10, 11, 56, 57, 58, 59, 60, 61, 62, 63, 64, 73, 74, 88],
        'server': list(range(19, 21)) + list(range(23, 35)) + list(range(36, 46)) + [48, 51, 52, 68, 69, 72, 77, 78, 79, 80, 81, 83, 84, 85],
        'models': [50, 53, 70, 87], 'environment': [8, 66], 'docker': [65, 67, 82],
    }
    row_group = {index: group for group, indexes in groups.items() for index in indexes}
    descriptions = {
        'baseline': 'Reviewed and retained as the Custom baseline. Original CPP 98c25a5 is a selective reference; existing targeted changes retain their review evidence.',
        'package': 'Current source metadata and rebuilt Windows cp313 CUDA/RPC wheel reviewed. Distribution llama_cpp_python_custom_edition 0.1.0, llama_cpp import, JayAnderson360 metadata, MIT notices, and NumPy 2.3.2 retained. Other runtime/ABI coverage is separately dispositioned.',
        'server': 'Advanced remains the sole packaged server. Current packaged regressions passed (' + counts + '). Prior native/network evidence is retained for unchanged server code; compatibility, opt-in structured output, authentication/CORS and model switching retain coverage.',
        'models': 'Audio/reference codes, EmbeddingGemma, Qwen3-VL 8B, Gemma4, DFlash and corrected LiliCorr have scoped runtime evidence. The Qwen tokenizer audit found missing NFC handling, addressed by an opt-in native fix, byte-preserved fixture tensors and 14-case tokenizer parity. DFlash2: ' + dflash2 + '.',
        'environment': 'Individual Python, OS and backend dispositions recorded. Windows cp313, CPU/CUDA and supplemental Linux results are scoped separately. MinGW cp314 ABI mismatch, missing runtimes/toolchains/hosts remain unverified prerequisites, not passes.',
        'docker': 'Existing four-variant Docker and release/index evidence retained under the approved temporary local exception. Task resources removed; residual disk/log state explicitly accepted by the user on 2026-12-01. No further Docker cleanup or local testing is required.',
    }
    special = {
        2: 'Working tree remains uncommitted. Current PC 50.2 package/source verification passed. No commits, staging, pushes, publication or permanent engine-pin update performed.',
        12: 'JayAnderson360/llama.cpp remains the selected fork. Engine checkout is 8c16babba5d4c66e28a19d86e572e4b04f522d52 with uncommitted backports; source hashes match PC 50.2.',
        13: 'Engine checkout baseline 8c16bab with uncommitted backports differs from parent committed/indexed gitlink 1fdda89a4d16521152aa3ad65a5c51ca8d01b071. No new permanent pin was staged or committed. A fresh committed clone does not contain these dirty backports.',
        14: 'Historical timestamp retained. Current backports have no new committed revision or timestamp.',
        31: 'The later approved ordered-models decision is implemented: unique aliases, first default, one resident model, FIFO switching after active work, failure recovery and no eager loading when listing models. Historical single-model comparison text is preserved.',
        50: 'Tiny Voca, Kokoro and Qwen3-TTS synthesis and reference-code edge cases pass in the current packaged suite. Earlier populated retrieval returned 288 codes. Conditioning reset, replacement, empty/null and malformed media retain coverage.',
        53: 'DFlash block-limit/retry and corrected LiliCorr block-limit/retry and native-state parity passed. The prior LiliCorr layer mapping is superseded by the audited conversion. DFlash2: ' + dflash2 + '.',
        70: 'Current packaged PC 50.2 suite: ' + counts + '. DFlash2: ' + dflash2 + '. Conditional non-LiliCorr parity skips are not missing fixture coverage.',
        75: 'Fork origin and engine checkout baseline preserved; uncommitted native backports remain local. Parent gitlink remains at the older committed/indexed revision. Standalone llama.cpp checkout remains excluded and unchanged.',
        87: 'Current packaged PC 50.2 suite: ' + counts + '. DFlash2: ' + dflash2 + '. Cleanup acceptance recorded; final review is ' + ('ready for closure after the evidence audit' if final and dflash2_pass else 'pending DFlash2 and final evidence reconciliation') + '.',
        89: 'No commit, push, release, publication, staging or permanent pin update performed. Those actions require explicit user approval after verification closure.',
    }
    audited = []
    for index, row in enumerate(rows, 1):
        group = row_group.get(index, 'baseline')
        refs = evidence[group]
        for relative in refs:
            assert destination(relative).is_file(), relative
        row[status] = special.get(index, descriptions[group]) + ' Review 2026-12-01: incorporation/reports/decision-ledger-audit-20261201.json, row ' + str(index) + '.'
        audited.append({'row': index, 'area': row['Area'], 'disposition': row[status],
            'previousStatus': original[index - 1][status], 'evidence': refs,
            'commandReference': 'incorporation/reports/regression-inputs-' + ('final' if final else 'full') + '-20261201.json',
            'environmentReference': 'incorporation/reports/environment-dispositions-20261201.json'})
    protected = [column for column in headers if column != status]
    assert all(all(old[key] == new[key] for key in protected) for old, new in zip(original, rows))
    output = io.StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=headers, quoting=csv.QUOTE_ALL, lineterminator='\r\n')
    writer.writeheader()
    writer.writerows(rows)
    after = output.getvalue().encode(encoding)
    assert list(csv.DictReader(io.StringIO(after.decode(encoding)))) == rows
    assert b'\n' not in after.replace(b'\r\n', b'')
    report = {'rows': 89, 'columns': headers, 'protectedColumns': protected,
        'protectedColumnsPreserved': True, 'lineEndings': 'CRLF', 'regression': latest,
        'dflash2': dflash2, 'dflash2RuntimePassed': dflash2_pass,
        'cleanup': 'accepted by user on 2026-12-01; exact restoration is not claimed',
        'verificationPrerequisitesSatisfied': bool(final and dflash2_pass),
        'goalComplete': False, 'finalHumanReadableReviewRequired': True, 'rowAudit': audited,
        'beforeSha256': hashlib.sha256(before).hexdigest(), 'afterSha256': hashlib.sha256(after).hexdigest(),
        'applied': bool(apply)}
    if apply:
        backup = destination('incorporation/reports/decision-ledger-before-resume-20261201.csv')
        if not backup.exists():
            backup.write_bytes(before)
        csv_path.write_bytes(after)
    print(write_report('decision-ledger-audit-20261201.json', report))
    print(json.dumps({key: report[key] for key in ('rows', 'protectedColumnsPreserved', 'regression', 'dflash2', 'goalComplete', 'applied')}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    configure()
    reconcile(args.apply)
