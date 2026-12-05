#!/usr/bin/env python3
"""Check HKUDS/DeepTutor releases and update PKGBUILD for deeptutor-bin."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

UPSTREAM_REPO = "HKUDS/DeepTutor"
VERSION_RE = re.compile(r"^\d+(?:\.\d+)*$")
DIGEST_RE = re.compile(r"^sha256:([0-9a-f]{64})$")


def github_get_json(url: str) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "deeptutor-bin-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def parse_version(tag: str) -> tuple[str, tuple[int, ...]] | None:
    ver = tag.removeprefix("v")
    if not VERSION_RE.match(ver):
        return None
    return ver, tuple(int(part) for part in ver.split("."))


def find_linux_deb_asset(release: dict, ver: str) -> dict | None:
    expected = f"Open-DeepTutor-Linux-v{ver}.deb"
    for asset in release.get("assets", []):
        if asset.get("name") == expected and (asset.get("size") or 0) > 0:
            return asset
    return None


def resolve_candidate(tag: str | None) -> tuple[str, tuple[int, ...], dict, str] | None:
    if tag:
        url = f"https://api.github.com/repos/{UPSTREAM_REPO}/releases/tags/{tag}"
        release = github_get_json(url)
        assert isinstance(release, dict)
        parsed = parse_version(release.get("tag_name", ""))
        if not parsed:
            raise SystemExit(f"Unsupported version tag format: {release.get('tag_name')!r}")
        ver, ver_tuple = parsed
        asset = find_linux_deb_asset(release, ver)
        if not asset:
            raise SystemExit(f"Release {tag} does not have Open-DeepTutor-Linux-v{ver}.deb yet")
        return ver, ver_tuple, asset, release.get("html_url", "")

    releases = github_get_json(
        f"https://api.github.com/repos/{UPSTREAM_REPO}/releases?per_page=15"
    )
    assert isinstance(releases, list)
    best: tuple[str, tuple[int, ...], dict, str] | None = None
    for release in releases:
        if release.get("draft") or release.get("prerelease"):
            continue
        parsed = parse_version(release.get("tag_name", ""))
        if not parsed:
            continue
        ver, ver_tuple = parsed
        asset = find_linux_deb_asset(release, ver)
        if not asset:
            continue
        if best is None or ver_tuple > best[1]:
            best = (ver, ver_tuple, asset, release.get("html_url", ""))
    return best


def get_asset_sha256(asset: dict) -> str:
    digest = asset.get("digest")
    if isinstance(digest, str):
        match = DIGEST_RE.match(digest)
        if match:
            return match.group(1)

    # Fallback: stream download and hash if GitHub API omits digest.
    url = asset["browser_download_url"]
    print(f"Asset digest absent; downloading {url} to compute sha256...", file=sys.stderr)
    req = urllib.request.Request(url, headers={"User-Agent": "deeptutor-bin-updater"})
    h = hashlib.sha256()
    with urllib.request.urlopen(req, timeout=300) as resp:
        while chunk := resp.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def replace_once(text: str, pattern: str, replacement: str, label: str) -> str:
    new_text, count = re.subn(pattern, replacement, text, flags=re.MULTILINE)
    if count != 1:
        raise SystemExit(f"Expected exactly 1 match for {label} in PKGBUILD, got {count}")
    return new_text


def write_github_outputs(values: dict[str, str]) -> None:
    out_path = os.environ.get("GITHUB_OUTPUT")
    if not out_path:
        return
    with open(out_path, "a", encoding="utf-8") as fh:
        for key, val in values.items():
            fh.write(f"{key}={val}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pkgbuild", type=Path, default=Path("PKGBUILD"))
    parser.add_argument("--tag", default="", help="Specific upstream release tag (e.g. v1.7.6)")
    parser.add_argument("--force", action="store_true", help="Allow same-version or downgrade update")
    parser.add_argument("--dry-run", action="store_true", help="Do not modify PKGBUILD")
    args = parser.parse_args()

    content = args.pkgbuild.read_text(encoding="utf-8")
    ver_match = re.search(r"^pkgver=(.+)$", content, flags=re.MULTILINE)
    sha_match = re.search(r"^sha256sums_x86_64=\('([^']+)'\)$", content, flags=re.MULTILINE)
    if not ver_match or not sha_match:
        raise SystemExit("Failed to parse pkgver or sha256sums_x86_64 from PKGBUILD")

    current_ver = ver_match.group(1).strip()
    current_sha = sha_match.group(1).strip()
    parsed_current = parse_version(current_ver)
    if not parsed_current:
        raise SystemExit(f"Unsupported current pkgver in PKGBUILD: {current_ver!r}")
    _, current_tuple = parsed_current

    candidate = resolve_candidate(args.tag.strip() or None)
    if candidate is None:
        print("No published Linux .deb release found upstream.")
        write_github_outputs({"updated": "false", "old_version": current_ver, "new_version": current_ver})
        return 0

    new_ver, new_tuple, asset, release_url = candidate
    if not args.force and new_tuple <= current_tuple:
        print(f"Up to date: current={current_ver}, latest_linux_deb={new_ver}")
        write_github_outputs({"updated": "false", "old_version": current_ver, "new_version": new_ver})
        return 0

    new_sha = get_asset_sha256(asset)
    if new_ver == current_ver and new_sha == current_sha:
        print(f"Already at {new_ver} with matching sha256 ({new_sha}).")
        write_github_outputs({"updated": "false", "old_version": current_ver, "new_version": new_ver})
        return 0

    updated_content = replace_once(content, r"^pkgver=.*$", f"pkgver={new_ver}", "pkgver")
    updated_content = replace_once(updated_content, r"^pkgrel=.*$", "pkgrel=1", "pkgrel")
    updated_content = replace_once(
        updated_content,
        r"^sha256sums_x86_64=\('[^']*'\)$",
        f"sha256sums_x86_64=('{new_sha}')",
        "sha256sums_x86_64",
    )

    if args.dry_run:
        print(f"[dry-run] Would update {current_ver} -> {new_ver} (sha256={new_sha})")
    else:
        args.pkgbuild.write_text(updated_content, encoding="utf-8")
        print(f"Updated PKGBUILD: {current_ver} -> {new_ver} (sha256={new_sha})")

    write_github_outputs(
        {
            "updated": "true",
            "old_version": current_ver,
            "new_version": new_ver,
            "sha256": new_sha,
            "release_url": release_url,
        }
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except urllib.error.HTTPError as err:
        raise SystemExit(f"GitHub API request failed: HTTP {err.code} {err.reason}") from err
