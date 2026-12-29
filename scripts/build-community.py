#!/usr/bin/env python3
"""Deterministically fetch, SHA-256 verify, cross-compile (uosc ziggy), and repack
all pinned community packages declared in upstream-lock.yaml using mpvhub-regtool.

Two-tier output policy:
- Lightweight pure Lua/GLSL `any/any` archives (<= 2 MiB, zero native executables/libs)
  are copied to BOTH `--release-blobs-dir` AND `--pages-blobs-dir` (with `mirrorPath: blobs/<file>`),
  giving global / China users fast zero-proxy jsDelivr + GitHub Pages delivery.
- Cross-platform native binary packages (e.g. `tomasklaen/uosc`) are emitted ONLY into
  `--release-blobs-dir` (never committed to `gh-pages` git history) with `mirrorPath` omitted.
"""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request
import zipfile

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required (install python3-yaml)", file=sys.stderr)
    sys.exit(2)

MAX_PAGES_BLOB_BYTES = 2 * 1024 * 1024
TARGETS = [
    ("linux", "amd64"),
    ("linux", "arm64"),
    ("darwin", "amd64"),
    ("darwin", "arm64"),
    ("windows", "amd64"),
    ("windows", "arm64"),
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch_verified(url: str, expected_sha256: str, cache_dir: str) -> bytes:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("https", "http"):
        raise ValueError(f"Unsupported URL scheme for upstream fetch: {url!r}")
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, expected_sha256)
    if os.path.isfile(cache_path):
        with open(cache_path, "rb") as fh:
            raw = fh.read()
        if sha256_bytes(raw) == expected_sha256.lower():
            return raw
        os.remove(cache_path)

    req = urllib.request.Request(  # noqa: S310
        url, headers={"User-Agent": "mpvhub-registry-builder/1.0"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
        raw = resp.read()
    got = sha256_bytes(raw)
    if got != expected_sha256.lower():
        raise RuntimeError(f"SHA-256 mismatch for {url}: got {got}, expected {expected_sha256}")
    with open(cache_path, "wb") as fh:
        fh.write(raw)
    return raw


def safe_relpath(rel: str) -> str:
    norm = rel.replace("\\", "/").lstrip("/")
    if not norm or ".." in norm.split("/"):
        raise ValueError(f"Unsafe relative path: {rel!r}")
    return norm


def verify_macho_arm64_codesig(bin_path: str) -> None:
    """Verify darwin/arm64 Mach-O binary carries LC_CODE_SIGNATURE (0x1d) for Apple Silicon."""
    with open(bin_path, "rb") as fh:
        raw = fh.read()
    if len(raw) < 32:
        raise RuntimeError(f"{bin_path}: truncated Mach-O binary")
    magic, cputype, _sub, _ft, ncmds, _sizeofcmds, _flags, _res = struct.unpack("<IIIIIIII", raw[:32])
    if magic != 0xFEEDFACF:
        raise RuntimeError(f"{bin_path}: expected 64-bit Mach-O magic 0xfeedfacf, got {hex(magic)}")
    if cputype != 0x0100000C:
        raise RuntimeError(f"{bin_path}: expected arm64 cputype 0x0100000c, got {hex(cputype)}")
    off = 32
    found_sig = False
    for _ in range(ncmds):
        if off + 8 > len(raw):
            break
        cmd, cmdsize = struct.unpack("<II", raw[off : off + 8])
        if cmdsize < 8:
            break
        if cmd == 0x1D:  # LC_CODE_SIGNATURE
            found_sig = True
            break
        off += cmdsize
    if not found_sig:
        raise RuntimeError(
            f"{bin_path}: darwin/arm64 Mach-O binary is missing LC_CODE_SIGNATURE ad-hoc signature!"
        )


def pack_dir(regtool: str, src_dir: str, out_path: str, os_tag: str, arch_tag: str) -> dict:
    proc = subprocess.run(
        [regtool, "pack", "--src", src_dir, "--os", os_tag, "--arch", arch_tag, "--out", out_path],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(proc.stdout)


def extract_provenance(spec: dict) -> dict | None:
    """Derive CI provenance from 40-hex commit SHA URLs or an explicit provenance block."""
    explicit = spec.get("provenance")
    if isinstance(explicit, dict) and explicit.get("sourceRepo") and explicit.get("sourceCommit"):
        return explicit
    urls = []
    for item in (spec.get("files") or []) + (spec.get("extra_files") or []):
        if item.get("url"):
            urls.append(item["url"])
    for key in ("zip_url", "tar_url"):
        if spec.get(key):
            urls.append(spec[key])
    for sobj in (spec.get("sources") or {}).values():
        if isinstance(sobj, dict) and sobj.get("url"):
            urls.append(sobj["url"])

    built_by = "github-actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "local"
    for u in urls:
        m = re.match(r"^https://raw\.githubusercontent\.com/([^/]+)/([^/]+)/([0-9a-f]{40})/", u)
        if m:
            return {
                "sourceRepo": f"https://github.com/{m.group(1)}/{m.group(2)}",
                "sourceCommit": m.group(3),
                "builtBy": built_by,
            }
        m = re.match(r"^https://github\.com/([^/]+)/([^/]+)/archive/([0-9a-f]{40})\.(?:tar\.gz|zip)$", u)
        if m:
            return {
                "sourceRepo": f"https://github.com/{m.group(1)}/{m.group(2)}",
                "sourceCommit": m.group(3),
                "builtBy": built_by,
            }
        m = re.match(r"^https://gist\.githubusercontent\.com/([^/]+)/([0-9a-f]+)/raw/([0-9a-f]{40})/", u)
        if m:
            return {
                "sourceRepo": f"https://gist.github.com/{m.group(1)}/{m.group(2)}",
                "sourceCommit": m.group(3),
                "builtBy": built_by,
            }
    return None


def collect_scan_summary(metas: list) -> tuple[list, list]:
    caps = set()
    findings = []
    seen = set()
    for meta in metas:
        rr = (meta or {}).get("riskReport") or {}
        for c in rr.get("capabilities") or []:
            caps.add(c)
        for f in rr.get("findings") or []:
            fk = (f.get("file", ""), f.get("line", 0), f.get("rule", ""), f.get("capability", ""))
            if fk not in seen:
                seen.add(fk)
                findings.append(f)
    return sorted(caps), findings


def extract_header_license(file_path: str) -> str:
    """Extract leading '//' comment license block from a GLSL shader header."""
    lines = []
    with open(file_path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            stripped = raw.rstrip("\r\n")
            if stripped.startswith("//"):
                body = stripped[2:]
                if body.startswith(" "):
                    body = body[1:]
                lines.append(body)
            elif not lines and stripped.strip() == "":
                continue
            else:
                break
    text = "\n".join(lines).strip()
    if not text:
        raise RuntimeError(f"Failed to extract leading '//' license header from {file_path}")
    return text + "\n"


def build_files_any(
    pkg_id: str, spec: dict, regtool: str, cache_dir: str, release_dir: str, pages_dir: str, release_base: str
) -> tuple[list, list]:
    slug_safe = pkg_id.replace("/", "-")
    ver = spec["version"]
    archive_name = f"{slug_safe}-{ver}-any.tar.gz"
    out_path = os.path.join(release_dir, archive_name)
    repo_root = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    licenses_root = os.path.realpath(os.path.join(repo_root, "licenses"))

    with tempfile.TemporaryDirectory(prefix="mpvhub-pkg-") as stage:
        has_doc = False
        provenance_lines = [
            f"# {pkg_id} v{ver}",
            "",
            "Pinned upstream sources verified by mpvhub-registry:",
            "",
        ]
        for item in spec["files"]:
            dest = safe_relpath(item["dest"])
            raw = fetch_verified(item["url"], item["sha256"], cache_dir)
            full = os.path.join(stage, dest)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as fh:
                fh.write(raw)
            if dest.upper().startswith(("LICENSE", "README")):
                has_doc = True
            provenance_lines.append(f"- `{dest}` <- {item['url']} (sha256: `{item['sha256']}`)")
        for lf in spec.get("local_files", []):
            src_rel = safe_relpath(lf["src"])
            dest = safe_relpath(lf["dest"])
            src_abs = os.path.realpath(os.path.join(repo_root, src_rel))
            if not (src_abs == licenses_root or src_abs.startswith(licenses_root + os.sep)):
                raise RuntimeError(f"{pkg_id}: local_files src must reside inside licenses/: {src_rel}")
            if not os.path.isfile(src_abs):
                raise RuntimeError(f"{pkg_id}: local_files src missing: {src_rel}")
            full = os.path.join(stage, dest)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            shutil.copy2(src_abs, full)
            if dest.upper().startswith(("LICENSE", "COPYING", "NOTICE", "README")):
                has_doc = True
        hdr_src = spec.get("license_from_header")
        if hdr_src:
            staged_hdr = os.path.join(stage, safe_relpath(hdr_src))
            lic_text = extract_header_license(staged_hdr)
            with open(os.path.join(stage, "LICENSE"), "w", encoding="utf-8") as fh:
                fh.write(lic_text)
            has_doc = True
        if not has_doc:
            with open(os.path.join(stage, "README.md"), "w", encoding="utf-8") as fh:
                fh.write("\n".join(provenance_lines) + "\n")
        meta = pack_dir(regtool, stage, out_path, "any", "any")

    art = dict(meta["artifact"])
    art["url"] = f"{release_base}/{archive_name}"
    art["sha256"] = meta["sha256"]
    art["size"] = meta["size"]
    if meta["size"] <= MAX_PAGES_BLOB_BYTES and not art.get("executables") and not art.get("nativeLibs"):
        os.makedirs(pages_dir, exist_ok=True)
        shutil.copy2(out_path, os.path.join(pages_dir, archive_name))
        art["mirrorPath"] = f"blobs/{archive_name}"
    else:
        art.pop("mirrorPath", None)
    return [art], [meta]


def build_zip_shaders_any(
    pkg_id: str, spec: dict, regtool: str, cache_dir: str, release_dir: str, pages_dir: str, release_base: str
) -> tuple[list, list]:
    slug_safe = pkg_id.replace("/", "-")
    ver = spec["version"]
    archive_name = f"{slug_safe}-{ver}-any.tar.gz"
    out_path = os.path.join(release_dir, archive_name)
    dest_dir = safe_relpath(spec["dest_dir"])

    zip_bytes = fetch_verified(spec["zip_url"], spec["zip_sha256"], cache_dir)
    with tempfile.TemporaryDirectory(prefix="mpvhub-zip-") as stage:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                base = os.path.basename(info.filename)
                if not base.lower().endswith(".glsl") or base.startswith("."):
                    continue
                target = os.path.join(stage, dest_dir, base)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "wb") as fh:
                    fh.write(zf.read(info))
        for item in spec.get("extra_files", []):
            dest = safe_relpath(item["dest"])
            raw = fetch_verified(item["url"], item["sha256"], cache_dir)
            target = os.path.join(stage, dest)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as fh:
                fh.write(raw)
        meta = pack_dir(regtool, stage, out_path, "any", "any")

    art = dict(meta["artifact"])
    art["url"] = f"{release_base}/{archive_name}"
    art["sha256"] = meta["sha256"]
    art["size"] = meta["size"]
    if meta["size"] <= MAX_PAGES_BLOB_BYTES and not art.get("executables") and not art.get("nativeLibs"):
        os.makedirs(pages_dir, exist_ok=True)
        shutil.copy2(out_path, os.path.join(pages_dir, archive_name))
        art["mirrorPath"] = f"blobs/{archive_name}"
    else:
        art.pop("mirrorPath", None)
    return [art], [meta]


def build_zip_extract_any(
    pkg_id: str, spec: dict, regtool: str, cache_dir: str, release_dir: str, pages_dir: str, release_base: str
) -> tuple[list, list]:
    slug_safe = pkg_id.replace("/", "-")
    ver = spec["version"]
    archive_name = f"{slug_safe}-{ver}-any.tar.gz"
    out_path = os.path.join(release_dir, archive_name)

    zip_bytes = fetch_verified(spec["zip_url"], spec["zip_sha256"], cache_dir)
    wanted = {m["member"]: safe_relpath(m["dest"]) for m in spec["extract"]}
    found = set()
    with tempfile.TemporaryDirectory(prefix="mpvhub-zipex-") as stage:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                if info.filename in wanted:
                    dest = wanted[info.filename]
                    target = os.path.join(stage, dest)
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with open(target, "wb") as fh:
                        fh.write(zf.read(info))
                    found.add(info.filename)
        missing = sorted(set(wanted.keys()) - found)
        if missing:
            raise RuntimeError(f"{pkg_id}: missing expected zip member(s): {missing}")
        for item in spec.get("extra_files", []):
            dest = safe_relpath(item["dest"])
            raw = fetch_verified(item["url"], item["sha256"], cache_dir)
            target = os.path.join(stage, dest)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as fh:
                fh.write(raw)
        meta = pack_dir(regtool, stage, out_path, "any", "any")

    art = dict(meta["artifact"])
    art["url"] = f"{release_base}/{archive_name}"
    art["sha256"] = meta["sha256"]
    art["size"] = meta["size"]
    if meta["size"] <= MAX_PAGES_BLOB_BYTES and not art.get("executables") and not art.get("nativeLibs"):
        os.makedirs(pages_dir, exist_ok=True)
        shutil.copy2(out_path, os.path.join(pages_dir, archive_name))
        art["mirrorPath"] = f"blobs/{archive_name}"
    else:
        art.pop("mirrorPath", None)
    return [art], [meta]


def build_tarball_dir_any(
    pkg_id: str, spec: dict, regtool: str, cache_dir: str, release_dir: str, pages_dir: str, release_base: str
) -> tuple[list, list]:
    slug_safe = pkg_id.replace("/", "-")
    ver = spec["version"]
    archive_name = f"{slug_safe}-{ver}-any.tar.gz"
    out_path = os.path.join(release_dir, archive_name)
    dest_dir = safe_relpath(spec["dest_dir"])
    include_files = set(spec.get("include_files", []))
    include_prefixes = tuple(spec.get("include_prefixes", []))
    map_files = {k: safe_relpath(v) for k, v in (spec.get("map_files") or {}).items()}

    tar_bytes = fetch_verified(spec["tar_url"], spec["tar_sha256"], cache_dir)
    with tempfile.TemporaryDirectory(prefix="mpvhub-tar-") as stage:
        with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tf:
            for member in tf.getmembers():
                if not member.isfile() or member.issym() or member.islnk():
                    continue
                parts = safe_relpath(member.name).split("/", 1)
                if len(parts) < 2:
                    continue
                inner = parts[1]
                target_rel = None
                if inner in map_files:
                    target_rel = map_files[inner]
                elif inner in include_files or (include_prefixes and inner.startswith(include_prefixes)):
                    target_rel = f"{dest_dir}/{inner}"
                if not target_rel:
                    continue
                target = os.path.join(stage, target_rel)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with tf.extractfile(member) as src_fh, open(target, "wb") as dst_fh:
                    shutil.copyfileobj(src_fh, dst_fh)
        for item in spec.get("extra_files", []):
            dest = safe_relpath(item["dest"])
            raw = fetch_verified(item["url"], item["sha256"], cache_dir)
            target = os.path.join(stage, dest)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as fh:
                fh.write(raw)
        meta = pack_dir(regtool, stage, out_path, "any", "any")

    art = dict(meta["artifact"])
    art["url"] = f"{release_base}/{archive_name}"
    art["sha256"] = meta["sha256"]
    art["size"] = meta["size"]
    if meta["size"] <= MAX_PAGES_BLOB_BYTES and not art.get("executables") and not art.get("nativeLibs"):
        os.makedirs(pages_dir, exist_ok=True)
        shutil.copy2(out_path, os.path.join(pages_dir, archive_name))
        art["mirrorPath"] = f"blobs/{archive_name}"
    else:
        art.pop("mirrorPath", None)
    return [art], [meta]


def _extract_uosc_sources(work: str, uosc_src_tar: bytes) -> str:
    src_root = os.path.join(work, "src")
    os.makedirs(src_root, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(uosc_src_tar), mode="r:gz") as tf:
        for member in tf.getmembers():
            if member.issym() or member.islnk():
                continue
            rel = safe_relpath(member.name)
            if member.isdir():
                os.makedirs(os.path.join(src_root, rel), exist_ok=True)
            elif member.isfile():
                target = os.path.join(src_root, rel)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with tf.extractfile(member) as src_fh, open(target, "wb") as dst_fh:
                    shutil.copyfileobj(src_fh, dst_fh)
    entries = os.listdir(src_root)
    if len(entries) != 1:
        raise RuntimeError(f"Unexpected uosc source tarball root entries: {entries}")
    return os.path.join(src_root, entries[0])


def _prepare_uosc_base_stage(
    work: str,
    ver: str,
    spec: dict,
    srcs: dict,
    uosc_zip: bytes,
    uosc_conf: bytes,
    uosc_license: bytes,
) -> str:
    base_stage = os.path.join(work, "base")
    os.makedirs(base_stage, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(uosc_zip)) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = safe_relpath(info.filename)
            if rel.startswith("scripts/uosc/bin/ziggy"):
                continue
            if not (rel.startswith("scripts/") or rel.startswith("fonts/")):
                continue
            target = os.path.join(base_stage, rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as fh:
                fh.write(zf.read(info))
    os.makedirs(os.path.join(base_stage, "script-opts"), exist_ok=True)
    with open(os.path.join(base_stage, "script-opts", "uosc.conf"), "wb") as fh:
        fh.write(uosc_conf)
    with open(os.path.join(base_stage, "LICENSE"), "wb") as fh:
        fh.write(uosc_license)
    prov = spec.get("provenance") or {}
    notice_lines = [
        f"uosc {ver} — LGPL-2.1 Corresponding Source Notice",
        f"Upstream Repository: {prov.get('sourceRepo', 'https://github.com/tomasklaen/uosc')}",
        f"Upstream Tag / Commit: {prov.get('sourceTag', ver)} ({prov.get('sourceCommit', '')})",
        f"Corresponding Source Tarball: {srcs['uosc_src_tar']['url']}",
        f"Source Tarball SHA-256: {srcs['uosc_src_tar']['sha256']}",
        "Build Script: https://github.com/BeingNoAbility/mpvhub-registry/blob/main/scripts/build-community.py",
    ]
    with open(os.path.join(base_stage, "NOTICE"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(notice_lines) + "\n")
    return base_stage


def build_uosc_cross(
    pkg_id: str,
    spec: dict,
    regtool: str,
    cache_dir: str,
    release_dir: str,
    release_base: str,
) -> tuple[list, list]:
    slug_safe = pkg_id.replace("/", "-")
    ver = spec["version"]
    srcs = spec["sources"]
    uosc_zip = fetch_verified(srcs["uosc_zip"]["url"], srcs["uosc_zip"]["sha256"], cache_dir)
    uosc_conf = fetch_verified(srcs["uosc_conf"]["url"], srcs["uosc_conf"]["sha256"], cache_dir)
    uosc_src_tar = fetch_verified(srcs["uosc_src_tar"]["url"], srcs["uosc_src_tar"]["sha256"], cache_dir)
    uosc_license = fetch_verified(srcs["license"]["url"], srcs["license"]["sha256"], cache_dir)

    artifacts = []
    metas = []
    with tempfile.TemporaryDirectory(prefix="mpvhub-uosc-") as work:
        go_mod_dir = _extract_uosc_sources(work, uosc_src_tar)
        base_stage = _prepare_uosc_base_stage(work, ver, spec, srcs, uosc_zip, uosc_conf, uosc_license)

        # Cross-compile ziggy natively for every (os, arch) and pack deterministically
        for goos, goarch in TARGETS:
            bin_name = "ziggy-windows.exe" if goos == "windows" else f"ziggy-{goos}"
            stage = os.path.join(work, f"stage-{goos}-{goarch}")
            shutil.copytree(base_stage, stage)
            bin_dst = os.path.join(stage, "scripts", "uosc", "bin", bin_name)
            os.makedirs(os.path.dirname(bin_dst), exist_ok=True)

            env = os.environ.copy()
            env["CGO_ENABLED"] = "0"
            env["GOOS"] = goos
            env["GOARCH"] = goarch
            subprocess.run(
                [
                    "go",
                    "build",
                    "-trimpath",
                    "-ldflags",
                    "-s -w",
                    "-o",
                    bin_dst,
                    "./src/ziggy/ziggy.go",
                ],
                cwd=go_mod_dir,
                env=env,
                check=True,
            )
            if goos != "windows":
                os.chmod(bin_dst, 0o755)  # noqa: S103
            if goos == "darwin" and goarch == "arm64":
                verify_macho_arm64_codesig(bin_dst)

            archive_name = f"{slug_safe}-{ver}-{goos}-{goarch}.tar.gz"
            out_path = os.path.join(release_dir, archive_name)
            meta = pack_dir(regtool, stage, out_path, goos, goarch)

            art = dict(meta["artifact"])
            art["url"] = f"{release_base}/{archive_name}"
            art["sha256"] = meta["sha256"]
            art["size"] = meta["size"]
            art.pop("mirrorPath", None)  # Heavy native binary stays strictly on GitHub Releases
            artifacts.append(art)
            metas.append(meta)
            print(
                f"  packed {pkg_id} ({goos}/{goarch}): {archive_name} "
                f"({meta['size']} bytes, execs={art.get('executables')})"
            )

    return artifacts, metas


def main():
    ap = argparse.ArgumentParser(description="Build & verify pinned community packages for mpvhub-registry")
    ap.add_argument("--lock", default="upstream-lock.yaml", help="Path to upstream-lock.yaml")
    ap.add_argument("--regtool", required=True, help="Path to compiled mpvhub-regtool binary")
    ap.add_argument("--release-blobs-dir", required=True, help="Output directory for GitHub Release blobs")
    ap.add_argument(
        "--pages-blobs-dir", required=True, help="Output directory for lightweight gh-pages blobs (<=2 MiB)"
    )
    ap.add_argument("--release-base", required=True, help="HTTPS base URL for GitHub Release downloads")
    ap.add_argument(
        "--cache-dir", default=".cache/upstream", help="Local download cache (re-verified via SHA-256)"
    )
    ap.add_argument("--out", required=True, help="Output JSON map of packageId -> artifacts[]")
    ap.add_argument("--only", action="append", default=[], help="Optional packageId filter (repeatable)")
    args = ap.parse_args()

    with open(args.lock, encoding="utf-8") as fh:
        lock = yaml.safe_load(fh)
    if lock.get("schemaVersion") != 1 or not isinstance(lock.get("packages"), dict):
        raise SystemExit("ERROR: invalid upstream-lock.yaml")

    os.makedirs(args.release_blobs_dir, exist_ok=True)
    os.makedirs(args.pages_blobs_dir, exist_ok=True)
    release_base = args.release_base.rstrip("/")
    only_set = set(args.only)

    result = {}
    for pkg_id, spec in sorted(lock["packages"].items()):
        if only_set and pkg_id not in only_set:
            continue
        kind = spec["kind"]
        print(f"Building community package {pkg_id}@{spec['version']} ({kind})...")
        if kind == "files-any":
            arts, metas = build_files_any(
                pkg_id,
                spec,
                args.regtool,
                args.cache_dir,
                args.release_blobs_dir,
                args.pages_blobs_dir,
                release_base,
            )
        elif kind == "zip-shaders-any":
            arts, metas = build_zip_shaders_any(
                pkg_id,
                spec,
                args.regtool,
                args.cache_dir,
                args.release_blobs_dir,
                args.pages_blobs_dir,
                release_base,
            )
        elif kind == "zip-extract-any":
            arts, metas = build_zip_extract_any(
                pkg_id,
                spec,
                args.regtool,
                args.cache_dir,
                args.release_blobs_dir,
                args.pages_blobs_dir,
                release_base,
            )
        elif kind == "tarball-dir-any":
            arts, metas = build_tarball_dir_any(
                pkg_id,
                spec,
                args.regtool,
                args.cache_dir,
                args.release_blobs_dir,
                args.pages_blobs_dir,
                release_base,
            )
        elif kind == "uosc-cross-ziggy":
            arts, metas = build_uosc_cross(
                pkg_id, spec, args.regtool, args.cache_dir, args.release_blobs_dir, release_base
            )
        else:
            raise SystemExit(f"ERROR: unknown upstream-lock kind {kind!r} for {pkg_id}")
        caps, findings = collect_scan_summary(metas)
        entry = {"version": str(spec["version"]), "artifacts": arts}
        if caps:
            entry["capabilities"] = caps
        if findings:
            entry["scanFindings"] = findings
        prov = extract_provenance(spec)
        if prov:
            entry["provenance"] = prov
        result[pkg_id] = entry
        print(f"  OK: {pkg_id} -> {len(arts)} artifact(s), capabilities={caps}")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(f"OK: built {len(result)} community package(s) -> {args.out}")


if __name__ == "__main__":
    main()
