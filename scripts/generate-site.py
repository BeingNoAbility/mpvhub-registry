#!/usr/bin/env python3
"""Generate the static read-only public mpvhub Registry Explorer website (M3 #5)
into dist/pages/index.html + dist/pages/v1/catalog.json.

Zero external JS/CSS frameworks, zero innerHTML (strict DOM textContent XSS-safe),
bilingual EN / 简体中文 switcher, live search, category filters, and recipe preview.
"""
import argparse
import gzip
import json
import os


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>mpvhub Official Registry</title>
  <style>
    :root {
      --bg: #0b0e15; --panel: #141925; --inset: #0f131d; --border: rgba(148,163,184,0.16);
      --text: #edf1f8; --muted: #93a1b8; --accent: #5aa9ff; --ok: #3cd070; --warn: #f5b942; --err: #ff6b6b;
    }
    * { box-sizing: border-box; }
    body { margin: 0; background: var(--bg); color: var(--text); font: 14px/1.55 system-ui, -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei UI", sans-serif; }
    .wrap { max-width: 1120px; margin: 0 auto; padding: 28px 20px 64px; }
    .card { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 18px; }
    .row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    .between { justify-content: space-between; }
    .stack { display: flex; flex-direction: column; gap: 14px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 12px; }
    .muted { color: var(--muted); }
    .small { font-size: 12px; }
    .badge { display: inline-flex; align-items: center; padding: 2px 8px; border-radius: 999px; font-size: 11.5px; background: rgba(148,163,184,0.1); border: 1px solid var(--border); color: var(--muted); }
    .badge.ok { color: #6ee79c; background: rgba(60,208,112,0.1); border-color: rgba(60,208,112,0.28); }
    .badge.warn { color: #f8ca68; background: rgba(245,185,66,0.1); border-color: rgba(245,185,66,0.28); }
    .badge.err { color: #ff9494; background: rgba(255,107,107,0.1); border-color: rgba(255,107,107,0.28); }
    .badge.accent { color: #8bc4ff; background: rgba(90,169,255,0.13); border-color: rgba(90,169,255,0.28); }
    button { cursor: pointer; font: inherit; color: var(--text); background: #1a2130; border: 1px solid rgba(148,163,184,0.24); border-radius: 8px; padding: 6px 12px; }
    button.primary { background: var(--accent); color: #07101f; border-color: transparent; font-weight: 600; }
    input[type="search"] { background: var(--inset); border: 1px solid rgba(148,163,184,0.24); border-radius: 8px; padding: 7px 12px; color: var(--text); font: inherit; width: 260px; max-width: 100%; }
    code { background: var(--inset); border: 1px solid var(--border); border-radius: 6px; padding: 2px 6px; font-size: 12px; }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .cmd-box { display: flex; align-items: center; justify-content: space-between; gap: 8px; background: var(--inset); border: 1px solid var(--border); border-radius: 8px; padding: 6px 10px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; overflow-x: auto; }
  </style>
</head>
<body>
  <div class="wrap stack" id="app">
    <header class="card stack">
      <div class="row between">
        <div>
          <h1 style="margin:0 0 4px;font-size:22px">mpvhub Official Registry</h1>
          <div class="small muted" id="subtitle"></div>
        </div>
        <div class="row">
          <a href="https://github.com/BeingNoAbility/mpvhub" target="_blank" rel="noopener noreferrer">mpvhub App ↗</a>
          <a href="https://github.com/BeingNoAbility/mpvhub-registry" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
          <button id="langBtn" type="button">简体中文</button>
        </div>
      </div>
      <div class="row" id="trustRow"></div>
    </header>

    <div class="card row between">
      <div class="row" id="tabs"></div>
      <input id="search" type="search" />
    </div>

    <div class="row" id="catRow"></div>
    <main class="grid" id="grid"></main>
  </div>

  <script>
    const I18N = {
      en: {
        subtitle: 'Ed25519-signed plugin, shader & starter recipe marketplace for upstream mpv',
        tabCatalog: 'Catalog', tabRecipes: 'Starter Recipes',
        search: 'Search plugins, shaders, slots...',
        all: 'All', ui: 'UI / OSC', extension: 'L3 Extensions', script: 'Scripts', shader: 'Shaders', font: 'Fonts',
        ready: 'Installable', pending: 'Catalog Only', copy: 'Copy', copied: 'Copied',
        upstream: 'Upstream ↗', includes: 'Includes: ',
        langSwitch: '简体中文',
      },
      'zh-CN': {
        subtitle: '面向原版 mpv 的 Ed25519 签名插件、着色器与一键开箱配方市场',
        tabCatalog: '插件目录', tabRecipes: '开箱配方',
        search: '搜索插件、着色器、槽位...',
        all: '全部', ui: '现代界面', extension: 'L3 扩展', script: '体验脚本', shader: '画质着色器', font: '字体包',
        ready: '已上架可装', pending: '待上架', copy: '复制', copied: '已复制',
        upstream: '上游主页 ↗', includes: '包含插件：',
        langSwitch: 'English',
      },
    };
    let locale = (navigator.language || '').toLowerCase().startsWith('zh') ? 'zh-CN' : 'en';
    let catalog = null;
    let activeTab = 'catalog';
    let activeCat = 'all';
    let query = '';

    const el = (tag, cls, text) => {
      const node = document.createElement(tag);
      if (cls) node.className = cls;
      if (text !== undefined) node.textContent = text;
      return node;
    };
    const t = (k) => (I18N[locale] && I18N[locale][k]) || I18N.en[k] || k;
    const locField = (fallback, l10n, field) => (l10n && l10n[locale] && l10n[locale][field]) || fallback;

    function copyText(text, btn) {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(() => {
          btn.textContent = t('copied');
          setTimeout(() => { btn.textContent = t('copy'); }, 1500);
        }).catch(() => {});
      }
    }

    function render() {
      if (!catalog) return;
      document.getElementById('subtitle').textContent = t('subtitle');
      document.getElementById('langBtn').textContent = t('langSwitch');
      const searchEl = document.getElementById('search');
      searchEl.placeholder = t('search');

      const trustRow = document.getElementById('trustRow');
      trustRow.replaceChildren();
      const sig = catalog.signature || {};
      const readyCount = (catalog.packages || []).filter((p) => (p.artifacts || []).length > 0).length;
      trustRow.append(
        el('span', 'badge ok', `Ed25519 · #${catalog.serial || sig.serial || 1}`),
        el('span', 'badge accent', `${readyCount} / ${(catalog.packages || []).length} ${t('ready')}`),
        el('span', 'badge', `${(catalog.recipes || []).length} ${t('tabRecipes')}`)
      );
      if (sig.expiresAt) {
        trustRow.append(el('span', 'badge', `TTL -> ${new Date(sig.expiresAt * 1000).toISOString().slice(0, 10)}`));
      }

      const tabsEl = document.getElementById('tabs');
      tabsEl.replaceChildren();
      [['catalog', `${t('tabCatalog')} (${(catalog.packages || []).length})`], ['recipes', `${t('tabRecipes')} (${(catalog.recipes || []).length})`]].forEach(([id, label]) => {
        const b = el('button', activeTab === id ? 'primary' : '', label);
        b.type = 'button';
        b.onclick = () => { activeTab = id; render(); };
        tabsEl.append(b);
      });

      const catRow = document.getElementById('catRow');
      catRow.replaceChildren();
      if (activeTab === 'catalog') {
        ['all', 'ui', 'extension', 'script', 'shader', 'font'].forEach((c) => {
          const b = el('button', activeCat === c ? 'primary' : '', t(c));
          b.type = 'button';
          b.onclick = () => { activeCat = c; render(); };
          catRow.append(b);
        });
      }

      const grid = document.getElementById('grid');
      grid.replaceChildren();
      const q = query.trim().toLowerCase();

      if (activeTab === 'catalog') {
        const pkgs = [...(catalog.packages || [])]
          .filter((p) => {
            if (activeCat !== 'all' && p.category !== activeCat) return false;
            if (!q) return true;
            const hay = `${p.id} ${p.name} ${locField(p.name, p.l10n, 'name')} ${p.summary} ${locField(p.summary, p.l10n, 'summary')} ${(p.provides || []).join(' ')}`.toLowerCase();
            return hay.includes(q);
          })
          .sort((a, b) => ((b.artifacts || []).length > 0 ? 1 : 0) - ((a.artifacts || []).length > 0 ? 1 : 0));

        pkgs.forEach((p) => {
          const card = el('article', 'card stack');
          card.style.justifyContent = 'space-between';
          const top = el('div', 'stack');
          top.style.gap = '6px';
          const head = el('div', 'row between');
          head.append(el('strong', '', locField(p.name, p.l10n, 'name')), el('span', 'small muted', `v${p.version}`));
          const meta = el('div', 'small muted');
          meta.append(el('code', '', p.id));
          if (p.license) meta.append(document.createTextNode(` · ${p.license}`));
          const sum = el('div', 'small', locField(p.summary, p.l10n, 'summary'));
          const badges = el('div', 'row');
          const hasArt = (p.artifacts || []).length > 0;
          badges.append(el('span', hasArt ? 'badge ok' : 'badge', hasArt ? t('ready') : t('pending')));
          (p.riskBadges || []).forEach((rb) => {
            if (rb !== 'pure-script') badges.append(el('span', rb === 'native-binary' ? 'badge err' : 'badge warn', rb));
          });
          (p.provides || []).forEach((s) => badges.append(el('span', 'badge accent', s)));
          top.append(head, meta, sum, badges);

          const foot = el('div', 'stack');
          foot.style.gap = '8px';
          if (hasArt) {
            const cmd = `mpvhub install ${p.id}`;
            const box = el('div', 'cmd-box');
            box.append(el('span', '', cmd));
            const cp = el('button', 'small', t('copy'));
            cp.type = 'button';
            cp.onclick = () => copyText(cmd, cp);
            box.append(cp);
            foot.append(box);
          }
          if (p.homepage && /^https?:\/\//i.test(p.homepage)) {
            const link = el('a', 'small', t('upstream'));
            link.href = p.homepage;
            link.target = '_blank';
            link.rel = 'noopener noreferrer';
            foot.append(link);
          }
          card.append(top, foot);
          grid.append(card);
        });
      } else {
        (catalog.recipes || []).forEach((r) => {
          const card = el('article', 'card stack');
          const head = el('div', 'row between');
          head.append(el('strong', '', locField(r.name, r.l10n, 'name')), el('code', '', r.id));
          const desc = el('div', 'small muted', locField(r.description, r.l10n, 'description'));
          const inc = el('div', 'row');
          inc.append(el('span', 'small muted', t('includes')));
          (r.packages || []).forEach((pid) => inc.append(el('span', 'badge accent', pid)));
          const cmd = `mpvhub install --recipe=${r.id}`;
          const box = el('div', 'cmd-box');
          box.append(el('span', '', cmd));
          const cp = el('button', 'small', t('copy'));
          cp.type = 'button';
          cp.onclick = () => copyText(cmd, cp);
          box.append(cp);
          card.append(head, desc, inc, box);
          grid.append(card);
        });
      }
    }

    document.getElementById('langBtn').onclick = () => {
      locale = locale === 'zh-CN' ? 'en' : 'zh-CN';
      render();
    };
    document.getElementById('search').oninput = (e) => {
      query = e.target.value || '';
      render();
    };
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
