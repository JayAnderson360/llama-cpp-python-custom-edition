#!/bin/sh
set -eu
repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
exec docker build --tag "${IMAGE_NAME:-custom-edition-openblas}" \
    --file "$repo_root/docker/open_llama/Dockerfile" "$@" "$repo_root"
