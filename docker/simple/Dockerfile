ARG IMAGE=python:3-slim-bookworm
FROM ${IMAGE}
RUN apt-get update && apt-get install -y --no-install-recommends \
    git ninja-build libopenblas-dev build-essential \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . /app
RUN python3 -m pip install --no-cache-dir ".[server]"
ENV CONFIG_FILE=/app/config.json
EXPOSE 8000
CMD ["/bin/sh", "/app/docker/simple/run.sh"]
