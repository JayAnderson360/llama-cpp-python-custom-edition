# Custom Edition containers

Build from the Custom Edition repository root with its engine submodule
initialized. Each image installs the local checkout and starts Advanced with
`python -m llama_cpp.server -C /app/config.json`.

| Dockerfile | Backend |
| --- | --- |
| `docker/simple/Dockerfile` | CPU |
| `docker/openblas_simple/Dockerfile` | CPU with OpenBLAS |
| `docker/open_llama/Dockerfile` | CPU with OpenBLAS |
| `docker/cuda_simple/Dockerfile` | NVIDIA CUDA |

## Build and run

```sh
docker build -t custom-edition -f docker/simple/Dockerfile .
docker run --rm -p 8000:8000 \
  --mount type=bind,source=/absolute/path/config.json,target=/app/config.json,readonly \
  --mount type=bind,source=/absolute/path/models,target=/models,readonly \
  custom-edition
```

Set `server.host` to `0.0.0.0` in the configuration for container access.
Model paths in that configuration refer to the container's `/models` mount.
`CONFIG_FILE` selects a different configuration path inside the container.
See the [server configuration guide](../docs/server.md) and the
[single-model example](../examples/server-configs/single.json).

The `open_llama` helper scripts also accept the configuration and model mounts.
They resolve the repository root from their own location.

```sh
sh docker/open_llama/build.sh
CONFIG_FILE=/absolute/path/config.json MODEL_DIR=/absolute/path/models \
  sh docker/open_llama/start.sh
```

`IMAGE_NAME` selects the helper image name and `PORT` selects the host port.

## CUDA

Select the CUDA architecture at build time and enable GPU access at startup.
For an RTX 5080, compute capability 12.0 is `120`.

```sh
docker build -t custom-edition-cuda -f docker/cuda_simple/Dockerfile \
  --build-arg CUDA_DOCKER_ARCH=120 .
docker run --rm --gpus all -p 8000:8000 \
  --mount type=bind,source=/absolute/path/config.json,target=/app/config.json,readonly \
  --mount type=bind,source=/absolute/path/models,target=/models,readonly \
  custom-edition-cuda
```

The host needs an NVIDIA driver and Docker GPU support. Choose
`CUDA_DOCKER_ARCH` for the GPU that will run the image. Set the Advanced
configuration's `n_gpu_layers` for the desired model offload.

## Validation records

The temporary local Docker exception and its cleanup evidence are recorded in
the PC 50.2 validation workspace. The [validation boundaries](../docs/validation-boundaries.md)
describe the approved source and validation locations.
