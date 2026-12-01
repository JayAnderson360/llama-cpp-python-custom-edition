ARG IMAGE=python:3-slim-bookworm
FROM ${IMAGE}
RUN apt-get update && apt-get install -y --no-install-recommends \
    git libopenblas-dev ninja-build build-essential pkg-config \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . /app
ARG CMAKE_ARGS="-DGGML_BLAS=ON -DGGML_BLAS_VENDOR=OpenBLAS"
RUN CMAKE_ARGS="${CMAKE_ARGS}" python3 -m pip install --no-cache-dir ".[server]"
ENV CONFIG_FILE=/app/config.json
EXPOSE 8000
CMD ["/bin/sh", "/app/docker/open_llama/start_server.sh"]
