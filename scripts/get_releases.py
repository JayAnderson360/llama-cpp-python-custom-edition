"""Fetch Custom Edition release tags without Bash or jq."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Optional
from urllib.request import Request, urlopen


DEFAULT_REPOSITORY = "JayAnderson360/llama-cpp-python-custom-edition"


def github_json(url: str, token: Optional[str]) -> Any:
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_release_tags(repository: str, token: Optional[str] = None) -> list[str]:
    tags: list[str] = []
    page = 1
    while True:
        payload = github_json(
            f"https://api.github.com/repos/{repository}/releases"
            f"?page={page}&per_page=100",
            token,
        )
        if not isinstance(payload, list):
            raise RuntimeError("GitHub releases response was not a JSON list")
        page_tags = [
            entry["tag_name"]
            for entry in payload
            if isinstance(entry, dict) and isinstance(entry.get("tag_name"), str)
        ]
        if not page_tags:
            break
        tags.extend(page_tags)
        page += 1
    return tags


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", default=DEFAULT_REPOSITORY)
    parser.add_argument("--output", type=Path, default=Path("all_releases.txt"))
    args = parser.parse_args()

    tags = fetch_release_tags(args.repository, os.environ.get("GITHUB_TOKEN"))
    args.output.write_text("\n".join(tags) + ("\n" if tags else ""), encoding="utf-8")
    print(f"Wrote {len(tags)} release tags to {args.output}")


if __name__ == "__main__":
    main()
