"""Remove only this run's rejected Inkling fixture staging after recording it."""

from datetime import datetime, timezone
import json
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verification_workspace import configure, destination, write_report

configure()
target = destination('native-capabilities/models/dflash2')
assert target.name == 'dflash2' and target.parent == destination('native-capabilities/models')
assert destination('incorporation/reports/dflash2-compatibility-inspection-20261201.json').is_file()
compatibility = json.loads(destination('incorporation/reports/dflash2-compatibility-inspection-20261201.json').read_text(encoding='utf-8'))
assert compatibility['targetArchitectureInNativeRegistry'] is False
entries = [target, *target.rglob('*')]
record = []
for path in entries:
    path.resolve().relative_to(target.resolve())
    info = path.lstat()
    assert not stat.S_ISLNK(info.st_mode)
    assert not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, path
    record.append({'path': str(path), 'directory': path.is_dir(), 'bytes': info.st_size if path.is_file() else None})
write_report('rejected-inkling-fixture-cleanup-before-20261201.json', {
    'timestampUtc': datetime.now(timezone.utc).isoformat(), 'root': str(target),
    'reason': 'The exact target architecture inkling2_loop is unsupported by this baseline; replaced with verified RedHatAI Qwen3-4B DFlash2.',
    'boundaryAndReparseChecksPassed': True, 'entries': record,
})
for path in sorted(entries, key=lambda p: len(p.parts), reverse=True):
    if path.is_dir():
        path.rmdir()
    else:
        path.unlink()
assert not target.exists()
print(write_report('rejected-inkling-fixture-cleanup-after-20261201.json', {
    'root': str(target), 'exists': target.exists(), 'removedEntries': len(entries),
    'removedFileBytes': sum(item['bytes'] or 0 for item in record),
    'reportsPreserved': True, 'approvedWorkspaceOnly': True,
}), flush=True)
