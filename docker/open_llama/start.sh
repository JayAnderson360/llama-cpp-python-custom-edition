#!/bin/sh
set -eu
: "${CONFIG_FILE:?Set CONFIG_FILE to the host configuration file}"
: "${MODEL_DIR:?Set MODEL_DIR to the host model directory}"
exec docker run --rm --publish "${PORT:-8000}:8000" \
    --mount "type=bind,source=$CONFIG_FILE,target=/app/config.json,readonly" \
    --mount "type=bind,source=$MODEL_DIR,target=/models,readonly" \
    "$@" "${IMAGE_NAME:-custom-edition-openblas}"
