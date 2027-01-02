# Build with make image. Only the verified wheel and locked runtime requirements
# enter the build context. The build bind mount is absent from the final image.
FROM python:3.12.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN --mount=type=bind,source=dist,target=/artifacts \
    python -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: \
        --require-hashes -r /artifacts/runtime.txt && \
    python -m pip install --disable-pip-version-check --no-cache-dir --no-index \
        --no-deps /artifacts/spoolarchy-*.whl && \
    python -m pip check

USER 10001:10001
ENTRYPOINT ["spoolarchy"]
CMD ["serve", "--config", "/etc/spoolarchy/spoolarchy.toml"]
