"""Collect remaining verification evidence on PC 50.2 without global installs."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
import sys
import runpy
from datetime import datetime, timezone
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


ROOT = Path(r"C:\Users\AJ\Desktop\WorkSpace_1")


def destination(relative):
    path = (ROOT / relative).resolve()
    path.relative_to(ROOT.resolve())
    return path


def configure():
    if os.name != "nt" or not ROOT.is_dir():
        raise RuntimeError("Run only in the existing PC 50.2 validation workspace")
    for name in (
        "TEMP", "TMP", "TMPDIR", "PIP_CACHE_DIR", "UV_CACHE_DIR", "HF_HOME",
        "HF_HUB_CACHE", "TRANSFORMERS_CACHE", "CUDA_CACHE_PATH", "XDG_CACHE_HOME",
        "APPDATA", "LOCALAPPDATA", "CONDA_PKGS_DIRS", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
        "TIKTOKEN_CACHE_DIR", "TORCH_HOME", "TRITON_CACHE_DIR", "HF_XET_CACHE",
    ):
        path = destination(f"native-capabilities/environment/{name}")
        path.mkdir(parents=True, exist_ok=True)
        os.environ[name] = str(path)
    os.environ.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
                      HF_HUB_DISABLE_TELEMETRY="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
                      PIP_CONFIG_FILE="NUL", DO_NOT_TRACK="1", OTEL_SDK_DISABLED="true")


def write_report(name, data):
    path = destination("incorporation/reports/" + name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return str(path)


def fetch_json(url):
    request = Request(url, headers={"User-Agent": "CustomEditionVerification/0.1"})
    with urlopen(request, timeout=60) as response:
        return json.load(response)


def capture(args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=30)
        return {"command": args, "exitCode": result.returncode,
                "stdout": result.stdout, "stderr": result.stderr}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"command": args, "error": str(error)}


def inventory():
    data = {"timestampUtc": datetime.now(timezone.utc).isoformat(),
            "host": platform.node(), "platform": platform.platform(),
            "python": sys.version, "executable": sys.executable,
            "workspace": str(ROOT), "disk": shutil.disk_usage(ROOT)._asdict(),
            "cacheEnvironment": {key: value for key, value in os.environ.items()
                                 if key in {"TEMP", "TMP", "HF_HOME", "HF_HUB_CACHE",
                                            "PIP_CACHE_DIR", "CUDA_CACHE_PATH", "CONDA_PKGS_DIRS"}}}
    data["tools"] = {name: shutil.which(name) for name in (
        "python", "py", "conda", "docker", "wsl", "bash", "jq", "vulkaninfo",
        "glslc", "nvcc", "hipcc", "icx", "dpcpp", "mcc", "nvidia-smi")}
    data["commands"] = [capture(["py", "--list-paths"]),
                        capture(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv"])]
    ps = ("Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion | ConvertTo-Json; "
          "[pscustomobject]@{VulkanLoader=(Test-Path -LiteralPath 'C:\\Windows\\System32\\vulkan-1.dll')} | ConvertTo-Json")
    data["commands"].append(capture(["powershell.exe", "-NoProfile", "-Command", ps]))
    data["workspaceInterpreters"] = [str(p) for p in ROOT.rglob("python.exe")
                                    if "models" not in p.parts and "source" not in p.parts]
    print(write_report("remaining-environment-inventory-20261126.json", data))


def fixtures():
    results = {}
    for query in ("DFlash GGUF", "Qwen3-4B-DFlash", "DFlash2", "LiliCorr", "lilicorr", "Inkling-2-Mini-GGUF"):
        try:
            models = fetch_json("https://huggingface.co/api/models?" + urlencode({"search": query, "limit": 30}))
            results[query] = [{"id": m["id"], "sha": m.get("sha")} for m in models]
        except Exception as error:
            results[query] = {"error": str(error)}
    candidates = {}
    for repo in ("z-lab/Qwen3-4B-DFlash-b16", "incoai/Inkling-2-Mini-DFlash2", "Qwen/Qwen3-4B-GGUF"):
        try:
            data = fetch_json("https://huggingface.co/api/models/" + repo + "?blobs=true")
            candidates[repo] = {key: data.get(key) for key in ("id", "sha", "gated", "cardData", "siblings")}
        except Exception as error:
            candidates[repo] = {"error": str(error)}
    report = {"timestampUtc": datetime.now(timezone.utc).isoformat(), "searches": results,
              "candidates": candidates}
    print(write_report("remaining-fixture-search-20261126.json", report))
    print(json.dumps({"searchCounts": {key: len(value) for key, value in results.items()}, "candidateRevisions": {
        key: value.get("sha", value.get("error")) for key, value in candidates.items()}}, indent=2))


def inspect_model(args):
    data = fetch_json("https://huggingface.co/api/models/" + args.repo + "?blobs=true")
    result = {key: data.get(key) for key in ("id", "sha", "gated", "cardData", "siblings")}
    names = {item["rfilename"] for item in data["siblings"]}
    if "config.json" in names:
        result["config"] = fetch_json(f"https://huggingface.co/{args.repo}/resolve/{data['sha']}/config.json")
    print(write_report("model-candidate-" + args.repo.replace("/", "--") + ".json", result))
    print(json.dumps({"id": data["id"], "revision": data["sha"], "gated": data.get("gated"),
                      "config": result.get("config"), "files": [{"name": f["rfilename"], "bytes": f.get("size")}
                      for f in data["siblings"] if f["rfilename"].endswith((".gguf", ".safetensors"))]}, indent=2))


def patch_dflash(args):
    """Copy a validation-only GGUF and add its published target-layer IDs."""
    source = destination(args.input)
    output = destination(args.output)
    sys.path.insert(0, str(destination("native-capabilities/source/vendor/llama.cpp/gguf-py")))
    import gguf
    get_field_data = lambda reader, key: reader.get_field(key).contents() if reader.get_field(key) else None

    reader = gguf.GGUFReader(source, "r")
    arch = get_field_data(reader, gguf.Keys.General.ARCHITECTURE)
    key = gguf.Keys.LLM.TARGET_LAYERS.format(arch=arch)
    writer = gguf.GGUFWriter(output, arch=arch, endianess=reader.endianess)
    alignment = get_field_data(reader, gguf.Keys.General.ALIGNMENT)
    if alignment is not None:
        writer.data_alignment = alignment
    for field in reader.fields.values():
        if field.name == gguf.Keys.General.ARCHITECTURE or field.name.startswith("GGUF."):
            continue
        value_type = field.types[0]
        sub_type = field.types[-1] if value_type == gguf.GGUFValueType.ARRAY else None
        writer.add_key_value(field.name, field.contents(), value_type, sub_type=sub_type)
    writer.add_array(key, [2, 10, 18, 26, 34])
    for tensor in reader.tensors:
        writer.add_tensor_info(tensor.name, tensor.data.shape, tensor.data.dtype,
                               tensor.data.nbytes, tensor.tensor_type)
    writer.write_header_to_file()
    writer.write_kv_data_to_file()
    writer.write_ti_data_to_file()
    for tensor in reader.tensors:
        writer.write_tensor_data(tensor.data, tensor_endianess=reader.endianess)
    writer.close()
    print(write_report("dflash-metadata-adaptation-20261126.json", {
        "input": str(source), "output": str(output), "architecture": arch,
        "metadataKey": key, "targetLayers": [2, 10, 18, 26, 34],
        "sourceRevision": "lym00/Qwen3-4B-DFlash-GGUF-Test@9d2ec464a15346d8a7d7a696c06694eb1bf690b5",
        "reason": "The published GGUF omitted the target_layers field required by the pinned native loader.",
    }))


def _single_download_writer(function):
    def locked(args):
        import msvcrt
        target = destination(args.dest)
        target.parent.mkdir(parents=True, exist_ok=True)
        lock_path = target.with_name(target.name + '.download.lock')
        with lock_path.open('a+b') as lock:
            if lock.seek(0, 2) == 0:
                lock.write(b'0')
                lock.flush()
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as error:
                raise RuntimeError('Another process already owns this download destination') from error
            try:
                return function(args)
            finally:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
    return locked


@_single_download_writer
def download(args):
    metadata = fetch_json(f"https://huggingface.co/api/models/{args.repo}/revision/{args.revision}?blobs=true")
    if metadata["sha"] != args.revision:
        raise ValueError("Use the resolved immutable revision")
    entry = next(item for item in metadata["siblings"] if item["rfilename"] == args.file)
    target = destination(args.dest)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    expected = entry.get("lfs", {}).get("sha256")
    size = entry.get("size", entry.get("lfs", {}).get("size"))
    if not target.exists():
        nonce = datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')
        url = f"https://huggingface.co/{args.repo}/resolve/{args.revision}/{quote(args.file, safe='/')}?download=true&cb={nonce}"
        if size and size > 32 * 1024 ** 2:
            start = partial.stat().st_size if partial.exists() else 0
            chunks = partial.with_name(partial.name + '.chunks')
            chunks.mkdir(exist_ok=True)
            chunks.resolve().relative_to(ROOT.resolve())

            def fetch_range(offset):
                end = min(size - 1, offset + 64 * 1024 ** 2 - 1)
                chunk = (chunks / str(offset)).resolve()
                chunk.relative_to(ROOT.resolve())
                if chunk.exists() and chunk.stat().st_size == end - offset + 1:
                    return chunk, end
                for attempt in range(4):
                    try:
                        header = chunk.with_name(chunk.name + '.headers')
                        result = subprocess.run(['curl.exe', '--fail', '--location', '--ipv4', '--http1.1',
                            '--connect-timeout', '10', '--max-time', '600', '--speed-time', '30',
                            '--speed-limit', '4096', '--silent', '--show-error', '--range', f'{offset}-{end}',
                            '--dump-header', str(header), '--output', str(chunk), '--write-out', '%{http_code}',
                            url + f'&range_start={offset}&attempt={attempt}'],
                            capture_output=True, text=True, encoding='utf-8', errors='replace',
                            creationflags=subprocess.CREATE_NO_WINDOW)
                        if result.returncode:
                            raise OSError(f'curl exit {result.returncode}: {result.stderr}')
                        ranges = [line.split(':', 1)[1].strip() for line in header.read_text(encoding='latin-1').splitlines()
                                  if line.lower().startswith('content-range:')]
                        if result.stdout != '206' or not ranges or ranges[-1] != f'bytes {offset}-{end}/{size}':
                            raise ValueError('Server did not honor the exact requested byte range')
                        if chunk.stat().st_size != end - offset + 1:
                            raise ValueError('Truncated range response')
                        header.unlink()
                        return chunk, end
                    except (OSError, ValueError) as error:
                        print(f'Range {offset} retry {attempt + 1}: {error}', flush=True)
                        if attempt == 3:
                            raise
                        time.sleep(1)

            workers = max(1, min(int(getattr(args, 'workers', 1)), 8))
            with ThreadPoolExecutor(max_workers=workers) as pool:
                for chunk, end in pool.map(fetch_range, range(start, size, 64 * 1024 ** 2)):
                    with partial.open('ab') as output, chunk.open('rb') as data:
                        shutil.copyfileobj(data, output)
                    chunk.unlink()
                    print(f'{args.file}: {end + 1}/{size} bytes', flush=True)
            if not any(chunks.iterdir()):
                chunks.rmdir()
        else:
            result = subprocess.run(["curl.exe", "--fail", "--location", "--retry", "4", "--connect-timeout", "30",
                                     "--speed-limit", "1024", "--speed-time", "60", "--max-time", "3600",
                                     "--continue-at", "-", "--silent", "--show-error", "--output", str(partial), url])
            if result.returncode:
                raise RuntimeError(f"Download failed with exit {result.returncode}; partial retained")
    verified_path = target if target.exists() else partial
    with verified_path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if size is not None and verified_path.stat().st_size != size:
        raise ValueError("Downloaded file size mismatch")
    if expected and digest != expected:
        raise ValueError("Downloaded file SHA256 mismatch")
    if verified_path == partial:
        partial.replace(target)
    evidence = {"timestampUtc": datetime.now(timezone.utc).isoformat(), "repo": args.repo,
                "revision": args.revision, "file": args.file, "path": str(target),
                "bytes": target.stat().st_size, "sha256": digest,
                "expectedSha256": expected, "hashMatchesPublished": digest == expected if expected else None}
    report_name = 'download-' + args.repo.replace('/', '--') + '--' + args.revision[:12] + '--' + args.file.replace('/', '__') + '.json'
    print(write_report(report_name, evidence))


def ref_edges():
    task = destination("native-capabilities")
    os.environ.update(
        LLAMA_TEST_QWEN_TTS_MODEL=str(task / "models/Qwen3-TTS-12Hz-1.7B-Base-Q4_K_M.gguf"),
        LLAMA_TEST_QWEN_TTS_REF_MMPROJ=str(task / "models/mmproj-Qwen3-TTS-12Hz-1.7B-Base-ref-F16.gguf"),
        LLAMA_TEST_QWEN_TTS_REFERENCE=str(task / "models/tiny-voca-reference.wav"),
        LLAMA_TEST_N_GPU_LAYERS="-1",
    )
    test_file = task / "source/tests/test_native_capabilities.py"
    write_report("reference-edge-case-inputs-20261126.json", {
        "python": sys.executable,
        "testSha256": hashlib.sha256(test_file.read_bytes()).hexdigest(),
        "fixtures": {key: value for key, value in os.environ.items() if key.startswith("LLAMA_TEST_")},
    })
    sys.argv = [str(task / "run.py"), "tests", "tests/test_native_capabilities.py",
                "-k", "repeated_access", "--basetemp=" + str(task / "temp-ref-final"),
                "-o", "cache_dir=" + str(task / "pytest-cache"),
                "--junitxml=" + str(task / "reports/ref-edge-cases.xml"), "-q"]
    with (task / "reports/ref-edge-cases.log").open("w", encoding="utf-8") as log:
        sys.stdout = log
        sys.stderr = log
        runpy.run_path(str(task / "run.py"), run_name="__main__")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("inventory")
    sub.add_parser("fixtures")
    sub.add_parser("ref-edges")
    inspect = sub.add_parser("inspect")
    inspect.add_argument("--repo", required=True)
    patch = sub.add_parser("patch-dflash")
    patch.add_argument("--input", required=True)
    patch.add_argument("--output", required=True)
    down = sub.add_parser("download")
    for key in ("repo", "revision", "file", "dest"):
        down.add_argument("--" + key, required=True)
    args = parser.parse_args()
    configure()
    if args.action == "inventory":
        inventory()
    elif args.action == "fixtures":
        fixtures()
    elif args.action == "ref-edges":
        ref_edges()
    elif args.action == "inspect":
        inspect_model(args)
    elif args.action == "patch-dflash":
        patch_dflash(args)
    else:
        download(args)


if __name__ == "__main__":
    main()
