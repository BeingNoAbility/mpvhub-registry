const RELEASES_URL = 'https://github.com/BeingNoAbility/mpvhub/releases/latest';

const I18N = {
  en: {
    pageTitle: 'mpvhub Plugin Store',
    heroTitle: 'Make Upstream mpv Cozy & Effortless',
    heroSub:
      'Verified modern interfaces, handy scripts, video filters, and one-click starter packs for standard mpv — zero player forks, reversible anytime.',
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
    safetyDisclosure:
      'Security note: mpv scripts and extensions run with your OS user privileges (no OS sandbox). Capabilities shown above are machine-audited via static scanning; every package is verified with Ed25519 signatures and SHA-256 checksums.',
    catalogTitle: 'All Plugins & Filters',
    catalogShowing: '{n} item(s)',
    search: 'Search plugins, subtitles, UI, filters...',
    all: 'All',
    ui: 'Modern UI',
    extension: 'Extensions',
    script: 'Scripts',
    shader: 'Video Filters',
    font: 'Fonts',
    ready: 'Ready',
    pending: 'Planned',
    installBtn: 'Install in mpvhub',
    installPackBtn: 'Install Pack',
    upstream: 'Project ↗',
    includes: 'Includes:',
    langSwitch: '简体中文',
    themeAuto: 'Theme: Auto',
    themeLight: 'Theme: Light',
    themeDark: 'Theme: Dark',
    trustSummary:
      'Every package and starter pack is protected by official digital signatures and local SHA-256 verification.',
    trustToggle: 'View cryptographic signing & refresh details',
    registryRepo: 'Registry Repository ↗',
    modalClose: 'Close',
    modalStep1Pkg: 'Already have mpvhub? Open Plugin Store and search for "{name}" to install in one click.',
    modalStep1Pack:
      'Already have mpvhub? Open Plugin Store → Starter Packs and click "{name}" to apply in one click.',
    modalStep2:
      'New to mpvhub? Download the lightweight desktop companion app — zero bloat, works with standard mpv.',
    modalCopyName: 'Copy Name',
    modalCopied: 'Copied',
    modalCliToggle: 'Terminal / CLI install command',
    byAuthor: 'by {ns}',
    modalLicense: 'License',
    modalWinNote:
      'Windows tip: if SmartScreen prompts on first launch, click "More info -> Run anyway" (you can verify SHA256SUMS.txt first).',
    modalMacNote:
      'macOS Beta tip: if downloaded via browser, run `xattr -dr com.apple.quarantine /path/to/mpvhub` once.',
    previewToggle: 'Preview desktop Studio & phone remote screenshots',
    shotStore: 'Studio Plugin Store & Starter Packs',
    shotMpvconf: 'Visual mpv.conf + Live Diff (Dark)',
    shotCompanion: 'Phone Companion Remote (Wi-Fi)',
    copy: 'Copy',
    copied: 'Copied',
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
    safetyDisclosure:
      '安全提示：mpv 脚本与扩展均以当前系统用户权限运行（无系统沙箱）。以上能力由静态扫描自动审计生成，全部包均受 Ed25519 官方数字签名与 SHA-256 完整性校验保护。',
    catalogTitle: '全部插件与滤镜',
    catalogShowing: '共 {n} 款',
    search: '搜索插件、字幕、弹幕、界面...',
    all: '全部',
    ui: '现代界面',
    extension: '增强功能',
    script: '实用脚本',
    shader: '画质滤镜',
    font: '字体包',
    ready: '立即可装',
    pending: '规划中',
    installBtn: '在 mpvhub 中安装',
    installPackBtn: '安装此套装',
    upstream: '项目主页 ↗',
    includes: '包含插件：',
    langSwitch: 'English',
    themeAuto: '主题：自动',
    themeLight: '主题：浅色',
    themeDark: '主题：暗色',
    trustSummary: '全部插件与套装均受官方数字签名与本地完整性校验保护，安全可信。',
    trustToggle: '查看官方签名序号与有效期明细',
    registryRepo: '仓库源码 ↗',
    modalClose: '关闭',
    modalStep1Pkg: '已安装 mpvhub？打开桌面端「插件商店」，搜索「{name}」即可一键安装。',
    modalStep1Pack: '已安装 mpvhub？打开桌面端「插件商店 → 精选套装」，点击「{name}」即可一键应用。',
    modalStep2: '还没有 mpvhub？下载轻量桌面应用，无需手改配置，直接管理原版 mpv。',
    modalCopyName: '复制名称',
    modalCopied: '已复制',
    modalCliToggle: '终端用户命令行安装 (CLI)',
    byAuthor: '作者：{ns}',
    modalLicense: '开源许可',
    modalWinNote:
      'Windows 提示：未签名开源包首次打开如遇 SmartScreen 拦截，可核对 SHA256SUMS.txt 后点「更多信息 → 仍要运行」。',
    modalMacNote:
      'macOS Beta 提示：浏览器下载后首次运行请先执行 `xattr -dr com.apple.quarantine /path/to/mpvhub`。',
    previewToggle: '展开查看桌面控制中心与手机遥控实机截图',
    shotStore: '桌面端插件商店与精选开箱套装',
    shotMpvconf: '可视化 mpv.conf 调参与 Diff 校验（深色）',
    shotCompanion: '手机扫码副屏遥控器（局域网 Wi-Fi）',
    copy: '复制',
    copied: '已复制',
    emptySearch: '没有找到匹配的插件，换个关键词或分类试试吧。',
  },
};

let locale = ((typeof navigator !== 'undefined' && navigator.language) || '').toLowerCase().startsWith('zh')
  ? 'zh-CN'
  : 'en';
try {
  const savedLocale = localStorage.getItem('mpvhub_site_locale');
  if (savedLocale === 'en' || savedLocale === 'zh-CN') locale = savedLocale;
} catch {}

function detectOSKey(userAgent) {
  const raw =
    userAgent !== undefined ? userAgent : typeof navigator !== 'undefined' ? navigator.userAgent : '';
  const ua = String(raw || '').toLowerCase();
  if (ua.includes('android') || ua.includes('iphone') || ua.includes('ipad') || ua.includes('ipod'))
    return '';
  if (ua.includes('win')) return 'windows';
  if (ua.includes('mac')) return 'darwin';
  return 'linux';
}

function detectOSLabel(userAgent) {
  const raw =
    userAgent !== undefined ? userAgent : typeof navigator !== 'undefined' ? navigator.userAgent : '';
  const ua = String(raw || '').toLowerCase();
  if (ua.includes('android') || ua.includes('iphone') || ua.includes('ipad') || ua.includes('ipod'))
    return '';
  if (ua.includes('win')) return 'Windows';
  if (ua.includes('mac')) return 'macOS';
  if (ua.includes('linux')) return 'Linux';
  return '';
}

const el = (tag, cls, text, style) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined && text !== null) node.textContent = text;
  if (style) Object.assign(node.style, style);
  return node;
};

function extLink(href, label, cls) {
  const link = el('a', cls || '', label);
  link.href = href;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  return link;
}

const t = (k, vars) => {
  let s = I18N[locale]?.[k] || I18N.en[k] || k;
  if (vars) {
    Object.keys(vars).forEach((vk) => {
      s = s.replaceAll(`{${vk}}`, String(vars[vk]));
    });
  }
  return s;
};

const locField = (fallback, l10n, field) => {
  if (locale === 'en') return fallback;
  return l10n?.[locale]?.[field] || fallback;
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

function formatBytes(n) {
  if (!n || n <= 0) return '';
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(2)} MB`;
}
