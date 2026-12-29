#!/usr/bin/env python3
"""Generate the static read-only public mpvhub Registry Storefront (M3 #5)
into dist/pages/index.html + dist/pages/v1/catalog.json.

Zero external JS/CSS frameworks, zero build step, strict DOM textContent XSS-safe
(zero innerHTML), warm paper light / cinema dark themes, bilingual EN / 简体中文,
starter packs featured first, consumer-first catalog ordering, and OS-aware download CTA.
"""
import argparse
import gzip
import json
import os


HTML_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>mpvhub Plugin Store</title>
  <style>
    :root, :root[data-theme="light"] {
      color-scheme: light;
      --bg: #f6f4ef; --panel: #ffffff; --panel-2: #f7f4ee; --inset: #f2eee6;
      --border: rgba(44,38,32,0.09); --border-strong: rgba(44,38,32,0.17);
      --hover: rgba(44,38,32,0.05); --text: #231f1b; --muted: #6e665d;
      --accent: #b84d27; --accent-hover: #9e3f1d; --accent-text: #ffffff;
      --accent-soft: #9e3f1d; --accent-bg: rgba(184,77,39,0.11); --accent-border: rgba(184,77,39,0.28);
      --ok-bg: rgba(38,138,85,0.10); --ok-border: rgba(38,138,85,0.26); --ok-text: #1c6e42;
      --warn-bg: rgba(196,134,30,0.11); --warn-border: rgba(196,134,30,0.30); --warn-text: #8c5a10;
      --ext-text: #5b3ec2; --font-text: #20608a;
      --shadow-sm: 0 2px 8px rgba(45,35,22,0.05), 0 1px 2px rgba(45,35,22,0.04);
      --shadow-hover: 0 8px 20px rgba(45,35,22,0.09);
      --shadow-modal: 0 24px 64px rgba(32,24,16,0.22);
      --backdrop: rgba(30,24,18,0.44);
    }
    @media (prefers-color-scheme: dark) {
      :root:not([data-theme="light"]) {
        color-scheme: dark;
        --bg: #151311; --panel: #211e1a; --panel-2: #2b2722; --inset: #181512;
        --border: rgba(242,232,218,0.09); --border-strong: rgba(242,232,218,0.18);
        --hover: rgba(255,245,232,0.06); --text: #f3ede4; --muted: #a69c90;
        --accent: #eb845c; --accent-hover: #f39773; --accent-text: #1c120d;
        --accent-soft: #f5a687; --accent-bg: rgba(235,132,92,0.15); --accent-border: rgba(235,132,92,0.34);
        --ok-bg: rgba(82,204,135,0.13); --ok-border: rgba(82,204,135,0.30); --ok-text: #7ee3a8;
        --warn-bg: rgba(234,179,84,0.13); --warn-border: rgba(234,179,84,0.32); --warn-text: #f5cd7e;
        --ext-text: #b79ff7; --font-text: #7cc0eb;
        --shadow-sm: 0 2px 10px rgba(0,0,0,0.28);
        --shadow-hover: 0 8px 24px rgba(0,0,0,0.42);
        --shadow-modal: 0 24px 64px rgba(0,0,0,0.62);
        --backdrop: rgba(8,6,4,0.72);
      }
    }
    :root[data-theme="dark"] {
      color-scheme: dark;
      --bg: #151311; --panel: #211e1a; --panel-2: #2b2722; --inset: #181512;
      --border: rgba(242,232,218,0.09); --border-strong: rgba(242,232,218,0.18);
      --hover: rgba(255,245,232,0.06); --text: #f3ede4; --muted: #a69c90;
      --accent: #eb845c; --accent-hover: #f39773; --accent-text: #1c120d;
      --accent-soft: #f5a687; --accent-bg: rgba(235,132,92,0.15); --accent-border: rgba(235,132,92,0.34);
      --ok-bg: rgba(82,204,135,0.13); --ok-border: rgba(82,204,135,0.30); --ok-text: #7ee3a8;
      --warn-bg: rgba(234,179,84,0.13); --warn-border: rgba(234,179,84,0.32); --warn-text: #f5cd7e;
      --ext-text: #b79ff7; --font-text: #7cc0eb;
      --shadow-sm: 0 2px 10px rgba(0,0,0,0.28);
      --shadow-hover: 0 8px 24px rgba(0,0,0,0.42);
      --shadow-modal: 0 24px 64px rgba(0,0,0,0.62);
      --backdrop: rgba(8,6,4,0.72);
    }
    * { box-sizing: border-box; }
    body { margin: 0; background: var(--bg); color: var(--text); font: 14px/1.58 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei UI", sans-serif; -webkit-font-smoothing: antialiased; }
    .wrap { max-width: 1120px; margin: 0 auto; padding: 24px 20px 68px; }
    .stack { display: flex; flex-direction: column; gap: 18px; }
    .row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    .between { justify-content: space-between; }
    [hidden] { display: none !important; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 14px; }
    .recipe-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
    .recipe-grid.collapsed > .recipe-mini:nth-child(n+5) { display: none; }
    .card { background: var(--panel); border: 1px solid var(--border); border-radius: 14px; padding: 20px; box-shadow: var(--shadow-sm); transition: box-shadow 0.16s, border-color 0.16s, transform 0.12s; }
    .card.interactive:hover { box-shadow: var(--shadow-hover); border-color: var(--accent-border); transform: translateY(-1px); }
    .card.inset { background: var(--inset); box-shadow: none; }
    .hero { background: linear-gradient(150deg, var(--accent-bg) 0%, var(--panel) 58%); border: 1px solid var(--accent-border); border-radius: 18px; padding: 24px 28px; box-shadow: var(--shadow-sm); }
    .recipe-mini {
      position: relative; overflow: hidden; text-align: left;
      display: flex; flex-direction: column; justify-content: space-between; align-items: stretch;
      gap: 5px; padding: 13px 14px 11px; width: 100%; min-width: 0; white-space: normal;
      border-radius: 13px; background: var(--panel); border: 1px solid var(--border);
      box-shadow: var(--shadow-sm); font-weight: 400;
      transition: box-shadow 0.16s, border-color 0.16s, transform 0.12s, background 0.15s;
    }
    .recipe-mini:hover { background: var(--panel); box-shadow: var(--shadow-hover); border-color: var(--accent-border); transform: translateY(-1px); }
    .recipe-mini:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .recipe-mini-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-width: 0; }
    .recipe-mini-title { font-weight: 600; font-size: 13.5px; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
    .recipe-mini-count { font-size: 11px; padding: 2px 7px; flex-shrink: 0; transition: background 0.15s, color 0.15s, border-color 0.15s; }
    .recipe-mini:hover .recipe-mini-count { color: var(--accent-soft); background: var(--accent-bg); border-color: var(--accent-border); }
    .recipe-mini-desc { font-size: 12px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: block; }
    .ribbon { position: absolute; top: 0; left: 0; right: 0; height: 4px; background: linear-gradient(90deg, var(--accent), #f0ad78); }
    .recipe-mini .ribbon { height: 3.5px; }
    .ribbon.mood-anime { background: linear-gradient(90deg, #9b6ee6, #e582a2); }
    .ribbon.mood-cinema { background: linear-gradient(90deg, #d98e32, #e5b85c); }
    .ribbon.mood-laptop { background: linear-gradient(90deg, #329b72, #6bc2a0); }
    .ribbon.mood-minimal { background: linear-gradient(90deg, #5288c4, #87b4e0); }
    .ribbon.mood-language { background: linear-gradient(90deg, #4b9c8e, #78c4b8); }
    .ribbon.mood-bedtime { background: linear-gradient(90deg, #6e63b8, #b088d4); }
    .ribbon.mood-essentials { background: linear-gradient(90deg, #d96b43, #f0a46f); }
    .cat-dot { display: inline-flex; align-items: center; justify-content: center; width: 32px; height: 32px; border-radius: 9px; font-size: 13px; font-weight: 700; flex-shrink: 0; }
    .cat-dot.ui { background: rgba(184,77,39,0.13); color: var(--accent-soft); }
    .cat-dot.extension { background: rgba(124,92,212,0.14); color: var(--ext-text); }
    .cat-dot.script { background: rgba(38,138,85,0.14); color: var(--ok-text); }
    .cat-dot.shader { background: rgba(204,138,36,0.14); color: var(--warn-text); }
    .cat-dot.font { background: rgba(66,133,180,0.14); color: var(--font-text); }
    .muted { color: var(--muted); }
    .small { font-size: 12.5px; }
    .badge { display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: 999px; font-size: 11.5px; font-weight: 500; white-space: nowrap; background: var(--inset); border: 1px solid var(--border); color: var(--muted); }
    .badge.ok { color: var(--ok-text); background: var(--ok-bg); border-color: var(--ok-border); }
    .badge.accent { color: var(--accent-soft); background: var(--accent-bg); border-color: var(--accent-border); }
    .badge.warn { color: var(--warn-text); background: var(--warn-bg); border-color: var(--warn-border); }
    button, .btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; cursor: pointer; font: inherit; color: var(--text); background: var(--panel); border: 1px solid var(--border-strong); border-radius: 10px; padding: 7px 14px; font-weight: 500; text-decoration: none; white-space: nowrap; flex-shrink: 0; transition: background 0.15s, border-color 0.15s; }
    button:hover, .btn:hover { background: var(--panel-2); border-color: var(--accent-border); text-decoration: none; }
    button.primary, .btn.primary { background: var(--accent); color: var(--accent-text); border-color: transparent; font-weight: 600; box-shadow: 0 2px 8px rgba(184,77,39,0.24); }
    button.primary:hover, .btn.primary:hover { background: var(--accent-hover); border-color: transparent; }
    button.ghost { background: transparent; border-color: transparent; color: var(--muted); }
    button.ghost:hover { background: var(--hover); color: var(--text); border-color: transparent; }
    button.pill { padding: 5px 12px; font-size: 12.5px; border-radius: 999px; }
    input[type="search"] { background: var(--inset); border: 1px solid var(--border-strong); border-radius: 10px; padding: 8px 13px; color: var(--text); font: inherit; width: 270px; max-width: 100%; }
    input[type="search"]:focus { outline: 2px solid var(--accent); outline-offset: 1px; }
    a { color: var(--accent-soft); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .sec-head { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
    .sec-head h2 { margin: 0; font-size: 18px; letter-spacing: -0.01em; }
    .cmd-box { display: flex; align-items: center; justify-content: space-between; gap: 10px; background: var(--inset); border: 1px solid var(--border); border-radius: 10px; padding: 8px 12px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12.5px; }
    .cmd-code { overflow-x: auto; white-space: nowrap; min-width: 0; flex: 1; }
    .cmd-box button { white-space: nowrap; flex-shrink: 0; padding: 4px 10px; font-size: 12px; }
    .step-dot { display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px; border-radius: 50%; background: var(--accent-bg); color: var(--accent-soft); font-size: 12px; font-weight: 700; flex-shrink: 0; }
    .modal-backdrop { position: fixed; inset: 0; background: var(--backdrop); backdrop-filter: blur(5px); display: flex; align-items: center; justify-content: center; padding: 20px; z-index: 100; }
    .modal-card { max-width: 560px; width: 100%; max-height: 86vh; overflow: auto; box-shadow: var(--shadow-modal); border-color: var(--border-strong); }
    .modal-card.has-ribbon { position: relative; overflow-x: hidden; padding-top: 24px; }
    .modal-opts { background: var(--inset); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; margin-top: 6px; overflow-x: auto; }
    .info-box { padding: 10px 13px; border-radius: 10px; background: var(--accent-bg); border: 1px solid var(--accent-border); color: var(--accent-soft); font-size: 12.5px; }
    .ok-box { padding: 10px 13px; border-radius: 10px; background: var(--ok-bg); border: 1px solid var(--ok-border); color: var(--ok-text); font-size: 12.5px; }
    .shot-strip { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin-top: 8px; }
    .shot-card { padding: 0; overflow: hidden; border-radius: 12px; background: var(--panel); border: 1px solid var(--border); box-shadow: var(--shadow-sm); display: flex; flex-direction: column; text-align: left; }
    .shot-card:hover { border-color: var(--accent-border); box-shadow: var(--shadow-hover); transform: translateY(-1px); }
    .shot-card img { width: 100%; aspect-ratio: 16 / 10; object-fit: cover; object-position: top; display: block; background: var(--inset); }
    .shot-card span { padding: 7px 10px; font-size: 12px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .shot-zoom-img { width: 100%; max-height: 70vh; object-fit: contain; border-radius: 10px; background: var(--inset); border: 1px solid var(--border); }
    .modal-card.wide { max-width: 860px; }
    details summary { cursor: pointer; color: var(--muted); font-size: 12.5px; user-select: none; list-style: none; }
    details summary::-webkit-details-marker { display: none; }
    details summary::before { content: '▸'; display: inline-block; margin-right: 5px; }
    details[open] > summary::before { content: '▾'; }
    details summary:hover { color: var(--text); }
    footer { border-top: 1px solid var(--border); padding-top: 18px; margin-top: 12px; }
    @media (max-width: 959px) {
      .recipe-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .recipe-grid.collapsed > .recipe-mini:nth-child(n+5) { display: flex; }
      .recipe-grid.collapsed > .recipe-mini:nth-child(n+4) { display: none; }
    }
    @media (max-width: 720px) {
      .hero { padding: 20px; }
      input[type="search"] { width: 100%; }
      .recipe-grid.collapsed {
        display: flex; overflow-x: auto; gap: 10px; scroll-snap-type: x mandatory;
        padding-bottom: 4px; -webkit-overflow-scrolling: touch;
      }
      .recipe-grid.collapsed > .recipe-mini,
      .recipe-grid.collapsed > .recipe-mini:nth-child(n+4) {
        display: flex; flex: 0 0 236px; scroll-snap-align: start;
      }
      .recipe-grid:not(.collapsed) { grid-template-columns: 1fr; }
      .shot-strip { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="wrap stack" id="app">
    <nav class="row between">
      <div class="row" style="gap:10px">
        <svg width="30" height="30" viewBox="0 0 28 28" fill="none" aria-hidden="true">
          <rect x="2" y="2" width="24" height="24" rx="8" fill="var(--accent)" />
          <path d="M11.5 9.6c0-.8.88-1.28 1.55-.85l6.8 4.4c.62.4.62 1.3 0 1.7l-6.8 4.4c-.67.43-1.55-.05-1.55-.85V9.6Z" fill="var(--accent-text)" />
        </svg>
        <strong style="font-size:17px;letter-spacing:-0.015em">mpvhub</strong>
      </div>
      <div class="row" style="gap:8px">
        <a class="small" href="https://github.com/BeingNoAbility/mpvhub" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
        <button id="themeBtn" type="button" class="ghost small"></button>
        <button id="langBtn" type="button" class="small"></button>
      </div>
    </nav>

    <header class="hero stack" style="gap:14px">
      <div class="row between" style="align-items:flex-start;gap:16px">
        <div class="stack" style="gap:6px;flex:1;min-width:240px">
          <h1 style="margin:0;font-size:25px;letter-spacing:-0.02em" id="heroTitle"></h1>
          <div class="muted" style="max-width:620px" id="heroSub"></div>
        </div>
        <div class="row">
          <a id="downloadCta" class="btn primary" href="https://github.com/BeingNoAbility/mpvhub/releases/latest" target="_blank" rel="noopener noreferrer"></a>
        </div>
      </div>
      <div class="row" id="heroStats"></div>
      <details id="previewDetails">
        <summary id="previewToggle"></summary>
        <div class="shot-strip" id="shotStrip"></div>
      </details>
    </header>

    <section class="stack" style="gap:10px" id="recipesSection">
      <div class="sec-head">
        <div class="row" style="gap:10px;align-items:baseline">
          <h2 id="recipesTitle"></h2>
          <span class="small muted" id="recipesHint"></span>
        </div>
        <button id="recipesToggle" type="button" class="ghost small" aria-expanded="false" aria-controls="recipesGrid"></button>
      </div>
      <div class="recipe-grid collapsed" id="recipesGrid"></div>
    </section>

    <section class="stack" style="gap:12px" id="catalogSection">
      <div class="sec-head">
        <h2 id="catalogTitle"></h2>
        <span class="small muted" id="catalogCount"></span>
      </div>
      <div class="card row between" style="padding:12px 16px;gap:10px">
        <div class="row" id="catRow" style="gap:6px"></div>
        <input id="search" type="search" />
      </div>
      <main class="grid" id="grid"></main>
    </section>

    <footer class="stack" style="gap:10px">
      <div class="row between small muted">
        <span id="trustSummary"></span>
        <a href="https://github.com/BeingNoAbility/mpvhub-registry" target="_blank" rel="noopener noreferrer" id="registryRepoLink"></a>
      </div>
      <details id="trustDetails">
        <summary id="trustToggle"></summary>
        <div class="row small" id="trustMeta" style="margin-top:8px"></div>
      </details>
    </footer>
  </div>

  <div id="modalHost"></div>

  <script>
    const RELEASES_URL = 'https://github.com/BeingNoAbility/mpvhub/releases/latest';
    const CAT_ORDER = { ui: 0, extension: 1, script: 2, shader: 3, font: 4 };
    const CAT_GLYPH = { ui: 'UI', extension: 'EX', script: 'SC', shader: 'FX', font: 'Aa' };
    const RECIPE_ORDER = {
      'mpvhub-essentials': 0,
      'minimal-modern': 1,
      'anime-danmaku': 2,
      'cinema-hdr': 3,
      'laptop-eco': 4,
      'language-learning': 5,
      'bedtime-cozy': 6,
    };

    const I18N = {
      en: {
        pageTitle: 'mpvhub Plugin Store',
        heroTitle: 'Make Upstream mpv Cozy & Effortless',
        heroSub: 'Verified modern interfaces, handy scripts, video filters, and one-click starter packs for standard mpv — zero player forks, reversible anytime.',
        downloadCta: 'Download mpvhub ({os})',
        downloadGeneric: 'Download mpvhub App',
        statReady: '{n} Ready-to-Install Plugins',
        statPacks: '{n} Curated Starter Packs',
        statSigned: 'Officially Signed & Verified',
        recipesTitle: 'Featured Starter Packs',
        recipesHint: 'Click any pack for full details & one-click install',
        recipesExpand: 'Show all ({n}) ▾',
        recipesCollapse: 'Show fewer ▴',
        packPkgCount: '{n} plugins',
        modalOptsToggle: 'View {n} included playback & plugin optimizations',
        modalMpvOpts: 'Managed mpv.conf options:',
        modalScriptOpts: 'Recommended plugin defaults:',
        modalShaderPresets: 'Preset shader modes:',
        modalCapabilities: 'Audited capabilities:',
        modalProvenanceToggle: 'Source provenance & build traceability',
        capNativeBinary: 'Native binary (full local & network access)',
        capSubprocess: 'External command',
        capNetwork: 'Network access',
        capFsWrite: 'File writes',
        capDynamicCode: 'Dynamic code',
        capNone: 'No extra OS capabilities detected',
        safetyDisclosure: 'Security note: mpv scripts and extensions run with your OS user privileges (no OS sandbox). Capabilities shown above are machine-audited via static scanning; every package is verified with Ed25519 signatures and SHA-256 checksums.',
        catalogTitle: 'All Plugins & Filters',
        catalogShowing: '{n} item(s)',
        search: 'Search plugins, subtitles, UI, filters...',
        all: 'All', ui: 'Modern UI', extension: 'Extensions', script: 'Scripts', shader: 'Video Filters', font: 'Fonts',
        ready: 'Ready', pending: 'Planned',
        installBtn: 'Install in mpvhub', installPackBtn: 'Install Pack',
        upstream: 'Project ↗', includes: 'Includes:',
        langSwitch: '简体中文',
        themeAuto: 'Theme: Auto', themeLight: 'Theme: Light', themeDark: 'Theme: Dark',
        trustSummary: 'Every package and starter pack is protected by official digital signatures and local SHA-256 verification.',
        trustToggle: 'View cryptographic signing & refresh details',
        registryRepo: 'Registry Repository ↗',
        modalClose: 'Close',
        modalStep1Pkg: 'Already have mpvhub? Open Plugin Store and search for "{name}" to install in one click.',
        modalStep1Pack: 'Already have mpvhub? Open Plugin Store → Starter Packs and click "{name}" to apply in one click.',
        modalStep2: 'New to mpvhub? Download the lightweight desktop companion app — zero bloat, works with standard mpv.',
        modalCopyName: 'Copy Name', modalCopied: 'Copied',
        modalCliToggle: 'Terminal / CLI install command',
        byAuthor: 'by {ns}',
        modalLicense: 'License',
        modalWinNote: 'Windows tip: if SmartScreen prompts on first launch, click "More info -> Run anyway" (you can verify SHA256SUMS.txt first).',
        modalMacNote: 'macOS Beta tip: if downloaded via browser, run `xattr -dr com.apple.quarantine /path/to/mpvhub` once.',
        previewToggle: 'Preview desktop Studio & phone remote screenshots',
        shotStore: 'Studio Plugin Store & Starter Packs',
        shotMpvconf: 'Visual mpv.conf + Live Diff (Dark)',
        shotCompanion: 'Phone Companion Remote (Wi-Fi)',
        copy: 'Copy', copied: 'Copied',
        emptySearch: 'No matching plugins found. Try another keyword or switch category.',
      },
      'zh-CN': {
        pageTitle: 'mpvhub 插件广场',
        heroTitle: '让原版 mpv 温馨、好看又顺手',
        heroSub: '精选现代播放器界面、实用脚本、画质滤镜与一键开箱套装——不魔改原版 mpv，自动备份、随时还原。',
        downloadCta: '下载 mpvhub 桌面应用 ({os})',
        downloadGeneric: '下载 mpvhub 桌面应用',
        statReady: '{n} 款立即可装插件',
        statPacks: '{n} 套精选开箱套装',
        statSigned: '官方数字签名保护',
        recipesTitle: '精选开箱套装',
        recipesHint: '点击任意套装查看包含插件与一键安装方式',
        recipesExpand: '展开全部 ({n}) ▾',
        recipesCollapse: '收起 ▴',
        packPkgCount: '{n} 款插件',
        modalOptsToggle: '查看包含的 {n} 项画质与插件默认优化',
        modalMpvOpts: '托管 mpv.conf 参数：',
        modalScriptOpts: '套装推荐插件设置：',
        modalShaderPresets: '包含预设着色器档位：',
        modalCapabilities: '静态审计能力声明：',
        modalProvenanceToggle: '源码溯源与构建信息',
        capNativeBinary: '原生二进制（完整本地与网络权限）',
        capSubprocess: '调用外部命令',
        capNetwork: '网络访问',
        capFsWrite: '写入文件',
        capDynamicCode: '动态代码',
        capNone: '未检测到额外系统能力',
        safetyDisclosure: '安全提示：mpv 脚本与扩展均以当前系统用户权限运行（无系统沙箱）。以上能力由静态扫描自动审计生成，全部包均受 Ed25519 官方数字签名与 SHA-256 完整性校验保护。',
        catalogTitle: '全部插件与滤镜',
        catalogShowing: '共 {n} 款',
        search: '搜索插件、字幕、弹幕、界面...',
        all: '全部', ui: '现代界面', extension: '增强功能', script: '实用脚本', shader: '画质滤镜', font: '字体包',
        ready: '立即可装', pending: '规划中',
        installBtn: '在 mpvhub 中安装', installPackBtn: '安装此套装',
        upstream: '项目主页 ↗', includes: '包含插件：',
        langSwitch: 'English',
        themeAuto: '主题：自动', themeLight: '主题：浅色', themeDark: '主题：暗色',
        trustSummary: '全部插件与套装均受官方数字签名与本地完整性校验保护，安全可信。',
        trustToggle: '查看官方签名序号与有效期明细',
        registryRepo: '仓库源码 ↗',
        modalClose: '关闭',
        modalStep1Pkg: '已安装 mpvhub？打开桌面端「插件商店」，搜索「{name}」即可一键安装。',
        modalStep1Pack: '已安装 mpvhub？打开桌面端「插件商店 → 精选套装」，点击「{name}」即可一键应用。',
        modalStep2: '还没有 mpvhub？下载轻量桌面应用，无需手改配置，直接管理原版 mpv。',
        modalCopyName: '复制名称', modalCopied: '已复制',
        modalCliToggle: '终端用户命令行安装 (CLI)',
        byAuthor: '作者：{ns}',
        modalLicense: '开源许可',
        modalWinNote: 'Windows 提示：未签名开源包首次打开如遇 SmartScreen 拦截，可核对 SHA256SUMS.txt 后点「更多信息 → 仍要运行」。',
        modalMacNote: 'macOS Beta 提示：浏览器下载后首次运行请先执行 `xattr -dr com.apple.quarantine /path/to/mpvhub`。',
        previewToggle: '展开查看桌面控制中心与手机遥控实机截图',
        shotStore: '桌面端插件商店与精选开箱套装',
        shotMpvconf: '可视化 mpv.conf 调参与 Diff 校验（深色）',
        shotCompanion: '手机扫码副屏遥控器（局域网 Wi-Fi）',
        copy: '复制', copied: '已复制',
        emptySearch: '没有找到匹配的插件，换个关键词或分类试试吧。',
      },
    };

    let locale = (navigator.language || '').toLowerCase().startsWith('zh') ? 'zh-CN' : 'en';
    let themePref = 'auto';
    try {
      const savedTheme = localStorage.getItem('mpvhub_site_theme');
      if (savedTheme === 'auto' || savedTheme === 'light' || savedTheme === 'dark') themePref = savedTheme;
      const savedLocale = localStorage.getItem('mpvhub_site_locale');
      if (savedLocale === 'en' || savedLocale === 'zh-CN') locale = savedLocale;
    } catch {}

    let catalog = null;
    let activeCat = 'all';
    let query = '';
    let recipesExpanded = false;
    let modalItem = null;
    let lastTriggerEl = null;

    function detectOSKey() {
      const ua = (navigator.userAgent || '').toLowerCase();
      if (ua.includes('android') || ua.includes('iphone') || ua.includes('ipad') || ua.includes('ipod')) return '';
      if (ua.includes('win')) return 'windows';
      if (ua.includes('mac')) return 'darwin';
      return 'linux';
    }

    function detectOSLabel() {
      const ua = (navigator.userAgent || '').toLowerCase();
      if (ua.includes('android') || ua.includes('iphone') || ua.includes('ipad') || ua.includes('ipod')) return '';
      if (ua.includes('win')) return 'Windows';
      if (ua.includes('mac')) return 'macOS';
      if (ua.includes('linux')) return 'Linux';
      return '';
    }

    function applyTheme() {
      const root = document.documentElement;
      if (themePref === 'auto') {
        delete root.dataset.theme;
      } else {
        root.dataset.theme = themePref;
      }
    }
    applyTheme();

    const el = (tag, cls, text) => {
      const node = document.createElement(tag);
      if (cls) node.className = cls;
      if (text !== undefined) node.textContent = text;
      return node;
    };
    const t = (k, vars) => {
      let s = (I18N[locale] && I18N[locale][k]) || I18N.en[k] || k;
      if (vars) {
        Object.keys(vars).forEach((vk) => { s = s.replaceAll('{' + vk + '}', String(vars[vk])); });
      }
      return s;
    };
    const locField = (fallback, l10n, field) => {
      if (locale === 'en') return fallback;
      return (l10n && l10n[locale] && l10n[locale][field]) || fallback;
    };

    function moodClass(id) {
      if (id.includes('anime')) return 'mood-anime';
      if (id.includes('cinema') || id.includes('hdr')) return 'mood-cinema';
      if (id.includes('laptop') || id.includes('eco')) return 'mood-laptop';
      if (id.includes('minimal') || id.includes('modern')) return 'mood-minimal';
      if (id.includes('language')) return 'mood-language';
      if (id.includes('bedtime') || id.includes('cozy')) return 'mood-bedtime';
      return 'mood-essentials';
    }

    function copyText(text, btn, defaultLabel, doneLabel) {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(() => {
          btn.textContent = doneLabel;
          setTimeout(() => { btn.textContent = defaultLabel; }, 1500);
        }).catch(() => {});
      }
    }

    function closeModal() {
      modalItem = null;
      const host = document.getElementById('modalHost');
      host.replaceChildren();
      if (lastTriggerEl && lastTriggerEl.isConnected && typeof lastTriggerEl.focus === 'function') {
        lastTriggerEl.focus();
      }
      lastTriggerEl = null;
    }

    function formatBytes(n) {
      if (!n || n <= 0) return '';
      if (n < 1024) return n + ' B';
      if (n < 1024 * 1024) return (n / 1024).toFixed(1) + ' KB';
      return (n / (1024 * 1024)).toFixed(2) + ' MB';
    }

    function renderModal(pkgById, shouldFocus) {
      const host = document.getElementById('modalHost');
      host.replaceChildren();
      if (!modalItem) return;

      const backdrop = el('div', 'modal-backdrop');
      backdrop.onclick = (e) => { if (e.target === backdrop) closeModal(); };

      if (modalItem.kind === 'screenshot') {
        const card = el('div', 'card modal-card wide stack');
        card.setAttribute('role', 'dialog');
        card.setAttribute('aria-modal', 'true');
        card.setAttribute('aria-labelledby', 'modalTitle');
        card.style.gap = '12px';
        const head = el('div', 'row between');
        const titleEl = el('strong', '', modalItem.title);
        titleEl.id = 'modalTitle';
        const closeBtn = el('button', 'ghost small', t('modalClose'));
        closeBtn.type = 'button';
        closeBtn.onclick = () => closeModal();
        head.append(titleEl, closeBtn);
        const img = document.createElement('img');
        img.className = 'shot-zoom-img';
        img.src = modalItem.src;
        img.alt = modalItem.title;
        card.append(head, img);
        backdrop.append(card);
        host.append(backdrop);
        if (shouldFocus) closeBtn.focus();
        return;
      }

      const card = el('div', modalItem.mood ? 'card modal-card has-ribbon stack' : 'card modal-card stack');
      card.setAttribute('role', 'dialog');
      card.setAttribute('aria-modal', 'true');
      card.setAttribute('aria-labelledby', 'modalTitle');
      card.style.gap = '14px';

      if (modalItem.mood) {
        card.append(el('div', 'ribbon ' + modalItem.mood));
      }

      const head = el('div', 'row between');
      const titleEl = el('strong', '', modalItem.title);
      titleEl.id = 'modalTitle';
      titleEl.style.fontSize = '16px';
      head.append(titleEl);
      const closeBtn = el('button', 'ghost small', t('modalClose'));
      closeBtn.type = 'button';
      closeBtn.onclick = () => closeModal();
      head.append(closeBtn);
      card.append(head);

      if (modalItem.kind === 'package') {
        const metaRow = el('div', 'row small');
        metaRow.style.gap = '8px';
        if (modalItem.pkgId) {
          const ns = String(modalItem.pkgId).split('/')[0];
          metaRow.append(el('span', 'muted', t('byAuthor', { ns })));
        }
        if (modalItem.license) {
          metaRow.append(el('span', 'badge', t('modalLicense') + ': ' + modalItem.license));
        }
        if (modalItem.sizeBytes > 0) {
          metaRow.append(el('span', 'badge', formatBytes(modalItem.sizeBytes)));
        }
        if (modalItem.homepage && /^https?:\\/\\//i.test(modalItem.homepage)) {
          const up = el('a', 'small', t('upstream'));
          up.href = modalItem.homepage;
          up.target = '_blank';
          up.rel = 'noopener noreferrer';
          metaRow.append(up);
        }
        if (metaRow.childNodes.length > 0) card.append(metaRow);
      }

      if (modalItem.desc) {
        card.append(el('div', 'small muted', modalItem.desc));
      }

      const CAP_LABEL_KEYS = {
        'native-binary': 'capNativeBinary',
        subprocess: 'capSubprocess',
        network: 'capNetwork',
        'fs-write': 'capFsWrite',
        'dynamic-code': 'capDynamicCode',
      };

      if (modalItem.kind === 'package' && (modalItem.shaderPresets || []).length > 0) {
        const spWrap = el('div', 'stack');
        spWrap.style.gap = '6px';
        spWrap.append(el('span', 'small muted', t('modalShaderPresets')));
        const pills = el('div', 'row');
        pills.style.gap = '6px';
        modalItem.shaderPresets.forEach((pr) => {
          const lbl = locField(pr.label || pr.id, pr.l10n, 'label');
          pills.append(el('span', pr.default ? 'badge accent' : 'badge', lbl));
        });
        spWrap.append(pills);
        card.append(spWrap);
      }

      if (modalItem.kind === 'recipe' && (modalItem.packages || []).length > 0) {
        const incWrap = el('div', 'stack');
        incWrap.style.gap = '6px';
        incWrap.append(el('span', 'small muted', t('includes')));
        const pills = el('div', 'row');
        pills.style.gap = '6px';
        modalItem.packages.forEach((pid) => {
          const pm = pkgById && pkgById[pid];
          const label = pm ? locField(pm.name, pm.l10n, 'name') : pid;
          const presetId = modalItem.recipeShaderPresets && modalItem.recipeShaderPresets[pid];
          pills.append(el('span', 'badge', presetId ? label + ' · ' + presetId : label));
        });
        incWrap.append(pills);
        card.append(incWrap);

        const mpvOpts = modalItem.mpvOpts || [];
        const scriptOpts = modalItem.scriptOpts || [];
        const totalOpts = mpvOpts.length + scriptOpts.length;
        if (totalOpts > 0) {
          const optDet = el('details');
          optDet.append(el('summary', '', t('modalOptsToggle', { n: totalOpts })));
          const optWrap = el('div', 'stack');
          optWrap.style.gap = '8px';
          optWrap.style.marginTop = '8px';
          if (mpvOpts.length > 0) {
            const mpvSec = el('div');
            mpvSec.append(el('div', 'small muted', t('modalMpvOpts')));
            const box = el('div', 'modal-opts');
            mpvOpts.forEach(([k, v]) => { box.append(el('div', '', k + '=' + v)); });
            mpvSec.append(box);
            optWrap.append(mpvSec);
          }
          if (scriptOpts.length > 0) {
            const scSec = el('div');
            scSec.append(el('div', 'small muted', t('modalScriptOpts')));
            const box = el('div', 'modal-opts');
            scriptOpts.forEach((entry) => {
              const pm = pkgById && pkgById[entry.pkgId];
              const pName = pm ? locField(pm.name, pm.l10n, 'name') : entry.pkgId;
              box.append(el('div', '', pName + ': ' + entry.key + '=' + entry.val));
            });
            scSec.append(box);
            optWrap.append(scSec);
          }
          optDet.append(optWrap);
          card.append(optDet);
        }
      }

      const caps = modalItem.capabilities || [];
      const capWrap = el('div', 'stack');
      capWrap.style.gap = '6px';
      capWrap.append(el('span', 'small muted', t('modalCapabilities')));
      const capRow = el('div', 'row');
      capRow.style.gap = '6px';
      if (caps.length > 0) {
        caps.forEach((c) => {
          const key = CAP_LABEL_KEYS[c];
          capRow.append(el('span', 'badge warn', key ? t(key) : c));
        });
      } else {
        capRow.append(el('span', 'badge ok', t('capNone')));
      }
      capWrap.append(capRow);
      card.append(capWrap);

      card.append(el('div', caps.length > 0 ? 'info-box' : 'ok-box', t('safetyDisclosure')));

      if (modalItem.provenance && modalItem.provenance.sourceRepo) {
        const provDet = el('details');
        provDet.append(el('summary', '', t('modalProvenanceToggle')));
        const provRow = el('div', 'row small');
        provRow.style.marginTop = '8px';
        provRow.style.gap = '8px';
        if (/^https:\\/\\//i.test(modalItem.provenance.sourceRepo)) {
          const a = el('a', '', modalItem.provenance.sourceRepo.replace(/^https:\\/\\//i, ''));
          a.href = modalItem.provenance.sourceRepo;
          a.target = '_blank';
          a.rel = 'noopener noreferrer';
          provRow.append(a);
        }
        if (modalItem.provenance.sourceCommit) {
          provRow.append(el('span', 'badge', modalItem.provenance.sourceCommit.slice(0, 10)));
        }
        if (modalItem.provenance.builtBy) {
          provRow.append(el('span', 'badge', modalItem.provenance.builtBy));
        }
        provDet.append(provRow);
        card.append(provDet);
      }

      const stepBox = el('div', 'card inset stack');
      stepBox.style.gap = '12px';
      stepBox.style.padding = '14px 16px';

      const s1 = el('div', 'row between');
      s1.style.flexWrap = 'nowrap';
      const s1Left = el('div', 'row small');
      s1Left.style.flexWrap = 'nowrap';
      s1Left.style.alignItems = 'flex-start';
      s1Left.append(
        el('span', 'step-dot', '1'),
        el('span', '', modalItem.kind === 'recipe'
          ? t('modalStep1Pack', { name: modalItem.title })
          : t('modalStep1Pkg', { name: modalItem.title }))
      );
      const copyNameBtn = el('button', 'small', t('modalCopyName'));
      copyNameBtn.type = 'button';
      copyNameBtn.onclick = () => copyText(modalItem.title, copyNameBtn, t('modalCopyName'), t('modalCopied'));
      s1.append(s1Left, copyNameBtn);

      const s2 = el('div', 'row between');
      s2.style.flexWrap = 'nowrap';
      const s2Left = el('div', 'row small');
      s2Left.style.flexWrap = 'nowrap';
      s2Left.style.alignItems = 'flex-start';
      s2Left.append(el('span', 'step-dot', '2'), el('span', '', t('modalStep2')));
      const osName = detectOSLabel();
      const dl = el('a', 'btn primary small', osName ? t('downloadCta', { os: osName }) : t('downloadGeneric'));
      dl.href = RELEASES_URL;
      dl.target = '_blank';
      dl.rel = 'noopener noreferrer';
      s2.append(s2Left, dl);

      stepBox.append(s1, s2);
      const osKeyNow = detectOSKey();
      if (osKeyNow === 'windows') {
        stepBox.append(el('div', 'small muted', t('modalWinNote')));
      } else if (osKeyNow === 'darwin') {
        stepBox.append(el('div', 'small muted', t('modalMacNote')));
      }
      card.append(stepBox);

      const det = el('details');
      det.append(el('summary', '', t('modalCliToggle')));
      const box = el('div', 'cmd-box');
      box.style.marginTop = '8px';
      box.append(el('span', 'cmd-code', modalItem.cli));
      const cp = el('button', 'small', t('copy'));
      cp.type = 'button';
      cp.onclick = () => copyText(modalItem.cli, cp, t('copy'), t('copied'));
      box.append(cp);
      det.append(box);
      card.append(det);

      backdrop.append(card);
      host.append(backdrop);
      if (shouldFocus) closeBtn.focus();
    }

    function render() {
      if (!catalog) return;
      document.documentElement.lang = locale;
      document.title = t('pageTitle');
      document.getElementById('heroTitle').textContent = t('heroTitle');
      document.getElementById('heroSub').textContent = t('heroSub');
      document.getElementById('langBtn').textContent = t('langSwitch');
      document.getElementById('themeBtn').textContent =
        themePref === 'light' ? t('themeLight') : themePref === 'dark' ? t('themeDark') : t('themeAuto');

      const osName = detectOSLabel();
      document.getElementById('downloadCta').textContent = osName ? t('downloadCta', { os: osName }) : t('downloadGeneric');

      const packages = catalog.packages || [];
      const recipes = catalog.recipes || [];
      const pkgById = {};
      packages.forEach((p) => { pkgById[p.id] = p; });
      const readyCount = packages.filter((p) => (p.artifacts || []).length > 0).length;

      const heroStats = document.getElementById('heroStats');
      heroStats.replaceChildren(
        el('span', 'badge ok', t('statSigned')),
        el('span', 'badge accent', t('statReady', { n: readyCount })),
        el('span', 'badge', t('statPacks', { n: recipes.length }))
      );

      document.getElementById('previewToggle').textContent = t('previewToggle');
      const shotBase = 'https://cdn.jsdelivr.net/gh/BeingNoAbility/mpvhub@main/docs/assets/';
      const shots = [
        { src: shotBase + (locale === 'zh-CN' ? 'studio-store-zh.png' : 'studio-store-en.png'), label: t('shotStore') },
        { src: shotBase + 'studio-mpvconf-dark.png', label: t('shotMpvconf') },
        { src: shotBase + 'companion-remote.png', label: t('shotCompanion') },
      ];
      const shotStrip = document.getElementById('shotStrip');
      shotStrip.replaceChildren();
      shots.forEach((sh) => {
        const btn = el('button', 'shot-card');
        btn.type = 'button';
        const img = document.createElement('img');
        img.src = sh.src;
        img.alt = sh.label;
        img.loading = 'lazy';
        btn.append(img, el('span', '', sh.label));
        btn.onclick = () => {
          lastTriggerEl = btn;
          modalItem = { kind: 'screenshot', title: sh.label, src: sh.src };
          renderModal(pkgById, true);
        };
        shotStrip.append(btn);
      });

      // 1. Featured Starter Packs Section (compact single-row strip + click-to-expand modal)
      const q = query.trim().toLowerCase();
      const sortedRecipes = [...recipes].sort((a, b) => {
        const oA = Object.prototype.hasOwnProperty.call(RECIPE_ORDER, a.id) ? RECIPE_ORDER[a.id] : 99;
        const oB = Object.prototype.hasOwnProperty.call(RECIPE_ORDER, b.id) ? RECIPE_ORDER[b.id] : 99;
        if (oA !== oB) return oA - oB;
        return a.id.localeCompare(b.id);
      });
      const recipesSection = document.getElementById('recipesSection');
      recipesSection.hidden = Boolean(q) || sortedRecipes.length === 0;
      document.getElementById('recipesTitle').textContent = t('recipesTitle');
      document.getElementById('recipesHint').textContent = t('recipesHint');
      const toggleBtn = document.getElementById('recipesToggle');
      toggleBtn.hidden = sortedRecipes.length <= 4;
      toggleBtn.textContent = recipesExpanded ? t('recipesCollapse') : t('recipesExpand', { n: sortedRecipes.length });
      toggleBtn.setAttribute('aria-expanded', recipesExpanded ? 'true' : 'false');

      const rGrid = document.getElementById('recipesGrid');
      rGrid.className = recipesExpanded ? 'recipe-grid' : 'recipe-grid collapsed';
      rGrid.replaceChildren();
      const osKey = detectOSKey();
      sortedRecipes.forEach((r) => {
        const card = el('button', 'recipe-mini');
        card.type = 'button';
        const mood = moodClass(r.id);
        card.append(el('div', 'ribbon ' + mood));

        const rName = locField(r.name, r.l10n, 'name');
        const rDesc = locField(r.description, r.l10n, 'description');
        const rPkgs = r.packages || [];
        const packCapSet = new Set();
        rPkgs.forEach((pid) => {
          const pm = pkgById[pid];
          if (pm) (pm.capabilities || []).forEach((c) => packCapSet.add(c));
        });
        const packCaps = [...packCapSet].sort();

        const head = el('div', 'recipe-mini-head');
        head.append(
          el('span', 'recipe-mini-title', rName),
          el('span', 'badge recipe-mini-count', t('packPkgCount', { n: rPkgs.length }))
        );
        const descEl = el('span', 'recipe-mini-desc', rDesc);
        card.append(head, descEl);

        const mergedMpvOpts = Object.entries({ ...(r.options || {}), ...((r.osOptions && r.osOptions[osKey]) || {}) });
        const scriptOpts = [];
        const scDefaults = r.scriptOptsDefaults || {};
        Object.keys(scDefaults).sort().forEach((pid) => {
          const kv = scDefaults[pid] || {};
          Object.keys(kv).sort().forEach((k) => {
            scriptOpts.push({ pkgId: pid, key: k, val: kv[k] });
          });
        });

        card.onclick = () => {
          lastTriggerEl = card;
          modalItem = {
            kind: 'recipe',
            mood,
            title: rName,
            desc: rDesc,
            packages: rPkgs,
            recipeShaderPresets: r.shaderPresets || {},
            mpvOpts: mergedMpvOpts,
            scriptOpts,
            cli: 'mpvhub install --recipe=' + r.id,
            capabilities: packCaps,
          };
          renderModal(pkgById, true);
        };
        rGrid.append(card);
      });

      // 2. Full Plugin Catalog Section (consumer-first category sorting)
      document.getElementById('catalogTitle').textContent = t('catalogTitle');
      const searchEl = document.getElementById('search');
      searchEl.placeholder = t('search');

      const catRow = document.getElementById('catRow');
      catRow.replaceChildren();
      ['all', 'ui', 'extension', 'script', 'shader', 'font'].forEach((c) => {
        if (c !== 'all' && !packages.some((p) => p.category === c)) return;
        const b = el('button', activeCat === c ? 'primary pill' : 'ghost pill', t(c));
        b.type = 'button';
        b.onclick = () => { activeCat = c; render(); };
        catRow.append(b);
      });

      const pkgs = [...packages]
        .filter((p) => {
          if (activeCat !== 'all' && p.category !== activeCat) return false;
          if (!q) return true;
          const hay = (p.id + ' ' + p.name + ' ' + locField(p.name, p.l10n, 'name') + ' ' + p.summary + ' ' + locField(p.summary, p.l10n, 'summary')).toLowerCase();
          return hay.includes(q);
        })
        .sort((a, b) => {
          const avA = (a.artifacts || []).length > 0 ? 0 : 1;
          const avB = (b.artifacts || []).length > 0 ? 0 : 1;
          if (avA !== avB) return avA - avB;
          const cA = CAT_ORDER[a.category] ?? 5;
          const cB = CAT_ORDER[b.category] ?? 5;
          if (cA !== cB) return cA - cB;
          const oscA = (a.provides || []).includes('slot:osc') ? 0 : ((a.id || '').startsWith('mpvhub/') ? 1 : 2);
          const oscB = (b.provides || []).includes('slot:osc') ? 0 : ((b.id || '').startsWith('mpvhub/') ? 1 : 2);
          if (oscA !== oscB) return oscA - oscB;
          return a.id.localeCompare(b.id);
        });

      document.getElementById('catalogCount').textContent = t('catalogShowing', { n: pkgs.length });
      const grid = document.getElementById('grid');
      grid.replaceChildren();

      if (pkgs.length === 0) {
        grid.append(el('div', 'card muted small', t('emptySearch')));
      } else {
        pkgs.forEach((p) => {
          const hasArt = (p.artifacts || []).length > 0;
          const pName = locField(p.name, p.l10n, 'name');
          const pSum = locField(p.summary, p.l10n, 'summary');
          const pCaps = p.capabilities || [];

          const card = el('article', 'card interactive stack');
          card.style.justifyContent = 'space-between';
          card.style.gap = '12px';

          const top = el('div', 'stack');
          top.style.gap = '8px';

          const head = el('div', 'row between');
          head.style.flexWrap = 'nowrap';
          head.style.alignItems = 'flex-start';
          const left = el('div', 'row');
          left.style.flexWrap = 'nowrap';
          left.style.minWidth = '0';
          const ns = String(p.id || '').split('/')[0];
          const titleStack = el('div', 'stack');
          titleStack.style.gap = '2px';
          titleStack.style.minWidth = '0';
          titleStack.append(el('strong', '', pName));
          if (ns) titleStack.append(el('span', 'small muted', t('byAuthor', { ns })));
          left.append(
            el('span', 'cat-dot ' + (p.category || 'script'), CAT_GLYPH[p.category] || 'PL'),
            titleStack
          );
          head.append(left, el('span', 'small muted', 'v' + p.version));
          top.append(head, el('div', 'small muted', pSum));

          const foot = el('div', 'row between');
          foot.style.paddingTop = '10px';
          foot.style.borderTop = '1px solid var(--border)';
          const fLeft = el('div', 'row');
          fLeft.style.gap = '8px';
          fLeft.append(el('span', hasArt ? 'badge ok' : 'badge', hasArt ? t('ready') : t('pending')));
          if (p.license) {
            fLeft.append(el('span', 'badge', p.license));
          }
          if (p.homepage && /^https?:\\/\\//i.test(p.homepage)) {
            const link = el('a', 'small', t('upstream'));
            link.href = p.homepage;
            link.target = '_blank';
            link.rel = 'noopener noreferrer';
            fLeft.append(link);
          }
          foot.append(fLeft);

          if (hasArt) {
            const osMatch = (p.artifacts || []).find((a) => a.os === osKey || a.os === 'any') || p.artifacts[0];
            const inst = el('button', 'primary small', t('installBtn'));
            inst.type = 'button';
            inst.onclick = () => {
              lastTriggerEl = inst;
              modalItem = {
                kind: 'package',
                pkgId: p.id,
                title: pName,
                desc: pSum,
                license: p.license || '',
                homepage: p.homepage || '',
                sizeBytes: (osMatch && osMatch.size) || 0,
                cli: 'mpvhub install ' + p.id,
                capabilities: pCaps,
                shaderPresets: p.shaderPresets || [],
                provenance: p.provenance || null,
              };
              renderModal(pkgById, true);
            };
            foot.append(inst);
          }

          card.append(top, foot);
          grid.append(card);
        });
      }

      // 3. Footer Cryptographic Trust Details (tucked away cleanly)
      document.getElementById('trustSummary').textContent = t('trustSummary');
      document.getElementById('trustToggle').textContent = t('trustToggle');
      document.getElementById('registryRepoLink').textContent = t('registryRepo');
      const sig = catalog.signature || {};
      const trustMeta = document.getElementById('trustMeta');
      trustMeta.replaceChildren(
        el('span', 'badge ok', 'Ed25519 · Serial #' + (catalog.serial || sig.serial || 1)),
        el('span', 'badge', 'Key: ' + ((sig.keyIds || []).join(', ') || 'official'))
      );
      if (sig.expiresAt) {
        trustMeta.append(el('span', 'badge', 'Valid until ' + new Date(sig.expiresAt * 1000).toISOString().slice(0, 10)));
      }

      renderModal(pkgById);
    }

    document.getElementById('langBtn').onclick = () => {
      locale = locale === 'zh-CN' ? 'en' : 'zh-CN';
      try { localStorage.setItem('mpvhub_site_locale', locale); } catch {}
      render();
    };
    document.getElementById('themeBtn').onclick = () => {
      const order = ['auto', 'light', 'dark'];
      themePref = order[(order.indexOf(themePref) + 1) % order.length];
      try { localStorage.setItem('mpvhub_site_theme', themePref); } catch {}
      applyTheme();
      render();
    };
    document.getElementById('recipesToggle').onclick = () => {
      recipesExpanded = !recipesExpanded;
      render();
    };
    document.getElementById('search').oninput = (e) => {
      query = e.target.value || '';
      render();
    };
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && modalItem) {
        closeModal();
      }
    });
    fetch('./v1/catalog.json', { cache: 'no-store' })
      .then((r) => r.json())
      .then((data) => { catalog = data; render(); })
      .catch((e) => { document.getElementById('grid').textContent = 'Failed to load v1/catalog.json: ' + e; });
  </script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="Generate static public mpvhub Registry Explorer pages")
    ap.add_argument("--index-gz", required=True, help="Path to signed v1/index.v1.json.gz")
    ap.add_argument("--sig-json", default="", help="Optional path to v1/index.v1.sig.json")
    ap.add_argument("--out-dir", required=True, help="Output pages root directory (e.g. dist/pages)")
    args = ap.parse_args()

    idx = json.loads(gzip.decompress(open(args.index_gz, "rb").read()).decode("utf-8"))
    sig = {}
    if args.sig_json and os.path.isfile(args.sig_json):
        sig = json.load(open(args.sig_json, encoding="utf-8"))

    catalog_doc = {
        "formatVersion": idx.get("formatVersion", 1),
        "serial": idx.get("serial", 1),
        "generatedAt": idx.get("generatedAt", 0),
        "signature": {
            "serial": sig.get("serial"),
            "generatedAt": sig.get("generatedAt"),
            "expiresAt": sig.get("expiresAt"),
            "keyIds": [s.get("keyId") for s in sig.get("signatures", []) if s.get("keyId")],
        },
        "packages": idx.get("packages", []),
        "recipes": idx.get("recipes", []),
    }

    os.makedirs(os.path.join(args.out_dir, "v1"), exist_ok=True)
    with open(os.path.join(args.out_dir, "v1", "catalog.json"), "w", encoding="utf-8") as fh:
        json.dump(catalog_doc, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(args.out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(HTML_TEMPLATE)
    with open(os.path.join(args.out_dir, ".nojekyll"), "w", encoding="utf-8") as fh:
        fh.write("")
    print(f"OK: generated static registry site ({len(catalog_doc['packages'])} packages, {len(catalog_doc['recipes'])} recipes) -> {args.out_dir}")


if __name__ == "__main__":
    main()
