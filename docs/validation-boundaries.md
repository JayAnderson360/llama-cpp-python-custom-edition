# Validation boundaries

## Cleanup acceptance, 2026-12-01

The user accepted the local Docker cleanup as "cleaned as it can get."
The last direct inventory found no task containers, images, or build cache;
the original RabbitMQ image and volume were preserved. The temporary validation
folder was absent. Docker's VHDX measured 2,901,409,792 bytes against the
2,075,131,904-byte baseline, and runtime logs retained project references.
Exact restoration is not claimed. Docker was subsequently running again;
the historical stopped-state reports below do not describe its current state.
Do not delete the disk, erase logs, compact it, or shut down the user's runtime
under the superseded cleanup request. No further local Docker work is required.
Remaining validation resumes on PC 50.2 inside WorkSpace_1.

Custom Edition source work belongs in
`C:\Users\J.A.X\Documents\GitHub\llama-cpp-python-custom-edition`.
Validation artifacts belong in `C:\Users\AJ\Desktop\WorkSpace_1`.
The standalone `C:\Users\J.A.X\Documents\GitHub\llama.cpp` checkout is
read-only for this project.

The validation workspace may contain model files, source snapshots used as
build input, wheel files, Python environments, package caches, conversion
outputs, test logs, reports, and the decision CSV. Each process that supports
an explicit cache or temporary-directory setting should point it below the
validation workspace.

## Docker boundary

Docker image build context, model mounts, container output, exported images,
test reports, and application logs can be placed below `WorkSpace_1`.

Windows Docker Desktop also requires system-level locations and services for
the Docker client, daemon, named pipes, application configuration, engine
data, image layers, VM or WSL2 storage, networking, and installer logs. Those
components use locations outside `WorkSpace_1`. The PC 50.2 workspace rule
therefore prevents installing Docker Desktop or enabling WSL there.

## Approved temporary local exception

The user approved using the source PC's existing Docker Desktop and WSL
installation temporarily to advance the nine remaining verification items.
The temporary build context is
`C:\Users\J.A.X\Documents\GitHub\_custom_edition_docker_validation_20261125`.
This exception covers task-specific container builds, runtime checks, and
release-tool checks. Source fixes still belong in the Custom Edition repository.

The initial Docker inventory contains no containers, the existing
`rabbitmq:4.0-management` image, one existing volume, and the three default
Docker networks. Docker Desktop's Linux daemon and the `docker-desktop` WSL
distribution were stopped. Cleanup must remove the run's containers, images,
build cache, fixtures, and temporary folder, preserve the initial resources,
and restore the stopped daemon and distribution state.

Save test results and cleanup evidence under the existing PC 50.2
`WorkSpace_1\incorporation\reports` directory. Record the local host exception
in the checklist alongside the existing PC 50.2 results. Docker's internal
logs and virtual-disk metadata change when the runtime starts and builds images.
Artifact cleanup and shutdown do not restore those bytes to their earlier state.

### Recorded result on 2026-11-25

All four Docker variants built and passed their startup and shutdown checks.
The installed Linux CPU CPython 3.15 and CUDA CPython 3.10.12 packages each
passed 915 tests and 38 subtests, with 137 fixture or RPC skips. These are
supplemental results from the approved local exception, separate from the
PC 50.2 Windows evidence. They do not establish model-dependent checks whose
fixtures were absent from the containers.

Task containers, images, build cache, and Buildx references were removed.
Docker Desktop and its WSL distribution were stopped, preserving the existing
RabbitMQ image, volume, and default networks. The verified temporary folder was
removed recursively only after its absolute path was checked and no reparse
points remained. Its dependency junction was removed without traversing the
shared runtime. Docker's data disk remains 2,860,515,328 bytes versus
2,075,131,904 bytes before the run; runtime logs and metadata also changed.
Byte-for-byte restoration is not claimed because Docker runtime logs, metadata,
and the data disk changed.

The decision CSV and verification artifacts are saved under PC 50.2
`WorkSpace_1`. The final cleanup record is
`incorporation/reports/docker-local-20261125-cleanup.json`; image, runtime,
release-tool, test, source-review, and hash manifests share that report prefix.
The temporary exception does not authorize future local testing or downloads
outside the nine-item plan.

SFTP file access to PC 50.2 remains available. The command-access probe failed
with an incompatible-shell startup error. Further conversions and test runs
require restored command access; an SFTP transfer alone is not test evidence.

On 2026-11-26, a second harmless `echo` probe through the saved WinSCP session
authenticated successfully but timed out while opening the remote command
channel, including when the requested shell was set to `powershell.exe`. No
remote command or model test was started by that probe.

The later approved SSH session restored command execution on PC 50.2. Within
`WorkSpace_1`, Qwen3-VL 8B embedding readiness passed after conversion,
Qwen3-TTS populated reference-code retrieval returned 288 codes, and the
Gemma4 shared-MTP real-model test passed. That historical session still lacked
DFlash-family fixtures. The later 2026-12-01 execution supersedes that gap for
DFlash and corrected LiliCorr, and acquires a compatible RedHatAI Qwen3-4B
DFlash2 checkpoint. Current dispositions and exact test evidence are maintained
in `docs/completion-plan.md` and the WorkSpace_1 decision ledger.
