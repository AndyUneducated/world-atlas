# The Linux build's system, as CI has it (M316, docs/platforms.md): Ubuntu 24.04's userland (its C library is what
# the map's exp, pow and sin come from), the very Python build actions/setup-python installs on an ubuntu-24.04
# runner (github.com/actions/python-versions, the version in pipeline/python-version, which the workflow reads too),
# and the pinned wheels of pipeline/requirements.txt. scripts/linux.sh builds and runs it.
FROM ubuntu:24.04
ARG PYTHON_VERSION
ARG TARGETARCH
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update -q && apt-get install -yq --no-install-recommends ca-certificates curl git libexpat1 zlib1g libssl3t64 libffi8 libsqlite3-0 libbz2-1.0 liblzma5 \
    && rm -rf /var/lib/apt/lists/*
# setup-python unpacks the build into the runner's tool cache; it is built to live there
RUN set -e; arch=$([ "$TARGETARCH" = amd64 ] && echo x64 || echo "$TARGETARCH"); \
    url=$(curl -fsSL https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json \
          | grep -o "https://[^\"]*/python-${PYTHON_VERSION}-linux-24.04-${arch}.tar.gz" | head -1); \
    test -n "$url"; home=/opt/hostedtoolcache/Python/${PYTHON_VERSION}/${arch}; mkdir -p "$home"; \
    curl -fsSL "$url" | tar -xz -C "$home"; ln -s "$home" /opt/python; \
    echo "$home/lib" > /etc/ld.so.conf.d/python.conf; ldconfig; /opt/python/bin/python3 --version
ENV PATH=/opt/python/bin:$PATH
COPY requirements.txt /tmp/requirements.txt
RUN python3 -m pip install -q --root-user-action=ignore -r /tmp/requirements.txt && ln -sf /opt/python/bin/python3 /opt/python/bin/python
RUN git config --system --add safe.directory /w
WORKDIR /w
