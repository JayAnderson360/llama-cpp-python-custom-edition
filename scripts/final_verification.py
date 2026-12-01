"""Remaining verification orchestration; execute only in PC 50.2 WorkSpace_1."""

import argparse
import hashlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import platform
import runpy
import subprocess
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verification_workspace import ROOT, capture, configure, destination, download, fetch_json, write_report


def audit():
    task = destination('native-capabilities')
    result = {'host': platform.node(), 'python': sys.version, 'executable': sys.executable,
              'environment': {k: v for k, v in os.environ.items() if k.endswith('CACHE_DIR')
                              or k in ('TEMP', 'TMP', 'APPDATA', 'LOCALAPPDATA')},
              'wheels': [], 'installs': {}}
    for wheel in (task / 'wheels').glob('*.whl'):
        with zipfile.ZipFile(wheel) as archive:
            name = next(n for n in archive.namelist() if n.endswith('.dist-info/METADATA'))
            result['wheels'].append({'path': str(wheel), 'bytes': wheel.stat().st_size,
                                    'sha256': hashlib.file_digest(wheel.open('rb'), 'sha256').hexdigest(),
                                    'metadata': archive.read(name).decode()})
    for name in ('native-capabilities/install', 'incorporation/install',
                 'structured-output-verification-20261118/.venv/Lib/site-packages'):
        path = destination(name)
        result['installs'][name] = {d.metadata['Name']: d.version for d in metadata.distributions(path=[str(path)])}
    result['modelFiles'] = [str(p.relative_to(ROOT)) for p in (task / 'models').rglob('*.gguf')]
    result['reports'] = [p.name for p in (task / 'reports').iterdir() if p.is_file()]
    result['cleanup'] = {'status': 'accepted-by-user', 'date': '2026-12-01',
        'statement': 'ok i will consider this as cleaned as it can get.',
        'exactRestorationClaimed': False, 'vhdxBytesLastObserved': 2901409792,
        'originalVhdxBytes': 2075131904, 'logsAndMetadataResidualAcknowledged': True}
    result['disk'] = __import__('shutil').disk_usage(ROOT)._asdict()
    print(write_report('resumed-provenance-inventory-20261201.json', result))
    print(json.dumps({'python': result['python'], 'wheelSha256': result['wheels'][0]['sha256'],
                      'installs': result['installs'], 'disk': result['disk']}, indent=2))


def candidate():
    result = {}
    for repo in ('incoai/Inkling-2-Mini-DFlash2', 'ggml-org/Inkling-2-Mini-GGUF'):
        data = fetch_json('https://huggingface.co/api/models/' + repo + '?blobs=true')
        result[repo] = data
        print(json.dumps({'repo': repo, 'sha': data['sha'], 'files': [
            {'name': f['rfilename'], 'size': f.get('size')} for f in data['siblings']
            if f['rfilename'].endswith(('.gguf', '.safetensors', 'config.json'))]}, indent=2))
        if any(f['rfilename'] == 'config.json' for f in data['siblings']):
            result[repo]['resolvedConfig'] = fetch_json(f"https://huggingface.co/{repo}/resolve/{data['sha']}/config.json")
    print(write_report('dflash2-target-search-20261201.json', result))


def prepare():
    task = destination('native-capabilities')
    install = destination('native-capabilities/final-20261201/install')
    install.mkdir(parents=True, exist_ok=True)
    wheel_dir = task / 'final-20261201/wheels-current'
    if not wheel_dir.exists():
        wheel_dir = task / 'final-20261201/wheels'
    wheels = list((wheel_dir if wheel_dir.exists() else task / 'wheels').glob('*.whl'))
    assert len(wheels) == 1
    mismatches = []
    with zipfile.ZipFile(wheels[0]) as archive:
        for member in archive.infolist():
            target = (install / member.filename).resolve()
            target.relative_to(install.resolve())
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            data = archive.read(member)
            target.write_bytes(data)
            if member.filename.startswith('llama_cpp/') and member.filename.endswith('.py'):
                source = task / 'source' / member.filename
                if not source.exists() or source.read_bytes() != data:
                    mismatches.append(member.filename)
    sys.path[:0] = [str(install), str(destination('incorporation/install'))]
    cuda = destination('gpu-env/Library/bin')
    handle = os.add_dll_directory(str(cuda))
    os.environ['PATH'] = str(cuda) + os.pathsep + os.environ['PATH']
    os.environ.pop('LLAMA_CPP_LIB', None)
    os.environ.pop('MTMD_CPP_LIB', None)
    import numpy
    import llama_cpp
    from llama_cpp import llama_cpp as native
    assert numpy.__version__ == '2.3.2'
    result = {'python': sys.version, 'executable': sys.executable,
              'packagePath': llama_cpp.__file__, 'numpyPath': numpy.__file__,
              'numpyVersion': numpy.__version__, 'nativeLibrary': native._lib._name,
              'wheelVsSnapshotPythonMismatches': mismatches,
              'dependencies': {d.metadata['Name']: d.version for d in metadata.distributions()},
              'wheel': str(wheels[0]),
              'wheelSha256': hashlib.sha256(wheels[0].read_bytes()).hexdigest(),
              'sourceBuildInputs': {name: hashlib.sha256((task / 'source' / name).read_bytes()).hexdigest()
                                    for name in ('pyproject.toml', 'CMakeLists.txt', 'README.md', 'LICENSE.md')},
              'libraryHashes': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (install / 'llama_cpp/lib').glob('*.dll')}}
    from packaging.requirements import Requirement
    requirements = metadata.requires('llama_cpp_python_custom_edition')
    unmet = []
    for text in requirements:
        requirement = Requirement(text)
        if requirement.marker and not any(requirement.marker.evaluate({'extra': extra}) for extra in ('', 'server', 'test')):
            continue
        try:
            version = metadata.version(requirement.name)
            if version not in requirement.specifier:
                unmet.append({'requirement': text, 'installed': version})
        except metadata.PackageNotFoundError:
            unmet.append({'requirement': text, 'installed': None})
    result['unmetDeclaredRequirements'] = unmet
    assert not unmet, unmet
    from shutil import copy2
    previous = destination('incorporation/reports/isolated-runtime-provenance-20261201.json')
    saved = previous.with_name('isolated-runtime-provenance-20261201-before-readme.json')
    if previous.exists() and not saved.exists():
        copy2(previous, saved)
    print(write_report('isolated-runtime-provenance-20261201.json', result))
    print(json.dumps({k: result[k] for k in result if k != 'dependencies'}, indent=2))


def digest_tree(base, python_only=False, include_entries=False):
    entries = []
    for path in base.rglob('*'):
        relative = path.relative_to(base)
        if not path.is_file() or any(p in ('.git', '__pycache__', '.pytest_cache') for p in relative.parts):
            continue
        if python_only and path.suffix != '.py':
            continue
        entries.append((relative.as_posix(), hashlib.sha256(path.read_bytes()).hexdigest()))
    entries.sort()
    content = ''.join(f'{path}\t{digest}\n' for path, digest in entries).encode()
    result = {'files': len(entries), 'sha256': hashlib.sha256(content).hexdigest()}
    if include_entries:
        result['entries'] = dict(entries)
    return result


def compare(expected):
    source = destination('native-capabilities/source')
    actual = {'engine': digest_tree(source / 'vendor/llama.cpp', include_entries=True),
              'package': digest_tree(source / 'llama_cpp', True, True),
              'tests': digest_tree(source / 'tests', True, True)}
    write_report('source-snapshot-hashes-20261201.json', {k: v.pop('entries') for k, v in actual.items()})
    import base64
    result = {'expectedLocalSource': json.loads(base64.b64decode(expected)), 'validationSnapshot': actual}
    result['matches'] = result['expectedLocalSource'] == actual
    print(write_report('source-snapshot-comparison-20261201.json', result))
    print(json.dumps(result, indent=2))
    if not result['matches']:
        raise RuntimeError('Source snapshot differs; reconcile before final tests')


def fetch_dflash2():
    specs = [
        ('RedHatAI/Qwen3-4B-speculator.dflash2', '27aa911ddb040c61adeeade08e92949e24c9e17b',
         'config.json', 'native-capabilities/models/dflash2-qwen3/draft-hf/config.original.json'),
        ('RedHatAI/Qwen3-4B-speculator.dflash2', '27aa911ddb040c61adeeade08e92949e24c9e17b',
         'model.safetensors', 'native-capabilities/models/dflash2-qwen3/draft-hf/model.safetensors')]
    for repo, revision, file, dest in specs:
        print('Fetching ' + file, flush=True)
        download(argparse.Namespace(repo=repo, revision=revision, file=file, dest=dest, workers=8))


def repair_download():
    partial = destination('native-capabilities/models/dflash2/Inkling-2-Mini-IQ4_NL.gguf.partial')
    quarantine = partial.with_name(partial.name + '.overlap-quarantine-20261201')
    assert partial.is_file() and not quarantine.exists()
    # Last observed prefix before the first overlapping retry process started.
    safe_prefix = 5342097408
    assert partial.stat().st_size >= safe_prefix
    original_size = partial.stat().st_size
    partial.rename(quarantine)
    with quarantine.open('rb') as original, partial.open('xb') as restored:
        remaining = safe_prefix
        while remaining:
            block = original.read(min(16 * 1024 ** 2, remaining))
            assert block
            restored.write(block)
            remaining -= len(block)
    print(write_report('dflash2-overlap-repair-20261201.json', {
        'reason': 'Start-Process returned handles did not retain the expected StartInfo.FileName; the prior termination guard skipped the stop and overlapping retry workers continued.',
        'stoppedParentPids': [22976, 20512, 17244, 19208, 21404],
        'quarantinedPath': str(quarantine), 'quarantinedBytes': original_size,
        'restoredPrefixBytes': safe_prefix,
        'prefixStatus': 'single-writer history retained, not independently authenticated; published full-file SHA256 remains mandatory',
        'prevention': 'OS-held nonblocking per-destination download lock, and future process termination verified against current CIM command lines',
        'allPathsWithinWorkSpace1': True,
    }), flush=True)


def build():
    task = destination('native-capabilities')
    old = destination('rebase-verification-20261121')
    tool = json.loads((old / 'gpu-tools/host-toolchain.json').read_text(encoding='utf-8-sig'))
    vc, sdk, sv = Path(tool['vc']), Path(tool['sdk']), tool['sdk_version']
    for path in (vc, sdk):
        path.resolve().relative_to(ROOT.resolve())
    cuda = destination('gpu-env/Library')
    os.environ.update(CUDA_PATH=str(cuda), CUDAToolkit_ROOT=str(cuda),
        VCToolsInstallDir=str(vc) + '\\', VCINSTALLDIR=str(old / 'gpu-tools/msvc/VC') + '\\',
        VSINSTALLDIR=str(old / 'gpu-tools/msvc') + '\\', WindowsSdkDir=str(sdk) + '\\',
        WindowsSDKVersion=sv + '\\', CMAKE_BUILD_PARALLEL_LEVEL='8', CMAKE_GENERATOR='Ninja')
    os.environ['INCLUDE'] = ';'.join(str(p) for p in (vc / 'include', *(sdk / 'Include' / sv / n for n in ('ucrt', 'shared', 'um', 'winrt'))))
    os.environ['LIB'] = ';'.join(str(p) for p in (vc / 'lib/x64', sdk / 'Lib' / sv / 'ucrt/x64', sdk / 'Lib' / sv / 'um/x64'))
    os.environ['PATH'] = ';'.join(str(p) for p in (vc / 'bin/Hostx64/x64', sdk / 'bin' / sv / 'x64', cuda / 'bin', old / 'deps/bin', old / 'deps/cmake/data/bin')) + ';' + os.environ['PATH']
    compiler = vc / 'bin/Hostx64/x64/cl.exe'
    os.environ['CMAKE_ARGS'] = (
        '-DGGML_CUDA=ON -DGGML_RPC=ON -DGGML_NATIVE=OFF -DCMAKE_CUDA_ARCHITECTURES=86 '
        '-DCMAKE_CUDA_FLAGS="--use-local-env --threads 2" '
        f'-DCMAKE_C_COMPILER="{compiler}" -DCMAKE_CXX_COMPILER="{compiler}" '
        f'-DCMAKE_CUDA_COMPILER="{cuda / "bin/nvcc.exe"}" -DCMAKE_CUDA_HOST_COMPILER="{compiler}" '
        '-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_OPENSSL=OFF')
    sys.path[:0] = [str(destination('structured-output-verification-20261118/deps313')),
                    str(old / 'deps'), str(destination('structured-output-verification-20261118/.venv/Lib/site-packages'))]
    os.chdir(task / 'source')
    from scikit_build_core.build import build_wheel
    output = task / 'final-20261201/wheels-current'
    output.mkdir(parents=True, exist_ok=True)
    name = build_wheel(str(output), {'build-dir': str(task / 'build')})
    print(write_report('fresh-wheel-current-20261201.json', {'wheel': str(output / name),
        'sha256': hashlib.sha256((output / name).read_bytes()).hexdigest(),
        'cmakeArgs': os.environ['CMAKE_ARGS'], 'python': sys.version}), flush=True)


def tests(focus):
    task = destination('native-capabilities')
    install = task / 'final-20261201/install'
    sys.path[:0] = [str(install), str(destination('incorporation/install'))]
    cuda = destination('gpu-env/Library/bin')
    handle = os.add_dll_directory(str(cuda))
    os.environ['PATH'] = str(cuda) + os.pathsep + os.environ['PATH']
    for key in ('LLAMA_CPP_LIB', 'MTMD_CPP_LIB'):
        os.environ.pop(key, None)
    mapping = {
        'TRANSFORMER_MODEL': 'rebase-verification-20261121/models/qwen2.5-0.5b-instruct-q4_k_m.gguf',
        'HYBRID_MODEL': 'rebase-verification-20261121/models/Qwen3.5-0.8B-Q4_K_M.gguf',
        'MMPROJ': 'rebase-verification-20261121/models/mmproj-Qwen3.5-0.8b-Q8_0.gguf',
        'MULTIMODAL_EMBEDDING_MODEL': 'native-capabilities/models/embeddinggemma-2-Q8_0.gguf',
        'MULTIMODAL_EMBEDDING_MMPROJ': 'native-capabilities/models/mmproj-embeddinggemma-2-Q8_0.gguf',
        'QWEN3VL_EMBEDDING_MODEL': 'native-capabilities/models/qwen3-vl-embedding-8b-Q8_0-nfc.gguf',
        'QWEN3VL_EMBEDDING_MMPROJ': 'native-capabilities/models/qwen3-vl-embedding-8b-mmproj-Q8_0.gguf',
        'GEMMA4_MODEL': 'native-capabilities/models/gemma4/gemma-4-E2B-it-Q4_0.gguf',
        'GEMMA4_ASSISTANT': 'native-capabilities/models/gemma4/mtp-gemma-4-E2B-it-BF16.gguf',
        'DFLASH_MODEL': 'native-capabilities/models/dflash/Qwen3-4B-Q4_K_M.gguf',
        'DFLASH_DRAFT': 'native-capabilities/models/dflash/Qwen3-4B-DFlash-bf16-converted.gguf',
        'LILICORR_MODEL': 'native-capabilities/models/dflash/Qwen3-4B-Q4_K_M.gguf',
        'LILICORR_DRAFT': 'native-capabilities/models/lilicorr/Qwen3-4B-LiliCorr-bf16-vocab-audited.gguf',
        'DFLASH2_MODEL': 'native-capabilities/models/dflash/Qwen3-4B-Q4_K_M.gguf',
        'DFLASH2_DRAFT': 'native-capabilities/models/dflash2-qwen3/Qwen3-4B-DFlash2-bf16.gguf',
        'TINY_VOCA_MODEL': 'native-capabilities/models/tiny-voca-F32.gguf',
        'TINY_VOCA_MMPROJ': 'native-capabilities/models/mmproj-tiny-voca-F32.gguf',
        'QWEN_TTS_MODEL': 'native-capabilities/models/Qwen3-TTS-12Hz-1.7B-Base-Q4_K_M.gguf',
        'QWEN_TTS_MMPROJ': 'native-capabilities/models/mmproj-Qwen3-TTS-12Hz-1.7B-Base-Q8_0.gguf',
        'QWEN_TTS_REF_MMPROJ': 'native-capabilities/models/mmproj-Qwen3-TTS-12Hz-1.7B-Base-ref-F16.gguf',
        'QWEN_TTS_REFERENCE': 'native-capabilities/models/tiny-voca-reference.wav',
        'KOKORO_MODEL': 'native-capabilities/models/Kokoro-82M-F32.gguf',
        'KOKORO_MMPROJ': 'native-capabilities/models/mmproj-Kokoro-82M-F16.gguf'}
    fixtures, absent = {}, {}
    for key, relative in mapping.items():
        path = destination(relative)
        if path.is_file():
            os.environ['LLAMA_TEST_' + key] = str(path)
            fixtures[key] = str(path)
        else:
            absent[key] = str(path)
            os.environ.pop('LLAMA_TEST_' + key, None)
    os.environ.update(LLAMA_TEST_N_GPU_LAYERS='-1', LLAMA_TEST_REQUIRE_RPC='1',
                      LLAMA_TEST_DFLASH2_N_GPU_LAYERS='-1')
    os.chdir(task / 'source')
    import numpy
    import llama_cpp
    import pytest
    assert numpy.__version__ == '2.3.2'
    assert install in Path(llama_cpp.__file__).parents
    name = 'full' if not focus else focus
    if focus == 'final':
        required = ('DFLASH2_MODEL', 'DFLASH2_DRAFT', 'LILICORR_DRAFT', 'QWEN3VL_EMBEDDING_MODEL')
        assert all(key in fixtures for key in required), absent
        assert destination('incorporation/reports/qwen3vl-tokenizer-parity-20261201.json').is_file()
        parity = json.loads(destination('incorporation/reports/qwen3vl-tokenizer-parity-20261201.json').read_text(encoding='utf-8'))
        assert not parity['mismatches']
    out = task / 'final-20261201'
    command = ['tests', '-q', '-ra', '--basetemp=' + str(out / ('temp-' + name)),
               '-o', 'cache_dir=' + str(out / 'pytest-cache'), '--junitxml=' + str(out / (name + '.xml'))]
    if focus in ('lilicorr', 'dflash2'):
        command[:1] = ['tests/test_speculation.py', '-k', 'real and ' + focus]
    elif focus == 'bpe-nfc':
        command[:1] = ['tests/test_formats.py', '-k', 'bpe_nfc']
    elif focus == 'qwen-nfc':
        command[:1] = ['tests/test_runtime.py', '-k', 'multimodal_embedding and QWEN3VL']
    print(write_report('regression-inputs-' + name + '-20261201.json', {
        'python': sys.version, 'package': llama_cpp.__file__, 'numpy': numpy.__version__,
        'pytestArgs': command, 'fixtures': fixtures, 'absentFixtures': absent}), flush=True)
    from datetime import datetime, timezone
    started = datetime.now(timezone.utc).isoformat()
    code = pytest.main(command)
    print(write_report('regression-result-' + name + '-20261201.json', {
        'exitCode': int(code), 'startedUtc': started,
        'finishedUtc': datetime.now(timezone.utc).isoformat(), 'junit': str(out / (name + '.xml'))}), flush=True)
    raise SystemExit(code)


def environment():
    import shutil
    result = {'host': platform.node(), 'platform': platform.platform(),
        'commands': [capture(['py', '--list-paths']), capture(['nvidia-smi',
        '--query-gpu=name,driver_version,memory.total', '--format=csv'])],
        'toolsOnPath': {n: shutil.which(n) for n in ('docker', 'bash', 'jq', 'glslc', 'hipcc', 'icx', 'dpcpp', 'mcc')},
        'python': [], 'backends': [], 'operatingSystems': []}
    for version in ('3.9', '3.10', '3.11', '3.12', '3.13', '3.14', '3.15'):
        entry = {'version': version, 'scope': 'Windows PC 50.2'}
        if version == '3.13':
            entry.update(status='verified', evidence='native-capabilities/final-20261201/full.xml',
                         numpy='2.3.2', interpreter='CPython 3.13.0 MSVC x64')
        elif version == '3.14':
            entry.update(status='unverified-ABI-prerequisite', interpreter='toolchain MinGW CPython 3.14.5',
                evidence='native-capabilities/final-20261201/python314-mingw-probe.log',
                reason='The present toolchain interpreter requires .cp314-mingw_x86_64_ucrt_llvm.pyd; the CPython 3.13 MSVC NumPy extension cannot import.',
                prerequisite='Matching MinGW dependency builds or a standard Windows CPython 3.14 environment and compatible dependency/native wheel builds.')
        elif version == '3.15':
            entry.update(status='supplemental-Linux-evidence-only',
                evidence='incorporation/reports/docker-local-20261125-docker-openblas-build.log',
                reason='Linux container built NumPy 2.3.2 from source and passed the recorded suite. Windows 3.15 is installed, but the cp313 package/dependencies do not establish a matching Windows 3.15 environment.',
                prerequisite='Build a Windows cp315 wheel and all matching dependencies within the declared ranges before claiming Windows 3.15 compatibility.')
        else:
            entry.update(status='unverified-runtime-prerequisite',
                reason='No matching interpreter in the recorded workspace inventory or current py launcher inventory.',
                prerequisite=f'Workspace-contained CPython {version}, matching dependencies and package/native artifact, then focused and full tests.')
            if version == '3.10':
                entry['supplementalEvidence'] = 'Linux CPython 3.10.12 CUDA container: 915 passed, 38 subtests, 137 fixture/RPC skips; NumPy 2.2.6.'
        result['python'].append(entry)
    result['operatingSystems'] = [
        {'platform': 'Windows 11 x64 PC 50.2', 'status': 'verified', 'evidence': 'native-capabilities/final-20261201/full.xml'},
        {'platform': 'Linux x64 containers on local PC', 'status': 'verified-supplemental', 'evidence': 'incorporation/reports/docker-local-20261125-docker-summary.json', 'limit': 'Container validation does not prove bare-metal Linux driver installation or every distribution.'},
        {'platform': 'macOS', 'status': 'unverified-host-prerequisite', 'prerequisite': 'Authorized macOS host and Apple compiler/native build'},
        {'platform': 'Windows/Linux ARM64 and other OS/architectures', 'status': 'unverified-host-prerequisite', 'prerequisite': 'Matching host, compiler, dependencies and runtime tests'},
        {'platform': 'PC 50.2 WSL/Docker', 'status': 'excluded-by-workspace-boundary', 'prerequisite': 'No installation permitted under the strict PC 50.2 workspace-only rule; existing temporary local exception evidence retained.'}]
    result['backends'] = [
        {'backend': 'CPU', 'status': 'verified-functional', 'evidence': 'native-capabilities/reports/provenance.json'},
        {'backend': 'NVIDIA CUDA', 'status': 'verified-functional', 'evidence': 'native-capabilities/final-20261201/full.xml', 'device': 'RTX 3080 10 GB', 'compiler': str(destination('gpu-env/Library/bin/nvcc.exe'))},
        {'backend': 'Vulkan', 'status': 'unverified-toolchain-runtime', 'detected': 'Vulkan loader and vulkaninfo, NVIDIA and Intel GPUs', 'prerequisite': 'glslc/Vulkan build toolchain, a Vulkan native artifact and runtime tests; loader detection alone is insufficient', 'sleep': 'Vulkan sleep backport omitted'},
        {'backend': 'SYCL', 'status': 'unverified-toolchain-runtime', 'detected': 'Intel UHD 770', 'prerequisite': 'Compatible oneAPI/SYCL compiler, runtime and native build; supported device capabilities must be established'},
        {'backend': 'ROCm/HIP', 'status': 'unverified-hardware-toolchain', 'prerequisite': 'Supported AMD GPU, drivers, HIP compiler/runtime and native build', 'sleep': 'Not implemented by these backports'},
        {'backend': 'Metal', 'status': 'unverified-host-hardware', 'prerequisite': 'macOS with supported Apple GPU and Metal build/runtime'},
        {'backend': 'MUSA', 'status': 'unverified-hardware-toolchain', 'prerequisite': 'Supported MUSA GPU, drivers, compiler/runtime and native build', 'sleep': 'Not implemented by these backports'}]
    result['performanceScope'] = 'Functional CPU/CUDA validation and selected timing checks; no cross-backend comparative benchmark claim.'
    print(write_report('environment-dispositions-20261201.json', result))
    print(json.dumps({'pythonDispositions': len(result['python']), 'backendDispositions': len(result['backends'])}))


def fixture_audit():
    root = destination('native-capabilities')
    sys.path[:0] = [str(destination('incorporation/install')), str(root / 'source/vendor/llama.cpp/gguf-py')]
    import gguf
    specifications = [
        ('models/dflash2-qwen3/Qwen3-4B-DFlash2-bf16.gguf', [1, 9, 17, 25, 33]),
        ('models/lilicorr/Qwen3-4B-LiliCorr-bf16-vocab-audited.gguf', [2, 10, 18, 26, 34]),
        ('models/qwen3-vl-embedding-8b-Q8_0-nfc.gguf', None)]
    files = []
    for relative, expected_layers in specifications:
        path = root / relative
        reader = gguf.GGUFReader(path, 'r')
        selected = {key: field.contents() for key, field in reader.fields.items()
                    if key in ('general.architecture', 'dflash.target_layers', 'dflash.block_size',
                               'dflash.selector_top_k', 'dflash.sample_from_anchor',
                               'dflash.attention.causal', 'tokenizer.ggml.normalizer.nfc')}
        if expected_layers is not None:
            assert selected['dflash.target_layers'] == expected_layers
        else:
            assert selected['tokenizer.ggml.normalizer.nfc']
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        files.append({'path': str(path), 'bytes': path.stat().st_size, 'sha256': digest,
                      'metadata': selected, 'tensorCount': len(reader.tensors)})
    print(write_report('final-fixture-audit-20261201.json', {'files': files,
        'dflash2Target': 'Qwen/Qwen3-4B-GGUF@bc640142c66e1fdd12af0bd68f40445458f3869b',
        'dflash2Draft': 'RedHatAI/Qwen3-4B-speculator.dflash2@27aa911ddb040c61adeeade08e92949e24c9e17b',
        'originalConfigsPreserved': True, 'exactTargetVocabularyBridge': 'scripts/speculative_fixture_vocab.py',
        'layerConvention': 'Published hidden-state tuple index -> subtract one for converter decoder ID -> converter adds one for GGUF target_layers',
        'allOutputsWithinWorkSpace1': True}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('audit', 'candidate', 'prepare', 'compare', 'fetch-dflash2', 'repair-download', 'tests', 'build', 'environment', 'fixture-audit'))
    parser.add_argument('--expected')
    parser.add_argument('--focus', default='')
    args = parser.parse_args()
    configure()
    os.environ.update(XDG_CONFIG_HOME=str(destination('native-capabilities/environment/XDG_CONFIG_HOME')),
                      XDG_DATA_HOME=str(destination('native-capabilities/environment/XDG_DATA_HOME')))
    {'audit': audit, 'candidate': candidate, 'prepare': prepare,
     'compare': lambda: compare(args.expected), 'fetch-dflash2': fetch_dflash2,
     'repair-download': repair_download,
     'tests': lambda: tests(args.focus), 'build': build, 'environment': environment,
     'fixture-audit': fixture_audit}[args.action]()


if __name__ == '__main__':
    main()
