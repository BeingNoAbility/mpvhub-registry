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

let themePref = 'auto';
try {
  const savedTheme = localStorage.getItem('mpvhub_site_theme');
  if (savedTheme === 'auto' || savedTheme === 'light' || savedTheme === 'dark') themePref = savedTheme;
} catch {}

let catalog = null;
let activeCat = 'all';
let query = '';
let recipesExpanded = false;

function applyTheme() {
  const root = document.documentElement;
  if (themePref === 'auto') delete root.dataset.theme;
  else root.dataset.theme = themePref;
}
applyTheme();

function renderScreenshots(pkgById) {
  document.getElementById('previewToggle').textContent = t('previewToggle');
  const shotBase = 'https://cdn.jsdelivr.net/gh/BeingNoAbility/mpvhub@main/docs/assets/';
  const shots = [
    {
      src: `${shotBase}${locale === 'zh-CN' ? 'studio-store-zh.png' : 'studio-store-en.png'}`,
      label: t('shotStore'),
    },
    { src: `${shotBase}studio-mpvconf-dark.png`, label: t('shotMpvconf') },
    { src: `${shotBase}companion-remote.png`, label: t('shotCompanion') },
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
}

function renderRecipes(recipes, pkgById, osKey, q) {
  const sortedRecipes = [...recipes].sort((a, b) => {
    const oA = RECIPE_ORDER[a.id] ?? 99;
    const oB = RECIPE_ORDER[b.id] ?? 99;
    return oA !== oB ? oA - oB : a.id.localeCompare(b.id);
  });

  document.getElementById('recipesSection').hidden = Boolean(q) || sortedRecipes.length === 0;
  document.getElementById('recipesTitle').textContent = t('recipesTitle');
  document.getElementById('recipesHint').textContent = t('recipesHint');

  const toggleBtn = document.getElementById('recipesToggle');
  toggleBtn.hidden = sortedRecipes.length <= 4;
  toggleBtn.textContent = recipesExpanded
    ? t('recipesCollapse')
    : t('recipesExpand', { n: sortedRecipes.length });
  toggleBtn.setAttribute('aria-expanded', recipesExpanded ? 'true' : 'false');

  const rGrid = document.getElementById('recipesGrid');
  rGrid.className = recipesExpanded ? 'recipe-grid' : 'recipe-grid collapsed';
  rGrid.replaceChildren();

  sortedRecipes.forEach((r) => {
    const card = el('button', 'recipe-mini');
    card.type = 'button';
    const mood = moodClass(r.id);
    card.append(el('div', `ribbon ${mood}`));

    const rName = locField(r.name, r.l10n, 'name');
    const rDesc = locField(r.description, r.l10n, 'description');
    const rPkgs = r.packages || [];
    const packCapSet = new Set();
    rPkgs.forEach((pid) => {
      const pm = pkgById[pid];
      if (!pm) return;
      for (const c of pm.capabilities || []) {
        packCapSet.add(c);
      }
    });

    const head = el('div', 'recipe-mini-head');
    head.append(
      el('span', 'recipe-mini-title', rName),
      el('span', 'badge recipe-mini-count', t('packPkgCount', { n: rPkgs.length })),
    );
    card.append(head, el('span', 'recipe-mini-desc', rDesc));

    const mergedMpvOpts = Object.entries({ ...(r.options || {}), ...(r.osOptions?.[osKey] || {}) });
    const scriptOpts = [];
    const scDefaults = r.scriptOptsDefaults || {};
    Object.keys(scDefaults)
      .sort()
      .forEach((pid) => {
        const kv = scDefaults[pid] || {};
        Object.keys(kv)
          .sort()
          .forEach((k) => {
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
        cli: `mpvhub install --recipe=${r.id}`,
        capabilities: [...packCapSet].sort(),
      };
      renderModal(pkgById, true);
    };
    rGrid.append(card);
  });
}

function packageSlotRank(pkg) {
  if ((pkg.provides || []).includes('slot:osc')) return 0;
  return (pkg.id || '').startsWith('mpvhub/') ? 1 : 2;
}

function compareCatalogPackages(a, b) {
  const avA = (a.artifacts || []).length > 0 ? 0 : 1;
  const avB = (b.artifacts || []).length > 0 ? 0 : 1;
  if (avA !== avB) return avA - avB;
  const cA = CAT_ORDER[a.category] ?? 5;
  const cB = CAT_ORDER[b.category] ?? 5;
  if (cA !== cB) return cA - cB;
  const oscA = packageSlotRank(a);
  const oscB = packageSlotRank(b);
  return oscA !== oscB ? oscA - oscB : a.id.localeCompare(b.id);
}

function renderCatalog(packages, pkgById, osKey, q) {
  document.getElementById('catalogTitle').textContent = t('catalogTitle');
  document.getElementById('search').placeholder = t('search');

  const catRow = document.getElementById('catRow');
  catRow.replaceChildren();
  ['all', 'ui', 'extension', 'script', 'shader', 'font'].forEach((c) => {
    if (c !== 'all' && !packages.some((p) => p.category === c)) return;
    const b = el('button', activeCat === c ? 'primary pill' : 'ghost pill', t(c));
    b.type = 'button';
    b.onclick = () => {
      activeCat = c;
      render();
    };
    catRow.append(b);
  });

  const pkgs = [...packages]
    .filter((p) => {
      if (activeCat !== 'all' && p.category !== activeCat) return false;
      if (!q) return true;
      const hay = [
        p.id,
        p.name,
        locField(p.name, p.l10n, 'name'),
        p.summary,
        locField(p.summary, p.l10n, 'summary'),
      ]
        .join(' ')
        .toLowerCase();
      return hay.includes(q);
    })
    .sort(compareCatalogPackages);

  document.getElementById('catalogCount').textContent = t('catalogShowing', { n: pkgs.length });
  const grid = document.getElementById('grid');
  grid.replaceChildren();
  if (pkgs.length === 0) {
    grid.append(el('div', 'card muted small', t('emptySearch')));
    return;
  }

  pkgs.forEach((p) => {
    const hasArt = (p.artifacts || []).length > 0;
    const pName = locField(p.name, p.l10n, 'name');
    const pSum = locField(p.summary, p.l10n, 'summary');

    const card = el('article', 'card interactive stack', null, {
      justifyContent: 'space-between',
      gap: '12px',
    });
    const top = el('div', 'stack', null, { gap: '8px' });
    const head = el('div', 'row between', null, { flexWrap: 'nowrap', alignItems: 'flex-start' });
    const left = el('div', 'row', null, { flexWrap: 'nowrap', minWidth: '0' });
    const ns = String(p.id || '').split('/')[0];
    const titleStack = el('div', 'stack', null, { gap: '2px', minWidth: '0' });
    titleStack.append(el('strong', '', pName));
    if (ns) titleStack.append(el('span', 'small muted', t('byAuthor', { ns })));
    left.append(el('span', `cat-dot ${p.category || 'script'}`, CAT_GLYPH[p.category] || 'PL'), titleStack);
    head.append(left, el('span', 'small muted', `v${p.version}`));
    top.append(head, el('div', 'small muted', pSum));

    const foot = el('div', 'row between', null, { paddingTop: '10px', borderTop: '1px solid var(--border)' });
    const fLeft = el('div', 'row', null, { gap: '8px' });
    fLeft.append(el('span', hasArt ? 'badge ok' : 'badge', hasArt ? t('ready') : t('pending')));
    if (p.license) fLeft.append(el('span', 'badge', p.license));
    if (p.homepage && /^https?:\/\//i.test(p.homepage)) {
      fLeft.append(extLink(p.homepage, t('upstream'), 'small'));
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
          sizeBytes: osMatch?.size || 0,
          cli: `mpvhub install ${p.id}`,
          capabilities: p.capabilities || [],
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

function renderTrustFooter() {
  document.getElementById('trustSummary').textContent = t('trustSummary');
  document.getElementById('trustToggle').textContent = t('trustToggle');
  document.getElementById('registryRepoLink').textContent = t('registryRepo');
  const sig = catalog.signature || {};
  const trustMeta = document.getElementById('trustMeta');
  trustMeta.replaceChildren(
    el('span', 'badge ok', `Ed25519 · Serial #${catalog.serial || sig.serial || 1}`),
    el('span', 'badge', `Key: ${(sig.keyIds || []).join(', ') || 'official'}`),
  );
  if (sig.expiresAt) {
    trustMeta.append(
      el('span', 'badge', `Valid until ${new Date(sig.expiresAt * 1000).toISOString().slice(0, 10)}`),
    );
  }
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
  document.getElementById('downloadCta').textContent = osName
    ? t('downloadCta', { os: osName })
    : t('downloadGeneric');

  const packages = catalog.packages || [];
  const recipes = catalog.recipes || [];
  const pkgById = {};
  packages.forEach((p) => {
    pkgById[p.id] = p;
  });
  const readyCount = packages.filter((p) => (p.artifacts || []).length > 0).length;

  document
    .getElementById('heroStats')
    .replaceChildren(
      el('span', 'badge ok', t('statSigned')),
      el('span', 'badge accent', t('statReady', { n: readyCount })),
      el('span', 'badge', t('statPacks', { n: recipes.length })),
    );

  const q = query.trim().toLowerCase();
  const osKey = detectOSKey();
  renderScreenshots(pkgById);
  renderRecipes(recipes, pkgById, osKey, q);
  renderCatalog(packages, pkgById, osKey, q);
  renderTrustFooter();
  renderModal(pkgById);
}

document.getElementById('langBtn').onclick = () => {
  locale = locale === 'zh-CN' ? 'en' : 'zh-CN';
  try {
    localStorage.setItem('mpvhub_site_locale', locale);
  } catch {}
  render();
};
document.getElementById('themeBtn').onclick = () => {
  const order = ['auto', 'light', 'dark'];
  themePref = order[(order.indexOf(themePref) + 1) % order.length];
  try {
    localStorage.setItem('mpvhub_site_theme', themePref);
  } catch {}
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

fetch('./v1/catalog.json', { cache: 'no-store' })
  .then((r) => r.json())
  .then((data) => {
    catalog = data;
    render();
  })
  .catch((e) => {
    document.getElementById('grid').textContent = `Failed to load v1/catalog.json: ${e}`;
  });
