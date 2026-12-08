# RAG Glass Box: standard-library Python only, so there is no dependency stage.
# Same pinned base and non-root pattern as my is373_ci_cd calculator image.
FROM python:3.13.15-slim-trixie@sha256:7c61056e61ac89e852de05f3dc6fa51a6dd2181797bceed46aa725dd7cb2cd3b

# Apply distro security fixes published after the pinned base was built,
# then remove install tooling the app never uses at runtime.
RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall --yes pip setuptools \
    && rm -rf /usr/local/lib/python3.13/ensurepip \
    && groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p /data && chown 10001:10001 /data

WORKDIR /app
COPY app.py ./
COPY glassbox ./glassbox
COPY static ./static
COPY data/corpora ./data/corpora
COPY data/eval ./data/eval

ARG COMMIT_SHA=local
ARG BUILT_AT=unavailable
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 PORT=8000 \
    GLASSBOX_DB=/data/glassbox.sqlite \
    RATE_LIMIT_PER_MINUTE=20 PUBLIC_MODE=1
# The release identity goes in a FILE, not an env var: the WUD updater recreates the container
# by copying the old container's environment, so an env var would keep reporting the old commit.
RUN printf '{"commit": "%s", "built_at": "%s"}\n' "$COMMIT_SHA" "$BUILT_AT" > /app/release.json
LABEL org.opencontainers.image.source="https://github.com/DylanJHrusko/is373-individual-record" \
      org.opencontainers.image.revision="$COMMIT_SHA" \
      org.opencontainers.image.created="$BUILT_AT"

USER 10001:10001
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=6 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["python", "app.py"]
