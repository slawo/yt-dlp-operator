FROM mcr.microsoft.com/devcontainers/base:ubuntu

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    ffmpeg \
    python3 \
    python3-pip \
    unzip && \
    rm -rf /var/lib/apt/lists/*

RUN curl -fsSL https://deno.land/install.sh | sh -s -- --yes

ENV DENO_INSTALL=/root/.deno
ENV PATH=/root/.deno/bin:${PATH}

RUN python3 -m pip install --no-cache-dir --break-system-packages \
    yt-dlp \
    yt-dlp-ejs
