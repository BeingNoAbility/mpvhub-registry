# mpvhub 官方插件源

[English](./README.md) | 简体中文

**[mpvhub](https://github.com/BeingNoAbility/mpvhub) 的官方插件、画质着色器、免费字幕字体与开箱配方仓库。**

直接访问在线插件商店 **[beingnoability.github.io/mpvhub-registry](https://beingnoability.github.io/mpvhub-registry/)** 浏览全部 **32 款即点即装资产** 与 **7 套开箱配方**，或在 `mpvhub` 客户端内一键安全安装，告别手动复制文件。

---

## 这里面有什么？

- **32 款全部可一键安装的精选资产**（覆盖全部 5 大分类，每款均经签名与校验、可直接安装）：
  - **12 款官方第一方插件**：`uvu-anime`、`hold-speed`、`smart-pause`、`stream-reload`、`auto-crop`、`night-audio`、`sleep-timer`、`sub-pause`、`chapter-skip`、`sharpen-lite`、`file-remote`、`bookmarks`。
  - **18 款精选社区脚本与画质着色器**：`uosc`、`ModernZ`、`thumbfast`、`memo`、`autoload`、`playlistmanager`、`file-browser`、`crop`、`seek-to`、`clipshot`、`smart-copy-paste`、`quality-menu`、`Anime4K`、`RAVU`、`FSRCNNX`、`SSimSuperRes`、`KrigBilateral`、`Adaptive Sharpen`。
  - **2 款开源可商用（SIL OFL-1.1）字幕字体包**：**霞鹜文楷 Lite（LXGW WenKai Lite）** 与 **Inter**。
- **7 套跨平台开箱配方**（已通过 Linux、Windows 与 macOS 的 `x64` / `ARM64` 跨平台兼容与默认热键零冲突校验；Linux 与 Windows 已实机验证，macOS 原生构建为公开 **Beta**）：全能开箱、追番弹幕、家庭影院 HDR、外语精听跟读、深夜窝床助眠、笔记本省电、极简现代。

---

## 技术细节（默认折叠，按需展开）

<details>
<summary><strong>架构设计、供应链验签与公共端点</strong></summary>

### Homebrew 式解耦与零信任分发
- **声明式元数据与配方（`packages/`、`recipes/`）**：纯分片 YAML 清单，严格对齐 `BeingNoAbility/mpvhub` 的 JSON Schema（`schema/mpv-pkg.schema.json`、`schema/recipe.schema.json`），并经 `scripts/build-index.py` 自动执行跨官方包与同配方内默认热键零冲突校验。
- **SHA-256 不可变上游锁定（`upstream-lock.yaml`）**：所有社区脚本、着色器、字体包与跨平台二进制均固定拉取不可变上游版本/提交，先核对精确 SHA-256，再由 `mpvhub-regtool pack` 确定性重打包。
- **双层加速分发**：
  - **`gh-pages` 分支**：仅托管 `v1/index.v1.json.gz`、`v1/index.v1.sig.json`、静态商店前端及 `<= 2 MiB` 的轻量纯脚本/着色器/字体包（`v1/blobs/*`），同时通过 GitHub Pages 与 jsDelivr 加速。
  - **GitHub Releases（`registry-blobs-v1`）**：承载较大字体包（如 `lxgw/wenkai-lite` 7.9 MiB）与 6 平台原生二进制包（如 `tomasklaen/uosc` 的原生 `ziggy`），绝不污染 `gh-pages` Git 历史。
  - **端到端零信任校验**：`mpvhub` 本地强制验签 Ed25519、单调递增 `serial` 防回滚、90 天 `expiresAt` 防冻结、逐包 SHA-256 与原生二进制白名单，所有 CDN/镜像均为非信任传输层。
- **第一方同步**：通过 `repository_dispatch`（`first-party-release`）自动同步 `BeingNoAbility/mpvhub` 第一方插件产物，并支持从不可变 `SHA256SUMS.txt` 与 Release Assets 自动验签恢复。

### 公共端点
- **在线目录页**：`https://beingnoability.github.io/mpvhub-registry/`
- **主签名索引地址**：`https://beingnoability.github.io/mpvhub-registry/v1`
- **全球 CDN 镜像**：`https://cdn.jsdelivr.net/gh/BeingNoAbility/mpvhub-registry@gh-pages/v1`
- **GitHub Releases 兜底源**：`https://github.com/BeingNoAbility/mpvhub-registry/releases/download/registry-blobs-v1`

</details>

<details>
<summary><strong>贡献插件包与维护者配置</strong></summary>

### 提交新包或开箱配方
1. 新增或更新 `packages/<namespace>/<slug>/manifest.yaml`（参考 [mpvhub 插件开发指南](https://github.com/BeingNoAbility/mpvhub/blob/main/docs/plugin-dev-guide.md)）。
2. 若提交社区重打包资产，在 `upstream-lock.yaml` 中固定不可变上游 URL 与精确 SHA-256。
3. 提交 Pull Request —— `pr-check.yml` 自动完成 JSON Schema、默认热键冲突、槽位规则、上游锁 SHA-256、与主仓库 Schema 一致性及零二进制入库校验。

### 维护者所需 Secrets 与 Variables
配置与 `BeingNoAbility/mpvhub` 一致的官方 Ed25519 签名密钥对：
- Repository Variable `MPVHUB_REGISTRY_KEY_ID`（如 `official-2026`）
- Repository Variable `MPVHUB_REGISTRY_PUBKEY_HEX`（64 位十六进制 Ed25519 公钥）
- Repository Secret `MPVHUB_REGISTRY_PRIVKEY`（128 位十六进制 Ed25519 私钥）
- 可选 Secret `MPVHUB_RELEASE_SYNC_TOKEN`（拥有 `BeingNoAbility/mpvhub` `contents:write` 权限的 Fine-grained PAT，用于向主仓库 Release 资产同步镜像 `index.v1.*`）

在仓库 **Settings → Pages → Deploy from a branch → `gh-pages` / `/ (root)`** 启用 GitHub Pages。

</details>

---

## 赞助支持

如果 `mpvhub` 官方插件源为你省下了折腾时间，欢迎请作者喝杯咖啡，支持插件收录与持续维护：

- **爱发电（Afdian）**：[afdian.com/a/BeingNoAbility](https://afdian.com/a/BeingNoAbility)
- **Ko-fi**：[ko-fi.com/beingnoability](https://ko-fi.com/beingnoability)
