"""Assert completion evidence and save the final report inside WorkSpace_1."""

import csv
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from completion_evidence import load, suite
from verification_workspace import configure, destination, write_report

configure()
review = load('incorporation/reports/local-source-final-review-20261201.json')
ledger = load('incorporation/reports/decision-ledger-audit-20261201.json')
comparison = load('incorporation/reports/source-snapshot-comparison-20261201.json')
provenance = load('incorporation/reports/isolated-runtime-provenance-20261201.json')
fixtures = load('incorporation/reports/final-fixture-audit-20261201.json')
parity = load('incorporation/reports/qwen3vl-tokenizer-parity-20261201.json')
environment = load('incorporation/reports/environment-dispositions-20261201.json')
assert review['parentDiffCheckExit'] == review['vendorDiffCheckExit'] == 0
assert not review['standaloneStatus'] and not review['sourceHelperBytecodeDirectoryExists']
assert review['noCommitPushPublicationOrStagingPerformed']
assert comparison['matches'] and not provenance['wheelVsSnapshotPythonMismatches']
assert not provenance['unmetDeclaredRequirements']
assert ledger['applied'] and ledger['protectedColumnsPreserved'] and ledger['rows'] == 89
assert ledger['verificationPrerequisitesSatisfied'] and ledger['dflash2RuntimePassed']
assert not parity['mismatches'] and parity['cases'] == 14
assert load('incorporation/reports/regression-result-bpe-nfc-20261201.json')['exitCode'] == 0
assert not load('incorporation/reports/rejected-inkling-fixture-cleanup-after-20261201.json')['exists']
full = suite('final')
assert full['passed'] == 1052 and full['subtests'] == 38 and full['skipped'] == 2
assert all(s['reason'] == 'LiliCorr state-batch parity requires a LiliCorr sidecar' for s in full['skips'])
original_csv = destination('incorporation/reports/decision-ledger-before-resume-20261201.csv').read_bytes()
current_csv = destination('custom-edition-vs-original-cpp-differences.csv').read_bytes()
before = list(csv.DictReader(io.StringIO(original_csv.decode('utf-8-sig'))))
after = list(csv.DictReader(io.StringIO(current_csv.decode('utf-8-sig'))))
assert len(before) == len(after) == 89
protected = [c for c in after[0] if c != 'Current Checklist Status']
assert all(all(a[key] == b[key] for key in protected) for a, b in zip(before, after))
assert all(row['Current Checklist Status'].strip() for row in after)
assert b'\n' not in current_csv.replace(b'\r\n', b'')
helper_hashes = {}
for relative, expected in review['currentSourceFiles'].items():
    if relative.startswith('scripts/'):
        path = destination('native-capabilities/' + Path(relative).name)
    else:
        path = destination('native-capabilities/source/' + relative)
    assert path.is_file(), path
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    assert actual == expected, (relative, expected, actual)
    helper_hashes[relative] = actual
assert len(environment['python']) == 7 and len(environment['backends']) == 7
result = {
    'timestampUtc': datetime.now(timezone.utc).isoformat(), 'goalComplete': True,
    'acceptanceDefinition': 'Every item has runtime evidence or an explicit environment disposition; limitations are not passing tests.',
    'items': {
        '1': 'verified audio synthesis', '2': 'verified populated reference codes and edge cases',
        '3': 'verified acquired optional-model checks, including DFlash2 and corrected LiliCorr/Qwen3-VL',
        '4': 'recorded Docker functional passes and user-accepted cleanup residual',
        '5': 'recorded release/index tooling passes; no publication',
        '6': 'Windows CPython 3.13 verified; supplemental Linux 3.10/3.15 and individual untested-version prerequisites',
        '7': 'Windows and supplemental Linux-container evidence; other host/architecture prerequisites dispositioned',
        '8': 'CPU/CUDA functional evidence; other backends individually dispositioned without performance claims',
        '9': 'final package/source/native/fixture hashes, full regression and 89-row historical-field preservation verified'},
    'regression': full, 'provenance': provenance, 'fixtureAudit': fixtures,
    'sourceSnapshotComparison': comparison, 'localSourceReview': review,
    'transferredSourceHashes': helper_hashes,
    'csv': {'path': str(destination('custom-edition-vs-original-cpp-differences.csv')),
            'rows': 89, 'columns': 7, 'protectedColumnsComparedWithPreResumeBackup': protected,
            'protectedFieldsPreserved': True, 'sha256': hashlib.sha256(current_csv).hexdigest()},
    'cleanupAcceptance': load('incorporation/reports/resumed-provenance-inventory-20261201.json')['cleanup'],
    'limitations': environment,
    'freshCloneLimitation': 'Parent HEAD/index gitlink remains 1fdda89; vendor checkout is 8c16bab plus uncommitted backports and the local NFC correction. A committed clone does not reproduce this working tree.',
    'approvalGatedWork': ['Commit reviewed engine changes', 'Publish engine revision', 'Update parent gitlink',
                          'Commit/push parent changes', 'Release or package-index publication'],
    'noNewLocalDockerWork': True,
    'boundaryScope': 'Task-specific paths and transfer/source hashes checked; no whole-machine forensic claim.',
    'incidents': [
        'Four November 26 verification bytecode files were found in the local source checkout and removed with the empty directory; see source-bytecode-cleanup-20261201.json.',
        'Overlapping Inkling retries were stopped and quarantined; the unsupported target staging was removed after saving evidence. The replacement RedHatAI draft passed its public hash before testing.',
        'An earlier validation-only unknown-tokenizer fallback and LiliCorr layer shift were superseded by exact-vocabulary conversion, normalization audit, regression and final suite.'],
}
evidence_path = write_report('custom-edition-completion-20261201.json', result)
lines = ['# Custom Edition completion review', '',
    'Completed 2026-12-01 under the approved evidence-or-environment-disposition definition.', '',
    '**Final PC 50.2 packaged suite: 1,052 passed, 38 subtests passed, 2 intentionally inapplicable parity combinations skipped, zero failures.**', '',
    '| Item | Disposition |', '| --- | --- |']
lines += [f'| {number} | {status} |' for number, status in result['items'].items()]
lines += ['', '## Corrections verified during final review', '',
    '- Reconciled stale validation snapshot files and rebuilt the cp313 wheel with NumPy 2.3.2. Declared package/server/test requirements are satisfied.',
    '- Corrected LiliCorr hidden-state layer IDs and ran interrupted retry plus native-state parity.',
    '- Verified RedHatAI/Qwen3-4B-speculator.dflash2 at its immutable revision and published SHA256, converted against the exact Qwen3-4B target vocabulary, and passed real-model verification/retry.',
    '- Fixed native BPE NFC handling only for explicitly enabled metadata. The new regression failed before the fix and passed after rebuilding. Qwen3-VL tokenizer parity matches all 14 audited cases; all 398 fixture tensors are byte-preserved.',
    '- Preserved all six historical/decision columns across all 89 CSV rows, comparing against the pre-resume backup.', '',
    '## Evidence and reproduction', '',
    f'- Full suite: `{full["junit"]}` and adjacent `final.log`.',
    '- Command and fixture environment: `incorporation/reports/regression-inputs-final-20261201.json`.',
    '- Launcher: workspace CPython 3.13, `native-capabilities/final_verification.py tests --focus final`.',
    '- Package, DLL, build-input hashes and installed dependencies: `isolated-runtime-provenance-20261201.json`.',
    '- Full engine/package/test snapshot comparison: `source-snapshot-comparison-20261201.json`.',
    '- Converted fixture hashes and metadata: `final-fixture-audit-20261201.json`.',
    '- Row-by-row decisions/evidence: `decision-ledger-audit-20261201.json`.', '',
    '## Environment limits', '',
    'CPU/CUDA checks are functional validation, not cross-backend performance benchmarks. Windows CPython 3.13 and supplemental Linux-container 3.10/3.15 results are separate. Each untested Python version, OS/architecture and GPU backend has its own prerequisite in `environment-dispositions-20261201.json`. MinGW Python 3.14 has an observed dependency ABI mismatch. Vulkan/SYCL hardware detection is not runtime verification.', '',
    '## Boundaries, cleanup and approval', '',
    'Source edits remain in the Custom Edition GitHub checkout. Models, builds, caches, test execution and reports remain in PC 50.2 WorkSpace_1. The standalone llama.cpp checkout is clean. Task bytecode left from November 26 was removed from the source checkout. Rejected Inkling partials/caches were removed with recorded path/reparse checks; evidence was preserved.', '',
    'The user accepted Docker cleanup as "cleaned as it can get." Disk allocation and log/metadata residuals remain acknowledged; byte-for-byte restoration is not claimed. No Docker/WSL changes were made during this resumed execution.', '',
    result['freshCloneLimitation'], '',
    'No commit, push, publication, release, staging or permanent engine-pin change was performed. Those actions remain approval-gated and are separate from this completed verification goal.', '',
    '## Recorded execution incidents', '']
lines += ['- ' + incident for incident in result['incidents']]
lines += ['', 'Detailed machine-readable review: `' + evidence_path + '`.', '']
report_path = destination('incorporation/reports/custom-edition-completion-20261201.md')
report_path.write_text('\n'.join(lines), encoding='utf-8')
ledger['goalComplete'] = True
ledger['finalHumanReadableReviewRequired'] = False
ledger['finalReport'] = str(report_path)
write_report('decision-ledger-audit-20261201.json', ledger)
print(evidence_path)
print(str(report_path))
print('NINE_ITEMS_CLEARED_WITH_SCOPED_EVIDENCE')
