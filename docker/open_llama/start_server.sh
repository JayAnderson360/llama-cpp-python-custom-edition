#!/bin/sh
set -eu
ulimit -l unlimited
exec python3 -m llama_cpp.server -C "${CONFIG_FILE:-/app/config.json}"
