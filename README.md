<p align="center">
  <img src="assets/logo.svg" alt="mpvhub logo" width="76" height="76" />
</p>

# mpvhub Official Plugin Registry

English | [简体中文](README.zh-CN.md)

**The official plugin, shader, subtitle font, and Starter Recipe catalog for [mpvhub](https://github.com/BeingNoAbility/mpvhub).**

Browse all **32 curated packages** (12 official first-party plugins + 20 community packages) and **7 one-click Starter Recipes** on the accessible **[mpvhub Plugin Store](https://beingnoability.github.io/mpvhub-registry/)** — or install them directly inside `mpvhub` with zero manual file copying.

---

## What's Inside (`v1.3.0`)

- **32 verified, ready-to-install packages** across all 5 categories (`script`, `ui`, `shader`, `font`, `extension`), every one cryptographically signed, capability-audited, and checksum-verified:
  - **12 Official First-Party Plugins** (synced to `v1.3.0`): `mpvhub/auto-crop` (`1.0.2`), `mpvhub/bookmarks` (`1.0.3`), `mpvhub/chapter-skip` (`1.0.2`), `mpvhub/file-remote` (`1.0.3`), `mpvhub/hold-speed` (`1.0.2`), `mpvhub/night-audio` (`1.0.2`), `mpvhub/sharpen-lite` (`1.0.1`), `mpvhub/sleep-timer` (`1.0.2`), `mpvhub/smart-pause` (`1.0.2`), `mpvhub/stream-reload` (`1.0.2`), `mpvhub/sub-pause` (`1.1.2`), and `uvu/uvu-anime` (`0.2.4`).
  - **20 Curated Community Packages**:
    - **18 Scripts, UIs & GLSL Shaders**: `uosc`, `ModernZ`, `thumbfast`, `memo`, `autoload`, `playlistmanager`, `file-browser`, `crop`, `seek-to`, `clipshot`, `smart-copy-paste`, `quality-menu`, `Anime4K v4`, `RAVU Lite`, `FSRCNNX`, `SSimSuperRes`, `KrigBilateral`, and `Adaptive Sharpen`.
    - **2 Free Open-Source Subtitle Font Packs** (SIL OFL-1.1): **LXGW WenKai Lite** and **Inter**.
- **7 Cross-Platform Starter Recipes**: `mpvhub Official Essentials`, `Minimal Modern`, `Anime 4K + Danmaku`, `Cinema HDR`, `Language Listening & Shadowing`, `Late-Night Cozy Bedside`, and `Low-Power Laptop` — all verified across Linux (`gpu-api=vulkan`), Windows (`gpu-api=d3d11`), and macOS (`gpu-api=auto`) on `x64` and `ARM64` with zero default hotkey conflicts.

---

## Technical Details

<details>
<summary><strong>Architecture, Validation Gates, Signing & Mirrors</strong></summary>

### Sharded Manifest Layout & Validation Gates
- **Sharded Declarative Layout (`packages/<ns>/<name>/manifest.yaml`, `recipes/*.yaml`)**: Every package manifest lives directly under `packages/<ns>/<name>/manifest.yaml` and is validated against `schema/mpv-pkg.schema.json` and `schema/recipe.schema.json` (checked for parity against canonical `BeingNoAbility/mpvhub`). CI also enforces zero compiled binaries tracked in Git.
- **3-OS Dual-Track Zero-Hotkey-Conflict Gate (`scripts/build-index.py`)**: Checks both Track A (`inputBindings` merged with per-OS `osOverrides.<os>.inputBindings`) and Track B (`optionsSchema` `keybinding` defaults) across Linux, macOS (`darwin`), and Windows to guarantee zero conflicts:
  1. Within any single package;
  2. Across all 12 first-party packages (`mpvhub/*` and `uvu/uvu-anime`);
  3. Within every Starter Recipe.
- **SHA-256 Upstream Locking & License Compliance (`upstream-lock.yaml`, `pr-check.yml`)**: All 20 community packages are fetched from immutable pinned upstream URLs, verified against exact SHA-256 hashes, verified to bundle a top-level `LICENSE` file, and repacked deterministically via `mpvhub-regtool pack` with full `provenance` metadata.
- **Strict First-Party Version-Drift Fail-Fast (`scripts/merge-index.py`)**:
  - Fails fast by default if any first-party `packages/<ns>/<name>/manifest.yaml` version differs from the published `BeingNoAbility/mpvhub` release index (`index.v1.json.gz`), preventing silent version skew (emergency bypass requires explicit `--allow-first-party-version-skew`).
  - Honors `repository_dispatch` (`first-party-release`) `client_payload.tag` to avoid GitHub latest-release API races, re-scans and unions first-party tarballs with `mpvhub-regtool scan`, verifies that all 7 Starter Recipes cover all 6 OS/Arch targets (`--require-all-recipes`), and retains immutable `SHA256SUMS.txt` release-asset fallback recovery.

### Ed25519 Signing, Anti-Rollback / Anti-Freeze & Two-Tier Mirrors
- **Signed Index with Monotonic `serial` & 90-Day TTL**: `publish-registry.yml` computes a strictly monotonic `serial` above `gh-pages`, `registry-blobs-v1`, and `mpvhub` releases, signs `v1/index.v1.json.gz` + detached `v1/index.v1.sig.json` with a 90-day `expiresAt` TTL via `mpvhub-regtool build-index` (with monthly scheduled anti-freeze re-signing), and verifies the output via `mpvhub-regtool verify`.
- **GitHub Pages (`gh-pages`) & jsDelivr CDN**: Hosts `v1/index.v1.json.gz`, `v1/index.v1.sig.json`, the WCAG 2.1 AA static storefront, and lightweight `<= 2 MiB` pure Lua/GLSL/font `any/any` archives (`v1/blobs/*`), followed by a best-effort jsDelivr edge cache purge on publish.
- **GitHub Releases (`registry-blobs-v1`)**: Hosts larger packages (such as `lxgw/wenkai-lite`) and 6-platform native binary archives (such as `tomasklaen/uosc` with native `ziggy`), plus mirrored signed index files and `SHA256SUMS.txt`, keeping heavy binaries out of `gh-pages` Git history.
- **End-to-End Zero-Trust Client Verification**: `mpvhub` verifies Ed25519 signatures, monotonic `serial`, 90-day TTL, per-archive SHA-256, and capability allowlists locally on every fetch and install — Pages, jsDelivr, and custom mirrors are untrusted transports.

### Public Endpoints
- **Online Storefront**: `https://beingnoability.github.io/mpvhub-registry/`
- **Primary Signed Index (GitHub Pages)**: `https://beingnoability.github.io/mpvhub-registry/v1`
- **Global CDN Mirror (jsDelivr)**: `https://cdn.jsdelivr.net/gh/BeingNoAbility/mpvhub-registry@gh-pages/v1`
- **GitHub Releases Blobs & Fallback (`registry-blobs-v1`)**: `https://github.com/BeingNoAbility/mpvhub-registry/releases/download/registry-blobs-v1`

</details>

<details>
<summary><strong>Contributing a Package & Maintainer Setup</strong></summary>

### Contributing a Package or Starter Recipe
1. Add or update `packages/<ns>/<name>/manifest.yaml` (see the [mpvhub Plugin Authoring Guide](https://github.com/BeingNoAbility/mpvhub/blob/main/docs/plugin-dev-guide.md) and [Dual-Repo Release Runbook](https://github.com/BeingNoAbility/mpvhub/blob/main/docs/release-runbook.md)).
2. For community repacks, pin the immutable upstream URL, exact SHA-256 hash, and top-level `LICENSE` mapping in `upstream-lock.yaml`.
3. Open a Pull Request — `pr-check.yml` automatically validates JSON Schemas, the 3-OS dual-track zero-hotkey-conflict gate, slot rules, upstream lock SHA-256 & `LICENSE` bundling, schema parity with `BeingNoAbility/mpvhub`, and zero committed binaries.

### Required Repository Secrets & Variables (Maintainers)
Configure the same official Ed25519 signing keypair embedded in `BeingNoAbility/mpvhub`:
- Repository Variable `MPVHUB_REGISTRY_KEY_ID` (e.g. `official-2026`)
- Repository Variable `MPVHUB_REGISTRY_PUBKEY_HEX` (64-char hex Ed25519 public key)
- Repository Secret `MPVHUB_REGISTRY_PRIVKEY` (128-char hex Ed25519 private key)
- Optional Variable `MPVHUB_REGISTRY_SERIAL` (minimum floor for monotonic `serial`)
- Optional Secret `MPVHUB_RELEASE_SYNC_TOKEN` (fine-grained PAT with `contents:write` on `BeingNoAbility/mpvhub` to mirror `index.v1.*` to the main repository release assets)

Enable GitHub Pages in **Settings -> Pages -> Deploy from a branch -> `gh-pages` / `/ (root)`**.

</details>

---

## Support

If the `mpvhub` official plugin registry saves you time, consider buying me a coffee or supporting ongoing curation and maintenance:

- **Ko-fi**: [ko-fi.com/beingnoability](https://ko-fi.com/beingnoability)
- **Afdian**: [afdian.com/a/BeingNoAbility](https://afdian.com/a/BeingNoAbility)
