# Custom Edition remaining-work plan

Updated 2026-12-01. This plan supersedes older remaining-work summaries without
discarding their passing results. The phases below retain the execution contract;
the current closure record and acceptance evidence are summarized first.

## Authorized publication follow-up, 2026-12-01

After accepting verification closure, the user explicitly approved committing
and pushing the reviewed changes. No feature branches are created: the engine
uses its existing `master` branch and Custom Edition its existing `main` branch.
Engine commit `e44d95f3d0be61519d02da2761d1763d7a5ffb44` is published to
`JayAnderson360/llama.cpp`; this parent snapshot pins that exact revision.
The validation results below describe the same tested runtime source before
committing. Their historical references to an uncommitted tree and the older
gitlink describe that verification snapshot, not the published parent snapshot.
The validation helpers preserve that evidence-phase record. Publishing releases
or packages remains outside this commit/push authorization.

## Goal and completion contract

Complete the approved Custom Edition incorporation work and all nine verification
dispositions. Preserve Advanced as the sole server, the independent Custom
Edition identity, opt-in structured output, and alias-based on-demand serving
with one resident model. Every runnable check needs reproducible evidence;
unavailable environments need specific prerequisites and an honest disposition.
An environment disposition is not a test pass.

Cleanup is a separate acceptance requirement. Removing task artifacts does not
establish restoration of Docker's original disk, logs, or metadata. Do not mark
the overall goal complete while that requirement is unresolved. If exact
restoration cannot be established without a pre-run backup, explain the remaining
effects and obtain an explicit decision rather than silently redefining success.

On 2026-12-01 the user explicitly accepted the remaining Docker state as
"cleaned as it can get." This settles the cleanup acceptance requirement;
it does not assert byte-for-byte restoration. The last direct inventory preserved
the original RabbitMQ image and volume, with no task containers or build cache.
The VHDX was 2,901,409,792 bytes versus the original 2,075,131,904 bytes;
runtime log references remain. Do not delete or compact the disk, erase logs,
or stop the subsequently restarted Docker runtime to pursue the superseded
restoration request. The temporary local testing exception is no longer needed.

The user resumed execution on 2026-12-01. SSH access was restored and verified.
The earlier pause and Docker-restoration blocker no longer describe the work.

## Resumed execution, 2026-12-01

SSH command access to PC 50.2 is working. The source comparison matches all
4,295 engine files, 23 package Python files, and 11 test files after reconciling
three stale validation-snapshot files. The wheel was rebuilt in WorkSpace_1.
The isolated Windows CPython 3.13 runtime uses NumPy 2.3.2, avoiding the mixed
CPython 3.15 dependencies in the older validation installation.

The first refreshed packaged suite passed 1,050 tests and 38 subtests, with
three skips. Later verification superseded that snapshot: the final suite passed
1,052 tests and 38 subtests, with two conditional non-LiliCorr parity skips and
no missing-fixture skips or failures. The corrected LiliCorr conversion preserves published
hidden-state indices [2, 10, 18, 26, 34]; the earlier conversion shifted them
by one. Both interrupted-generation retry and native-state parity now pass.

The Inkling candidate was rejected: its GGUF architecture `inkling2_loop` is
absent from the selected native registry, and its converter architecture is
unsupported. The incomplete download was stopped, its rejected staging removed,
and reports retained. DFlash2 instead passed with the existing Qwen3-4B target
and `RedHatAI/Qwen3-4B-speculator.dflash2@27aa911ddb040c61adeeade08e92949e24c9e17b`.
The downloaded checkpoint matched its published SHA256. Conversion preserves
the published hidden-state layer IDs and copies the exact pinned target vocab.
The selected block-limit/verification/interrupted-retry test passed on CUDA.

The Qwen3-VL tokenizer audit exposed omitted NFC normalization for decomposed
accents. A local engine correction honors the existing explicit NFC metadata;
the focused regression failed before and passed after rebuilding. The corrected
fixture preserves all 398 tensors byte-for-byte, matches the official tokenizer
on all 14 audit cases, and passes embedding readiness. This local correction is
separate from the four upstream backports. Its final engine digest is
`2548effd5095f935c3242d617ce37e33f06f86502e65945bec1ba90e9109a26f`.

The available toolchain Python 3.14.5 is a MinGW build, not the standard
Windows CPython ABI. Its NumPy import probe fails against the installed
CPython 3.13 extension. Preserve that specific ABI prerequisite in the matrix.

## Closure evidence

| Item | Final disposition |
| --- | --- |
| 1. Audio synthesis | Tiny Voca, Kokoro and Qwen3-TTS checks pass in the final packaged suite. |
| 2. Reference codes | Populated retrieval and reset/replacement/null/empty/malformed-media/repeated-access cases pass. |
| 3. Optional models | All acquired fixture cases run, including DFlash2 and corrected LiliCorr/Qwen3-VL. Two parity combinations are intentionally inapplicable, not missing fixtures. |
| 4. Docker | Four variants passed under the earlier local exception; cleanup residual accepted by the user. No Docker changes during resumed execution. |
| 5. Release/index tooling | Recorded shell/Python lookup and local index checks retained; no publishing attempted. |
| 6. Python versions | Windows CPython 3.13 verified, Linux 3.10/3.15 supplemental evidence retained; each other version has a specific runtime/ABI prerequisite. |
| 7. Operating systems | Windows and supplemental Linux containers verified; macOS/other architecture hosts and PC 50.2 WSL installation are dispositioned explicitly. |
| 8. Backends | CPU/CUDA functional evidence retained; each untested GPU backend has hardware/toolchain prerequisites. No comparative benchmark claim. |
| 9. Evidence review | Final suite, source/package/native/fixture hashes and 89-row reconciliation completed; historical and decision columns preserved. Final report under WorkSpace_1. |

Canonical evidence on PC 50.2:

- `native-capabilities/final-20261201/final.xml` and `final.log`.
- `incorporation/reports/isolated-runtime-provenance-20261201.json`.
- `incorporation/reports/source-snapshot-comparison-20261201.json`.
- `incorporation/reports/final-fixture-audit-20261201.json`.
- `incorporation/reports/environment-dispositions-20261201.json`.
- `incorporation/reports/decision-ledger-audit-20261201.json`.
- `incorporation/reports/custom-edition-completion-20261201.md`.

The four prior generated helper bytecode files in the local source repository
were removed, along with their verified empty directory. The cleanup record
is `incorporation/reports/source-bytecode-cleanup-20261201.json`.
The download retry overlap incident and rejected Inkling staging cleanup are
recorded separately. No unverified or overlapping-download artifact was used
for a passing model result. The verified replacement draft matches its public hash.

All nine items are cleared under the approved definition: runtime evidence or
an explicit environment disposition. An untested environment remains untested.
Committing/publishing the engine, updating the parent gitlink and publishing
Custom Edition remain separate approval-gated work, outside verification closure.

## Boundaries and approvals

| Location | Authorized use |
| --- | --- |
| `C:\Users\J.A.X\Documents\GitHub` | Local source workspace containing repositories. |
| `C:\Users\J.A.X\Documents\GitHub\llama-cpp-python-custom-edition` | Active source edits, test code, configuration, documentation, and approved vendored-engine edits. |
| PC 50.2, `C:\Users\AJ\Desktop\WorkSpace_1` | Models, downloads, validation snapshots, environments, installations, builds, conversion outputs, caches, temporary files, test execution, logs, reports, and the decision CSV. |
| `C:\Users\J.A.X\Documents\GitHub\llama.cpp` | Excluded standalone checkout; no modifications. |

Before each execution phase, resolve absolute paths and check that destinations
remain in the intended root. Check reparse points before recursive cleanup.
Do not stage generated files in the source workspace. Test code belongs in the
source repository; execution and generated evidence belong on PC 50.2.

Set process-local Hugging Face, pip, Python bytecode, pytest, CUDA, package-manager,
and temporary-directory settings beneath WorkSpace_1 before starting tools or
their subprocesses. Record the actual settings and executable paths. Use only
explicit workspace paths for discovery. Transfer from source to a verified
validation snapshot; compare hashes and do not edit production source there.

The temporary local Docker/WSL exception is limited to completing this nine-item
plan and its cleanup. It does not authorize unrelated local testing, new system
installations, deletion of pre-existing resources, or installation of Docker/WSL
on PC 50.2. Preserve the original RabbitMQ image, volume, and default networks.

No commits, pushes, publications, releases, or permanent engine-pin changes
without explicit approval. Preserve existing uncommitted work. User-requested
chat model selection is separate from repository and validation changes.

## Starting state and evidence to preserve

| Item | Starting disposition | Remaining obligation |
| --- | --- | --- |
| 1. Audio synthesis | Recorded Tiny Voca, Kokoro, and Qwen3-TTS synthesis passes. | Carry evidence into the final ledger; rerun only when affected by changes. |
| 2. Reference codes | Populated getter returned 288 codes; null/empty, malformed-media, repeated-access, reset, replacement, and restored-reference coverage now passes. | Carry the edge-case report into the final ledger. |
| 3. Optional models | EmbeddingGemma, Qwen3-VL 8B readiness, Gemma4 shared-MTP, real Qwen3-4B DFlash, and selected LiliCorr parity checks passed. | Substantiate DFlash2 prerequisites; audit LiliCorr conversion layer indices and run the remaining acquired-fixture cases. |
| 4. Docker | Four variants built and passed runtime checks under the local exception; residual cleanup accepted by the user on 2026-12-01. | Preserve results and acceptance; no further local Docker work. |
| 5. Release/index tooling | Shell and Python checks passed, including fixture-based checks and the fork's then-empty release list. | Preserve evidence; do not infer publication verification. |
| 6. Python versions | Windows 3.13 and supplemental Linux 3.10.12/3.15 evidence. | Other versions have explicit environment dispositions. |
| 7. Operating systems | Windows and supplemental Linux-container evidence. | macOS and other hosts have explicit host/toolchain prerequisites. |
| 8. Backends | CPU and NVIDIA CUDA evidence; Vulkan prerequisites detected. | Vulkan runtime and other backends have explicit dispositions. |
| 9. Review | CSV refreshed after DFlash/LiliCorr and environment evidence; diff checks pass. | Final review remains pending cleanup and final provenance reconciliation. |

The prior Windows suite had 1,041 passes, 38 subtests, and nine optional skips.
Later selected tests improved coverage. Do not mechanically add selected-test
counts or repeat the old skip count as a new full-suite result. The supplemental
Linux CPU and CUDA suites each recorded 915 passes, 38 subtests, and 137
fixture/RPC skips; preserve that distinction.

Existing evidence is under WorkSpace_1, particularly:

- `native-capabilities/reports/qwen3vl-embedding-evidence.json`
- `native-capabilities/reports/qwen3tts-ref-codes-evidence.json`
- `native-capabilities/reports/gemma4-evidence.json`
- `incorporation/reports/docker-local-20261125-cleanup.json`
- `incorporation/reports/nine-item-status-20261126-final.json`
- `custom-edition-vs-original-cpp-differences.csv`

A filename containing "final" is not completion evidence. Preserve earlier
reports and timestamp later revisions rather than erasing historical results.

## Phase A: cleanup reconciliation and access

Steps 1–5 below are the historical cleanup procedure, now settled by the user's
2026-12-01 acceptance above. Do not repeat them. Continue with workspace access,
provenance, remaining model coverage, and the final evidence review.

1. Capture a fresh read-only Docker inventory and compare with the saved baseline.
   The latest inventory had zero containers, only the original RabbitMQ image,
   the original volume, zero build cache, and no temporary validation folder.
2. Determine whether any new unrelated workloads are active before shutdown.
   Restore the originally stopped Docker Desktop/WSL state when safe within the
   existing cleanup authorization. Do not terminate unrelated distributions.
3. Record the exact Docker VHDX path, size, and supported non-destructive
   reclamation options. The latest size was 2,894,069,760 bytes; the recorded
   original was 2,075,131,904 bytes. Optimize-VHD was unavailable and the current
   process was not elevated. Do not invent an administrator workaround.
4. Use only supported cleanup/compaction that preserves existing user resources.
   Do not delete or replace the Docker disk, factory-reset Docker, unregister
   its distribution, delete the original volume/image, or erase unrelated logs.
5. Verify post-cleanup containers, images, volumes, networks, build cache, task
   ports, temporary paths, runtime state, and disk size. Record unresolved log,
   metadata, or disk differences honestly; byte equality cannot be inferred from
   resource counts or a smaller disk.
6. Reconnect to PC 50.2 using the approved SSH route. Never write credentials into
   scripts, reports, source, or command-line arguments. Verify WorkSpace_1 before
   starting execution, set all caches there, and record read-only host/tool data.
7. Save cleanup and access evidence only in WorkSpace_1. If cleanup needs user
   action, leave that requirement explicitly pending while independent PC 50.2
   verification continues.

## Phase B: reproducible source and fixture baseline

1. Record source HEAD, working-tree file hashes, submodule HEAD, dirty engine
   hashes, package metadata, interpreter, installed wheel, and loaded native
   library paths. Record snapshot and test-file hashes.
2. Current source HEAD is `12a7e3d131b19b9ce4588a3d0fe232bbbee6face`.
   The engine checkout is `8c16babba5d4c66e28a19d86e572e4b04f522d52`
   plus uncommitted backports. The parent HEAD and index still record
   `1fdda89a4d16521152aa3ad65a5c51ca8d01b071`. Preserve and describe this
   existing unstaged difference; do not stage or repin it.
3. Confirm that the installed artifact corresponds to the intended dirty source
   snapshot. Rebuild in WorkSpace_1 when native/source changes or provenance gaps
   require it; do not trust an older installed DLL because it imports successfully.
4. Preserve distribution `llama_cpp_python_custom_edition`, version `0.1.0`,
   import `llama_cpp`, required Instructor, and the agreed maintainer metadata.
   Keep required MIT/provenance notices and historical reference links.
5. Audit previous conversion adaptations, including pooling metadata and tokenizer
   mapping, against the pinned official source. Record exact inputs and commands.
   Any reusable converter correction belongs in the source repo, then transfers
   to validation; do not silently patch a validation source snapshot.

## Phase C: remaining model and reference-code coverage

1. Read the actual optional-test fixtures and required target/draft architectures.
   Match draft head, tokenizer, embedding shape, target family, and native support
   before downloading. Do not substitute a different model to manufacture a pass.
2. Search official/public compatible artifacts. Existing candidates include
   `z-lab/Qwen3-4B-DFlash-b16` and `incoai/Inkling-2-Mini-DFlash2`; these are
   candidates, not verified fixture selections. Resolve LiliCorr from the actual
   upstream reference and model configuration. Record revision, license/access
   status, file sizes, hashes, and matched target requirements.
3. Reuse verified workspace fixtures. Download missing files resumably into
   WorkSpace_1, with partial files, network caches, logs, and conversion staging
   in that root. Check available disk/RAM/VRAM and use resource-conscious settings.
4. Prefer compatible official GGUFs; otherwise use the vendored converter with the
   exact target metadata. Capture conversion commands and output hashes. Genuine
   source fixes require a focused regression before model retesting.
5. The real Qwen3-4B DFlash block-limit/interrupted-retry case passed after
   converting the pinned DFlash checkpoint with the official Qwen3-4B target.
   The real Qwen3-4B LiliCorr native-state parity case also passed after a
   validation-only adaptation flattened its nested speculator configuration.
   DFlash2 remains unavailable because the discovered Inkling-2-Mini candidate
   requires a matching target that is not present; no Qwen3-4B-DFlash2 candidate
   was found. Preserve these conversions, hashes, and adaptation reports.
6. For item 2, map populated, empty, null, malformed-input handling, repeated access,
   and reference replacement/pointer-lifetime expectations to existing tests.
   Fill missing safe API-level coverage; do not fabricate invalid native pointers.
7. If an official compatible artifact is unavailable or cannot run here, record
   the specific search result, revision, conversion error, or resource limit and
   the exact external prerequisite. Do not call this implementation verification.

## Phase D: environment matrix

1. Inventory already available interpreters/toolchains on PC 50.2 without global
   installation or broad filesystem scans. Use workspace-contained environments
   and package caches. Record interpreter versions and dependency state.
2. For each supported Python version, run focused import/package, server,
   structured-output, and native-binding tests where a compatible wheel/build is
   available. Investigate failures before classifying them as environment limits.
3. Preserve Windows and Linux-container coverage separately. No Docker/WSL system
   installation on PC 50.2. macOS requires an authorized macOS host. Do not extend
   the temporary local exception beyond this plan.
4. Inventory GPU and driver/toolchain capabilities before classifying a backend.
   Vulkan may be usable on NVIDIA hardware; absence of AMD or Apple hardware does
   not itself prove Vulkan unavailable. Metal, ROCm/HIP, SYCL, MUSA, and other
   targets each need their actual supported stack.
5. Test only supported available configurations within the authorized workspaces.
   Mark compile-only checks as compile evidence, not runtime validation. Record
   sleep-op support separately where this backport lacks a backend implementation.
6. Give each untested version/OS/backend its own disposition: missing prerequisite,
   affected behavior, available evidence, and the follow-up needed on another host.

## Phase E: regression, CSV, and final review

1. Run focused regressions for changed behavior, then one relevant full packaged
   suite on PC 50.2 using all compatible acquired fixtures. Preserve exact command,
   environment, durations, counts, skips/reasons, failures, and source/native hashes.
2. Recheck affected server contracts: compatibility tokenization and Copilot routes;
   chat/completions/embeddings/Responses; HTTP/WebSocket structured and plain output;
   streaming validation before success; Instructor retries; authentication and CORS;
   one-resident-model switching, queue fairness, recovery, cache isolation, WebSocket
   continuity, health, and valid metrics. Reuse existing evidence for unchanged
   behavior only when the source/build provenance makes that reuse justified.
3. Review binding, chat-format, embedding, multimodal, RPC, speculation, and
   cache/state changes against their approved decisions. Record a demonstrated gap
   and regression for each further upstream adaptation; retain Custom behavior
   when there is no demonstrated reason to change it.
4. Preserve the 89-row CSV's historical and decision fields. Validate its seven
   columns, quoting, actual CRLF line endings, and nonblank dispositions. Update
   status/evidence fields in place. Keep evidence paths, commands, environments,
   and limitations explicit, using companion reports where the schema requires.
5. Keep item 9 labelled "previous snapshot review completed; final update pending"
   until all later results and cleanup are reconciled. Do not erase completed work
   or call a limitation a successful test.
6. Run parent and vendor diff checks, inspect the final source diff, verify the
   standalone engine stays untouched, and audit named artifact/cache locations.
   Do not claim a complete whole-machine forensic audit from selected-path checks.
7. Deliver a final report separating verified behavior, environment dispositions,
   unresolved cleanup, and approval-gated publishing. Include the exact uncommitted
   engine/reference state and explain what a fresh committed clone would contain.

## Finish criteria

- All 89 CSV rows retain approved decisions and have current dispositions.
- Runnable remaining tests have reproducible evidence in WorkSpace_1.
- Every unavailable environment has a specific prerequisite and explanation.
- Source/docs match the agreed Custom behavior and evidence.
- Cleanup is verified against the baseline, or any unavoidable residual has an
  explicit user decision; it is never silently waived.
- No task artifacts remain in unauthorized locations; standalone engine unchanged.
- No commit, push, publication, release, or permanent pin update without approval.

After saving this plan, the app selection was verified as GPT-6.1 Sol with High
reasoning, as requested for continuation. Preserve this plan, completed results,
and boundaries across that model change. A model-selection change is not a
completion of the project goal.
