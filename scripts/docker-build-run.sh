#!/usr/bin/env sh
set -e
TAG="${1:-zgc-app:latest}"
PORT="${2:-8501}"
docker build -t "$TAG" .
docker rm -f zgc-app >/dev/null 2>&1 || true
docker run -d --name zgc-app -p "${PORT}:8501" "$TAG"
