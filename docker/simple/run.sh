#!/bin/sh
set -eu
exec python3 -m llama_cpp.server -C "${CONFIG_FILE:-/app/config.json}"
