"""Build a PEP 503 package index from Custom Edition GitHub releases."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
from pathlib import Path
from typing import Any, Optional
from urllib.request import Request, urlopen


DEFAULT_REPOSITORY = "JayAnderson360/llama-cpp-python-custom-edition"
PACKAGE_NAME = "llama-cpp-python-custom-edition"
WHEEL_PREFIX = "llama_cpp_python_custom_edition-"


def github_json(url: str, token: Optional[str]) -> Any:
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def release_wheels(repository: str, tag: str, token: Optional[str]) -> list[str]:
    payload = github_json(
        f"https://api.github.com/repos/{repository}/releases/tags/{tag}",
        token,
    )
    if not isinstance(payload, dict) or not isinstance(payload.get("assets"), list):
        raise RuntimeError(f"Release {tag!r} did not contain an assets list")
    return [
        asset["browser_download_url"]
        for asset in payload["assets"]
        if isinstance(asset, dict)
        and isinstance(asset.get("name"), str)
        and asset["name"].startswith(WHEEL_PREFIX)
        and asset["name"].endswith(".whl")
        and isinstance(asset.get("browser_download_url"), str)
    ]


def build_index(
    releases_file: Path,
    output_dir: Path,
    repository: str = DEFAULT_REPOSITORY,
    pattern: str = r"^[v]?[0-9]+\.[0-9]+\.[0-9]+$",
    token: Optional[str] = None,
) -> None:
    releases = [
        line.strip()
        for line in releases_file.read_text(encoding="utf-8").splitlines()
        if line.strip() and re.fullmatch(pattern, line.strip())
    ]
    package_dir = output_dir / PACKAGE_NAME
    package_dir.mkdir(parents=True, exist_ok=True)

    root_links = (
        f'<a href="{html.escape(PACKAGE_NAME)}/">{html.escape(PACKAGE_NAME)}</a>'
    )
    (output_dir / "index.html").write_text(
        "<!DOCTYPE html>\n<html><body>\n"
        f"{root_links}\n"
        "</body></html>\n",
        encoding="utf-8",
    )

    lines = [f"<!DOCTYPE html>", "<html><body>", f"<h1>Links for {PACKAGE_NAME}</h1>"]
    for tag in releases:
        version = re.match(r"^[v]?\d+\.\d+\.\d+", tag)
        if version is None:
            continue
        lines.append(f"<h2>{html.escape(version.group(0))}</h2>")
        for url in release_wheels(repository, tag, token):
            escaped_url = html.escape(url, quote=True)
            lines.append(f'<a href="{escaped_url}">{escaped_url}</a><br>')
    lines.extend(["</body>", "</html>", ""])
    (package_dir / "index.html").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("releases_file", type=Path, nargs="?", default=Path("all_releases.txt"))
    parser.add_argument("output_dir", type=Path, nargs="?", default=Path("index/whl/cpu"))
    parser.add_argument("--repository", default=DEFAULT_REPOSITORY)
    parser.add_argument("--pattern", default=r"^[v]?[0-9]+\.[0-9]+\.[0-9]+$")
    args = parser.parse_args()
    build_index(
        args.releases_file,
        args.output_dir,
        repository=args.repository,
        pattern=args.pattern,
        token=os.environ.get("GITHUB_TOKEN"),
    )
    print(f"Wrote PEP 503 index to {args.output_dir}")


if __name__ == "__main__":
    main()
