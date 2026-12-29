#!/usr/bin/env python3
"""Merge sharded YAML manifests, built community package artifacts, and first-party
plugin artifacts (from BeingNoAbility/mpvhub release index) into a canonical raw-index.json
ready for `mpvhub-regtool build-index`.

Also:
- Copies lightweight (<= 2 MiB) pure Lua/GLSL first-party `any/any` archives into `--pages-blobs-dir`
  after verifying their exact SHA-256 so China/global users get fast jsDelivr + Pages delivery.
- Enforces that EVERY starter recipe is 100% installable across ALL 6 target OS/Arch combinations.
"""

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request

MAX_PAGES_BLOB_BYTES = 2 * 1024 * 1024
REQUIRED_TARGETS = [
    ("linux", "amd64"),
    ("linux", "arm64"),
    ("darwin", "amd64"),
    ("darwin", "arm64"),
    ("windows", "amd64"),
    ("windows", "arm64"),
]


def artifact_matches(art: dict, goos: str, goarch: str) -> bool:
    ao = art.get("os", "any")
    aa = art.get("arch", "any")
    return (
        (ao == "any" or ao == goos)
        and (aa == "any" or aa == goarch)
        and bool(art.get("url"))
        and bool(art.get("sha256"))
    )


def _fetch_http_bytes(url: str) -> bytes:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("https", "http"):
        raise ValueError(f"Unsupported URL scheme: {url!r}")
    req = urllib.request.Request(  # noqa: S310
        url, headers={"User-Agent": "mpvhub-registry-merger/1.0"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
        return resp.read()


def mirror_lightweight_artifact(art: dict, pages_blobs_dir: str) -> None:
    if (
        art.get("os") != "any"
        or art.get("arch") != "any"
        or art.get("executables")
        or art.get("nativeLibs")
        or int(art.get("size", 0)) > MAX_PAGES_BLOB_BYTES
    ):
        art.pop("mirrorPath", None)
        return

    url = art["url"]
    expected = art["sha256"].lower()
    fname = os.path.basename(url.split("?", 1)[0])
    os.makedirs(pages_blobs_dir, exist_ok=True)
    dst = os.path.join(pages_blobs_dir, fname)

    if os.path.isfile(dst):
        with open(dst, "rb") as fh:
            data = fh.read()
        if hashlib.sha256(data).hexdigest() == expected:
            art["mirrorPath"] = f"blobs/{fname}"
            return

    data = _fetch_http_bytes(url)
    got = hashlib.sha256(data).hexdigest()
    if got != expected:
        raise RuntimeError(f"SHA-256 mismatch mirroring {url}: got {got}, expected {expected}")
    with open(dst, "wb") as fh:
        fh.write(data)
    art["mirrorPath"] = f"blobs/{fname}"


def scan_tarball_capabilities(
    regtool: str, url: str, expected_sha256: str, local_path: str = ""
) -> tuple[list, list, list, list]:
    """Download (or reuse verified local blob), SHA-256 verify, extract, and scan via regtool."""
    data = None
    expected = expected_sha256.lower()
    if local_path and os.path.isfile(local_path):
        with open(local_path, "rb") as fh:
            cand = fh.read()
        if hashlib.sha256(cand).hexdigest() == expected:
            data = cand
    if data is None:
        data = _fetch_http_bytes(url)
        got = hashlib.sha256(data).hexdigest()
        if got != expected:
            raise RuntimeError(f"SHA-256 mismatch scanning {url}: got {got}, expected {expected_sha256}")
    with tempfile.TemporaryDirectory(prefix="mpvhub-scan-") as td:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
            for member in tf.getmembers():
                if not member.isfile() or member.issym() or member.islnk():
                    continue
                rel = member.name.replace("\\", "/").lstrip("/")
                if not rel or ".." in rel.split("/"):
                    continue
                dst = os.path.join(td, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with tf.extractfile(member) as src_fh, open(dst, "wb") as dst_fh:
                    dst_fh.write(src_fh.read())
        proc = subprocess.run([regtool, "scan", td], check=True, capture_output=True, text=True)
        rep = json.loads(proc.stdout)
    caps = sorted(set(rep.get("capabilities") or []))
    findings = rep.get("findings") or []
    execs = sorted({f["file"] for f in findings if f.get("rule") == "compiled-binary" and f.get("file")})
    nlibs = sorted({f["file"] for f in findings if f.get("rule") == "native-lib" and f.get("file")})
    return caps, findings, execs, nlibs


def _dedup_append_findings(findings: list, dest: list, seen_fk: set) -> None:
    for f in findings:
        fk = (f.get("file", ""), f.get("line", 0), f.get("rule", ""), f.get("capability", ""))
        if fk not in seen_fk:
            seen_fk.add(fk)
            dest.append(f)


def _merge_community_artifacts(by_id: dict[str, dict], comm: dict[str, dict]) -> None:
    for pid, entry in sorted(comm.items()):
        if pid not in by_id:
            raise SystemExit(f"ERROR: community artifact {pid} has no manifest in packages/")
        if str(by_id[pid]["version"]) != str(entry["version"]):
            raise SystemExit(
                f"ERROR: version drift for {pid}: "
                f"manifest={by_id[pid]['version']} vs upstream-lock={entry['version']}"
            )
        by_id[pid]["artifacts"] = entry["artifacts"]
        for field in ("capabilities", "scanFindings", "provenance"):
            if entry.get(field):
                by_id[pid][field] = entry[field]
        print(
            f"  merged community {pid}@{entry['version']} "
            f"({len(entry['artifacts'])} artifact(s), capabilities={entry.get('capabilities', [])})"
        )


def _process_first_party_pkg(fp_pkg: dict, by_id: dict[str, dict], args) -> None:
    pid = fp_pkg["id"]
    arts = fp_pkg.get("artifacts") or []
    manifest_ver = str(by_id[pid]["version"])
    release_ver = str(fp_pkg.get("version", ""))
    if manifest_ver != release_ver:
        if args.allow_first_party_version_skew:
            print(
                f"  WARN: allowing first-party version skew for {pid}: "
                f"manifest={manifest_ver} vs release={release_ver}",
                file=sys.stderr,
            )
        else:
            raise SystemExit(
                f"ERROR: version drift for first-party {pid}: "
                f"manifest={manifest_ver} vs release={release_ver} "
                f"(sync packages/{pid}/manifest.yaml or pass --allow-first-party-version-skew)"
            )

    merged_caps = set(fp_pkg.get("capabilities") or [])
    merged_findings: list = []
    seen_fk: set = set()
    _dedup_append_findings(fp_pkg.get("scanFindings") or [], merged_findings, seen_fk)

    cleaned = []
    rescanned = False
    for a in arts:
        ac = dict(a)
        local_blob = ""
        if args.pages_blobs_dir:
            mirror_lightweight_artifact(ac, args.pages_blobs_dir)
            if ac.get("mirrorPath"):
                local_blob = os.path.join(args.pages_blobs_dir, os.path.basename(ac["mirrorPath"]))
        else:
            ac.pop("mirrorPath", None)
        fmt = str(ac.get("format") or "tar.gz").lower()
        if args.regtool and fmt in ("tar.gz", "tgz") and ac.get("url") and ac.get("sha256"):
            caps, findings, execs, nlibs = scan_tarball_capabilities(
                args.regtool, ac["url"], ac["sha256"], local_path=local_blob
            )
            rescanned = True
            merged_caps.update(caps)
            _dedup_append_findings(findings, merged_findings, seen_fk)
            if execs:
                ac["executables"] = sorted(set(ac.get("executables") or []) | set(execs))
            if nlibs:
                ac["nativeLibs"] = sorted(set(ac.get("nativeLibs") or []) | set(nlibs))
        cleaned.append(ac)

    if args.allow_first_party_version_skew:
        by_id[pid]["version"] = release_ver
    by_id[pid]["artifacts"] = cleaned
    if merged_caps:
        by_id[pid]["capabilities"] = sorted(merged_caps)
    if merged_findings:
        by_id[pid]["scanFindings"] = merged_findings
    if fp_pkg.get("provenance"):
        by_id[pid]["provenance"] = fp_pkg["provenance"]
    rescan_note = ", rescanned=yes" if rescanned else ""
    print(
        f"  merged first-party {pid}@{fp_pkg['version']} "
        f"({len(cleaned)} artifact(s){rescan_note}, capabilities={by_id[pid].get('capabilities', [])})"
    )


def _merge_first_party_index(by_id: dict[str, dict], comm: dict[str, dict], args) -> None:
    if not (args.first_party_index_gz and os.path.isfile(args.first_party_index_gz)):
        return
    with open(args.first_party_index_gz, "rb") as fp_fh:
        fp_idx = json.loads(gzip.decompress(fp_fh.read()).decode("utf-8"))
    for fp_pkg in fp_idx.get("packages", []):
        pid = fp_pkg.get("id", "")
        arts = fp_pkg.get("artifacts") or []
        if not (pid.startswith("mpvhub/") or pid == "uvu/uvu-anime"):
            continue
        if not arts or pid not in by_id or pid in comm:
            continue
        _process_first_party_pkg(fp_pkg, by_id, args)


def _recover_pkg_from_assets(
    pid: str,
    pkg: dict,
    tag: str,
    asset_by_name: dict[str, dict],
    sha_by_name: dict[str, str],
    args,
) -> None:
    prefix = (
        f"uvu-anime-registry-{tag}-"
        if pid == "uvu/uvu-anime"
        else f"mpvhub-{pid.split('/', 1)[1]}-registry-{tag}-"
    )
    matched = []
    rec_caps: set[str] = set()
    rec_findings: list = []
    seen_fk: set = set()
    for fname, aobj in sorted(asset_by_name.items()):
        if not (fname.startswith(prefix) and fname.endswith(".tar.gz")):
            continue
        sha = sha_by_name.get(fname)
        if not sha:
            continue
        suffix = fname[len(prefix) : -len(".tar.gz")]
        if suffix == "any":
            goos, goarch = "any", "any"
        elif "-" in suffix:
            goos, goarch = suffix.split("-", 1)
        else:
            continue
        art = {
            "os": goos,
            "arch": goarch,
            "url": aobj["url"],
            "sha256": sha,
            "size": int(aobj.get("size", 0)),
            "format": "tar.gz",
        }
        if args.regtool:
            caps, findings, execs, nlibs = scan_tarball_capabilities(args.regtool, aobj["url"], sha)
            rec_caps.update(caps)
            _dedup_append_findings(findings, rec_findings, seen_fk)
            if execs:
                art["executables"] = execs
            if nlibs:
                art["nativeLibs"] = nlibs
        if args.pages_blobs_dir:
            mirror_lightweight_artifact(art, args.pages_blobs_dir)
        matched.append(art)
    if not matched:
        return
    if not args.regtool:
        raise SystemExit(
            f"ERROR: fallback recovery for {pid} requires --regtool to audit capabilities/executables"
        )
    pkg["artifacts"] = matched
    if rec_caps:
        pkg["capabilities"] = sorted(rec_caps)
    if rec_findings:
        pkg["scanFindings"] = rec_findings
    print(
        f"  recovered first-party {pid}@{pkg['version']} from immutable {tag} release assets "
        f"({len(matched)} artifact(s), capabilities={sorted(rec_caps)})"
    )


def _recover_first_party_fallback(by_id: dict[str, dict], comm: dict[str, dict], args) -> None:
    if not (
        args.first_party_release_assets
        and os.path.isfile(args.first_party_release_assets)
        and args.first_party_sha256sums
        and os.path.isfile(args.first_party_sha256sums)
        and args.first_party_tag
    ):
        return
    sha_by_name: dict[str, str] = {}
    with open(args.first_party_sha256sums, encoding="utf-8") as fh:
        for line in fh:
            parts = line.strip().split()
            if len(parts) >= 2 and re.match(r"^[0-9a-fA-F]{64}$", parts[0]):
                sha_by_name[parts[-1].lstrip("*")] = parts[0].lower()
    with open(args.first_party_release_assets, encoding="utf-8") as fh:
        rel_assets = json.load(fh).get("assets", [])
    asset_by_name = {a["name"]: a for a in rel_assets if a.get("name") and a.get("url")}
    tag = args.first_party_tag.strip()

    for pid, pkg in sorted(by_id.items()):
        if not (pid.startswith("mpvhub/") or pid == "uvu/uvu-anime"):
            continue
        if pkg.get("artifacts") or pid in comm:
            continue
        _recover_pkg_from_assets(pid, pkg, tag, asset_by_name, sha_by_name, args)


def _verify_recipe_coverage(idx: dict, by_id: dict[str, dict]) -> None:
    missing = []
    for rec in idx.get("recipes", []):
        for pid in rec.get("packages", []):
            pkg = by_id.get(pid)
            arts = (pkg or {}).get("artifacts") or []
            for goos, goarch in REQUIRED_TARGETS:
                if not any(artifact_matches(a, goos, goarch) for a in arts):
                    missing.append(f"recipe={rec['id']} pkg={pid} target={goos}/{goarch}")
    if missing:
        raise SystemExit("ERROR: incomplete recipe artifact coverage:\n  " + "\n  ".join(missing[:20]))
    print(
        f"OK: verified all {len(idx.get('recipes', []))} recipes are 100% installable "
        "across all 6 OS/Arch targets!"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry-dir", default=".")
    ap.add_argument("--community-artifacts", required=True, help="JSON emitted by build-community.py")
    ap.add_argument(
        "--regtool",
        default="",
        help="Optional path to mpvhub-regtool for re-scanning first-party tarballs and fallback assets",
    )
    ap.add_argument(
        "--first-party-index-gz",
        default="",
        help="Optional index.v1.json.gz from BeingNoAbility/mpvhub release",
    )
    ap.add_argument(
        "--first-party-release-assets",
        default="",
        help="Optional gh release view --json assets from BeingNoAbility/mpvhub",
    )
    ap.add_argument(
        "--first-party-sha256sums",
        default="",
        help="Optional immutable SHA256SUMS.txt from BeingNoAbility/mpvhub release",
    )
    ap.add_argument(
        "--first-party-tag",
        default="",
        help="Optional BeingNoAbility/mpvhub release tag (e.g. v1.0.2)",
    )
    ap.add_argument(
        "--pages-blobs-dir",
        default="",
        help="If set, mirrors lightweight <=2 MiB first-party any/any archives here",
    )
    ap.add_argument("--serial", type=int, default=1)
    ap.add_argument(
        "--require-all-recipes",
        action="store_true",
        help="Fail if any recipe lacks artifacts on any of the 6 OS/Arch targets",
    )
    ap.add_argument(
        "--allow-first-party-version-skew",
        action="store_true",
        help="Emergency opt-in bypass: allow first-party release version to differ from manifest.yaml",
    )
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    build_script = os.path.join(args.registry_dir, "scripts", "build-index.py")
    subprocess.run(
        [
            sys.executable,
            build_script,
            "--registry-dir",
            args.registry_dir,
            "--validate-schema",
            "--draft",
            "--out",
            args.out,
        ],
        check=True,
    )
    with open(args.out, encoding="utf-8") as fh:
        idx = json.load(fh)
    idx["serial"] = args.serial
    by_id = {p["id"]: p for p in idx["packages"]}

    with open(args.community_artifacts, encoding="utf-8") as fh:
        comm = json.load(fh)
    _merge_community_artifacts(by_id, comm)
    _merge_first_party_index(by_id, comm, args)
    _recover_first_party_fallback(by_id, comm, args)

    if args.require_all_recipes:
        _verify_recipe_coverage(idx, by_id)

    installable_cnt = sum(1 for p in idx["packages"] if p.get("artifacts"))
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=2)
    print(
        f"OK: wrote merged raw index ({installable_cnt}/{len(idx['packages'])} "
        f"installable packages) -> {args.out}"
    )


if __name__ == "__main__":
    main()
