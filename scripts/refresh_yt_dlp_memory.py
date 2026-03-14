#!/usr/bin/env python3
"""Build a concise, version-aware memory snapshot for yt-dlp operators."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple


ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".cache" / "yt-dlp-upstream"
OUTPUT_DIR = ROOT / "yt_dlp_memory" / "generated"
DEFAULT_REPO_URL = "https://github.com/yt-dlp/yt-dlp.git"
DOC_CANDIDATES = [
    "README.md",
    "supportedsites.md",
    "Changelog.md",
]


def run_command(args: Sequence[str], cwd: Optional[Path] = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(args),
        cwd=str(cwd) if cwd else None,
        check=check,
        text=True,
        capture_output=True,
    )


def detect_version(binary: str) -> str:
    try:
        result = run_command([binary, "--version"])
    except FileNotFoundError as exc:
        raise RuntimeError(f"`{binary}` was not found. Install yt-dlp or pass --version explicitly.") from exc
    version = result.stdout.strip()
    if not version:
        raise RuntimeError(f"`{binary} --version` returned an empty result.")
    return version


def list_remote_tags(repo_url: str) -> set[str]:
    try:
        result = run_command(["git", "ls-remote", "--tags", repo_url], check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("`git` is required to refresh yt-dlp memory.") from exc
    if result.returncode != 0:
        return set()
    tags = set()
    for line in result.stdout.splitlines():
        if "refs/tags/" not in line:
            continue
        tag = line.rsplit("refs/tags/", 1)[-1]
        tag = tag.removesuffix("^{}")
        tags.add(tag)
    return tags


def clone_repo(repo_url: str, version: str) -> Tuple[Path, str]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    clone_dir = CACHE_DIR / re.sub(r"[^A-Za-z0-9._-]+", "_", version)
    if clone_dir.exists():
        shutil.rmtree(clone_dir)

    tags = list_remote_tags(repo_url)
    checkout_ref = version if version in tags else "master"

    clone_cmd = ["git", "clone", "--depth", "1"]
    if checkout_ref != "master":
        clone_cmd.extend(["--branch", checkout_ref])
    clone_cmd.extend([repo_url, str(clone_dir)])

    result = run_command(clone_cmd, check=False)
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or "unknown git clone failure"
        raise RuntimeError(f"Unable to clone yt-dlp repository: {message}")

    return clone_dir, checkout_ref


def read_file(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8", errors="replace")


def extract_markdown_sections(text: str, wanted_headings: Iterable[str], per_section_limit: int = 1400) -> List[Tuple[str, str]]:
    headings = {heading.lower(): heading for heading in wanted_headings}
    sections: List[Tuple[str, str]] = []
    current_heading: Optional[str] = None
    buffer: List[str] = []

    def flush() -> None:
        nonlocal current_heading, buffer
        if current_heading and buffer:
            content = "\n".join(buffer).strip()
            if content:
                sections.append((current_heading, content[:per_section_limit].strip()))
        current_heading = None
        buffer = []

    for line in text.splitlines():
        heading_match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if heading_match:
            flush()
            heading_name = heading_match.group(2).strip()
            if heading_name.lower() in headings:
                current_heading = headings[heading_name.lower()]
            continue
        if current_heading:
            buffer.append(line)
    flush()
    return sections


def collect_summary(repo_dir: Path, version: str, checkout_ref: str) -> str:
    parts: List[str] = [
        f"# yt-dlp Operator Memory",
        "",
        f"- Detected version: `{version}`",
        f"- Upstream checkout: `{checkout_ref}`",
        "",
    ]

    readme = read_file(repo_dir / "README.md")
    if readme:
        sections = extract_markdown_sections(
            readme,
            wanted_headings=[
                "Installation",
                "Usage and Options",
                "General Options",
                "Video Selection",
                "Filesystem Options",
                "Verbosity and Simulation Options",
                "Authentication Options",
                "Format Selection",
                "OUTPUT TEMPLATE",
            ],
        )
        if sections:
            parts.append("## README Highlights")
            parts.append("")
            for heading, content in sections[:8]:
                parts.append(f"### {heading}")
                parts.append("")
                parts.append(content)
                parts.append("")

    supportedsites = read_file(repo_dir / "supportedsites.md")
    if supportedsites:
        preview = "\n".join(supportedsites.splitlines()[:120]).strip()
        if preview:
            parts.extend(
                [
                    "## Supported Sites Snapshot",
                    "",
                    preview,
                    "",
                ]
            )

    changelog = read_file(repo_dir / "Changelog.md")
    if changelog:
        changelog_preview = "\n".join(changelog.splitlines()[:160]).strip()
        if changelog_preview:
            parts.extend(
                [
                    "## Changelog Snapshot",
                    "",
                    changelog_preview,
                    "",
                ]
            )

    return "\n".join(parts).strip() + "\n"


def collect_command_help(binary: str) -> str:
    try:
        result = run_command([binary, "--help"])
    except FileNotFoundError:
        return "yt-dlp binary not found locally, so command help could not be captured.\n"
    return result.stdout


def build_source_index(repo_dir: Path) -> str:
    files = []
    for relative in DOC_CANDIDATES:
        path = repo_dir / relative
        if path.exists():
            files.append(relative)

    important_dirs = [
        "yt_dlp",
        "yt_dlp/extractor",
        "yt_dlp/downloader",
        "test",
    ]
    lines = ["# Source Index", ""]
    if files:
        lines.append("## Key Documents")
        lines.extend(f"- {item}" for item in files)
        lines.append("")
    lines.append("## Important Directories")
    lines.extend(f"- {item}" for item in important_dirs if (repo_dir / item).exists())
    lines.append("")
    return "\n".join(lines)


def write_outputs(version: str, checkout_ref: str, summary: str, command_help: str, source_index: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "version.txt").write_text(f"{version}\n", encoding="utf-8")
    (OUTPUT_DIR / "summary.md").write_text(summary, encoding="utf-8")
    (OUTPUT_DIR / "command_help.txt").write_text(command_help, encoding="utf-8")
    (OUTPUT_DIR / "source_index.md").write_text(source_index, encoding="utf-8")
    metadata = {
        "version": version,
        "checkout_ref": checkout_ref,
        "generated_from": "scripts/refresh_yt_dlp_memory.py",
    }
    (OUTPUT_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Explicit yt-dlp version to use instead of auto-detecting it.")
    parser.add_argument("--yt-dlp-bin", default="yt-dlp", help="Path to the yt-dlp binary.")
    parser.add_argument("--repo-url", default=DEFAULT_REPO_URL, help="Upstream git repository URL.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    version = args.version or detect_version(args.yt_dlp_bin)
    repo_dir, checkout_ref = clone_repo(args.repo_url, version)
    summary = collect_summary(repo_dir, version, checkout_ref)
    command_help = collect_command_help(args.yt_dlp_bin)
    source_index = build_source_index(repo_dir)
    write_outputs(version, checkout_ref, summary, command_help, source_index)

    print(f"Wrote yt-dlp memory snapshot for version {version} to {OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)

