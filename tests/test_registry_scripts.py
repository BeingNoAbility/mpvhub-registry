#!/usr/bin/env python3
"""Unit tests for mpvhub-registry scripts (build-index.py, merge-index.py, generate-site.py).

100% offline using Python stdlib unittest (+ PyYAML already required by build-index.py),
a local loopback HTTP server for merge-index.py mirroring/scanning, and Node.js for
storefront JS syntax & UA detection checks.
"""

from __future__ import annotations

import functools
import gzip
import hashlib
import http.server
import importlib.util
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
BUILD_INDEX = SCRIPTS_DIR / "build-index.py"
MERGE_INDEX = SCRIPTS_DIR / "merge-index.py"
GENERATE_SITE = SCRIPTS_DIR / "generate-site.py"
SITE_DIR = SCRIPTS_DIR / "site"
HAS_JSONSCHEMA = importlib.util.find_spec("jsonschema") is not None


def _run_py(script: Path, args: list[str], cwd: Path = REPO_ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _write_yaml(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def _base_manifest(pkg_id: str, version: str = "1.0.0", **extra: object) -> dict:
    return {
        "schemaVersion": 1,
        "id": pkg_id,
        "name": f"Pkg {pkg_id}",
        "summary": f"Summary for {pkg_id}",
        "category": "script",
        "version": version,
        "artifacts": [],
        **extra,
    }


def _recipe(rec_id: str, packages: list[str], **extra: object) -> dict:
    return {
        "schemaVersion": 1,
        "id": rec_id,
        "name": f"Recipe {rec_id}",
        "description": f"Description for {rec_id}",
        "packages": packages,
        **extra,
    }


def _create_registry_fixture(root: Path, packages: list[dict], recipes: list[dict]) -> Path:
    shutil.copytree(REPO_ROOT / "schema", root / "schema")
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    wrapper = (
        "import importlib.util, subprocess, sys\n"
        f"real = {str(BUILD_INDEX)!r}\n"
        "argv = list(sys.argv[1:])\n"
        'if importlib.util.find_spec("jsonschema") is None:\n'
        '    argv = [a for a in argv if a != "--validate-schema"]\n'
        "raise SystemExit(subprocess.call([sys.executable, real, *argv]))\n"
    )
    (root / "scripts" / "build-index.py").write_text(wrapper, encoding="utf-8", newline="\n")
    for pkg in packages:
        ns, slug = pkg["id"].split("/", 1)
        _write_yaml(root / "packages" / ns / slug / "manifest.yaml", pkg)
    for rec in recipes:
        _write_yaml(root / "recipes" / f"{rec['id']}.yaml", rec)
    return root


def _build_draft(reg_dir: Path, out_path: Path, validate: bool = False) -> subprocess.CompletedProcess[str]:
    args = ["--registry-dir", str(reg_dir), "--draft", "--out", str(out_path)]
    if validate and HAS_JSONSCHEMA:
        args.insert(2, "--validate-schema")
    return _run_py(BUILD_INDEX, args)


def _make_tar_gz(files: dict[str, bytes]) -> tuple[bytes, str]:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, payload in sorted(files.items()):
            info = tarfile.TarInfo(name=name)
            info.size, info.mode = len(payload), 0o644
            tf.addfile(info, io.BytesIO(payload))
    raw = buf.getvalue()
    return raw, hashlib.sha256(raw).hexdigest()


class _SilentHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        del format, args


def _start_static_server(directory: Path) -> tuple[http.server.ThreadingHTTPServer, str]:
    handler = functools.partial(_SilentHandler, directory=str(directory))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    host, port = srv.server_address[:2]
    return srv, f"http://{host}:{port}"


def _prepare_regtool(tmp_dir: Path) -> str:
    """Compile real mpvhub-regtool from sibling mpvhub repo when available; else use a portable mock."""
    sibling = REPO_ROOT.parent / "mpvhub"
    go_bin = shutil.which("go")
    if go_bin and (sibling / "cmd" / "mpvhub-regtool").is_dir():
        out_bin = tmp_dir / ("mpvhub-regtool.exe" if os.name == "nt" else "mpvhub-regtool")
        proc = subprocess.run(
            [go_bin, "build", "-o", str(out_bin), "./cmd/mpvhub-regtool"],
            cwd=str(sibling),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and out_bin.is_file():
            return str(out_bin)

    scanner_py = tmp_dir / "mock_regtool.py"
    scanner_py.write_text(
        "import json, pathlib, sys\n"
        "root = pathlib.Path(sys.argv[2])\n"
        "caps, findings = set(), []\n"
        "rules = [('os.execute(', 'os.execute', 'subprocess'), ('io.open(', 'lua.io-write', 'fs-write')]\n"
        "for p in sorted(root.rglob('*')):\n"
        "    if not p.is_file(): continue\n"
        "    rel, txt = p.relative_to(root).as_posix(), p.read_text(encoding='utf-8', errors='ignore')\n"
        "    for needle, rule, cap in rules:\n"
        "        if needle in txt:\n"
        "            caps.add(cap)\n"
        "            findings.append({'file': rel, 'line': 1, 'rule': rule, 'capability': cap})\n"
        "print(json.dumps({'capabilities': sorted(caps), 'findings': findings}))\n",
        encoding="utf-8",
        newline="\n",
    )
    if os.name == "nt":
        wrapper = tmp_dir / "mock-regtool.cmd"
        wrapper.write_text(f'@echo off\r\n"{sys.executable}" "{scanner_py}" %*\r\n', encoding="utf-8")
        return str(wrapper)
    wrapper = tmp_dir / "mock-regtool.sh"
    wrapper.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{scanner_py}" "$@"\n', encoding="utf-8")
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
    return str(wrapper)


def _parse_css_color(raw: str) -> tuple[tuple[float, float, float], float]:
    if raw.startswith("#"):
        hx = "".join(ch * 2 for ch in raw[1:]) if len(raw) == 4 else raw[1:]
        return ((int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)), 1.0)
    m = re.match(r"rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)", raw)
    if m is None:
        raise ValueError(f"Unsupported color: {raw}")
    alpha = 1.0 if m.group(4) is None else float(m.group(4))
    return ((float(m.group(1)), float(m.group(2)), float(m.group(3))), alpha)


def _blend_rgb(
    fg: tuple[tuple[float, float, float], float], bg: tuple[tuple[float, float, float], float]
) -> tuple[float, float, float]:
    (fr, fg_, fb), a = fg
    (br, bg_, bb), _ = bg
    return (fr * a + br * (1.0 - a), fg_ * a + bg_ * (1.0 - a), fb * a + bb * (1.0 - a))


def _wcag_contrast(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> float:
    def rel_lum(rgb: tuple[float, float, float]) -> float:
        vals = [
            (ch / 255.0) / 12.92 if (ch / 255.0) <= 0.04045 else (((ch / 255.0) + 0.055) / 1.055) ** 2.4
            for ch in rgb
        ]
        return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]

    l1, l2 = rel_lum(c1), rel_lum(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


class TestBuildIndexScript(unittest.TestCase):
    def test_real_repo_compiles_32_packages_and_7_recipes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "raw-index.json"
            proc = _build_draft(REPO_ROOT, out_path, validate=True)
            self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}\nstdout={proc.stdout}")
            data = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(data["formatVersion"], 1)
            self.assertEqual(len(data["packages"]), 32)
            self.assertEqual(len(data["recipes"]), 7)

    def test_rejects_intra_package_hotkey_conflict_across_all_three_oses(self) -> None:
        for target_os in ("linux", "darwin", "windows"):
            with self.subTest(os=target_os), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                pkg = _base_manifest(
                    "demo/intra",
                    inputBindings=[{"key": "Alt+a", "command": "script-binding demo/base"}],
                    osOverrides={
                        target_os: {
                            "inputBindings": [{"key": "D", "command": "script-binding demo/os_override"}]
                        }
                    },
                    optionsSchema=[
                        {"key": "toggle_key", "label": "Toggle", "type": "keybinding", "default": "Shift+d"}
                    ],
                )
                _create_registry_fixture(root, [pkg], [])
                proc = _build_draft(root, root / "out.json")
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(f"[{target_os}] Intra-package default key conflict", proc.stdout + proc.stderr)

    def test_rejects_first_party_uvu_vs_mpvhub_hotkey_conflict_across_all_oses(self) -> None:
        for target_os in ("linux", "darwin", "windows"):
            with self.subTest(os=target_os), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                uvu_pkg = _base_manifest(
                    "uvu/uvu-anime",
                    optionsSchema=[
                        {"key": "key_danmaku", "label": "Danmaku", "type": "keybinding", "default": "Shift+d"}
                    ],
                )
                mpvhub_pkg = _base_manifest(
                    "mpvhub/helper",
                    osOverrides={
                        target_os: {
                            "inputBindings": [{"key": "D", "command": "script-binding helper/toggle"}]
                        }
                    },
                )
                _create_registry_fixture(root, [uvu_pkg, mpvhub_pkg], [])
                proc = _build_draft(root, root / "out.json")
                self.assertNotEqual(proc.returncode, 0)
                out = proc.stdout + proc.stderr
                self.assertIn(f"[{target_os}] First-party default key conflict", out)
                self.assertIn("uvu/uvu-anime", out)
                self.assertIn("mpvhub/helper", out)

    def test_rejects_starter_recipe_hotkey_conflict_across_all_oses(self) -> None:
        for target_os in ("linux", "darwin", "windows"):
            with self.subTest(os=target_os), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                pkg_a = _base_manifest(
                    "comm/alpha",
                    inputBindings=[{"key": "Ctrl+Shift+k", "command": "script-binding alpha/open"}],
                )
                pkg_b = _base_manifest(
                    "comm/beta",
                    osOverrides={
                        target_os: {
                            "inputBindings": [{"key": "ctrl+K", "command": "script-binding beta/open"}]
                        }
                    },
                )
                rec = _recipe("starter-collide", ["comm/alpha", "comm/beta"])
                _create_registry_fixture(root, [pkg_a, pkg_b], [rec])
                proc = _build_draft(root, root / "out.json")
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(
                    f"[{target_os}] Recipe 'starter-collide' key conflict", proc.stdout + proc.stderr
                )

    def test_rejects_secret_keys_in_script_opts_defaults_and_banned_capabilities(self) -> None:
        opt_pkg = _base_manifest(
            "comm/optpkg",
            scriptOptsName="optpkg",
            optionsSchema=[{"key": "custom_field", "label": "Credential", "type": "secret"}],
        )
        cases = [
            (
                [opt_pkg],
                [
                    _recipe(
                        "bad-hint",
                        ["comm/optpkg"],
                        scriptOptsDefaults={"comm/optpkg": {"service_api_key": "demo-val"}},
                    )
                ],
                "refuses secret-like key",
            ),
            (
                [opt_pkg],
                [
                    _recipe(
                        "bad-sec",
                        ["comm/optpkg"],
                        scriptOptsDefaults={"comm/optpkg": {"custom_field": "demo-val"}},
                    )
                ],
                "refuses secret field",
            ),
            (
                [_base_manifest("comm/banned", capabilities=["network"])],
                [],
                "forbidden source manifest key 'capabilities'",
            ),
        ]
        for pkgs, recs, expected_msg in cases:
            with self.subTest(expected=expected_msg), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                _create_registry_fixture(root, pkgs, recs)
                proc = _build_draft(root, root / "o.json")
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(expected_msg, proc.stdout + proc.stderr)


class TestMergeIndexScript(unittest.TestCase):
    def _build_merge_fixture(self, td: Path) -> dict[str, object]:
        reg_dir, blobs_src = td / "reg", td / "http_blobs"
        blobs_src.mkdir(parents=True)

        tar_bytes, tar_sha = _make_tar_gz(
            {
                "scripts/demo.lua": b'os.execute("echo hi")\nlocal f = io.open("x.txt", "w")\n',
                "LICENSE": b"MIT\n",
            }
        )
        tar_name = "mpvhub-demo-registry-v2.0.0-any.tar.gz"
        (blobs_src / tar_name).write_bytes(tar_bytes)

        heavy_bytes, heavy_sha = _make_tar_gz({"scripts/linux_only.lua": b"return true\n"})
        heavy_name = "mpvhub-heavy-registry-v1.0.0-linux-amd64.tar.gz"
        (blobs_src / heavy_name).write_bytes(heavy_bytes)

        packages = [
            _base_manifest("mpvhub/demo", version="1.0.0"),
            _base_manifest("mpvhub/heavy", version="1.0.0"),
            _base_manifest("comm/helper", version="1.0.0"),
        ]
        _create_registry_fixture(reg_dir, packages, [_recipe("starter-demo", ["mpvhub/demo", "comm/helper"])])
        srv, base_url = _start_static_server(blobs_src)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        art_any = {
            "os": "any",
            "arch": "any",
            "url": f"{base_url}/{tar_name}",
            "sha256": tar_sha,
            "size": len(tar_bytes),
            "format": "tar.gz",
        }
        comm_path = td / "community.json"
        comm_path.write_text(
            json.dumps({"comm/helper": {"version": "1.0.0", "capabilities": [], "artifacts": [art_any]}}),
            encoding="utf-8",
        )
        fp_idx_gz = td / "first-party-index.v1.json.gz"
        fp_idx = {
            "formatVersion": 1,
            "serial": 7,
            "packages": [
                {
                    "id": "mpvhub/demo",
                    "version": "2.0.0",
                    "capabilities": ["network"],
                    "artifacts": [art_any],
                },
                {
                    "id": "mpvhub/heavy",
                    "version": "1.0.0",
                    "capabilities": [],
                    "artifacts": [
                        {
                            "os": "linux",
                            "arch": "amd64",
                            "url": f"{base_url}/{heavy_name}",
                            "sha256": heavy_sha,
                            "size": len(heavy_bytes),
                            "format": "tar.gz",
                            "mirrorPath": "blobs/stale-should-strip.tar.gz",
                        }
                    ],
                },
            ],
        }
        fp_idx_gz.write_bytes(gzip.compress(json.dumps(fp_idx).encode("utf-8")))
        return {
            "reg_dir": reg_dir,
            "comm_path": comm_path,
            "fp_idx_gz": fp_idx_gz,
            "tar_name": tar_name,
            "tar_sha": tar_sha,
        }

    def test_version_drift_fail_fast_skew_flag_regtool_union_mirroring_and_recipe_gate(self) -> None:
        with tempfile.TemporaryDirectory() as td_raw:
            td = Path(td_raw)
            fx = self._build_merge_fixture(td)
            reg_dir = fx["reg_dir"]
            assert isinstance(reg_dir, Path)
            regtool = _prepare_regtool(td)
            blobs_out, out_path = td / "pages_blobs", td / "merged.json"
            base_args = [
                "--registry-dir",
                str(reg_dir),
                "--community-artifacts",
                str(fx["comm_path"]),
                "--first-party-index-gz",
                str(fx["fp_idx_gz"]),
                "--regtool",
                regtool,
                "--pages-blobs-dir",
                str(blobs_out),
                "--serial",
                "9",
                "--require-all-recipes",
                "--out",
                str(out_path),
            ]

            # 1) Default fails fast on first-party version drift (1.0.0 vs 2.0.0).
            proc_fail = _run_py(MERGE_INDEX, base_args)
            self.assertNotEqual(proc_fail.returncode, 0)
            self.assertIn("version drift for first-party mpvhub/demo", proc_fail.stderr)

            # 2) Explicit skew opt-in succeeds, unions regtool capabilities, and mirrors any/any blob.
            proc_ok = _run_py(MERGE_INDEX, [*base_args, "--allow-first-party-version-skew"])
            self.assertEqual(proc_ok.returncode, 0, msg=f"stderr={proc_ok.stderr}\nstdout={proc_ok.stdout}")
            merged = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(merged["serial"], 9)
            by_id = {p["id"]: p for p in merged["packages"]}
            demo = by_id["mpvhub/demo"]
            self.assertEqual(demo["version"], "2.0.0")
            self.assertEqual(demo["capabilities"], ["fs-write", "network", "subprocess"])
            self.assertEqual(demo["artifacts"][0]["mirrorPath"], f"blobs/{fx['tar_name']}")
            mirrored = blobs_out / str(fx["tar_name"])
            self.assertTrue(mirrored.is_file())
            self.assertEqual(hashlib.sha256(mirrored.read_bytes()).hexdigest(), fx["tar_sha"])
            self.assertNotIn("mirrorPath", by_id["mpvhub/heavy"]["artifacts"][0])

            # 3) --require-all-recipes fails when a recipe package lacks any of the 6 OS/Arch targets.
            _write_yaml(
                reg_dir / "recipes" / "starter-incomplete.yaml",
                _recipe("starter-incomplete", ["mpvhub/heavy"]),
            )
            proc_inc = _run_py(MERGE_INDEX, [*base_args, "--allow-first-party-version-skew"])
            self.assertNotEqual(proc_inc.returncode, 0)
            self.assertIn("incomplete recipe artifact coverage", proc_inc.stderr)
            self.assertIn("windows/amd64", proc_inc.stderr)


class TestGenerateSiteAndStorefrontChecks(unittest.TestCase):
    def test_generate_site_dry_run_html_script_catalog_and_ua_detection(self) -> None:
        with tempfile.TemporaryDirectory() as td_raw:
            td = Path(td_raw)
            raw_json = td / "raw.json"
            self.assertEqual(_build_draft(REPO_ROOT, raw_json).returncode, 0)

            idx_gz, sig_json, out_dir = td / "index.v1.json.gz", td / "index.v1.sig.json", td / "pages"
            idx_gz.write_bytes(gzip.compress(raw_json.read_bytes()))
            sig_json.write_text(
                json.dumps(
                    {
                        "serial": 42,
                        "generatedAt": 1735000000,
                        "expiresAt": 1742776000,
                        "signatures": [{"keyId": "mpvhub-2026-main", "sig": "deadbeef"}],
                    }
                ),
                encoding="utf-8",
            )
            gen_proc = _run_py(
                GENERATE_SITE,
                ["--index-gz", str(idx_gz), "--sig-json", str(sig_json), "--out-dir", str(out_dir)],
            )
            self.assertEqual(gen_proc.returncode, 0, msg=gen_proc.stderr)

            html_path, catalog_path = out_dir / "index.html", out_dir / "v1" / "catalog.json"
            self.assertTrue(
                html_path.is_file() and catalog_path.is_file() and (out_dir / ".nojekyll").is_file()
            )
            html = html_path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"/\*\s*__STOREFRONT_[A-Z0-9_]+__\s*\*/", html))
            self.assertNotIn("innerHTML", html)

            scripts = re.findall(r"<script>([\s\S]*?)</script>", html)
            self.assertEqual(len(scripts), 1)
            extracted_js = td / "storefront_extracted.js"
            extracted_js.write_text(scripts[0], encoding="utf-8", newline="\n")

            node_bin = shutil.which("node")
            self.assertIsNotNone(node_bin, "node is required to syntax-check generated storefront JS")
            chk = subprocess.run(
                [str(node_bin), "--check", str(extracted_js)], capture_output=True, text=True, check=False
            )
            self.assertEqual(chk.returncode, 0, msg=chk.stderr)

            cat = json.loads(catalog_path.read_text(encoding="utf-8"))
            self.assertEqual((len(cat["packages"]), len(cat["recipes"])), (32, 7))
            self.assertEqual(cat["signature"]["serial"], 42)
            self.assertEqual(cat["signature"]["keyIds"], ["mpvhub-2026-main"])

            # Verify detectOSLabel / detectOSKey on 8/8 desktop + mobile User-Agents in Node.
            ua_cases = [
                ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Windows", "windows"),
                ("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15", "macOS", "darwin"),
                ("Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0", "Linux", "linux"),
                ("Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36", "", "linux"),
                ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Mobile", "", ""),
                ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) Mobile", "", ""),
                ("Mozilla/5.0 (iPad; CPU OS 17_5 like Mac OS X) AppleWebKit/605.1.15", "", ""),
                ("Mozilla/5.0 (iPod touch; CPU iPhone OS 15_0 like Mac OS X) Mobile", "", ""),
            ]
            node_driver = (
                "const fs = require('node:fs'), vm = require('node:vm');\n"
                "const ctx = {};\n"
                "vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);\n"
                "const items = JSON.parse(process.argv[2]);\n"
                "const out = items.map(([u]) => [ctx.detectOSLabel(u), ctx.detectOSKey(u)]);\n"
                "console.log(JSON.stringify(out));\n"
            )
            ua_proc = subprocess.run(
                [
                    str(node_bin),
                    "-e",
                    node_driver,
                    str(SITE_DIR / "storefront-i18n.js"),
                    json.dumps(ua_cases),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            got = json.loads(ua_proc.stdout)
            self.assertEqual(len(got), 8)
            for (ua, want_lbl, want_key), (got_lbl, got_key) in zip(ua_cases, got, strict=True):
                self.assertEqual((got_lbl, got_key), (want_lbl, want_key), msg=f"UA={ua}")

    def test_storefront_css_36_wcag_aa_contrast_pairs(self) -> None:
        css = (SITE_DIR / "storefront.css").read_text(encoding="utf-8")

        def parse_vars(pattern: str) -> dict[str, str]:
            match = re.search(pattern, css, re.DOTALL)
            self.assertIsNotNone(match, msg=f"Missing CSS block for {pattern}")
            assert match is not None
            return {k: v.strip() for k, v in re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", match.group(1))}

        light = parse_vars(r':root,\s*:root\[data-theme="light"\]\s*\{(.*?)\}')
        dark = parse_vars(r':root\[data-theme="dark"\]\s*\{(.*?)\}')
        media_dark = parse_vars(
            r'@media\s*\(prefers-color-scheme:\s*dark\)\s*\{\s*:root:not\(\[data-theme="light"\]\)\s*\{(.*?)\}'
        )
        self.assertEqual(dark, media_dark, "prefers-color-scheme: dark tokens drifted from data-theme=dark")

        cat_bgs = {}
        for cat in ("ui", "extension", "script", "shader", "font"):
            m = re.search(rf"\.cat-dot\.{cat}\s*\{{[^}}]*background\s*:\s*([^;]+);", css, re.DOTALL)
            self.assertIsNotNone(m, msg=f"Missing .cat-dot.{cat} background")
            assert m is not None
            cat_bgs[cat] = _parse_css_color(m.group(1).strip())

        checked = 0
        for theme_name, v in (("light", light), ("dark", dark)):
            tok = {k: _parse_css_color(val) for k, val in v.items() if val.startswith(("#", "rgb"))}
            panel, bg, inset = tok["--panel"], tok["--bg"], tok["--inset"]
            pairs = [
                ("text/bg", tok["--text"][0], bg[0]),
                ("text/panel", tok["--text"][0], panel[0]),
                ("text/inset", tok["--text"][0], inset[0]),
                ("muted/bg", tok["--muted"][0], bg[0]),
                ("muted/panel", tok["--muted"][0], panel[0]),
                ("muted/inset", tok["--muted"][0], inset[0]),
                ("primary-btn", tok["--accent-text"][0], tok["--accent"][0]),
                ("primary-hover", tok["--accent-text"][0], tok["--accent-hover"][0]),
                ("link/bg", tok["--accent-soft"][0], bg[0]),
                ("link/panel", tok["--accent-soft"][0], panel[0]),
                ("accent-badge", tok["--accent-soft"][0], _blend_rgb(tok["--accent-bg"], panel)),
                ("ok-badge", tok["--ok-text"][0], _blend_rgb(tok["--ok-bg"], panel)),
                ("warn-badge", tok["--warn-text"][0], _blend_rgb(tok["--warn-bg"], panel)),
                ("cat-dot.ui", tok["--accent-soft"][0], _blend_rgb(cat_bgs["ui"], panel)),
                ("cat-dot.extension", tok["--ext-text"][0], _blend_rgb(cat_bgs["extension"], panel)),
                ("cat-dot.script", tok["--ok-text"][0], _blend_rgb(cat_bgs["script"], panel)),
                ("cat-dot.shader", tok["--warn-text"][0], _blend_rgb(cat_bgs["shader"], panel)),
                ("cat-dot.font", tok["--font-text"][0], _blend_rgb(cat_bgs["font"], panel)),
            ]
            for label, fg_rgb, bg_rgb in pairs:
                ratio = _wcag_contrast(fg_rgb, bg_rgb)
                self.assertGreaterEqual(
                    ratio, 4.5, msg=f"{theme_name} {label} contrast {ratio:.2f}:1 < 4.5:1 WCAG 2.1 AA"
                )
                checked += 1
        self.assertEqual(checked, 36)


if __name__ == "__main__":
    unittest.main()
