# yt-dlp Operator Helper Repo

This repository defines a GitHub Copilot-oriented `yt-dlp` operator agent and a small knowledge-refresh workflow so the agent can answer against a version-aware local memory snapshot.

## What this repo does

- Defines the repository Copilot persona in `.github/copilot-instructions.md`
- Detects the locally installed `yt-dlp` version when available
- Shallow-clones the upstream `yt-dlp` repository for that version
- Extracts high-value documentation into concise memory files under `yt_dlp_memory/generated/`

The goal is to help Copilot operate as a practical `yt-dlp` expert instead of answering from generic, potentially stale knowledge.

## Supported environments

This repo is intended to work in:

- local macOS or Linux shells
- WSL
- VS Code devcontainers

The refresh script is written in Python and only assumes `python3` and `git`. For actual download workflows, `ffmpeg` and `yt-dlp` should also be available in the active environment.

## Repository layout

```text
.github/copilot-instructions.md   Copilot agent definition
.devcontainer/                    Devcontainer definition for consistent setup
scripts/refresh_yt_dlp_memory.py  Refresh version-aware yt-dlp memory
yt_dlp_memory/generated/          Generated memory files for the agent
```

## Devcontainer usage

This repo includes a devcontainer that installs:

- Python 3
- Git
- Deno
- `ffmpeg`
- `yt-dlp`
- `yt-dlp-ejs`

It also:

- loads environment defaults from `.devcontainer/devcontainer.env`
- mounts the host home directory into the container at `/host-home`

Open the repository in a devcontainer and then run:

```bash
python3 scripts/refresh_yt_dlp_memory.py
```

The devcontainer is useful when you want a repeatable Linux environment for the Copilot agent and for `yt-dlp` operations.

The JavaScript runtime is included because current `yt-dlp` guidance for full YouTube support relies on `yt-dlp-ejs` plus a supported JS runtime. This devcontainer installs Deno, which the upstream wiki currently recommends.

### Devcontainer environment file

The committed file `.devcontainer/devcontainer.env` documents the main parameters you may want to tune, including:

- `YTDLP_DOWNLOAD_DIR` for the in-container download directory
- `YTDLP_OUTPUT_TEMPLATE` for default filename formatting
- `YTDLP_ARCHIVE_FILE` for archive tracking
- `YTDLP_COOKIES_FILE` for an optional cookies path
- `YTDLP_EXTRA_ARGS` for local extra flags

By default, downloaded files go to `/host-home/Downloads/yt-dlp`, which maps to:

- `~/Downloads/yt-dlp` on macOS and Linux
- `%USERPROFILE%\Downloads\yt-dlp` on Windows

To change the host folder, edit `YTDLP_DOWNLOAD_DIR` in `.devcontainer/devcontainer.env` and keep it under `/host-home`.

Examples:

```bash
YTDLP_DOWNLOAD_DIR=/host-home/Videos/yt-dlp
```

```bash
YTDLP_DOWNLOAD_DIR=/host-home/Desktop/yt-dlp-test
```

After changing the path, rebuild or reopen the devcontainer so the updated environment is applied.

## WSL usage

Under WSL, use the repo from the Linux filesystem when possible for better performance, then run:

```bash
python3 scripts/refresh_yt_dlp_memory.py
```

If `yt-dlp` is not yet installed in WSL, either install it there or pass an explicit version:

```bash
python3 scripts/refresh_yt_dlp_memory.py --version 2025.01.26
```

You can also use a path under your Linux home directory in WSL, such as `~/Downloads/yt-dlp`, for consistency with the devcontainer workflow.

## How the agent works

The Copilot agent is expected to:

- read this README for workflow
- read `yt_dlp_memory/generated/summary.md` before giving `yt-dlp` advice
- cite the active version from `yt_dlp_memory/generated/version.txt`
- tell the user to refresh memory if the snapshot is missing or stale

## Refresh the yt-dlp memory

Run:

```bash
python3 scripts/refresh_yt_dlp_memory.py
```

Useful options:

```bash
python3 scripts/refresh_yt_dlp_memory.py --version 2025.01.26
python3 scripts/refresh_yt_dlp_memory.py --yt-dlp-bin /usr/local/bin/yt-dlp
python3 scripts/refresh_yt_dlp_memory.py --repo-url https://github.com/yt-dlp/yt-dlp.git
```

What the script does:

1. Detects the `yt-dlp` version from the local binary unless `--version` is provided
2. Clones the upstream repository with `--depth 1`
3. Checks out the matching tag when possible
4. Reads a small set of high-value docs
5. Writes a compact memory snapshot for Copilot

## Generated memory files

After a successful refresh, the script writes:

- `yt_dlp_memory/generated/version.txt`
- `yt_dlp_memory/generated/summary.md`
- `yt_dlp_memory/generated/command_help.txt`
- `yt_dlp_memory/generated/source_index.md`
- `yt_dlp_memory/generated/metadata.json`

These files are intentionally small and repo-local so Copilot can reuse them quickly.

## Current status

This repo scaffolds the agent and the refresh workflow. It does not vendor `yt-dlp`, and it does not yet provide a higher-level operator CLI on top of `yt-dlp`.

## Notes

- If `yt-dlp` is not installed locally, pass `--version` explicitly or install `yt-dlp` first.
- The refresh script needs network access when cloning the upstream repository.
- The generated memory is a condensed aid, not a replacement for upstream documentation.
- In WSL and devcontainers, keep `yt-dlp` and `ffmpeg` installed inside the active Linux environment instead of relying on host binaries.
