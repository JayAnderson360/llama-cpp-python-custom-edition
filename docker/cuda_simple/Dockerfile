ARG CUDA_IMAGE=12.8.1-cudnn-devel-ubuntu22.04
FROM nvidia/cuda:${CUDA_IMAGE}
RUN apt-get update && apt-get install -y --no-install-recommends \
    git cmake ninja-build build-essential python3 python3-pip libgomp1 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . /app
ARG CUDA_DOCKER_ARCH=native
RUN CMAKE_ARGS="-DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=${CUDA_DOCKER_ARCH}" \
    python3 -m pip install --no-cache-dir ".[server]"
ENV CONFIG_FILE=/app/config.json
EXPOSE 8000
CMD ["/bin/sh", "/app/docker/simple/run.sh"]
