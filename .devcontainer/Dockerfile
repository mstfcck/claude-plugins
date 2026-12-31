# The newest and the oldest Python that we support, as in .github/workflows/ci.yml: `python3` is the newest,
# `python3.11` the oldest (make check PY=python3.11).
FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM mcr.microsoft.com/devcontainers/python:3.15-trixie
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PYTHON_INSTALL_DIR=/opt/python
RUN uv python install --no-bin 3.11 && ln -s "$(uv python find 3.11)" /usr/local/bin/python3.11
