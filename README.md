# mpvhub Official Plugin Registry

English | [简体中文](./README.zh-CN.md)

**The official plugin, shader, subtitle font, and starter pack catalog for [mpvhub](https://github.com/BeingNoAbility/mpvhub).**

Browse all **32 ready-to-install packages** and **7 one-click Starter Packs** online at **[beingnoability.github.io/mpvhub-registry](https://beingnoability.github.io/mpvhub-registry/)** — or install them directly inside the `mpvhub` app with zero manual file copying.

---

## What's Inside

- **32 verified, ready-to-install packages** across all 5 categories (every package is signed, checksum-verified, and ready to use):
  - **12 Official First-Party Plugins** (`uvu-anime`, `hold-speed`, `smart-pause`, `stream-reload`, `auto-crop`, `night-audio`, `sleep-timer`, `sub-pause`, `chapter-skip`, `sharpen-lite`, `file-remote`, `bookmarks`).
  - **18 Curated Community Scripts & Shaders** (`uosc`, `ModernZ`, `thumbfast`, `memo`, `autoload`, `playlistmanager`, `file-browser`, `crop`, `seek-to`, `clipshot`, `smart-copy-paste`, `quality-menu`, `Anime4K`, `RAVU`, `FSRCNNX`, `SSimSuperRes`, `KrigBilateral`, `Adaptive Sharpen`).
  - **2 Free Open-Source Subtitle Font Packs** (SIL OFL-1.1): **LXGW WenKai Lite** & **Inter**.
- **7 Cross-Platform Starter Packs** (checked for compatibility and zero hotkey conflicts across Linux, Windows, and macOS on `x64` & `ARM64`; runtime-verified on Linux & Windows, with native macOS builds in public **Beta**): Essentials, Anime & Danmaku, Home Cinema HDR, Language Learning, Bedtime Cozy, Laptop Battery Saver, and Minimal Modern.

---

## Technical Details

<details>
<summary><strong>Architecture, Supply-Chain Verification & Endpoints</strong></summary>

### Homebrew-Style Separation & Zero-Trust Delivery
- **Declarative Metadata & Recipes (`packages/`, `recipes/`)**: Sharded YAML manifests validated against the `mpvhub` JSON Schemas (`schema/mpv-pkg.schema.json`, `schema/recipe.schema.json`, canonical source in `BeingNoAbility/mpvhub`) plus cross-package & intra-recipe default hotkey zero-conflict checks (`scripts/build-index.py`).
- **SHA-256 Upstream Locking (`upstream-lock.yaml`)**: Every community script, shader, font pack, and cross-platform binary is fetched from pinned immutable upstream releases/commits and verified against exact SHA-256 digests before deterministic repacking via `mpvhub-regtool pack`.
- **Two-Tier Distribution**:
  - **`gh-pages` branch**: Hosts `v1/index.v1.json.gz`, `v1/index.v1.sig.json`, the static catalog site, and lightweight `<= 2 MiB` pure Lua/GLSL/font `any/any` archives (`v1/blobs/*`) served via GitHub Pages & jsDelivr.
  - **GitHub Releases (`registry-blobs-v1`)**: Hosts larger packages (e.g. `lxgw/wenkai-lite` 7.9 MiB) and 6-platform native binary archives (e.g. `tomasklaen/uosc` with native `ziggy`). Heavy blobs never enter `gh-pages` git history.
  - **End-to-End Trust**: `mpvhub` verifies detached Ed25519 signatures, monotonic `serial` anti-rollback, 90-day anti-freeze TTL, per-archive SHA-256, and static native-binary allowlists locally on every fetch and install — mirrors and CDNs are untrusted transports.
- **First-Party Sync**: First-party plugin artifacts from `BeingNoAbility/mpvhub` releases sync automatically via `repository_dispatch` (`first-party-release`) with immutable `SHA256SUMS.txt` fallback recovery.

### Public Endpoints
- **Web Catalog**: `https://beingnoability.github.io/mpvhub-registry/`
- **Primary Signed Index**: `https://beingnoability.github.io/mpvhub-registry/v1`
- **Global CDN Mirror**: `https://cdn.jsdelivr.net/gh/BeingNoAbility/mpvhub-registry@gh-pages/v1`
- **GitHub Releases Fallback**: `https://github.com/BeingNoAbility/mpvhub-registry/releases/download/registry-blobs-v1`

</details>

<details>
<summary><strong>Contributing a Package & Maintainer Setup</strong></summary>

### Contributing a Package or Starter Pack
1. Add or update `packages/<namespace>/<slug>/manifest.yaml` (see the [mpvhub Plugin Authoring Guide](https://github.com/BeingNoAbility/mpvhub/blob/main/docs/plugin-dev-guide.md)).
2. For community repacks, pin the immutable upstream URL and exact SHA-256 hash in `upstream-lock.yaml`.
3. Open a Pull Request — `pr-check.yml` automatically validates JSON Schemas, default hotkey conflicts, slot rules, upstream lock SHA-256 alignment, schema parity with `BeingNoAbility/mpvhub`, and zero committed binaries.

### Required Repository Secrets & Variables (Maintainers)
Configure the same official Ed25519 signing keypair used by `BeingNoAbility/mpvhub`:
- Repository Variable `MPVHUB_REGISTRY_KEY_ID` (e.g. `official-2026`)
- Repository Variable `MPVHUB_REGISTRY_PUBKEY_HEX` (64-char hex Ed25519 public key)
- Repository Secret `MPVHUB_REGISTRY_PRIVKEY` (128-char hex Ed25519 private key)
- Optional Secret `MPVHUB_RELEASE_SYNC_TOKEN` (fine-grained PAT with `contents:write` on `BeingNoAbility/mpvhub` to mirror `index.v1.*` to the main repository release assets)

Enable GitHub Pages in **Settings → Pages → Deploy from a branch → `gh-pages` / `/ (root)`**.

</details>

---

## Support

If the `mpvhub` plugin registry saves you time, consider buying me a coffee or supporting ongoing curation and maintenance:

- **Ko-fi**: [ko-fi.com/beingnoability](https://ko-fi.com/beingnoability)
- **爱发电 (Afdian)**: [afdian.com/a/BeingNoAbility](https://afdian.com/a/BeingNoAbility)
