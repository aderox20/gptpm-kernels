#!/usr/bin/env python3
"""Regenerate GPTPM latest stable and LTS manifests from published directories."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHANNELS = {
    "linux": ("stable", "linux"),
    "linux-lts": ("lts", "linux-lts"),
    "linux/linux-mainline": ("mainline", "linux-mainline"),
}
VERSION_RE = re.compile(r"^v?(\d+(?:\.\d+)+(?:[-+][0-9A-Za-z.-]+)?)$")


def version_key(version: str) -> tuple:
    """Sort numeric version components numerically, with prereleases below finals."""
    match = VERSION_RE.fullmatch(version)
    if not match:
        raise ValueError(f"Unsupported version directory: {version}")
    value = match.group(1)
    core, separator, suffix = value.partition("-")
    if not separator:
        core, plus, suffix = value.partition("+")
    numbers = tuple(int(part) for part in core.split("."))
    # A final release sorts above a prerelease of the same numeric version.
    return numbers, (1 if not suffix else 0), suffix


def published_versions(directory: Path) -> list[tuple[str, Path]]:
    found = []
    if not directory.is_dir():
        raise SystemExit(f"Missing kernel channel directory: {directory.relative_to(ROOT)}")
    for child in directory.iterdir():
        if not child.is_dir():
            continue
        version = child.name.removeprefix("v")
        if not VERSION_RE.fullmatch(version):
            continue
        required = ("vmlinuz", "modules.tar.xz", "SHA256SUMS")
        missing = [name for name in required if not (child / name).is_file()]
        if missing:
            print(f"Skipping {child.relative_to(ROOT)}; missing: {', '.join(missing)}")
            continue
        found.append((version, child))
    if not found:
        raise SystemExit(f"No complete published kernel versions found in {directory.relative_to(ROOT)}")
    return sorted(found, key=lambda item: version_key(item[0]))


def main() -> None:
    latest_dir = ROOT / "latest"
    latest_dir.mkdir(exist_ok=True)
    for folder, (channel, manifest_name) in CHANNELS.items():
        version, release_dir = published_versions(ROOT / folder)[-1]
        relative_release = Path("..") / folder / release_dir.name
        manifest = {
            "name": manifest_name,
            "channel": channel,
            "version": version,
            "release": relative_release.as_posix() + "/",
            "kernel": (relative_release / "vmlinuz").as_posix(),
            "modules": (relative_release / "modules.tar.xz").as_posix(),
            "sha256sums": (relative_release / "SHA256SUMS").as_posix(),
            "status": "published",
        }
        target = latest_dir / f"{manifest_name}.json"
        target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"{target.relative_to(ROOT)} -> {version}")


if __name__ == "__main__":
    main()
