# mpvhub Official Registry

Declarative package manifests, curated starter recipes, SHA-256-locked upstream community packaging pipelines, and Ed25519-signed index publishing for **[mpvhub](https://github.com/BeingNoAbility/mpvhub)**.

---

## Architecture (Homebrew-Style Separation)

- **Metadata & Recipes (`packages/`, `recipes/`)**: Pure YAML manifests validated against the frozen v1 JSON Schemas (`schema/mpv-pkg.schema.json`, `schema/recipe.schema.json`, canonical source of truth in `BeingNoAbility/mpvhub`).
- **Supply-Chain Locking (`upstream-lock.yaml`)**: Every community open-source script, shader, and binary (`uosc`, `ModernZ`, `thumbfast`, `memo`, `autoload`, `Anime4K`, `SSimSuperRes`, `KrigBilateral`, `FSRCNNX`, `Adaptive Sharpen`) is fetched from pinned upstream tags/commits and verified against exact SHA-256 digests before deterministic repacking via `mpvhub-regtool pack`.
- **Two-Tier Distribution & Zero-Trust Verification**:
  - **`gh-pages` branch**: Hosts ONLY `v1/index.v1.json.gz`, `v1/index.v1.sig.json`, the static catalog explorer site, and lightweight `< 2 MiB` pure Lua/GLSL `any/any` archives (`v1/blobs/*`). Accessible via GitHub Pages (`https://beingnoability.github.io/mpvhub-registry/v1`) and mirrored globally via jsDelivr (`https://cdn.jsdelivr.net/gh/BeingNoAbility/mpvhub-registry@gh-pages/v1`).
  - **GitHub Releases (`registry-blobs-v1`)**: Hosts cross-platform native binary packages (e.g. `tomasklaen/uosc` with native `ziggy` compiled for all 6 `linux`/`darwin`/`windows` × `amd64`/`arm64` targets). Heavy native binaries NEVER enter `gh-pages` git history.
  - **End-to-End Trust**: `mpvhub` verifies Ed25519 signatures, monotonic `serial` anti-rollback, 90-day anti-freeze TTL, per-archive SHA-256, and static native-binary allowlists locally on every fetch and install — mirrors and CDNs are completely untrusted transports.
- **First-Party Plugins**: First-party plugin source code lives in `BeingNoAbility/mpvhub/plugins/` (or standalone plugin repositories) and syncs verified release artifacts into this registry via `repository_dispatch` (`first-party-release`).

## Public Endpoints

- **Browse Web Catalog**: `https://beingnoability.github.io/mpvhub-registry/`
- **Primary Signed Index Base**: `https://beingnoability.github.io/mpvhub-registry/v1`
- **Global CDN Mirror**: `https://cdn.jsdelivr.net/gh/BeingNoAbility/mpvhub-registry@gh-pages/v1`
- **GitHub Releases Fallback**: `https://github.com/BeingNoAbility/mpvhub-registry/releases/download/registry-blobs-v1`

## Required Repository Secrets & Variables (Maintainers)

Configure the same official Ed25519 signing keypair used by `BeingNoAbility/mpvhub`:

- Repository Variable `MPVHUB_REGISTRY_KEY_ID` (e.g. `official-2026`)
- Repository Variable `MPVHUB_REGISTRY_PUBKEY_HEX` (64-char hex Ed25519 public key)
- Repository Secret `MPVHUB_REGISTRY_PRIVKEY` (128-char hex Ed25519 private key)
- Optional Secret `MPVHUB_RELEASE_SYNC_TOKEN` (fine-grained PAT with `contents:write` on `BeingNoAbility/mpvhub` to mirror `index.v1.*` to the latest `mpvhub` release for legacy `v1.0.0` clients during transition)

Enable GitHub Pages in **Settings → Pages → Deploy from a branch → `gh-pages` / `/ (root)`**.

## Contributing a Package or Recipe

1. Add or update `packages/<namespace>/<slug>/manifest.yaml` (following [mpvhub Plugin Authoring Guide](https://github.com/BeingNoAbility/mpvhub/blob/main/docs/plugin-dev-guide.md)).
2. If submitting a community repacked package, pin its upstream URL + exact SHA-256 in `upstream-lock.yaml`.
3. Open a Pull Request — `pr-check.yml` validates JSON Schema compliance, slot rules, upstream lock integrity, and zero committed binaries automatically.
