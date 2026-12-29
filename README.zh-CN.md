<p align="center">
  <img src="assets/logo.svg" alt="mpvhub 标志" width="76" height="76" />
</p>

# mpvhub 官方插件源

[English](README.md) | 简体中文

**[mpvhub](https://github.com/BeingNoAbility/mpvhub) 的官方插件、画质着色器、字幕字体与开箱配方仓库。**

前往支持无障碍访问的在线 **[mpvhub 插件商店](https://beingnoability.github.io/mpvhub-registry/)** 浏览全部 **32 款精选包**（12 款官方第一方插件 + 20 款社区精选包）与 **7 套一键开箱配方**，或直接在 `mpvhub` 客户端内免复制一键安装。

---

## 仓库内容（`v1.3.0`）

- **32 款经校验的即装即用包**（覆盖 `script`、`ui`、`shader`、`font`、`extension` 全 5 大分类，全部经数字签名、能力审计与哈希校验）：
  - **12 款官方第一方插件**（与 `v1.3.0` 严格同步）：`mpvhub/auto-crop`（`1.0.2`）、`mpvhub/bookmarks`（`1.0.3`）、`mpvhub/chapter-skip`（`1.0.2`）、`mpvhub/file-remote`（`1.0.3`）、`mpvhub/hold-speed`（`1.0.2`）、`mpvhub/night-audio`（`1.0.2`）、`mpvhub/sharpen-lite`（`1.0.1`）、`mpvhub/sleep-timer`（`1.0.2`）、`mpvhub/smart-pause`（`1.0.2`）、`mpvhub/stream-reload`（`1.0.2`）、`mpvhub/sub-pause`（`1.1.2`）以及 `uvu/uvu-anime`（`0.2.4`）。
  - **20 款社区精选包**：
    - **18 款脚本、界面与 GLSL 着色器**：`uosc`、`ModernZ`、`thumbfast`、`memo`、`autoload`、`playlistmanager`、`file-browser`、`crop`、`seek-to`、`clipshot`、`smart-copy-paste`、`quality-menu`、`Anime4K v4`、`RAVU Lite`、`FSRCNNX`、`SSimSuperRes`、`KrigBilateral` 与 `Adaptive Sharpen`。
    - **2 款开源免费字幕字体包**（SIL OFL-1.1）：**霞鹜文楷 Lite（LXGW WenKai Lite）** 与 **Inter**。
- **7 套跨平台开箱配方**：`mpvhub 官方精选开箱套装`、`极简现代`、`二次元追番全家桶`、`电影原盘 HDR 影院`、`外语精听与影子跟读`、`深夜寝室 / 躺床伴侣` 与 `轻薄本低功耗省电` —— 全部通过 Linux（`gpu-api=vulkan`）、Windows（`gpu-api=d3d11`）与 macOS（`gpu-api=auto`）在 `x64` 与 `ARM64` 架构下的跨平台兼容及默认热键零冲突验证。

---

## 技术细节（默认折叠，按需展开）

<details>
<summary><strong>架构设计、校验门禁、签名与多源镜像</strong></summary>

### 分片清单布局与校验门禁
- **声明式分片布局（`packages/<ns>/<name>/manifest.yaml`、`recipes/*.yaml`）**：每款包的清单均直接位于 `packages/<ns>/<name>/manifest.yaml`，严格校验 `schema/mpv-pkg.schema.json` 与 `schema/recipe.schema.json`（并检查与主仓库 `BeingNoAbility/mpvhub` 的 Schema 一致性），同时由 CI 禁止向 Git 提交任何已编译二进制文件。
- **3 平台双轨热键零冲突门禁（`scripts/build-index.py`）**：同时检查 Track A（根 `inputBindings` 与按系统 `osOverrides.<os>.inputBindings` 合并结果）和 Track B（`optionsSchema` 中 `keybinding` 类型默认值），覆盖 Linux、macOS（`darwin`）与 Windows 三大平台，确保：
  1. 任意单个包内部无默认按键冲突；
  2. 全部 12 款第一方包（`mpvhub/*` 及 `uvu/uvu-anime`）之间零冲突；
  3. 任意同一套开箱配方内的所有包之间零冲突。
- **SHA-256 不可变上游锁定与许可证合规（`upstream-lock.yaml`、`pr-check.yml`）**：全部 20 款社区包均从固定的不可变上游地址拉取、核验精确 SHA-256 哈希、强制校验顶层 `LICENSE` 打包合规，并由 `mpvhub-regtool pack` 确定性重打包且附完整 `provenance` 溯源元数据。
- **第一方版本漂移严格快速失败（`scripts/merge-index.py`）**：
  - 默认只要任意第一方包的 `packages/<ns>/<name>/manifest.yaml` 版本与已发布的 `BeingNoAbility/mpvhub` Release 索引（`index.v1.json.gz`）不一致即立即报错终止，防止版本静默漂移（应急放行需显式传入 `--allow-first-party-version-skew`）。
  - 优先采用 `repository_dispatch`（`first-party-release`）传入的 `client_payload.tag` 规避 GitHub API 竞态；使用 `mpvhub-regtool scan` 重新扫描并合并第一方包能力集合；通过 `--require-all-recipes` 校验全部 7 套开箱配方覆盖所有 6 个 OS/Arch 目标；并保留基于不可变 `SHA256SUMS.txt` 的 Release 资产兜底恢复逻辑。

### Ed25519 签名、防回滚 / 防冻结与双层镜像分发
- **带单调递增 `serial` 与 90 天 TTL 的签名索引**：`publish-registry.yml` 自动计算高于 `gh-pages`、`registry-blobs-v1` 及 `mpvhub` Release 的严格单调递增 `serial`，通过 `mpvhub-regtool build-index` 签发 `v1/index.v1.json.gz` 与分离式 `v1/index.v1.sig.json`（90 天 `expiresAt` 防冻结有效期，并由每月定时任务自动续签），再由 `mpvhub-regtool verify` 完成发布前验签。
- **GitHub Pages（`gh-pages`）与 jsDelivr CDN**：托管 `v1/index.v1.json.gz`、`v1/index.v1.sig.json`、符合 WCAG 2.1 AA 标准的静态插件商店页面及 `<= 2 MiB` 的轻量纯 Lua/GLSL/字体 `any/any` 包（`v1/blobs/*`），发布后自动触发尽力而为的 jsDelivr 边缘缓存刷新。
- **GitHub Releases（`registry-blobs-v1`）**：托管较大体积包（如 `lxgw/wenkai-lite`）与 6 平台原生二进制归档（如含原生 `ziggy` 的 `tomasklaen/uosc`），同时镜像签名索引与 `SHA256SUMS.txt`，确保重型二进制绝不污染 `gh-pages` Git 历史。
- **客户端端到端零信任校验**：`mpvhub` 在每次拉取与安装时都在本地独立验证 Ed25519 签名、单调递增 `serial`、90 天有效期、逐包 SHA-256 与能力白名单——GitHub Pages、jsDelivr 及自定义镜像均为非信任传输层。

### 公共端点
- **在线插件商店**：`https://beingnoability.github.io/mpvhub-registry/`
- **主签名索引地址（GitHub Pages）**：`https://beingnoability.github.io/mpvhub-registry/v1`
- **全球 CDN 镜像（jsDelivr）**：`https://cdn.jsdelivr.net/gh/BeingNoAbility/mpvhub-registry@gh-pages/v1`
- **GitHub Releases 资源与兜底源（`registry-blobs-v1`）**：`https://github.com/BeingNoAbility/mpvhub-registry/releases/download/registry-blobs-v1`

</details>

<details>
<summary><strong>贡献插件包与维护者配置</strong></summary>

### 提交新包或开箱配方
1. 新增或更新 `packages/<ns>/<name>/manifest.yaml`（参考 [mpvhub 插件开发指南](https://github.com/BeingNoAbility/mpvhub/blob/main/docs/plugin-dev-guide.zh-CN.md) 与 [双仓库发布 Runbook](https://github.com/BeingNoAbility/mpvhub/blob/main/docs/release-runbook.zh-CN.md)）。
2. 提交社区重打包资产时，请在 `upstream-lock.yaml` 中固定不可变上游 URL、精确 SHA-256 哈希与顶层 `LICENSE` 映射。
3. 提交 Pull Request —— `pr-check.yml` 会自动验证 JSON Schema、3 平台双轨热键零冲突门禁、虚拟槽位规则、上游锁 SHA-256 与 `LICENSE` 打包合规、与 `BeingNoAbility/mpvhub` 的 Schema 一致性以及零二进制入库。

### 维护者所需 Secrets 与 Variables
配置与 `BeingNoAbility/mpvhub` 内置公钥一致的官方 Ed25519 签名密钥对：
- Repository Variable `MPVHUB_REGISTRY_KEY_ID`（如 `official-2026`）
- Repository Variable `MPVHUB_REGISTRY_PUBKEY_HEX`（64 位十六进制 Ed25519 公钥）
- Repository Secret `MPVHUB_REGISTRY_PRIVKEY`（128 位十六进制 Ed25519 私钥）
- 可选 Variable `MPVHUB_REGISTRY_SERIAL`（单调递增 `serial` 的最小下限）
- 可选 Secret `MPVHUB_RELEASE_SYNC_TOKEN`（拥有 `BeingNoAbility/mpvhub` `contents:write` 权限的 Fine-grained PAT，用于向主仓库 Release 资产镜像 `index.v1.*`）

在仓库 **Settings -> Pages -> Deploy from a branch -> `gh-pages` / `/ (root)`** 启用 GitHub Pages。

</details>

---

## 赞助支持

如果 `mpvhub` 官方插件源为你节省了折腾时间，欢迎请作者喝杯咖啡，支持插件收录与持续维护：

- **爱发电（Afdian）**：[afdian.com/a/BeingNoAbility](https://afdian.com/a/BeingNoAbility)
- **Ko-fi**：[ko-fi.com/beingnoability](https://ko-fi.com/beingnoability)
