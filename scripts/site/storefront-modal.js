const CAP_LABEL_KEYS = {
  'native-binary': 'capNativeBinary',
  subprocess: 'capSubprocess',
  network: 'capNetwork',
  'fs-write': 'capFsWrite',
  'dynamic-code': 'capDynamicCode',
};

let modalItem = null;
let lastTriggerEl = null;

function copyText(text, btn, defaultLabel, doneLabel) {
  if (navigator.clipboard?.writeText) {
    navigator.clipboard
      .writeText(text)
      .then(() => {
        btn.textContent = doneLabel;
        setTimeout(() => {
          btn.textContent = defaultLabel;
        }, 1500);
      })
      .catch(() => {});
  }
}

function closeModal() {
  modalItem = null;
  document.getElementById('modalHost').replaceChildren();
  if (lastTriggerEl?.isConnected && typeof lastTriggerEl.focus === 'function') {
    lastTriggerEl.focus();
  }
  lastTriggerEl = null;
}

function createDialogCard(cls, title, gap, opts) {
  const card = el('div', cls, null, { gap });
  card.setAttribute('role', 'dialog');
  card.setAttribute('aria-modal', 'true');
  card.setAttribute('aria-labelledby', 'modalTitle');
  if (opts?.mood) card.append(el('div', `ribbon ${opts.mood}`));

  const head = el('div', 'row between');
  const titleEl = el('strong', '', title, opts?.titleSize ? { fontSize: opts.titleSize } : null);
  titleEl.id = 'modalTitle';
  const closeBtn = el('button', 'ghost small', t('modalClose'));
  closeBtn.type = 'button';
  closeBtn.onclick = () => closeModal();
  head.append(titleEl, closeBtn);
  card.append(head);
  return { card, closeBtn };
}

function appendPackageMeta(card, item) {
  const metaRow = el('div', 'row small', null, { gap: '8px' });
  if (item.pkgId) {
    const ns = String(item.pkgId).split('/')[0];
    metaRow.append(el('span', 'muted', t('byAuthor', { ns })));
  }
  if (item.license) metaRow.append(el('span', 'badge', `${t('modalLicense')}: ${item.license}`));
  if (item.sizeBytes > 0) metaRow.append(el('span', 'badge', formatBytes(item.sizeBytes)));
  if (item.homepage && /^https?:\/\//i.test(item.homepage)) {
    metaRow.append(extLink(item.homepage, t('upstream'), 'small'));
  }
  if (metaRow.childNodes.length > 0) card.append(metaRow);
}

function appendShaderPresets(card, presets) {
  const spWrap = el('div', 'stack', null, { gap: '6px' });
  spWrap.append(el('span', 'small muted', t('modalShaderPresets')));
  const pills = el('div', 'row', null, { gap: '6px' });
  presets.forEach((pr) => {
    const lbl = locField(pr.label || pr.id, pr.l10n, 'label');
    pills.append(el('span', pr.default ? 'badge accent' : 'badge', lbl));
  });
  spWrap.append(pills);
  card.append(spWrap);
}

function renderOptSection(label, lines) {
  const sec = el('div');
  sec.append(el('div', 'small muted', label));
  const box = el('div', 'modal-opts');
  lines.forEach((line) => {
    box.append(el('div', '', line));
  });
  sec.append(box);
  return sec;
}

function appendRecipeDetails(card, item, pkgById) {
  const incWrap = el('div', 'stack', null, { gap: '6px' });
  incWrap.append(el('span', 'small muted', t('includes')));
  const pills = el('div', 'row', null, { gap: '6px' });
  item.packages.forEach((pid) => {
    const pm = pkgById?.[pid];
    const label = pm ? locField(pm.name, pm.l10n, 'name') : pid;
    const presetId = item.recipeShaderPresets?.[pid];
    pills.append(el('span', 'badge', presetId ? `${label} · ${presetId}` : label));
  });
  incWrap.append(pills);
  card.append(incWrap);

  const mpvOpts = item.mpvOpts || [];
  const scriptOpts = item.scriptOpts || [];
  const totalOpts = mpvOpts.length + scriptOpts.length;
  if (totalOpts === 0) return;

  const optDet = el('details');
  optDet.append(el('summary', '', t('modalOptsToggle', { n: totalOpts })));
  const optWrap = el('div', 'stack', null, { gap: '8px', marginTop: '8px' });
  if (mpvOpts.length > 0) {
    optWrap.append(
      renderOptSection(
        t('modalMpvOpts'),
        mpvOpts.map(([k, v]) => `${k}=${v}`),
      ),
    );
  }
  if (scriptOpts.length > 0) {
    const lines = scriptOpts.map((entry) => {
      const pm = pkgById?.[entry.pkgId];
      const pName = pm ? locField(pm.name, pm.l10n, 'name') : entry.pkgId;
      return `${pName}: ${entry.key}=${entry.val}`;
    });
    optWrap.append(renderOptSection(t('modalScriptOpts'), lines));
  }
  optDet.append(optWrap);
  card.append(optDet);
}

function appendCapabilitiesAndProvenance(card, item) {
  const caps = item.capabilities || [];
  const capWrap = el('div', 'stack', null, { gap: '6px' });
  capWrap.append(el('span', 'small muted', t('modalCapabilities')));
  const capRow = el('div', 'row', null, { gap: '6px' });
  if (caps.length > 0) {
    caps.forEach((c) => {
      const key = CAP_LABEL_KEYS[c];
      capRow.append(el('span', 'badge warn', key ? t(key) : c));
    });
  } else {
    capRow.append(el('span', 'badge ok', t('capNone')));
  }
  capWrap.append(capRow);
  card.append(capWrap, el('div', caps.length > 0 ? 'info-box' : 'ok-box', t('safetyDisclosure')));

  if (!item.provenance?.sourceRepo) return;
  const provDet = el('details');
  provDet.append(el('summary', '', t('modalProvenanceToggle')));
  const provRow = el('div', 'row small', null, { marginTop: '8px', gap: '8px' });
  if (/^https:\/\//i.test(item.provenance.sourceRepo)) {
    const label = item.provenance.sourceRepo.replace(/^https:\/\//i, '');
    provRow.append(extLink(item.provenance.sourceRepo, label, ''));
  }
  if (item.provenance.sourceCommit) {
    provRow.append(el('span', 'badge', item.provenance.sourceCommit.slice(0, 10)));
  }
  if (item.provenance.builtBy) {
    provRow.append(el('span', 'badge', item.provenance.builtBy));
  }
  provDet.append(provRow);
  card.append(provDet);
}

function renderStepRow(num, text, actionEl) {
  const row = el('div', 'row between', null, { flexWrap: 'nowrap' });
  const left = el('div', 'row small', null, { flexWrap: 'nowrap', alignItems: 'flex-start' });
  left.append(el('span', 'step-dot', num), el('span', '', text));
  row.append(left, actionEl);
  return row;
}

function appendInstallSteps(card, item) {
  const stepBox = el('div', 'card inset stack', null, { gap: '12px', padding: '14px 16px' });
  const copyNameBtn = el('button', 'small', t('modalCopyName'));
  copyNameBtn.type = 'button';
  copyNameBtn.onclick = () => copyText(item.title, copyNameBtn, t('modalCopyName'), t('modalCopied'));

  const s1Text =
    item.kind === 'recipe'
      ? t('modalStep1Pack', { name: item.title })
      : t('modalStep1Pkg', { name: item.title });
  const osName = detectOSLabel();
  const dlLabel = osName ? t('downloadCta', { os: osName }) : t('downloadGeneric');
  stepBox.append(
    renderStepRow('1', s1Text, copyNameBtn),
    renderStepRow('2', t('modalStep2'), extLink(RELEASES_URL, dlLabel, 'btn primary small')),
  );

  const osKeyNow = detectOSKey();
  if (osKeyNow === 'windows') stepBox.append(el('div', 'small muted', t('modalWinNote')));
  else if (osKeyNow === 'darwin') stepBox.append(el('div', 'small muted', t('modalMacNote')));
  card.append(stepBox);

  const det = el('details');
  det.append(el('summary', '', t('modalCliToggle')));
  const box = el('div', 'cmd-box', null, { marginTop: '8px' });
  box.append(el('span', 'cmd-code', item.cli));
  const cp = el('button', 'small', t('copy'));
  cp.type = 'button';
  cp.onclick = () => copyText(item.cli, cp, t('copy'), t('copied'));
  box.append(cp);
  det.append(box);
  card.append(det);
}

function renderModal(pkgById, shouldFocus) {
  const host = document.getElementById('modalHost');
  host.replaceChildren();
  if (!modalItem) return;

  const backdrop = el('div', 'modal-backdrop');
  backdrop.onclick = (e) => {
    if (e.target === backdrop) closeModal();
  };

  if (modalItem.kind === 'screenshot') {
    const { card, closeBtn } = createDialogCard('card modal-card wide stack', modalItem.title, '12px');
    const img = document.createElement('img');
    img.className = 'shot-zoom-img';
    img.src = modalItem.src;
    img.alt = modalItem.title;
    card.append(img);
    backdrop.append(card);
    host.append(backdrop);
    if (shouldFocus) closeBtn.focus();
    return;
  }

  const cardCls = modalItem.mood ? 'card modal-card has-ribbon stack' : 'card modal-card stack';
  const { card, closeBtn } = createDialogCard(cardCls, modalItem.title, '14px', {
    mood: modalItem.mood,
    titleSize: '16px',
  });
  if (modalItem.kind === 'package') appendPackageMeta(card, modalItem);
  if (modalItem.desc) card.append(el('div', 'small muted', modalItem.desc));
  if (modalItem.kind === 'package' && (modalItem.shaderPresets || []).length > 0) {
    appendShaderPresets(card, modalItem.shaderPresets);
  }
  if (modalItem.kind === 'recipe' && (modalItem.packages || []).length > 0) {
    appendRecipeDetails(card, modalItem, pkgById);
  }
  appendCapabilitiesAndProvenance(card, modalItem);
  appendInstallSteps(card, modalItem);

  backdrop.append(card);
  host.append(backdrop);
  if (shouldFocus) closeBtn.focus();
}

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && modalItem) closeModal();
});
