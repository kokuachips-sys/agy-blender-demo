import {
  copyFileSync,
  createReadStream,
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  realpathSync,
  renameSync,
  rmSync,
  statSync,
  unlinkSync,
  writeFileSync,
} from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { execFile, execFileSync, spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PLUGIN_ROOT = path.resolve(__dirname, '..', '..');
const HTML_PATH = path.join(__dirname, 'ui.html');
const PLUGIN_JSON_PATH = path.join(PLUGIN_ROOT, 'plugin.json');
const DEFAULT_SETTINGS_PATH = path.join(PLUGIN_ROOT, 'settings.default.json');
const USER_SETTINGS_PATH = path.join(os.homedir(), '.gemini', 'config', 'agy-blender-demo.settings.json');
const USER_CALIBRATION_PATH = path.join(os.homedir(), '.gemini', 'config', 'agy-blender-demo.ui_calibration.json');
const DEFAULT_OUTPUT_DIR = path.join(os.homedir(), 'blender-demo');

const DEFAULT_UI_CALIBRATION = {
  shading_offsets_from_right: {
    WIREFRAME: 96,
    SOLID: 76,
    MATERIAL: 58,
    RENDERED: 38,
  },
  props_tab_x: 16,
  props_tabs_from_top: {
    TOOL: 22,
    RENDER: 58,
    OUTPUT: 86,
    VIEW_LAYER: 114,
    SCENE: 142,
    WORLD: 198,
    COLLECTION: 234,
    OBJECT: 270,
    MODIFIER: 298,
    PARTICLE: 326,
    PHYSICS: 354,
    CONSTRAINT: 382,
    DATA: 410,
    MATERIAL: 438,
  },
  props_world_from_top: 198,
};

const FALLBACK_DEFAULT_SETTINGS = {
  schema_version: 1,
  detail_preset: 'ultra',
  speed: 1.45,
  gpu_backend: 'opengl',
  output_dir: '',
  blender_exe: '',
  language: 'id',
  cinema_style: 'auto',
  features: {
    edit_mode: true,
    wireframe_inspect: true,
    mechanical_test: true,
    staged_materials: true,
    staged_studio_lights: true,
    click_each_ripples: true,
    curved_cyclorama: true,
    living_camera: true,
    chapter_cards: true,
    part_callouts: true,
    show_hud: true,
    show_screencast: true,
    headless_first: true,
  },
};

const PRESETS = [
  {
    id: 'low',
    name: 'Low',
    label: 'Ringkas & Cepat',
    steps: '12–20 langkah',
    objects: '15–35 objek',
    duration: '~45–60 detik',
    edit_mode_runs: '1× Edit Mode',
    material_stages: '1 tahap PBR',
    studio_mode: 'Studio 1-tahap',
    summary: 'Cocok untuk properti sederhana, meja/kursi dasar, atau preview cepat.',
    recommended_features: {
      edit_mode: true,
      wireframe_inspect: false,
      mechanical_test: false,
      staged_materials: false,
      staged_studio_lights: false,
      click_each_ripples: false,
    },
  },
  {
    id: 'medium',
    name: 'Medium',
    label: 'Standar Seimbang',
    steps: '25–45 langkah',
    objects: '35–60 objek',
    duration: '~1,5–2,5 menit',
    edit_mode_runs: '2× Edit Mode',
    material_stages: '2–3 tahap PBR',
    studio_mode: 'Studio 1-tahap',
    summary: 'Ideal untuk furnitur modern, kursi gaming, gadget, atau produk harian.',
    recommended_features: {
      edit_mode: true,
      wireframe_inspect: false,
      mechanical_test: true,
      staged_materials: true,
      staged_studio_lights: false,
      click_each_ripples: true,
    },
  },
  {
    id: 'high',
    name: 'High',
    label: 'Detail Tinggi',
    steps: '50–75 langkah',
    objects: '60–85 objek',
    duration: '~3–4 menit',
    edit_mode_runs: '3–4× Edit Mode',
    material_stages: '4 tahap PBR',
    studio_mode: 'Studio bertahap',
    summary: 'Pas untuk mesin, senjata sci-fi, hero prop, atau arsitektur detail.',
    recommended_features: {
      edit_mode: true,
      wireframe_inspect: true,
      mechanical_test: true,
      staged_materials: true,
      staged_studio_lights: true,
      click_each_ripples: true,
    },
  },
  {
    id: 'ultra',
    name: 'Ultra',
    label: 'Ultra-Detail Sinematik',
    steps: '80–120+ langkah',
    objects: '80–140 objek',
    duration: '~4,5–7 menit',
    edit_mode_runs: '4–6× Edit Mode',
    material_stages: '5–6 tahap PBR',
    studio_mode: 'Studio 4-lampu bertahap',
    summary: 'Maksimal untuk mobil lengkap, mecha, atau konten tutorial YouTube.',
    recommended_features: {
      edit_mode: true,
      wireframe_inspect: true,
      mechanical_test: true,
      staged_materials: true,
      staged_studio_lights: true,
      click_each_ripples: true,
    },
  },
];

const PRESET_MAP = new Map(PRESETS.map((p) => [p.id, p]));

function readJsonSafe(filePath, fallback) {
  try {
    if (!existsSync(filePath)) return fallback;
    const raw = readFileSync(filePath, 'utf8').replace(/^\uFEFF/, '');
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === 'object' ? parsed : fallback;
  } catch {
    return fallback;
  }
}

const PLUGIN_META = readJsonSafe(PLUGIN_JSON_PATH, { name: 'agy-blender-demo', version: '0.31.0' });
const DEFAULT_SETTINGS = sanitizeSettings(readJsonSafe(DEFAULT_SETTINGS_PATH, FALLBACK_DEFAULT_SETTINGS), FALLBACK_DEFAULT_SETTINGS);

function sanitizeSettings(input, base = DEFAULT_SETTINGS) {
  const src = input && typeof input === 'object' ? input : {};
  const baseFeats = (base && base.features) || FALLBACK_DEFAULT_SETTINGS.features;
  const inFeats = src.features && typeof src.features === 'object' ? src.features : {};

  const preset = typeof src.detail_preset === 'string' && PRESET_MAP.has(src.detail_preset.toLowerCase())
    ? src.detail_preset.toLowerCase()
    : base.detail_preset;

  let speed = Number(src.speed);
  if (!Number.isFinite(speed)) speed = Number(base.speed) || 1.45;
  speed = Math.round(Math.min(3.0, Math.max(0.5, speed)) * 100) / 100;

  const gpuBackend = typeof src.gpu_backend === 'string' && ['opengl', 'vulkan'].includes(src.gpu_backend.toLowerCase())
    ? src.gpu_backend.toLowerCase()
    : base.gpu_backend;

  const language = typeof src.language === 'string' && ['id', 'en'].includes(src.language.toLowerCase())
    ? src.language.toLowerCase()
    : base.language;

  const cinemaStyle = typeof src.cinema_style === 'string' && ['auto', 'clean', 'moody', 'blueprint'].includes(src.cinema_style.toLowerCase())
    ? src.cinema_style.toLowerCase()
    : (base.cinema_style || 'auto');

  const outputDir = typeof src.output_dir === 'string' ? src.output_dir.trim().slice(0, 400) : String(base.output_dir || '');
  const blenderExe = typeof src.blender_exe === 'string' ? src.blender_exe.trim().slice(0, 400) : String(base.blender_exe || '');

  const features = {};
  for (const key of Object.keys(FALLBACK_DEFAULT_SETTINGS.features)) {
    if (typeof inFeats[key] === 'boolean') {
      features[key] = inFeats[key];
    } else if (typeof baseFeats[key] === 'boolean') {
      features[key] = baseFeats[key];
    } else {
      features[key] = FALLBACK_DEFAULT_SETTINGS.features[key];
    }
  }

  return {
    schema_version: 1,
    detail_preset: preset,
    speed,
    gpu_backend: gpuBackend,
    output_dir: outputDir,
    blender_exe: blenderExe,
    language,
    cinema_style: cinemaStyle,
    features,
  };
}

function loadSettings() {
  const saved = readJsonSafe(USER_SETTINGS_PATH, null);
  return saved ? sanitizeSettings(saved, DEFAULT_SETTINGS) : sanitizeSettings(DEFAULT_SETTINGS, FALLBACK_DEFAULT_SETTINGS);
}

function saveSettingsAtomic(settings) {
  const clean = sanitizeSettings(settings, DEFAULT_SETTINGS);
  const dir = path.dirname(USER_SETTINGS_PATH);
  mkdirSync(dir, { recursive: true });
  const payload = JSON.stringify(clean, null, 2) + '\n';
  const tmpPath = `${USER_SETTINGS_PATH}.tmp.${process.pid}.${Date.now()}`;
  writeFileSync(tmpPath, payload, 'utf8');
  try {
    renameSync(tmpPath, USER_SETTINGS_PATH);
  } catch {
    copyFileSync(tmpPath, USER_SETTINGS_PATH);
    try { unlinkSync(tmpPath); } catch {}
  }
  return clean;
}

function resolveOutputDir(settings) {
  const raw = (settings && settings.output_dir ? settings.output_dir : '').trim();
  if (!raw) return DEFAULT_OUTPUT_DIR;
  if (raw.startsWith('~')) {
    return path.resolve(path.join(os.homedir(), raw.slice(1)));
  }
  return path.resolve(raw);
}

// ---------------------------------------------------------------------------
// Blender Auto-Detection (cached per custom path)
// ---------------------------------------------------------------------------
let blenderCache = { key: null, data: null, checkedAt: 0 };

function isRegularFile(filePath) {
  try {
    return existsSync(filePath) && statSync(filePath).isFile();
  } catch {
    return false;
  }
}

function probeBlenderVersion(exePath) {
  if (!isRegularFile(exePath)) return null;
  try {
    const out = execFileSync(exePath, ['--version'], {
      encoding: 'utf8',
      timeout: 5000,
      windowsHide: true,
      stdio: ['ignore', 'pipe', 'ignore'],
    });
    const m = String(out || '').match(/Blender\s+([0-9]+(?:\.[0-9]+)*)/i);
    return m ? m[1] : null;
  } catch {
    return null;
  }
}

function detectBlender(customExe = '', forceRefresh = false) {
  const key = String(customExe || '').trim().toLowerCase();
  const now = Date.now();
  if (!forceRefresh && blenderCache.key === key && blenderCache.data && (now - blenderCache.checkedAt) < 30000) {
    return blenderCache.data;
  }

  const candidates = [];
  const pushIfExists = (exe, source) => {
    if (!exe) return;
    const norm = path.resolve(exe);
    if (!candidates.some((c) => c.exe.toLowerCase() === norm.toLowerCase()) && isRegularFile(norm)) {
      candidates.push({ exe: norm, source });
    }
  };

  const customTrimmed = String(customExe || '').trim().replace(/^["']|["']$/g, '');
  const customProvided = Boolean(customTrimmed);
  let customValid = false;
  let customVersion = null;
  if (customProvided) {
    let normCustom = path.resolve(customTrimmed);
    try {
      if (existsSync(normCustom) && statSync(normCustom).isDirectory()) {
        const inside = path.join(normCustom, 'blender.exe');
        if (isRegularFile(inside)) normCustom = inside;
      }
    } catch {}
    customVersion = probeBlenderVersion(normCustom);
    if (customVersion) {
      customValid = true;
      pushIfExists(normCustom, 'custom');
    }
  }

  const roots = [
    { dir: 'C:\\Program Files\\Blender Foundation', source: 'program_files' },
    { dir: path.join(process.env.LOCALAPPDATA || '', 'Programs', 'Blender Foundation'), source: 'local_appdata' },
  ];

  for (const r of roots) {
    if (!r.dir || !existsSync(r.dir)) continue;
    try {
      const entries = readdirSync(r.dir, { withFileTypes: true })
        .filter((d) => d.isDirectory() && /^Blender/i.test(d.name))
        .map((d) => d.name)
        .sort((a, b) => b.localeCompare(a, undefined, { numeric: true, sensitivity: 'base' }));
      for (const name of entries) {
        pushIfExists(path.join(r.dir, name, 'blender.exe'), r.source);
      }
    } catch {}
  }

  pushIfExists('C:\\Program Files (x86)\\Steam\\steamapps\\common\\Blender\\blender.exe', 'steam');

  try {
    const whereOut = execFileSync('where', ['blender'], {
      encoding: 'utf8',
      timeout: 3000,
      windowsHide: true,
      stdio: ['ignore', 'pipe', 'ignore'],
    });
    for (const line of whereOut.split(/\r?\n/)) {
      const t = line.trim();
      if (t) pushIfExists(t, 'path');
    }
  } catch {}

  let result;
  if (candidates.length > 0) {
    let chosen = null;
    let version = null;
    for (const cand of candidates) {
      const v = (cand.source === 'custom' && customVersion) ? customVersion : probeBlenderVersion(cand.exe);
      if (v) {
        chosen = cand;
        version = v;
        break;
      }
    }
    if (chosen) {
      result = {
        found: true,
        exe: chosen.exe,
        version,
        source: chosen.source,
        custom_missing: customProvided && !customValid,
        candidates: candidates.map((c) => c.exe),
      };
    } else {
      result = {
        found: false,
        exe: '',
        version: '',
        source: 'none',
        custom_missing: customProvided && !customValid,
        candidates: [],
      };
    }
  } else {
    result = {
      found: false,
      exe: '',
      version: '',
      source: 'none',
      custom_missing: customProvided && !customValid,
      candidates: [],
    };
  }

  blenderCache = { key, data: result, checkedAt: now };
  return result;
}

// ---------------------------------------------------------------------------
// Local Demo Project Scanner & Safe Path Guards
// ---------------------------------------------------------------------------
const WINDOWS_RESERVED_SLUG_RE = /^(con|prn|aux|nul|com[1-9]|lpt[1-9])$/i;

function isReservedWindowsSlug(slug) {
  return WINDOWS_RESERVED_SLUG_RE.test(String(slug || '').trim());
}

function sanitizeSlug(raw, isAutoDerived = false) {
  const folded = String(raw || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
  const slug = folded.toLowerCase().replace(/[^a-z0-9_-]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 64);
  if (!slug || slug === '.' || slug === '..') {
    return isAutoDerived ? 'model-import' : '';
  }
  if (isReservedWindowsSlug(slug)) {
    return isAutoDerived ? `${slug}-model` : '';
  }
  return slug;
}

function isPathInsidePrefix(baseDir, targetPath) {
  const base = path.resolve(baseDir).toLowerCase();
  const full = path.resolve(targetPath).toLowerCase();
  const prefix = base.endsWith(path.sep) ? base : (base + path.sep);
  return full !== base && full.startsWith(prefix);
}

function isPathInsideReal(baseDir, targetPath, allowEqual = false) {
  try {
    const realBase = realpathSync(baseDir).toLowerCase();
    const realTarget = realpathSync(targetPath).toLowerCase();
    if (allowEqual && realTarget === realBase) return true;
    const prefix = realBase.endsWith(path.sep) ? realBase : (realBase + path.sep);
    return realTarget !== realBase && realTarget.startsWith(prefix);
  } catch {
    return false;
  }
}

function isOutputDirInvalidFile(dirPath) {
  try {
    return existsSync(dirPath) && !statSync(dirPath).isDirectory();
  } catch {
    return false;
  }
}

function resolveSafeProjectDir(outputDir, slug) {
  if (typeof slug !== 'string') return null;
  const clean = slug.trim();
  if (!clean || clean === '.' || clean === '..' || /[\\/:*?"<>|]/.test(clean) || isReservedWindowsSlug(clean)) return null;
  const base = path.resolve(outputDir);
  const full = path.resolve(base, clean);
  if (!isPathInsidePrefix(base, full)) {
    return null;
  }
  if (!existsSync(full)) return null;
  try {
    if (!statSync(full).isDirectory()) return null;
  } catch {
    return null;
  }
  if (!isPathInsideReal(base, full, false)) return null;
  return full;
}

function resolveSafePreviewFile(projectDir, relFile) {
  if (typeof relFile !== 'string') return null;
  const clean = relFile.trim().replace(/^[/\\]+/, '');
  if (!clean || clean.includes('..') || clean.includes(':')) return null;
  const ext = path.extname(clean).toLowerCase();
  if (!['.png', '.jpg', '.jpeg', '.webp'].includes(ext)) return null;
  const base = path.resolve(projectDir);
  const full = path.resolve(base, clean);
  if (!isPathInsidePrefix(base, full)) return null;
  if (!existsSync(full)) return null;
  try {
    const st = statSync(full);
    if (!st.isFile() || st.size > 35 * 1024 * 1024) return null;
  } catch {
    return null;
  }
  if (!isPathInsideReal(base, full, false)) return null;
  return { full, ext, size: statSync(full).size };
}

function readHeadText(filePath, maxBytes = 16384) {
  try {
    if (!existsSync(filePath)) return '';
    const buf = readFileSync(filePath);
    return buf.subarray(0, Math.min(buf.length, maxBytes)).toString('utf8');
  } catch {
    return '';
  }
}

function prettifySlug(slug) {
  return slug
    .replace(/[-_]+/g, ' ')
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

function findPrimaryBlendFile(pDir) {
  try {
    const blends = readdirSync(pDir).filter((f) => f.toLowerCase().endsWith('.blend'));
    if (!blends.length) return null;
    const hasil = blends.find((f) => /_hasil\.blend$/i.test(f));
    if (hasil) return hasil;
    const nonSrc = blends.find((f) => f.toLowerCase() !== 'source_model.blend');
    return nonSrc || blends[0];
  } catch {
    return null;
  }
}

function extractPyStringLiteral(src, patternPrefix) {
  const re = new RegExp('\\b' + patternPrefix + '\\s*=\\s*(["\'])((?:\\\\.|(?!\\1).)*)\\1');
  const m = src.match(re);
  if (!m) return null;
  const raw = m[2];
  try {
    return JSON.parse('"' + raw.replace(/\\'/g, "'").replace(/(?<!\\)"/g, '\\"') + '"');
  } catch {
    return raw.replace(/\\(["'\\])/g, '$1');
  }
}

function scanProjects(outputDir) {
  const base = path.resolve(outputDir);
  if (!existsSync(base)) return [];
  let entries;
  try {
    entries = readdirSync(base, { withFileTypes: true }).filter((d) => d.isDirectory());
  } catch {
    return [];
  }

  const projects = [];
  for (const dir of entries) {
    const slug = dir.name;
    if (slug.startsWith('.') || slug === '__pycache__') continue;
    const pDir = path.join(base, slug);
    let demoPy = path.join(pDir, 'model_demo.py');
    let hasDemoPy = existsSync(demoPy);
    if (!hasDemoPy) {
      try {
        const alt = readdirSync(pDir).find((f) => /_demo\.py$/i.test(f));
        if (alt) {
          demoPy = path.join(pDir, alt);
          hasDemoPy = true;
        }
      } catch {}
    }
    const batPath = path.join(pDir, 'Jalankan Demo.bat');
    const hasBat = existsSync(batPath);
    if (!hasDemoPy && !hasBat) continue;

    const demoSrc = hasDemoPy ? readHeadText(demoPy, 20000) : '';
    const coreSrc = readHeadText(path.join(pDir, 'blender_demo_core.py'), 4096);

    const planPath = path.join(pDir, 'import_plan.json');
    const isImported = existsSync(planPath);
    const impPlan = isImported ? readJsonSafe(planPath, null) : null;

    const stepsMatch = demoSrc.match(/total_steps\s*=\s*(\d+)/);
    const totalSteps = (impPlan && Number.isInteger(Number(impPlan.total_steps)) && Number(impPlan.total_steps) > 0)
      ? Number(impPlan.total_steps)
      : (stepsMatch ? Number(stepsMatch[1]) : null);

    const extractedTitle = extractPyStringLiteral(demoSrc, 'demo_title')
      || extractPyStringLiteral(demoSrc, 'title');
    const title = (impPlan && typeof impPlan.title === 'string' && impPlan.title.trim())
      ? impPlan.title.trim()
      : (extractedTitle ? extractedTitle.trim() : prettifySlug(slug));

    const coreVerMatch = coreSrc.match(/CORE_VERSION\s*=\s*["']([^"']+)["']/);
    const coreVersion = coreVerMatch ? coreVerMatch[1] : null;

    // Detect .blend file (utamakan *_hasil.blend di atas source_model.blend)
    const blendFile = findPrimaryBlendFile(pDir);
    let blendSizeMb = null;
    let latestMtime = 0;
    try {
      for (const f of readdirSync(pDir)) {
        const fp = path.join(pDir, f);
        try {
          const st = statSync(fp);
          if (st.mtimeMs > latestMtime) latestMtime = st.mtimeMs;
          if (blendFile && f === blendFile) {
            blendSizeMb = Math.round((st.size / (1024 * 1024)) * 100) / 100;
          }
        } catch {}
      }
    } catch {}

    // Detect validation report (mendukung core.validate_dimensions(): all_dimensions_pass + dimensions dict)
    let dimsPass = null;
    let dimsCount = null;
    const valReportPath = path.join(pDir, 'renders', 'validation_report.json');
    if (existsSync(valReportPath)) {
      const rep = readJsonSafe(valReportPath, null);
      if (rep && typeof rep === 'object') {
        if (typeof rep.all_dimensions_pass === 'boolean') dimsPass = rep.all_dimensions_pass;
        else if (typeof rep.all_passed === 'boolean') dimsPass = rep.all_passed;
        else if (typeof rep.passed === 'boolean') dimsPass = rep.passed;
        if (rep.dimensions && typeof rep.dimensions === 'object' && !Array.isArray(rep.dimensions)) {
          dimsCount = Object.keys(rep.dimensions).length;
        } else if (Array.isArray(rep.checks)) dimsCount = rep.checks.length;
        else if (Array.isArray(rep.results)) dimsCount = rep.results.length;
      }
    }

    // Detect preview image & gallery renders
    const previewCandidates = [
      'renders/contact_sheet.png',
      'contact_sheet.png',
      'renders/clay_sheet.png',
    ];
    let previewFile = null;
    for (const rel of previewCandidates) {
      if (existsSync(path.join(pDir, rel))) {
        previewFile = rel;
        break;
      }
    }

    const extraRenders = [];
    const rendersDir = path.join(pDir, 'renders');
    if (existsSync(rendersDir)) {
      try {
        for (const f of readdirSync(rendersDir)) {
          if (/\.(png|jpg|jpeg|webp)$/i.test(f)) {
            extraRenders.push(`renders/${f}`);
          }
        }
      } catch {}
    }
    if (!extraRenders.includes('renders/contact_sheet.png') && existsSync(path.join(pDir, 'contact_sheet.png')) && !extraRenders.includes('contact_sheet.png')) {
      extraRenders.push('contact_sheet.png');
    }
    const renderRank = (rel) => {
      const n = path.basename(rel).toLowerCase();
      if (n === 'contact_sheet.png') return 0;
      if (n === 'hero_cycles_hq.png') return 1;
      if (n.startsWith('detail_')) return 2;
      if (n.includes('clay')) return 3;
      return 4;
    };
    extraRenders.sort((a, b) => (renderRank(a) - renderRank(b)) || a.localeCompare(b));

    // Detect exported .glb file (exports/<slug>.glb or root *.glb)
    let glbFile = null;
    let glbSizeMb = null;
    const glbCandidates = [
      `exports/${slug}.glb`,
      `${slug}.glb`,
    ];
    for (const rel of glbCandidates) {
      const gp = path.join(pDir, rel);
      if (existsSync(gp)) {
        try {
          const st = statSync(gp);
          glbFile = rel;
          glbSizeMb = Math.round((st.size / (1024 * 1024)) * 100) / 100;
          break;
        } catch {}
      }
    }

    const srtRel = `exports/${slug}_subtitles.srt`;
    const chaptersRel = `exports/${slug}_chapters.txt`;
    const hasSrt = existsSync(path.join(pDir, srtRel));
    const hasChapters = existsSync(path.join(pDir, chaptersRel));
    const hqRel = 'renders/hero_cycles_hq.png';
    const hasHqRender = existsSync(path.join(pDir, hqRel));
    let turntableFile = null;
    let turntableSizeMb = null;
    const ttRel = `exports/${slug}_turntable.mp4`;
    const ttFull = path.join(pDir, ttRel);
    if (existsSync(ttFull)) {
      try {
        const st = statSync(ttFull);
        turntableFile = ttRel;
        turntableSizeMb = Math.round((st.size / (1024 * 1024)) * 100) / 100;
      } catch {}
    }
    let zipFile = null;
    let zipSizeMb = null;
    const zipRel = `exports/${slug}_portable.zip`;
    const zipFull = path.join(pDir, zipRel);
    if (existsSync(zipFull)) {
      try {
        const st = statSync(zipFull);
        zipFile = zipRel;
        zipSizeMb = Math.round((st.size / (1024 * 1024)) * 100) / 100;
      } catch {}
    }
    let sourceFormat = null;
    if (isImported) {
      if (impPlan && typeof impPlan.source_format === 'string') {
        sourceFormat = impPlan.source_format.toLowerCase();
      } else {
        sourceFormat = 'blend';
      }
    }
    const currentPluginVer = String(PLUGIN_META.version || '0.31.0');
    const coreOutdated = Boolean(coreVersion && compareSemver(currentPluginVer, coreVersion) > 0);

    // Infer tier badge from step count
    let inferredTier = null;
    if (typeof totalSteps === 'number') {
      if (totalSteps >= 75) inferredTier = 'ultra';
      else if (totalSteps >= 48) inferredTier = 'high';
      else if (totalSteps >= 22) inferredTier = 'medium';
      else inferredTier = 'low';
    }

    projects.push({
      slug,
      title,
      dir: pDir,
      total_steps: totalSteps,
      inferred_tier: inferredTier,
      imported: isImported,
      source_format: sourceFormat,
      core_version: coreVersion,
      core_outdated: coreOutdated,
      has_bat: hasBat,
      blend_file: blendFile,
      blend_size_mb: blendSizeMb,
      glb_file: glbFile,
      glb_size_mb: glbSizeMb,
      srt_file: hasSrt ? srtRel : null,
      chapters_file: hasChapters ? chaptersRel : null,
      hq_render_file: hasHqRender ? hqRel : null,
      turntable_file: turntableFile,
      turntable_size_mb: turntableSizeMb,
      zip_file: zipFile,
      zip_size_mb: zipSizeMb,
      dims_pass: dimsPass,
      dims_count: dimsCount,
      missing_textures_count: Array.isArray(impPlan?.missing_textures) ? impPlan.missing_textures.length : 0,
      preview_file: previewFile,
      extra_renders: extraRenders,
      modified_at: latestMtime ? new Date(latestMtime).toISOString() : null,
      _mtime: latestMtime,
    });
  }

  projects.sort((a, b) => (b._mtime || 0) - (a._mtime || 0));
  return projects.map(({ _mtime, ...rest }) => rest);
}

// ---------------------------------------------------------------------------
// Shared API Handlers (SidecarApp & Standalone HTTP)
// ---------------------------------------------------------------------------
function buildOverview(forceBlenderRefresh = false) {
  const settings = loadSettings();
  const resolvedOutputDir = resolveOutputDir(settings);
  const blender = detectBlender(settings.blender_exe, forceBlenderRefresh);
  const projects = scanProjects(resolvedOutputDir);
  return {
    ok: true,
    plugin: {
      name: PLUGIN_META.name || 'agy-blender-demo',
      displayName: PLUGIN_META.displayName || 'Blender Guided Demo Studio',
      version: PLUGIN_META.version || '0.31.0',
    },
    settings_path: USER_SETTINGS_PATH,
    default_output_dir: DEFAULT_OUTPUT_DIR,
    resolved_output_dir: resolvedOutputDir,
    settings,
    presets: PRESETS,
    blender,
    projects,
  };
}

function handleGetOverview() {
  return { status: 200, body: buildOverview(false) };
}

function handleRefresh() {
  return { status: 200, body: buildOverview(true) };
}

function handleGetSettings() {
  const settings = loadSettings();
  return {
    status: 200,
    body: {
      ok: true,
      settings_path: USER_SETTINGS_PATH,
      resolved_output_dir: resolveOutputDir(settings),
      settings,
    },
  };
}

function handlePutSettings(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    return { status: 400, body: { ok: false, error: 'Payload pengaturan tidak valid.' } };
  }
  if (typeof data.output_dir === 'string' && data.output_dir.trim()) {
    const candOut = resolveOutputDir({ output_dir: data.output_dir });
    if (isOutputDirInvalidFile(candOut)) {
      return { status: 400, body: { ok: false, error: 'Folder output tidak valid — path tersebut adalah file, bukan folder.' } };
    }
  }
  const current = loadSettings();
  const merged = {
    ...current,
    ...data,
    features: {
      ...current.features,
      ...(data.features && typeof data.features === 'object' ? data.features : {}),
    },
  };
  const saved = saveSettingsAtomic(merged);
  const resolvedOutputDir = resolveOutputDir(saved);
  return {
    status: 200,
    body: {
      ok: true,
      settings_path: USER_SETTINGS_PATH,
      resolved_output_dir: resolvedOutputDir,
      settings: saved,
      blender: detectBlender(saved.blender_exe, true),
      projects: scanProjects(resolvedOutputDir),
    },
  };
}

function handleApplyPreset(data) {
  const presetId = typeof data?.preset === 'string' ? data.preset.toLowerCase().trim() : '';
  const preset = PRESET_MAP.get(presetId);
  if (!preset) {
    return { status: 400, body: { ok: false, error: `Preset tidak dikenal: "${presetId}". Pilih low, medium, high, atau ultra.` } };
  }
  const current = loadSettings();
  const applyFeatures = data?.apply_features !== false;
  const next = {
    ...current,
    detail_preset: preset.id,
    features: applyFeatures
      ? { ...current.features, ...preset.recommended_features }
      : { ...current.features },
  };
  const saved = saveSettingsAtomic(next);
  return {
    status: 200,
    body: {
      ok: true,
      preset: preset.id,
      settings: saved,
    },
  };
}

function handleResetSettings() {
  const saved = saveSettingsAtomic(DEFAULT_SETTINGS);
  const resolvedOutputDir = resolveOutputDir(saved);
  return {
    status: 200,
    body: {
      ok: true,
      settings: saved,
      resolved_output_dir: resolvedOutputDir,
      blender: detectBlender(saved.blender_exe, true),
      projects: scanProjects(resolvedOutputDir),
    },
  };
}

function handleProjectPreviewJson(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid atau tidak ditemukan.' } };
  }
  const resolved = resolveSafePreviewFile(pDir, data?.file || 'renders/contact_sheet.png');
  if (!resolved) {
    return { status: 404, body: { ok: false, error: 'File pratinjau tidak ditemukan atau tidak diizinkan.' } };
  }
  const mimeMap = {
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.webp': 'image/webp',
  };
  const mime = mimeMap[resolved.ext] || 'image/png';
  const b64 = readFileSync(resolved.full).toString('base64');
  return {
    status: 200,
    body: {
      ok: true,
      mime,
      dataUrl: `data:${mime};base64,${b64}`,
    },
  };
}

function handleLaunchProject(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const batPath = path.join(pDir, 'Jalankan Demo.bat');
  if (!existsSync(batPath)) {
    return { status: 404, body: { ok: false, error: 'File Jalankan Demo.bat tidak ditemukan di folder proyek.' } };
  }

  const mode = data?.mode === 'calibrate' ? 'calibrate' : 'run';
  // Gunakan nama file relatif karena cwd sudah pDir — 100% aman untuk folder induk mengandung '&', '(', ')', atau spasi!
  const args = ['/d', '/c', 'Jalankan Demo.bat'];
  if (settings.gpu_backend === 'vulkan') {
    args.push('vulkan');
  }
  if (mode === 'calibrate') {
    args.push('calibrate');
  } else {
    args.push(`--speed=${settings.speed}`);
    args.push(`--lang=${settings.language || 'id'}`);
  }

  const childEnv = { ...process.env };
  const detected = detectBlender(settings.blender_exe, false);
  if (detected.found && detected.source === 'custom' && detected.exe) {
    childEnv.BLENDER_EXE_OVERRIDE = detected.exe;
  } else {
    delete childEnv.BLENDER_EXE_OVERRIDE;
  }

  try {
    const child = spawn('cmd.exe', args, {
      cwd: pDir,
      env: childEnv,
      detached: true,
      stdio: 'ignore',
      windowsHide: false,
    });
    child.unref();
    return {
      status: 200,
      body: {
        ok: true,
        launched: true,
        project: data.project,
        mode,
        speed: settings.speed,
        gpu_backend: settings.gpu_backend,
      },
    };
  } catch (err) {
    return { status: 500, body: { ok: false, error: `Gagal menjalankan demo: ${String(err?.message || err)}` } };
  }
}

const activeHeadlessChecks = new Set();

async function handleCheckProject(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const slug = String(data.project).trim();
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses oleh aksi lain — tunggu selesai terlebih dahulu.` } };
  }

  const blender = detectBlender(settings.blender_exe, false);
  if (!blender.found || !blender.exe) {
    return { status: 400, body: { ok: false, error: 'Blender tidak ditemukan. Atur lokasi blender.exe terlebih dahulu.' } };
  }

  const checkScript = path.join(PLUGIN_ROOT, 'skills', 'blender-guided-demo', 'scripts', 'run_headless_check.py');
  if (!existsSync(checkScript)) {
    return { status: 500, body: { ok: false, error: 'Script run_headless_check.py tidak ditemukan di plugin.' } };
  }

  const args = ['--background', '--factory-startup', '--python-exit-code', '1'];
  if (settings.gpu_backend === 'opengl') {
    args.push('--gpu-backend', 'opengl');
  }
  args.push('--python', checkScript, '--', pDir);

  activeHeadlessChecks.add(slug);
  const startedAt = Date.now();
  try {
    const runResult = await new Promise((resolve) => {
      execFile(
        blender.exe,
        args,
        {
          cwd: pDir,
          timeout: 150000,
          maxBuffer: 4 * 1024 * 1024,
          windowsHide: true,
        },
        (error, stdout, stderr) => {
          resolve({
            exitCode: error ? (typeof error.code === 'number' ? error.code : 1) : 0,
            timedOut: Boolean(error && error.killed),
            stdout: String(stdout || ''),
            stderr: String(stderr || ''),
          });
        },
      );
    });

    const durationS = Math.round(((Date.now() - startedAt) / 1000) * 10) / 10;
    const combined = `${runResult.stdout}\n${runResult.stderr}`;
    const lines = combined.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    const auditLine = [...lines].reverse().find((l) => l.startsWith('[AUDIT]')) || '';
    const checkFailLine = [...lines].reverse().find((l) => l.startsWith('[CHECK] FAILED')) || '';
    const passed = runResult.exitCode === 0 && combined.includes('[CHECK] ALL_PASSED!');

    let stepsLabel = '';
    for (let i = lines.length - 1; i >= 0; i--) {
      const m = lines[i].match(/^\[(\d+\/\d+)\]/);
      if (m) {
        stepsLabel = m[1];
        break;
      }
    }

    return {
      status: 200,
      body: {
        ok: true,
        project: slug,
        passed,
        timed_out: runResult.timedOut,
        duration_s: durationS,
        steps_label: stepsLabel,
        audit_line: auditLine,
        error_line: passed ? '' : (checkFailLine || (runResult.timedOut ? 'Timeout melebihi 150 detik' : `Exit code ${runResult.exitCode}`)),
        output_tail: lines.slice(-12),
        projects: scanProjects(outDir),
      },
    };
  } finally {
    activeHeadlessChecks.delete(slug);
  }
}

const activeGlbExports = new Set();

async function handleExportGlb(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const slug = String(data.project).trim();
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses oleh aksi lain — tunggu selesai sebelum ekspor GLB.` } };
  }

  const primaryBlend = findPrimaryBlendFile(pDir);
  const blendPath = primaryBlend ? path.join(pDir, primaryBlend) : null;
  if (!blendPath) {
    return { status: 404, body: { ok: false, error: 'File .blend belum tersedia di proyek ini. Jalankan Cek Headless atau demo terlebih dahulu.' } };
  }

  const blender = detectBlender(settings.blender_exe, false);
  if (!blender.found || !blender.exe) {
    return { status: 400, body: { ok: false, error: 'Blender tidak ditemukan. Atur lokasi blender.exe terlebih dahulu.' } };
  }

  const exportScript = path.join(PLUGIN_ROOT, 'skills', 'blender-guided-demo', 'scripts', 'export_glb.py');
  if (!existsSync(exportScript)) {
    return { status: 500, body: { ok: false, error: 'Script export_glb.py tidak ditemukan di plugin.' } };
  }

  const relOut = `exports/${slug}.glb`;
  const outGlb = path.join(pDir, 'exports', `${slug}.glb`);
  const args = ['--background', '--factory-startup', '--python-exit-code', '1'];
  if (settings.gpu_backend === 'opengl') {
    args.push('--gpu-backend', 'opengl');
  }
  args.push('--python', exportScript, '--', blendPath, outGlb);

  activeGlbExports.add(slug);
  const startedAt = Date.now();
  try {
    const runResult = await new Promise((resolve) => {
      execFile(
        blender.exe,
        args,
        {
          cwd: pDir,
          timeout: 150000,
          maxBuffer: 4 * 1024 * 1024,
          windowsHide: true,
        },
        (error, stdout, stderr) => {
          resolve({
            exitCode: error ? (typeof error.code === 'number' ? error.code : 1) : 0,
            stdout: String(stdout || ''),
            stderr: String(stderr || ''),
          });
        },
      );
    });

    const durationS = Math.round(((Date.now() - startedAt) / 1000) * 10) / 10;
    const combined = `${runResult.stdout}\n${runResult.stderr}`;
    const okLine = combined.split(/\r?\n/).find((l) => l.includes('[GLB_EXPORT] OK')) || '';
    const exported = runResult.exitCode === 0 && Boolean(okLine) && existsSync(outGlb);
    if (!exported) {
      const failLine = combined.split(/\r?\n/).find((l) => l.includes('[GLB_EXPORT] FAILED')) || `Exit code ${runResult.exitCode}`;
      return { status: 500, body: { ok: false, exported: false, duration_s: durationS, error: failLine.trim() } };
    }

    const st = statSync(outGlb);
    const glbSizeMb = Math.round((st.size / (1024 * 1024)) * 100) / 100;
    const objsMatch = okLine.match(/objs=(\d+)/);
    return {
      status: 200,
      body: {
        ok: true,
        project: slug,
        exported: true,
        glb_file: relOut,
        glb_path: outGlb,
        glb_size_mb: glbSizeMb,
        objects_count: objsMatch ? Number(objsMatch[1]) : null,
        duration_s: durationS,
        projects: scanProjects(outDir),
      },
    };
  } finally {
    activeGlbExports.delete(slug);
  }
}

function compareSemver(a, b) {
  const pa = String(a || '0').replace(/^v/i, '').split('.').map((n) => parseInt(n, 10) || 0);
  const pb = String(b || '0').replace(/^v/i, '').split('.').map((n) => parseInt(n, 10) || 0);
  for (let i = 0; i < Math.max(pa.length, pb.length, 3); i++) {
    const da = pa[i] || 0;
    const db = pb[i] || 0;
    if (da !== db) return da > db ? 1 : -1;
  }
  return 0;
}

const GITHUB_REPO_SLUG = 'kokuachips-sys/agy-blender-demo';
let updateCache = { checkedAt: 0, data: null };

async function handleUpdateCheck(force = false) {
  const currentVersion = String(PLUGIN_META.version || '0.31.0').replace(/^v/i, '');
  const now = Date.now();
  if (!force && updateCache.data && (now - updateCache.checkedAt) < 10 * 60 * 1000) {
    return { status: 200, body: updateCache.data };
  }

  try {
    const res = await fetch(`https://api.github.com/repos/${GITHUB_REPO_SLUG}/releases/latest`, {
      headers: {
        'User-Agent': `agy-blender-demo/${currentVersion}`,
        Accept: 'application/vnd.github+json',
      },
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) {
      return {
        status: 200,
        body: {
          ok: true,
          offline: true,
          current_version: currentVersion,
          latest_version: currentVersion,
          update_available: false,
          release_url: `https://github.com/${GITHUB_REPO_SLUG}/releases`,
        },
      };
    }
    const rel = await res.json();
    const latestVersion = String(rel.tag_name || currentVersion).replace(/^v/i, '');
    const data = {
      ok: true,
      offline: false,
      current_version: currentVersion,
      latest_version: latestVersion,
      update_available: compareSemver(latestVersion, currentVersion) > 0,
      release_name: rel.name || `v${latestVersion}`,
      release_url: rel.html_url || `https://github.com/${GITHUB_REPO_SLUG}/releases`,
      published_at: rel.published_at || null,
    };
    updateCache = { checkedAt: now, data };
    return { status: 200, body: data };
  } catch {
    return {
      status: 200,
      body: {
        ok: true,
        offline: true,
        current_version: currentVersion,
        latest_version: currentVersion,
        update_available: false,
        release_url: `https://github.com/${GITHUB_REPO_SLUG}/releases`,
      },
    };
  }
}

function loadGlobalCalibration() {
  const base = JSON.parse(JSON.stringify(DEFAULT_UI_CALIBRATION));
  const saved = readJsonSafe(USER_CALIBRATION_PATH, null);
  if (saved && typeof saved === 'object') {
    if (saved.shading_offsets_from_right && typeof saved.shading_offsets_from_right === 'object') {
      Object.assign(base.shading_offsets_from_right, saved.shading_offsets_from_right);
    }
    if (saved.props_tabs_from_top && typeof saved.props_tabs_from_top === 'object') {
      Object.assign(base.props_tabs_from_top, saved.props_tabs_from_top);
    }
    if (Number.isFinite(Number(saved.props_tab_x))) base.props_tab_x = Number(saved.props_tab_x);
    if (Number.isFinite(Number(saved.props_world_from_top))) base.props_world_from_top = Number(saved.props_world_from_top);
  }
  return base;
}

function sanitizeCalibration(input, baseCal = DEFAULT_UI_CALIBRATION) {
  const clean = JSON.parse(JSON.stringify(baseCal || DEFAULT_UI_CALIBRATION));
  const src = input && typeof input === 'object' ? input : {};
  const clampPx = (v, lo, hi, fb) => {
    const n = Number(v);
    return Number.isFinite(n) ? Math.round(Math.min(hi, Math.max(lo, n))) : fb;
  };
  if (src.shading_offsets_from_right && typeof src.shading_offsets_from_right === 'object') {
    for (const k of Object.keys(clean.shading_offsets_from_right)) {
      if (src.shading_offsets_from_right[k] !== undefined) {
        clean.shading_offsets_from_right[k] = clampPx(src.shading_offsets_from_right[k], 8, 400, clean.shading_offsets_from_right[k]);
      }
    }
  }
  if (src.props_tabs_from_top && typeof src.props_tabs_from_top === 'object') {
    for (const k of Object.keys(clean.props_tabs_from_top)) {
      if (src.props_tabs_from_top[k] !== undefined) {
        clean.props_tabs_from_top[k] = clampPx(src.props_tabs_from_top[k], 8, 900, clean.props_tabs_from_top[k]);
      }
    }
  }
  if (src.props_tab_x !== undefined) {
    clean.props_tab_x = clampPx(src.props_tab_x, 4, 80, clean.props_tab_x);
  }
  clean.props_world_from_top = clean.props_tabs_from_top.WORLD;
  return clean;
}

function handleGetCalibration() {
  return {
    status: 200,
    body: {
      ok: true,
      calibration_path: USER_CALIBRATION_PATH,
      is_custom: existsSync(USER_CALIBRATION_PATH),
      calibration: loadGlobalCalibration(),
      defaults: DEFAULT_UI_CALIBRATION,
    },
  };
}

function saveCalibrationAtomic(cal) {
  const dir = path.dirname(USER_CALIBRATION_PATH);
  mkdirSync(dir, { recursive: true });
  const payload = JSON.stringify(cal, null, 2) + '\n';
  const tmpPath = `${USER_CALIBRATION_PATH}.tmp.${process.pid}.${Date.now()}`;
  writeFileSync(tmpPath, payload, 'utf8');
  try {
    renameSync(tmpPath, USER_CALIBRATION_PATH);
  } catch {
    copyFileSync(tmpPath, USER_CALIBRATION_PATH);
    try { unlinkSync(tmpPath); } catch {}
  }
}

function handlePutCalibration(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    return { status: 400, body: { ok: false, error: 'Payload kalibrasi tidak valid.' } };
  }
  const clean = sanitizeCalibration(data, loadGlobalCalibration());
  saveCalibrationAtomic(clean);
  return {
    status: 200,
    body: {
      ok: true,
      calibration_path: USER_CALIBRATION_PATH,
      is_custom: true,
      calibration: clean,
    },
  };
}

function handleResetCalibration() {
  try {
    if (existsSync(USER_CALIBRATION_PATH)) unlinkSync(USER_CALIBRATION_PATH);
  } catch {}
  return {
    status: 200,
    body: {
      ok: true,
      calibration_path: USER_CALIBRATION_PATH,
      is_custom: false,
      calibration: JSON.parse(JSON.stringify(DEFAULT_UI_CALIBRATION)),
    },
  };
}

function handleSyncRuntime(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const srcScripts = path.join(PLUGIN_ROOT, 'skills', 'blender-guided-demo', 'scripts');
  const runtimeFiles = ['blender_demo_core.py', 'blender_demo_materials.py', 'Jalankan Demo.bat'];
  for (const rf of runtimeFiles) {
    if (!existsSync(path.join(srcScripts, rf))) {
      return { status: 500, body: { ok: false, error: `File runtime tidak ditemukan di plugin: ${rf}` } };
    }
  }

  let targets = [];
  if (data && data.all === true) {
    targets = scanProjects(outDir).map((p) => ({ slug: p.slug, dir: p.dir }));
  } else {
    const pDir = resolveSafeProjectDir(outDir, data?.project);
    if (!pDir) {
      return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
    }
    const singleSlug = String(data.project).trim();
    if (isProjectBusy(singleSlug)) {
      return { status: 409, body: { ok: false, error: `Proyek "${singleSlug}" sedang diproses — tunggu selesai sebelum memperbarui engine.` } };
    }
    targets = [{ slug: singleSlug, dir: pDir }];
  }

  const updated = [];
  const skippedBusy = [];
  for (const t of targets) {
    if (isProjectBusy(t.slug)) {
      skippedBusy.push(t.slug);
      continue;
    }
    for (const rf of runtimeFiles) {
      copyFileSync(path.join(srcScripts, rf), path.join(t.dir, rf));
    }
    updated.push(t.slug);
  }

  return {
    status: 200,
    body: {
      ok: true,
      plugin_version: String(PLUGIN_META.version || '0.31.0'),
      updated_count: updated.length,
      updated_projects: updated,
      skipped_busy: skippedBusy,
      projects: scanProjects(outDir),
    },
  };
}

const activeSrtExports = new Set();

async function handleExportSrt(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const slug = String(data.project).trim();
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses oleh aksi lain — tunggu selesai sebelum ekspor SRT.` } };
  }

  const blender = detectBlender(settings.blender_exe, false);
  if (!blender.found || !blender.exe) {
    return { status: 400, body: { ok: false, error: 'Blender tidak ditemukan. Atur lokasi blender.exe terlebih dahulu.' } };
  }
  const checkScript = path.join(PLUGIN_ROOT, 'skills', 'blender-guided-demo', 'scripts', 'run_headless_check.py');
  if (!existsSync(checkScript)) {
    return { status: 500, body: { ok: false, error: 'Script run_headless_check.py tidak ditemukan.' } };
  }

  const args = ['--background', '--factory-startup', '--python-exit-code', '1'];
  if (settings.gpu_backend === 'opengl') {
    args.push('--gpu-backend', 'opengl');
  }
  args.push('--python', checkScript, '--', pDir, '--export-srt', '--no-save', `--lang=${settings.language || 'id'}`);

  activeSrtExports.add(slug);
  const startedAt = Date.now();
  try {
    const runResult = await new Promise((resolve) => {
      execFile(
        blender.exe,
        args,
        {
          cwd: pDir,
          timeout: 150000,
          maxBuffer: 4 * 1024 * 1024,
          windowsHide: true,
        },
        (error, stdout, stderr) => {
          resolve({
            exitCode: error ? (typeof error.code === 'number' ? error.code : 1) : 0,
            stdout: String(stdout || ''),
            stderr: String(stderr || ''),
          });
        },
      );
    });

    const durationS = Math.round(((Date.now() - startedAt) / 1000) * 10) / 10;
    const combined = `${runResult.stdout}\n${runResult.stderr}`;
    const okLine = combined.split(/\r?\n/).find((l) => l.includes('[SRT_EXPORT] OK')) || '';
    const srtRel = `exports/${slug}_subtitles.srt`;
    const chapRel = `exports/${slug}_chapters.txt`;
    const exported = runResult.exitCode === 0 && Boolean(okLine) && existsSync(path.join(pDir, srtRel));
    if (!exported) {
      return {
        status: 500,
        body: {
          ok: false,
          exported: false,
          duration_s: durationS,
          error: 'Gagal membuat subtitle SRT (pastikan core proyek sudah v0.8.0+ — klik Update Engine bila perlu).',
        },
      };
    }

    const stepsM = okLine.match(/steps=(\d+)/);
    const chapM = okLine.match(/chapters_count=(\d+)/);
    const totM = okLine.match(/total_s=([0-9.]+)/);
    return {
      status: 200,
      body: {
        ok: true,
        project: slug,
        exported: true,
        srt_file: srtRel,
        chapters_file: chapRel,
        steps_count: stepsM ? Number(stepsM[1]) : null,
        chapters_count: chapM ? Number(chapM[1]) : null,
        total_s: totM ? Number(totM[1]) : null,
        duration_s: durationS,
        projects: scanProjects(outDir),
      },
    };
  } finally {
    activeSrtExports.delete(slug);
  }
}

// Proteksi kontensi GPU/VRAM: hanya 1 proses render berat EEVEE/Cycles berjalan pada satu waktu (aman di GPU 2 GB)
let activeGpuRenderJob = null;

function gpuRenderBusyResponse() {
  if (!activeGpuRenderJob) return null;
  return {
    status: 409,
    body: {
      ok: false,
      error: `Proses render Blender lain sedang berjalan (${activeGpuRenderJob.kind}: "${activeGpuRenderJob.slug}") — tunggu selesai agar GPU tidak macet.`,
    },
  };
}

const activeHqRenders = new Set();

async function handleRenderHq(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const slug = String(data.project).trim();
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses oleh aksi lain — tunggu selesai sebelum Render HQ.` } };
  }
  const gpuBusy = gpuRenderBusyResponse();
  if (gpuBusy) return gpuBusy;

  const primaryBlend = findPrimaryBlendFile(pDir);
  const blendPath = primaryBlend ? path.join(pDir, primaryBlend) : null;
  if (!blendPath) {
    return { status: 404, body: { ok: false, error: 'File .blend belum tersedia. Jalankan Cek Headless terlebih dahulu.' } };
  }

  const blender = detectBlender(settings.blender_exe, false);
  if (!blender.found || !blender.exe) {
    return { status: 400, body: { ok: false, error: 'Blender tidak ditemukan.' } };
  }
  const renderScript = path.join(PLUGIN_ROOT, 'skills', 'blender-guided-demo', 'scripts', 'render_hq.py');
  if (!existsSync(renderScript)) {
    return { status: 500, body: { ok: false, error: 'Script render_hq.py tidak ditemukan.' } };
  }

  const samples = Math.min(256, Math.max(8, parseInt(data?.samples, 10) || 48));
  const resStr = typeof data?.res === 'string' && /^\d{3,4}x\d{3,4}$/i.test(data.res.trim()) ? data.res.trim() : '1920x1080';
  const devicePref = ['auto', 'cpu', 'gpu'].includes(String(data?.device || '').toLowerCase()) ? String(data.device).toLowerCase() : 'auto';
  const relOut = 'renders/hero_cycles_hq.png';
  const outPng = path.join(pDir, 'renders', 'hero_cycles_hq.png');
  const args = ['--background', '--factory-startup', '--python-exit-code', '1'];
  if (settings.gpu_backend === 'opengl') {
    args.push('--gpu-backend', 'opengl');
  }
  args.push('--python', renderScript, '--', blendPath, outPng, `--samples=${samples}`, `--res=${resStr}`, `--device=${devicePref}`);

  activeHqRenders.add(slug);
  activeGpuRenderJob = { kind: 'Render HQ', slug, startedAt: Date.now() };
  const startedAt = Date.now();
  try {
    const runResult = await new Promise((resolve) => {
      execFile(
        blender.exe,
        args,
        {
          cwd: pDir,
          timeout: 300000,
          maxBuffer: 4 * 1024 * 1024,
          windowsHide: true,
        },
        (error, stdout, stderr) => {
          resolve({
            exitCode: error ? (typeof error.code === 'number' ? error.code : 1) : 0,
            stdout: String(stdout || ''),
            stderr: String(stderr || ''),
          });
        },
      );
    });

    const durationS = Math.round(((Date.now() - startedAt) / 1000) * 10) / 10;
    const combined = `${runResult.stdout}\n${runResult.stderr}`;
    const okLine = combined.split(/\r?\n/).find((l) => l.includes('[HQ_RENDER] OK')) || '';
    const rendered = runResult.exitCode === 0 && Boolean(okLine) && existsSync(outPng);
    if (!rendered) {
      const failLine = combined.split(/\r?\n/).find((l) => l.includes('[HQ_RENDER] FAILED')) || `Exit code ${runResult.exitCode}`;
      return { status: 500, body: { ok: false, rendered: false, duration_s: durationS, error: failLine.trim() } };
    }

    const st = statSync(outPng);
    const sizeMb = Math.round((st.size / (1024 * 1024)) * 100) / 100;
    const engM = okLine.match(/engine=([A-Z_]+)/);
    const devM = okLine.match(/device=([^\s|]+)/);
    return {
      status: 200,
      body: {
        ok: true,
        project: slug,
        rendered: true,
        file: relOut,
        size_mb: sizeMb,
        samples,
        res: resStr,
        engine: engM ? engM[1] : 'CYCLES',
        device: devM ? devM[1] : 'CPU',
        duration_s: durationS,
        projects: scanProjects(outDir),
      },
    };
  } finally {
    activeHqRenders.delete(slug);
    if (activeGpuRenderJob?.slug === slug && activeGpuRenderJob?.kind === 'Render HQ') activeGpuRenderJob = null;
  }
}

const activeTurntables = new Set();

async function handleRenderTurntable(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const slug = String(data.project).trim();
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses oleh aksi lain — tunggu selesai sebelum Turntable MP4.` } };
  }
  const gpuBusy = gpuRenderBusyResponse();
  if (gpuBusy) return gpuBusy;

  const primaryBlend = findPrimaryBlendFile(pDir);
  const blendPath = primaryBlend ? path.join(pDir, primaryBlend) : null;
  if (!blendPath) {
    return { status: 404, body: { ok: false, error: 'File .blend belum tersedia. Jalankan Cek Headless terlebih dahulu.' } };
  }

  const blender = detectBlender(settings.blender_exe, false);
  if (!blender.found || !blender.exe) {
    return { status: 400, body: { ok: false, error: 'Blender tidak ditemukan.' } };
  }
  const ttScript = path.join(PLUGIN_ROOT, 'skills', 'blender-guided-demo', 'scripts', 'render_turntable.py');
  if (!existsSync(ttScript)) {
    return { status: 500, body: { ok: false, error: 'Script render_turntable.py tidak ditemukan di plugin.' } };
  }

  const frames = Math.min(240, Math.max(24, parseInt(data?.frames, 10) || 72));
  const fps = Math.min(60, Math.max(12, parseInt(data?.fps, 10) || 24));
  const samples = Math.min(64, Math.max(4, parseInt(data?.samples, 10) || 16));
  const resStr = typeof data?.res === 'string' && /^\d{3,4}x\d{3,4}$/i.test(data.res.trim()) ? data.res.trim() : '1280x720';
  const mode = String(data?.mode || 'turntable').trim().toLowerCase() === 'cinematic' ? 'cinematic' : 'turntable';
  const rawMood = String(data?.mood || settings.cinema_style || 'auto').trim().toLowerCase();
  const mood = ['auto', 'clean', 'moody', 'blueprint'].includes(rawMood) ? rawMood : 'auto';
  const relOut = `exports/${slug}_turntable.mp4`;
  const outMp4 = path.join(pDir, 'exports', `${slug}_turntable.mp4`);

  const args = ['--background', '--factory-startup', '--python-exit-code', '1'];
  if (settings.gpu_backend === 'opengl') {
    args.push('--gpu-backend', 'opengl');
  }
  args.push(
    '--python', ttScript,
    '--',
    blendPath, outMp4,
    `--frames=${frames}`,
    `--fps=${fps}`,
    `--res=${resStr}`,
    `--samples=${samples}`,
    `--mode=${mode}`,
    `--mood=${mood}`,
  );

  activeTurntables.add(slug);
  activeGpuRenderJob = { kind: 'Turntable MP4', slug, startedAt: Date.now() };
  const startedAt = Date.now();
  try {
    const runResult = await new Promise((resolve) => {
      execFile(
        blender.exe,
        args,
        {
          cwd: pDir,
          timeout: 600000,
          maxBuffer: 4 * 1024 * 1024,
          windowsHide: true,
        },
        (error, stdout, stderr) => {
          resolve({
            exitCode: error ? (typeof error.code === 'number' ? error.code : 1) : 0,
            stdout: String(stdout || ''),
            stderr: String(stderr || ''),
          });
        },
      );
    });

    const durationS = Math.round(((Date.now() - startedAt) / 1000) * 10) / 10;
    const combined = `${runResult.stdout}\n${runResult.stderr}`;
    const okLine = combined.split(/\r?\n/).find((l) => l.includes('[TURNTABLE] OK')) || '';
    const ok = runResult.exitCode === 0 && Boolean(okLine) && existsSync(outMp4);
    if (!ok) {
      const failLine = combined.split(/\r?\n/).find((l) => l.includes('[TURNTABLE] FAILED')) || `Exit code ${runResult.exitCode}`;
      return { status: 500, body: { ok: false, rendered: false, duration_s: durationS, error: failLine.trim() } };
    }

    const st = statSync(outMp4);
    const sizeMb = Math.round((st.size / (1024 * 1024)) * 100) / 100;
    return {
      status: 200,
      body: {
        ok: true,
        project: slug,
        rendered: true,
        mp4_file: relOut,
        mp4_path: outMp4,
        mp4_size_mb: sizeMb,
        frames,
        fps,
        res: resStr,
        mode,
        mood,
        duration_s: durationS,
        projects: scanProjects(outDir),
      },
    };
  } finally {
    activeTurntables.delete(slug);
    if (activeGpuRenderJob?.slug === slug && activeGpuRenderJob?.kind === 'Turntable MP4') activeGpuRenderJob = null;
  }
}

function handleGetProjectChapters(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const slug = String(data.project).trim();
  const chapRel = `exports/${slug}_chapters.txt`;
  const chapPath = path.join(pDir, chapRel);
  if (!existsSync(chapPath) || !isPathInsideReal(pDir, chapPath, false)) {
    return { status: 404, body: { ok: false, error: 'File chapters belum tersedia — klik Export SRT terlebih dahulu.' } };
  }
  const content = readFileSync(chapPath, 'utf8');
  return {
    status: 200,
    body: {
      ok: true,
      project: slug,
      chapters_file: chapRel,
      content,
    },
  };
}

const activeSheetRenders = new Set();

async function handleRenderSheet(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const slug = String(data.project).trim();
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses oleh aksi lain — tunggu selesai sebelum Update Thumbnail.` } };
  }
  const gpuBusy = gpuRenderBusyResponse();
  if (gpuBusy) return gpuBusy;
  const primaryBlend = findPrimaryBlendFile(pDir);
  const blendPath = primaryBlend ? path.join(pDir, primaryBlend) : null;
  if (!blendPath) {
    return { status: 404, body: { ok: false, error: 'File .blend belum tersedia di proyek ini.' } };
  }
  const blender = detectBlender(settings.blender_exe, false);
  if (!blender.found || !blender.exe) {
    return { status: 400, body: { ok: false, error: 'Blender tidak ditemukan.' } };
  }
  const sheetScript = path.join(PLUGIN_ROOT, 'skills', 'blender-guided-demo', 'scripts', 'render_sheet.py');
  if (!existsSync(sheetScript)) {
    return { status: 500, body: { ok: false, error: 'Script render_sheet.py tidak ditemukan di plugin.' } };
  }

  const relOut = 'renders/contact_sheet.png';
  const outPng = path.join(pDir, 'renders', 'contact_sheet.png');
  const args = ['--background', '--factory-startup', '--python-exit-code', '1'];
  if (settings.gpu_backend === 'opengl') args.push('--gpu-backend', 'opengl');
  args.push('--python', sheetScript, '--', blendPath, outPng);

  activeSheetRenders.add(slug);
  activeGpuRenderJob = { kind: 'Update Thumbnail', slug, startedAt: Date.now() };
  const startedAt = Date.now();
  try {
    const runResult = await new Promise((resolve) => {
      execFile(
        blender.exe,
        args,
        { cwd: pDir, timeout: 150000, maxBuffer: 4 * 1024 * 1024, windowsHide: true },
        (error, stdout, stderr) => {
          resolve({
            exitCode: error ? (typeof error.code === 'number' ? error.code : 1) : 0,
            combined: `${stdout || ''}\n${stderr || ''}`,
          });
        },
      );
    });
    const durationS = Math.round(((Date.now() - startedAt) / 1000) * 10) / 10;
    const okLine = runResult.combined.split(/\r?\n/).find((l) => l.includes('[SHEET_RENDER] OK')) || '';
    const ok = runResult.exitCode === 0 && Boolean(okLine) && existsSync(outPng);
    if (!ok) {
      const failLine = runResult.combined.split(/\r?\n/).find((l) => l.includes('[SHEET_RENDER] FAILED')) || `Exit code ${runResult.exitCode}`;
      return { status: 500, body: { ok: false, rendered: false, duration_s: durationS, error: failLine.trim() } };
    }
    return {
      status: 200,
      body: {
        ok: true,
        project: slug,
        rendered: true,
        file: relOut,
        duration_s: durationS,
        projects: scanProjects(outDir),
      },
    };
  } finally {
    activeSheetRenders.delete(slug);
    if (activeGpuRenderJob?.slug === slug && activeGpuRenderJob?.kind === 'Update Thumbnail') activeGpuRenderJob = null;
  }
}

function cleanupStaleProjectArtifacts(targetDir, slug, mode = 'all') {
  // Bersihkan artefak turunan model lama saat overwrite=true agar tidak bercampur dengan model baru
  const staleFiles = [
    path.join(targetDir, 'contact_sheet.png'),
    path.join(targetDir, 'contact_sheet_detail.png'),
    path.join(targetDir, 'ui_calibration_preview.png'),
    path.join(targetDir, 'renders', 'hero_cycles_hq.png'),
    path.join(targetDir, 'renders', 'clay_sheet.png'),
    path.join(targetDir, 'renders', 'validation_report.json'),
    path.join(targetDir, 'exports', `${slug}.glb`),
    path.join(targetDir, 'exports', `${slug}_turntable.mp4`),
    path.join(targetDir, 'exports', `${slug}_portable.zip`),
    path.join(targetDir, 'exports', `${slug}_subtitles.srt`),
    path.join(targetDir, 'exports', `${slug}_chapters.txt`),
  ];
  if (mode === 'sample') {
    // Jika menimpa bekas proyek Import dengan Demo Contoh, hapus sisa metadata & sumber import agar Galeri/QA tidak salah klasifikasi
    staleFiles.push(path.join(targetDir, 'import_plan.json'));
    staleFiles.push(path.join(targetDir, 'source_model.blend'));
  } else if (mode === 'import') {
    // Jika menimpa bekas proyek manual dengan hasil Import, bersihkan model_geometry.py usang
    staleFiles.push(path.join(targetDir, 'model_geometry.py'));
  }
  for (const fp of staleFiles) {
    try { if (existsSync(fp)) unlinkSync(fp); } catch {}
  }
  const rendersDir = path.join(targetDir, 'renders');
  if (existsSync(rendersDir)) {
    try {
      for (const f of readdirSync(rendersDir)) {
        if (/^detail_.*\.(png|jpg|jpeg|webp)$/i.test(f)) {
          try { unlinkSync(path.join(rendersDir, f)); } catch {}
        }
      }
    } catch {}
  }
  try {
    for (const f of readdirSync(targetDir)) {
      if (/_hasil\.blend\d*$/i.test(f)) {
        try { unlinkSync(path.join(targetDir, f)); } catch {}
      }
    }
  } catch {}
}

let sampleBusy = false;

async function handleCreateSampleDemo(data) {
  if (sampleBusy) {
    return { status: 409, body: { ok: false, error: 'Pembuatan demo contoh sedang berjalan.' } };
  }
  const gpuBusy = gpuRenderBusyResponse();
  if (gpuBusy) return gpuBusy;
  const rawSlug = typeof data?.slug === 'string' && data.slug.trim() ? data.slug.trim() : 'meja-minimalis-contoh';
  if (rawSlug === '.' || rawSlug === '..' || /[\\/:*?"<>|]/.test(rawSlug)) {
    return { status: 400, body: { ok: false, error: 'Nama folder contoh (slug) tidak valid.' } };
  }
  const slug = sanitizeSlug(rawSlug, false);
  if (!slug) {
    return { status: 400, body: { ok: false, error: 'Nama folder contoh (slug) tidak valid atau memakai nama khusus Windows.' } };
  }

  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  if (isOutputDirInvalidFile(outDir)) {
    return { status: 400, body: { ok: false, error: 'Folder output tidak valid — path tersebut adalah file, bukan folder.' } };
  }
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses — tunggu selesai terlebih dahulu.` } };
  }
  mkdirSync(outDir, { recursive: true });
  const targetDir = path.resolve(outDir, slug);
  if (!isPathInsidePrefix(outDir, targetDir)) {
    return { status: 400, body: { ok: false, error: 'Folder tujuan tidak valid.' } };
  }
  if (existsSync(targetDir) && data?.overwrite !== true) {
    return { status: 409, body: { ok: false, error: `Folder contoh "${slug}" sudah ada di Galeri.` } };
  }
  const existedBefore = existsSync(targetDir);

  const blender = detectBlender(settings.blender_exe, false);
  if (!blender.found || !blender.exe) {
    return { status: 400, body: { ok: false, error: 'Blender tidak ditemukan. Atur lokasi blender.exe terlebih dahulu.' } };
  }

  const skillRoot = path.join(PLUGIN_ROOT, 'skills', 'blender-guided-demo');
  const scriptsDir = path.join(skillRoot, 'scripts');
  const tplDir = path.join(skillRoot, 'templates');
  const checkScript = path.join(scriptsDir, 'run_headless_check.py');
  for (const reqFile of [
    path.join(scriptsDir, 'blender_demo_core.py'),
    path.join(scriptsDir, 'blender_demo_materials.py'),
    path.join(scriptsDir, 'Jalankan Demo.bat'),
    path.join(tplDir, 'model_geometry_template.py'),
    path.join(tplDir, 'model_demo_template.py'),
    checkScript,
  ]) {
    if (!existsSync(reqFile)) {
      return { status: 500, body: { ok: false, error: `File template tidak ditemukan: ${path.basename(reqFile)}` } };
    }
  }

  sampleBusy = true;
  activeGpuRenderJob = { kind: 'Demo Contoh', slug, startedAt: Date.now() };
  const startedAt = Date.now();
  try {
    if (existedBefore) cleanupStaleProjectArtifacts(targetDir, slug, 'sample');
    mkdirSync(path.join(targetDir, 'renders'), { recursive: true });
    for (const rf of ['blender_demo_core.py', 'blender_demo_materials.py', 'Jalankan Demo.bat']) {
      copyFileSync(path.join(scriptsDir, rf), path.join(targetDir, rf));
    }
    copyFileSync(path.join(tplDir, 'model_geometry_template.py'), path.join(targetDir, 'model_geometry.py'));
    const demoSrc = readFileSync(path.join(tplDir, 'model_demo_template.py'), 'utf8')
      .replace('title="Demo Model 3D"', () => 'title="Meja Minimalis (Demo Contoh)"')
      .replace('blend_filename="model_hasil.blend"', () => `blend_filename="${slug}_hasil.blend"`);
    writeFileSync(path.join(targetDir, 'model_demo.py'), demoSrc, 'utf8');

    const baseFlags = ['--background', '--factory-startup', '--python-exit-code', '1'];
    if (settings.gpu_backend === 'opengl') baseFlags.push('--gpu-backend', 'opengl');

    const sheetOut = path.join(targetDir, 'renders', 'contact_sheet.png');
    const geomRes = await new Promise((resolve) => {
      execFile(
        blender.exe,
        [...baseFlags, '--python', path.join(targetDir, 'model_geometry.py'), '--', sheetOut],
        { cwd: targetDir, timeout: 150000, maxBuffer: 4 * 1024 * 1024, windowsHide: true },
        (error, stdout, stderr) => resolve({
          exitCode: error ? (typeof error.code === 'number' ? error.code : 1) : 0,
          combined: `${stdout || ''}\n${stderr || ''}`,
        }),
      );
    });
    const sheetOk = geomRes.exitCode === 0 && existsSync(sheetOut);

    const qaRes = await new Promise((resolve) => {
      execFile(
        blender.exe,
        [...baseFlags, '--python', checkScript, '--', targetDir, '--export-srt', '--save-blend', `--lang=${settings.language || 'id'}`],
        { cwd: targetDir, timeout: 150000, maxBuffer: 4 * 1024 * 1024, windowsHide: true },
        (error, stdout, stderr) => {
          resolve({
            exitCode: error ? (typeof error.code === 'number' ? error.code : 1) : 0,
            combined: `${stdout || ''}\n${stderr || ''}`,
          });
        },
      );
    });

    const durationS = Math.round(((Date.now() - startedAt) / 1000) * 10) / 10;
    const qaPassed = qaRes.exitCode === 0 && qaRes.combined.includes('[CHECK] ALL_PASSED!');
    if (!qaPassed && !sheetOk) {
      if (!existedBefore) {
        try { rmSync(targetDir, { recursive: true, force: true }); } catch {}
      }
      return {
        status: 500,
        body: {
          ok: false,
          created: false,
          duration_s: durationS,
          error: `Gagal menyiapkan demo contoh (geometry exit=${geomRes.exitCode}, qa exit=${qaRes.exitCode}).`,
        },
      };
    }
    return {
      status: 200,
      body: {
        ok: true,
        created: true,
        slug,
        title: 'Meja Minimalis (Demo Contoh)',
        sheet_ok: sheetOk,
        qa_passed: qaPassed,
        duration_s: durationS,
        projects: scanProjects(outDir),
      },
    };
  } finally {
    sampleBusy = false;
    if (activeGpuRenderJob?.kind === 'Demo Contoh' && activeGpuRenderJob?.slug === slug) activeGpuRenderJob = null;
  }
}

const activeZipExports = new Set();

function handleExportConfig() {
  const s = loadSettings();
  const portableSettings = {
    ...s,
    output_dir: '',
    blender_exe: '',
  };
  return {
    status: 200,
    body: {
      ok: true,
      bundle: {
        schema_version: 1,
        service: 'agy-blender-demo',
        plugin_version: String(PLUGIN_META.version || '0.31.0'),
        exported_at: new Date().toISOString(),
        settings: portableSettings,
        ui_calibration: loadGlobalCalibration(),
      },
    },
  };
}

function handleImportConfig(data) {
  const src = (data && typeof data === 'object' && !Array.isArray(data) && data.bundle && typeof data.bundle === 'object' && !Array.isArray(data.bundle)) ? data.bundle : data;
  if (!src || typeof src !== 'object' || Array.isArray(src) || (!src.settings && !src.ui_calibration)) {
    return { status: 400, body: { ok: false, error: 'File JSON backup tidak valid — harus berisi "settings" atau "ui_calibration".' } };
  }
  const current = loadSettings();
  let savedSettings = current;
  if (src.settings && typeof src.settings === 'object' && !Array.isArray(src.settings)) {
    const incoming = { ...src.settings };
    if (data?.include_paths !== true) {
      incoming.output_dir = current.output_dir;
      incoming.blender_exe = current.blender_exe;
    } else if (typeof incoming.output_dir === 'string' && incoming.output_dir.trim()) {
      const candOut = resolveOutputDir({ output_dir: incoming.output_dir });
      if (isOutputDirInvalidFile(candOut)) {
        return { status: 400, body: { ok: false, error: 'Folder output pada JSON backup tidak valid (berupa file, bukan folder).' } };
      }
    }
    savedSettings = saveSettingsAtomic({
      ...current,
      ...incoming,
      features: {
        ...current.features,
        ...(incoming.features && typeof incoming.features === 'object' ? incoming.features : {}),
      },
    });
  }
  let savedCal = loadGlobalCalibration();
  if (src.ui_calibration && typeof src.ui_calibration === 'object' && !Array.isArray(src.ui_calibration)) {
    savedCal = sanitizeCalibration(src.ui_calibration);
    saveCalibrationAtomic(savedCal);
  }
  const resolvedOutputDir = resolveOutputDir(savedSettings);
  return {
    status: 200,
    body: {
      ok: true,
      imported: true,
      settings: savedSettings,
      calibration: savedCal,
      resolved_output_dir: resolvedOutputDir,
      blender: detectBlender(savedSettings.blender_exe, true),
      projects: scanProjects(resolvedOutputDir),
    },
  };
}

function handleGetProjectPlan(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const planPath = path.join(pDir, 'import_plan.json');
  if (!existsSync(planPath) || !isPathInsideReal(pDir, planPath, false)) {
    return { status: 404, body: { ok: false, error: 'Editor Bab hanya tersedia untuk proyek hasil + Import Model 3D.' } };
  }
  const plan = readJsonSafe(planPath, null);
  if (!plan || !Array.isArray(plan.chapters)) {
    return { status: 500, body: { ok: false, error: 'File import_plan.json tidak valid.' } };
  }
  return { status: 200, body: { ok: true, project: String(data.project).trim(), plan } };
}

function handlePutProjectPlan(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const slug = String(data.project).trim();
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses — tunggu selesai sebelum mengubah urutan bab.` } };
  }
  const planPath = path.join(pDir, 'import_plan.json');
  if (!existsSync(planPath) || !isPathInsideReal(pDir, planPath, false)) {
    return { status: 404, body: { ok: false, error: 'File import_plan.json tidak ditemukan.' } };
  }
  const plan = readJsonSafe(planPath, null);
  if (!plan || !Array.isArray(plan.chapters)) {
    return { status: 500, body: { ok: false, error: 'File import_plan.json rusak.' } };
  }

  if (typeof data?.title === 'string' && data.title.trim()) {
    plan.title = data.title.trim().slice(0, 120);
  }
  if (['mixed', 'scale', 'slide'].includes(data?.anim)) {
    plan.anim = data.anim;
  }
  const rawFront = String(data?.front_axis || '').toUpperCase();
  if (['-Y', '+Y', '+X', '-X'].includes(rawFront)) {
    plan.front_axis = rawFront;
    plan.front_axis_source = 'manual';
  }
  if (typeof data?.include_wireframe === 'boolean') {
    plan.include_wireframe = data.include_wireframe;
  }
  if (typeof data?.interior_mode === 'boolean') {
    plan.interior_mode = data.interior_mode;
  }

  if (Array.isArray(data?.chapters)) {
    if (data.chapters.length === 0) {
      return { status: 400, body: { ok: false, error: 'Daftar bab tidak boleh kosong.' } };
    }
    const validObjSet = new Set(Array.isArray(plan.object_names) ? plan.object_names : []);
    const cleanChapters = [];
    const seenObjs = new Set();
    let duplicateObj = null;
    for (const ch of data.chapters) {
      if (!ch || !Array.isArray(ch.groups)) continue;
      const cleanTitle = String(ch.title || '').trim().slice(0, 80) || `Bab ${cleanChapters.length + 1}`;
      const cleanGroups = [];
      for (const grp of ch.groups) {
        if (!Array.isArray(grp)) continue;
        const names = grp.filter((n) => typeof n === 'string' && (validObjSet.size === 0 || validObjSet.has(n)));
        if (names.length > 0) {
          for (const n of names) {
            if (seenObjs.has(n)) {
              duplicateObj = n;
              break;
            }
            seenObjs.add(n);
          }
          if (duplicateObj) break;
          cleanGroups.push(names);
        }
      }
      if (duplicateObj) break;
      if (cleanGroups.length > 0) {
        cleanChapters.push({ title: cleanTitle, groups: cleanGroups });
      }
    }
    if (duplicateObj) {
      return { status: 400, body: { ok: false, error: `Objek "${duplicateObj}" terduplikasi di lebih dari satu bab/langkah.` } };
    }
    if (cleanChapters.length === 0) {
      return { status: 400, body: { ok: false, error: 'Daftar bab tidak boleh kosong.' } };
    }
    if (validObjSet.size > 0 && seenObjs.size !== validObjSet.size) {
      return { status: 400, body: { ok: false, error: 'Perubahan bab harus tetap menyertakan seluruh objek model.' } };
    }
    plan.chapters = cleanChapters;
  }

  const buildSteps = plan.chapters.reduce((acc, ch) => acc + (Array.isArray(ch.groups) ? ch.groups.length : 0), 0);
  const editCount = Array.isArray(plan.edit_heroes) ? plan.edit_heroes.length : (plan.hero_mesh ? 1 : 0);
  const modRampCount = Array.isArray(plan.modifier_ramps) ? plan.modifier_ramps.length : 0;
  const mechCount = Array.isArray(plan.mechanical_tests) ? plan.mechanical_tests.length : 0;
  const focusCount = Array.isArray(plan.focus_steps) ? plan.focus_steps.length : 0;
  const matCount = Array.isArray(plan.material_groups) && plan.material_groups.length > 0 ? plan.material_groups.length : 1;
  const studioSteps = plan.staged_studio ? 5 : 1;
  plan.total_steps = 2 + buildSteps + editCount + modRampCount + mechCount + focusCount + (plan.include_wireframe ? 1 : 0) + matCount + studioSteps + 1;

  const tmpPlan = `${planPath}.tmp.${process.pid}`;
  writeFileSync(tmpPlan, JSON.stringify(plan, null, 2) + '\n', 'utf8');
  try {
    renameSync(tmpPlan, planPath);
  } catch {
    copyFileSync(tmpPlan, planPath);
    try { unlinkSync(tmpPlan); } catch {}
  }

  // Sinkronkan juga literal demo_title & total_steps di model_demo.py (pakai fungsi replacer agar karakter '$' aman!)
  const demoPy = path.join(pDir, 'model_demo.py');
  if (existsSync(demoPy)) {
    try {
      let src = readFileSync(demoPy, 'utf8');
      src = src.replace(/^demo_title\s*=\s*.*$/m, () => `demo_title = ${JSON.stringify(plan.title)}`);
      src = src.replace(/^total_steps\s*=\s*\d+$/m, () => `total_steps = ${plan.total_steps}`);
      writeFileSync(demoPy, src, 'utf8');
    } catch {}
  }

  return {
    status: 200,
    body: {
      ok: true,
      project: slug,
      saved: true,
      total_steps: plan.total_steps,
      plan,
      projects: scanProjects(outDir),
    },
  };
}

function copyDirClean(srcDir, dstDir, skipZipName) {
  mkdirSync(dstDir, { recursive: true });
  for (const entry of readdirSync(srcDir, { withFileTypes: true })) {
    const nm = entry.name;
    if (entry.isSymbolicLink()) continue;
    if (nm === '__pycache__' || nm.startsWith('.source_model.tmp') || nm.endsWith('.pyc') || /\.blend\d+$/i.test(nm) || /\.tmp$/i.test(nm)) continue;
    const srcPath = path.join(srcDir, nm);
    const dstPath = path.join(dstDir, nm);
    if (entry.isDirectory()) {
      copyDirClean(srcPath, dstPath, skipZipName);
    } else if (entry.isFile()) {
      if (skipZipName && nm.toLowerCase() === skipZipName.toLowerCase()) continue;
      copyFileSync(srcPath, dstPath);
    }
  }
}

async function handleExportZip(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const slug = String(data.project).trim();
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses — tunggu selesai sebelum mengemas ZIP.` } };
  }

  const zipName = `${slug}_portable.zip`;
  const relZip = `exports/${zipName}`;
  const outZip = path.join(pDir, 'exports', zipName);
  const tmpRoot = path.join(os.tmpdir(), `agy-zip-${slug}-${Date.now()}`);
  const stageDir = path.join(tmpRoot, slug);

  activeZipExports.add(slug);
  const startedAt = Date.now();
  try {
    mkdirSync(path.dirname(outZip), { recursive: true });
    copyDirClean(pDir, stageDir, zipName);
    // Gunakan .NET ZipFile langsung (100% aman untuk folder mengandung kurung siku '[...]', '&', spasi, & Unicode di PowerShell 5.1!)
    const srcEsc = tmpRoot.replace(/'/g, "''");
    const dstEsc = outZip.replace(/'/g, "''");
    const psCmd = `Add-Type -AssemblyName System.IO.Compression.FileSystem; if (Test-Path -LiteralPath '${dstEsc}') { Remove-Item -LiteralPath '${dstEsc}' -Force }; [System.IO.Compression.ZipFile]::CreateFromDirectory('${srcEsc}', '${dstEsc}', [System.IO.Compression.CompressionLevel]::Optimal, $false)`;
    await new Promise((resolve, reject) => {
      execFile(
        'powershell.exe',
        ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', psCmd],
        { timeout: 180000, windowsHide: true },
        (err) => (err ? reject(err) : resolve()),
      );
    });
    if (!existsSync(outZip)) {
      return { status: 500, body: { ok: false, error: 'File ZIP tidak terbentuk.' } };
    }
    const st = statSync(outZip);
    const sizeMb = Math.round((st.size / (1024 * 1024)) * 100) / 100;
    const durationS = Math.round(((Date.now() - startedAt) / 1000) * 10) / 10;
    return {
      status: 200,
      body: {
        ok: true,
        project: slug,
        exported: true,
        zip_file: relZip,
        zip_path: outZip,
        zip_size_mb: sizeMb,
        duration_s: durationS,
        projects: scanProjects(outDir),
      },
    };
  } catch (err) {
    return { status: 500, body: { ok: false, error: `Export ZIP gagal: ${String(err?.message || err)}` } };
  } finally {
    activeZipExports.delete(slug);
    try { rmSync(tmpRoot, { recursive: true, force: true }); } catch {}
  }
}

function handleProjectVideoJson(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
  }
  const slug = String(data.project).trim();
  const mp4Path = path.join(pDir, 'exports', `${slug}_turntable.mp4`);
  if (!existsSync(mp4Path) || !isPathInsideReal(pDir, mp4Path, false)) {
    return { status: 404, body: { ok: false, error: 'Video Turntable MP4 belum tersedia.' } };
  }
  const st = statSync(mp4Path);
  if (st.size > 25 * 1024 * 1024) {
    return { status: 413, body: { ok: false, error: 'File MP4 melebihi 25 MB untuk mode inline sidecar — buka langsung di Folder.' } };
  }
  const b64 = readFileSync(mp4Path).toString('base64');
  return {
    status: 200,
    body: {
      ok: true,
      mime: 'video/mp4',
      size_mb: Math.round((st.size / (1024 * 1024)) * 100) / 100,
      dataUrl: `data:video/mp4;base64,${b64}`,
    },
  };
}

function isProjectBusy(slug) {
  if (!slug) return false;
  return (
    activeHeadlessChecks.has(slug)
    || activeGlbExports.has(slug)
    || activeSrtExports.has(slug)
    || activeHqRenders.has(slug)
    || activeTurntables.has(slug)
    || activeSheetRenders.has(slug)
    || activeZipExports.has(slug)
    || (activeGpuRenderJob !== null && activeGpuRenderJob.slug === slug)
  );
}

function handleDeleteProject(data) {
  if (data?.confirm !== true) {
    return { status: 400, body: { ok: false, error: 'Konfirmasi hapus (confirm: true) diperlukan.' } };
  }
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  const pDir = resolveSafeProjectDir(outDir, data?.project);
  if (!pDir) {
    return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid atau tidak ditemukan.' } };
  }
  const slug = String(data.project).trim();
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses — tunggu selesai sebelum menghapus.` } };
  }
  try {
    rmSync(pDir, { recursive: true, force: true });
    return {
      status: 200,
      body: {
        ok: true,
        deleted: true,
        project: slug,
        projects: scanProjects(outDir),
      },
    };
  } catch (err) {
    return { status: 500, body: { ok: false, error: `Gagal menghapus proyek: ${String(err?.message || err)}` } };
  }
}

let updateApplying = false;

async function handleUpdateApply(data) {
  // Keamanan ketat: tolak override repositori tidak resmi via HTTP API
  if (data && data.repo && String(data.repo).trim() !== GITHUB_REPO_SLUG) {
    return { status: 400, body: { ok: false, error: 'Override repositori ditolak — updater hanya mengizinkan repositori resmi.' } };
  }
  if (updateApplying) {
    return { status: 409, body: { ok: false, error: 'Proses update sedang berlangsung.' } };
  }

  const chk = await handleUpdateCheck(true);
  const info = chk.body;
  if (info.offline) {
    return { status: 503, body: { ok: false, error: 'Tidak dapat menghubungi GitHub saat ini (offline).' } };
  }
  if (!info.update_available && data?.force !== true) {
    return {
      status: 200,
      body: {
        ok: true,
        updated: false,
        current_version: info.current_version,
        latest_version: info.latest_version,
        message: `Plugin sudah berada pada versi terbaru (v${info.current_version}).`,
      },
    };
  }

  const tag = `v${info.latest_version}`;
  if (!/^v[0-9]+\.[0-9]+\.[0-9]+(?:-[a-zA-Z0-9.]+)?$/.test(tag)) {
    return { status: 400, body: { ok: false, error: `Tag rilis tidak valid: ${tag}` } };
  }

  const zipUrl = `https://github.com/${GITHUB_REPO_SLUG}/archive/refs/tags/${tag}.zip`;
  const tmpRoot = path.join(os.tmpdir(), `agy-blender-demo-upd-${Date.now()}`);
  const zipPath = path.join(tmpRoot, `${tag}.zip`);
  const extractDir = path.join(tmpRoot, 'extract');

  updateApplying = true;
  try {
    mkdirSync(extractDir, { recursive: true });
    const res = await fetch(zipUrl, {
      headers: { 'User-Agent': `agy-blender-demo/${info.current_version}` },
      signal: AbortSignal.timeout(30000),
    });
    if (!res.ok) {
      return { status: 502, body: { ok: false, error: `Gagal mengunduh rilis ${tag} (HTTP ${res.status}).` } };
    }
    const ab = await res.arrayBuffer();
    writeFileSync(zipPath, Buffer.from(ab));

    // Ekstrak via .NET ZipFile (aman untuk path %TEMP% bertanda kurung siku '[...]') & verifikasi plugin.json resmi
    const zipEsc = zipPath.replace(/'/g, "''");
    const extEsc = extractDir.replace(/'/g, "''");
    await new Promise((resolve, reject) => {
      execFile(
        'powershell.exe',
        ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', `Add-Type -AssemblyName System.IO.Compression.FileSystem; [System.IO.Compression.ZipFile]::ExtractToDirectory('${zipEsc}', '${extEsc}')`],
        { timeout: 60000, windowsHide: true },
        (err) => (err ? reject(err) : resolve()),
      );
    });

    const sub = readdirSync(extractDir, { withFileTypes: true }).find((d) => d.isDirectory());
    if (!sub) {
      return { status: 500, body: { ok: false, error: 'Arsip rilis kosong.' } };
    }
    const pkgDir = path.join(extractDir, sub.name);
    const meta = readJsonSafe(path.join(pkgDir, 'plugin.json'), null);
    const installPs1 = path.join(pkgDir, 'install.ps1');
    if (!meta || meta.name !== 'agy-blender-demo' || !existsSync(installPs1)) {
      return { status: 500, body: { ok: false, error: 'Validasi paket gagal — plugin.json atau install.ps1 tidak valid.' } };
    }

    // Gunakan -SkipStudioRestart agar respons HTTP 200 terkirim dulu ke browser sebelum server standalone restart!
    await new Promise((resolve, reject) => {
      execFile(
        'powershell.exe',
        ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', installPs1, '-SkipStudioRestart'],
        { cwd: pkgDir, timeout: 60000, windowsHide: true },
        (err) => (err ? reject(err) : resolve()),
      );
    });

    if (standaloneServerActive) {
      const installedMain = path.join(os.homedir(), '.gemini', 'config', 'plugins', 'agy-blender-demo', 'sidecars', 'blender_studio', 'main.mjs');
      const nodeEsc = process.execPath.replace(/'/g, "''");
      const mainEsc = installedMain.replace(/'/g, "''");
      const activePort = parsePort();
      const portArg = activePort !== 24280 ? ` --port=${activePort}` : '';
      const restartCmd = `Start-Sleep -Milliseconds 650; Stop-Process -Id ${process.pid} -Force -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 350; $c = '"${nodeEsc}" "${mainEsc}" --standalone${portArg}'; try { $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $c } -ErrorAction Stop; if ($r.ReturnValue -ne 0) { throw 'wmi' } } catch { Start-Process -FilePath '${nodeEsc}' -ArgumentList '"${mainEsc}" --standalone${portArg}' -WindowStyle Hidden }`;
      try {
        const helper = spawn('powershell.exe', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-WindowStyle', 'Hidden', '-Command', restartCmd], {
          detached: true,
          stdio: 'ignore',
          windowsHide: true,
        });
        helper.unref();
      } catch {}
    }

    updateCache = { checkedAt: 0, data: null };
    return {
      status: 200,
      body: {
        ok: true,
        updated: true,
        from_version: info.current_version,
        to_version: info.latest_version,
        message: `Berhasil diperbarui ke v${info.latest_version}! Memuat ulang Studio otomatis…`,
      },
    };
  } catch (err) {
    return { status: 500, body: { ok: false, error: `Update gagal: ${String(err?.message || err)}` } };
  } finally {
    updateApplying = false;
    try { rmSync(tmpRoot, { recursive: true, force: true }); } catch {}
  }
}

let importBusy = false;

const SUPPORTED_3D_EXTS = new Set(['.blend', '.glb', '.gltf', '.fbx', '.obj', '.stl']);

async function handlePickBlendFile() {
  try {
    const psCmd = [
      '[Console]::OutputEncoding = [System.Text.Encoding]::UTF8',
      'Add-Type -AssemblyName System.Windows.Forms',
      '$top = New-Object System.Windows.Forms.Form',
      '$top.TopMost = $true',
      '$top.ShowInTaskbar = $false',
      '$top.StartPosition = [System.Windows.Forms.FormStartPosition]::CenterScreen',
      '$top.Size = New-Object System.Drawing.Size(1, 1)',
      '$dlg = New-Object System.Windows.Forms.OpenFileDialog',
      '$dlg.Title = "Pilih Model 3D (.blend / .glb / .gltf / .fbx / .obj / .stl)"',
      '$dlg.Filter = "3D Models (*.blend;*.glb;*.gltf;*.fbx;*.obj;*.stl)|*.blend;*.glb;*.gltf;*.fbx;*.obj;*.stl|Blender (*.blend)|*.blend|glTF / GLB (*.glb;*.gltf)|*.glb;*.gltf|FBX (*.fbx)|*.fbx|OBJ (*.obj)|*.obj|STL (*.stl)|*.stl|All Files (*.*)|*.*"',
      '$dlg.CheckFileExists = $true',
      'try { if ($dlg.ShowDialog($top) -eq [System.Windows.Forms.DialogResult]::OK) { Write-Output $dlg.FileName } } finally { $top.Dispose() }',
    ].join('; ');
    const chosen = await new Promise((resolve, reject) => {
      execFile(
        'powershell.exe',
        ['-NoProfile', '-STA', '-ExecutionPolicy', 'Bypass', '-Command', psCmd],
        { timeout: 120000, windowsHide: true },
        (err, stdout) => (err ? reject(err) : resolve(String(stdout || '').trim())),
      );
    });
    if (!chosen) return { status: 200, body: { ok: true, canceled: true } };
    const stem = path.basename(chosen, path.extname(chosen));
    return {
      status: 200,
      body: {
        ok: true,
        canceled: false,
        path: chosen,
        suggested_title: prettifySlug(stem),
        suggested_slug: sanitizeSlug(stem, true),
      },
    };
  } catch (err) {
    return { status: 500, body: { ok: false, error: `Gagal membuka dialog file: ${String(err?.message || err)}` } };
  }
}

async function handleImportBlend(data) {
  if (importBusy) {
    return { status: 409, body: { ok: false, error: 'Proses import model 3D lain sedang berjalan.' } };
  }
  const gpuBusy = gpuRenderBusyResponse();
  if (gpuBusy) return gpuBusy;
  const rawPath = typeof data?.blend_path === 'string' ? data.blend_path.trim().replace(/^["']|["']$/g, '') : '';
  const ext = path.extname(rawPath).toLowerCase();
  if (!rawPath || !SUPPORTED_3D_EXTS.has(ext)) {
    return { status: 400, body: { ok: false, error: 'Pilih file model 3D yang valid (.blend, .glb, .gltf, .fbx, .obj, atau .stl).' } };
  }
  const resolvedBlend = path.resolve(rawPath);
  if (!existsSync(resolvedBlend)) {
    return { status: 404, body: { ok: false, error: `File model 3D tidak ditemukan: ${resolvedBlend}` } };
  }
  if (!isRegularFile(resolvedBlend)) {
    return { status: 400, body: { ok: false, error: `Path sumber bukan file model 3D (berupa folder): ${resolvedBlend}` } };
  }

  const hasExplicitSlug = typeof data?.slug === 'string' && Boolean(data.slug.trim());
  const rawSlug = hasExplicitSlug
    ? data.slug.trim()
    : path.basename(resolvedBlend, path.extname(resolvedBlend));
  const slug = sanitizeSlug(rawSlug, !hasExplicitSlug);
  if (!slug) {
    return { status: 400, body: { ok: false, error: 'Nama folder proyek (slug) tidak valid atau memakai nama khusus Windows.' } };
  }

  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  if (isOutputDirInvalidFile(outDir)) {
    return { status: 400, body: { ok: false, error: 'Folder output tidak valid — path tersebut adalah file, bukan folder.' } };
  }
  if (isProjectBusy(slug)) {
    return { status: 409, body: { ok: false, error: `Proyek "${slug}" sedang diproses — tunggu selesai terlebih dahulu.` } };
  }
  mkdirSync(outDir, { recursive: true });
  const targetDir = path.resolve(outDir, slug);
  if (!isPathInsidePrefix(outDir, targetDir)) {
    return { status: 400, body: { ok: false, error: 'Folder tujuan tidak valid.' } };
  }
  const existedBefore = existsSync(targetDir);
  if (existedBefore && data?.overwrite !== true) {
    return { status: 409, body: { ok: false, error: `Folder "${slug}" sudah ada. Ganti nama proyek atau centang timpa (overwrite).` } };
  }

  const blender = detectBlender(settings.blender_exe, false);
  if (!blender.found || !blender.exe) {
    return { status: 400, body: { ok: false, error: 'Blender tidak ditemukan. Atur lokasi blender.exe terlebih dahulu.' } };
  }

  const importScript = path.join(PLUGIN_ROOT, 'skills', 'blender-guided-demo', 'scripts', 'import_blend_to_demo.py');
  const checkScript = path.join(PLUGIN_ROOT, 'skills', 'blender-guided-demo', 'scripts', 'run_headless_check.py');
  if (!existsSync(importScript) || !existsSync(checkScript)) {
    return { status: 500, body: { ok: false, error: 'Script import_blend_to_demo.py tidak ditemukan di plugin.' } };
  }

  const title = (typeof data?.title === 'string' && data.title.trim()) ? data.title.trim().slice(0, 120) : prettifySlug(slug);
  const preset = PRESET_MAP.has(String(data?.preset || '').toLowerCase()) ? String(data.preset).toLowerCase() : settings.detail_preset;
  const order = ['smart', 'bottom_up', 'collection', 'size_desc'].includes(data?.order) ? data.order : 'smart';
  const anim = ['mixed', 'scale', 'slide'].includes(data?.anim) ? data.anim : 'mixed';
  const rawFront = String(data?.front_axis || 'AUTO').toUpperCase();
  const frontAxis = ['AUTO', '-Y', '+Y', '+X', '-X'].includes(rawFront) ? rawFront : 'AUTO';
  const autoGround = data?.auto_ground !== false;
  const autoCenter = data?.auto_center !== false;
  const autoSplit = data?.auto_split !== false;
  const interior = data?.interior === true;

  const baseFlags = ['--background', '--factory-startup', '--python-exit-code', '1'];
  if (settings.gpu_backend === 'opengl') baseFlags.push('--gpu-backend', 'opengl');

  const importArgs = [
    ...baseFlags,
    '--python', importScript,
    '--',
    resolvedBlend,
    targetDir,
    `--title=${title}`,
    `--preset=${preset}`,
    `--order=${order}`,
    `--anim=${anim}`,
    `--front=${frontAxis}`,
    `--auto-ground=${autoGround ? '1' : '0'}`,
    `--auto-center=${autoCenter ? '1' : '0'}`,
    `--auto-split=${autoSplit ? '1' : '0'}`,
    `--interior=${interior ? '1' : '0'}`,
    `--lang=${settings.language || 'id'}`,
  ];

  importBusy = true;
  activeGpuRenderJob = { kind: 'Import Model 3D', slug, startedAt: Date.now() };
  const startedAt = Date.now();
  try {
    const step1 = await new Promise((resolve) => {
      execFile(blender.exe, importArgs, { timeout: 180000, maxBuffer: 4 * 1024 * 1024, windowsHide: true }, (error, stdout, stderr) => {
        resolve({
          exitCode: error ? (typeof error.code === 'number' ? error.code : 1) : 0,
          combined: `${stdout || ''}\n${stderr || ''}`,
        });
      });
    });

    const okImport = step1.exitCode === 0 && step1.combined.includes('[IMPORT_BLEND] OK');
    if (!okImport) {
      if (!existedBefore) {
        try { rmSync(targetDir, { recursive: true, force: true }); } catch {}
      }
      const failLine = step1.combined.split(/\r?\n/).find((l) => l.includes('[IMPORT_BLEND] FAILED')) || `Exit code ${step1.exitCode}`;
      return { status: 500, body: { ok: false, error: failLine.trim() } };
    }
    if (existedBefore) {
      cleanupStaleProjectArtifacts(targetDir, slug, 'import');
    }

    // Verifikasi otomatis headless + buat <slug>_hasil.blend + subtitle SRT & YouTube Chapters!
    const step2 = await new Promise((resolve) => {
      execFile(
        blender.exe,
        [...baseFlags, '--python', checkScript, '--', targetDir, '--export-srt', '--save-blend', `--lang=${settings.language || 'id'}`],
        { cwd: targetDir, timeout: 180000, maxBuffer: 4 * 1024 * 1024, windowsHide: true },
        (error, stdout, stderr) => {
          resolve({
            exitCode: error ? (typeof error.code === 'number' ? error.code : 1) : 0,
            combined: `${stdout || ''}\n${stderr || ''}`,
          });
        },
      );
    });

    const durationS = Math.round(((Date.now() - startedAt) / 1000) * 10) / 10;
    const qaPassed = step2.exitCode === 0 && step2.combined.includes('[CHECK] ALL_PASSED!');
    const auditLine = step2.combined.split(/\r?\n/).map((l) => l.trim()).reverse().find((l) => l.startsWith('[AUDIT]')) || '';
    const okLine = step1.combined.split(/\r?\n/).find((l) => l.includes('[IMPORT_BLEND] OK')) || '';
    const objsM = okLine.match(/objs=(\d+)/);
    const stepsM = okLine.match(/steps=(\d+)/);
    const frontM = okLine.match(/front=([^\s|]+)/);
    const texM = okLine.match(/packed_tex=(\d+)/);
    const missTexM = okLine.match(/missing_tex=(\d+)/);
    const fmtM = okLine.match(/fmt=([a-z0-9]+)/i);
    const importedPlan = readJsonSafe(path.join(targetDir, 'import_plan.json'), null);
    const missingTextures = Array.isArray(importedPlan?.missing_textures) ? importedPlan.missing_textures.slice(0, 6) : [];
    const missingTexturesCount = missTexM ? Number(missTexM[1]) : (Array.isArray(importedPlan?.missing_textures) ? importedPlan.missing_textures.length : 0);

    return {
      status: 200,
      body: {
        ok: true,
        imported: true,
        source_format: fmtM ? fmtM[1].toLowerCase() : ext.slice(1),
        slug,
        title,
        dir: targetDir,
        objects_count: objsM ? Number(objsM[1]) : null,
        total_steps: stepsM ? Number(stepsM[1]) : null,
        front_axis: frontM ? frontM[1] : frontAxis,
        packed_textures: texM ? Number(texM[1]) : 0,
        missing_textures_count: missingTexturesCount,
        missing_textures: missingTextures,
        qa_passed: qaPassed,
        audit_line: auditLine,
        duration_s: durationS,
        projects: scanProjects(outDir),
      },
    };
  } finally {
    importBusy = false;
    if (activeGpuRenderJob?.kind === 'Import Model 3D' && activeGpuRenderJob?.slug === slug) activeGpuRenderJob = null;
  }
}

function handleOpenFolder(data) {
  const settings = loadSettings();
  const outDir = resolveOutputDir(settings);
  let targetDir = outDir;
  if (data && typeof data.project === 'string' && data.project.trim()) {
    const pDir = resolveSafeProjectDir(outDir, data.project);
    if (!pDir) {
      return { status: 400, body: { ok: false, error: 'Folder proyek tidak valid.' } };
    }
    targetDir = pDir;
  } else {
    if (isOutputDirInvalidFile(targetDir)) {
      return { status: 400, body: { ok: false, error: 'Folder output tidak valid — path tersebut adalah file, bukan folder.' } };
    }
    mkdirSync(targetDir, { recursive: true });
  }

  try {
    const child = spawn('explorer.exe', [targetDir], {
      detached: true,
      stdio: 'ignore',
      windowsHide: false,
    });
    child.unref();
    return { status: 200, body: { ok: true, opened: targetDir } };
  } catch (err) {
    return { status: 500, body: { ok: false, error: `Gagal membuka folder: ${String(err?.message || err)}` } };
  }
}

// ---------------------------------------------------------------------------
// Cached ui.html loader (auto-reloads on edit)
// ---------------------------------------------------------------------------
let htmlCache = { mtimeMs: -1, html: null };

function loadHTML() {
  const mtimeMs = statSync(HTML_PATH).mtimeMs;
  if (htmlCache.html === null || mtimeMs !== htmlCache.mtimeMs) {
    htmlCache = { mtimeMs, html: readFileSync(HTML_PATH, 'utf8') };
  }
  return htmlCache.html;
}

// ---------------------------------------------------------------------------
// Dual-Mode Bootstrap: Antigravity SidecarApp OR Standalone Local HTTP Server
// ---------------------------------------------------------------------------
let standaloneServerActive = false;

const cliArgs = process.argv.slice(2);
const forceStandalone = cliArgs.includes('--standalone') || process.env.AGY_BLENDER_STUDIO_STANDALONE === '1';
const openBrowser = cliArgs.includes('--open');
const strictPort = cliArgs.includes('--strict-port');

function parsePort() {
  const arg = cliArgs.find((a) => a.startsWith('--port='));
  const raw = arg ? arg.split('=')[1] : process.env.AGY_BLENDER_STUDIO_PORT;
  const n = Number(raw);
  return Number.isInteger(n) && n >= 1024 && n <= 65535 ? n : 24280;
}

async function startSidecarMode() {
  const { SidecarApp, Response } = await import('sidecar_sdk');
  const app = new SidecarApp();

  const jsonRes = (result) => new Response(JSON.stringify(result.body), {
    status: result.status,
    contentType: 'application/json; charset=utf-8',
  });

  app.page('/', () => new Response(loadHTML(), { contentType: 'text/html; charset=utf-8' }));
  app.api('/api/overview', () => jsonRes(handleGetOverview()), 'GET');
  app.api('/api/refresh', () => jsonRes(handleRefresh()), 'POST');
  app.api('/api/settings', () => jsonRes(handleGetSettings()), 'GET');
  app.api('/api/settings', (data) => jsonRes(handlePutSettings(data)), 'PUT');
  app.api('/api/preset', (data) => jsonRes(handleApplyPreset(data)), 'POST');
  app.api('/api/reset', () => jsonRes(handleResetSettings()), 'POST');
  app.api('/api/project-preview', (data) => jsonRes(handleProjectPreviewJson(data)), 'POST');
  app.api('/api/project-video', (data) => jsonRes(handleProjectVideoJson(data)), 'POST');
  app.api('/api/calibration', () => jsonRes(handleGetCalibration()), 'GET');
  app.api('/api/calibration', (data) => jsonRes(handlePutCalibration(data)), 'PUT');
  app.api('/api/calibration/reset', () => jsonRes(handleResetCalibration()), 'POST');
  app.api('/api/config/export', () => jsonRes(handleExportConfig()), 'GET');
  app.api('/api/config/import', (data) => jsonRes(handleImportConfig(data)), 'POST');
  app.api('/api/update-check', async () => jsonRes(await handleUpdateCheck(false)), 'GET');
  app.api('/api/update-apply', async (data) => jsonRes(await handleUpdateApply(data)), 'POST');
  app.api('/api/projects/sync-runtime', (data) => jsonRes(handleSyncRuntime(data)), 'POST');
  app.api('/api/pick-blend', async () => jsonRes(await handlePickBlendFile()), 'POST');
  app.api('/api/projects/import-blend', async (data) => jsonRes(await handleImportBlend(data)), 'POST');
  app.api('/api/projects/check', async (data) => jsonRes(await handleCheckProject(data)), 'POST');
  app.api('/api/projects/export-glb', async (data) => jsonRes(await handleExportGlb(data)), 'POST');
  app.api('/api/projects/export-srt', async (data) => jsonRes(await handleExportSrt(data)), 'POST');
  app.api('/api/projects/render-hq', async (data) => jsonRes(await handleRenderHq(data)), 'POST');
  app.api('/api/projects/render-turntable', async (data) => jsonRes(await handleRenderTurntable(data)), 'POST');
  app.api('/api/projects/render-sheet', async (data) => jsonRes(await handleRenderSheet(data)), 'POST');
  app.api('/api/projects/create-sample', async (data) => jsonRes(await handleCreateSampleDemo(data)), 'POST');
  app.api('/api/projects/plan-get', (data) => jsonRes(handleGetProjectPlan(data)), 'POST');
  app.api('/api/projects/plan', (data) => jsonRes(handlePutProjectPlan(data)), 'PUT');
  app.api('/api/projects/export-zip', async (data) => jsonRes(await handleExportZip(data)), 'POST');
  app.api('/api/projects/chapters', (data) => jsonRes(handleGetProjectChapters(data)), 'POST');
  app.api('/api/projects/delete', (data) => jsonRes(handleDeleteProject(data)), 'POST');
  app.api('/api/projects/launch', (data) => jsonRes(handleLaunchProject(data)), 'POST');
  app.api('/api/projects/open-folder', (data) => jsonRes(handleOpenFolder(data)), 'POST');

  app.run();
}

function readRequestJson(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let total = 0;
    let tooLarge = false;
    req.on('data', (chunk) => {
      total += chunk.length;
      if (total > 1024 * 1024) {
        tooLarge = true;
        chunks.length = 0;
        if (total > 4 * 1024 * 1024) {
          req.resume();
        }
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => {
      if (tooLarge) {
        return reject(Object.assign(new Error('Body terlalu besar (maksimal 1 MB).'), { statusCode: 413 }));
      }
      const text = Buffer.concat(chunks).toString('utf8').replace(/^\uFEFF/, '').trim();
      if (!text) return resolve({});
      try {
        resolve(JSON.parse(text));
      } catch {
        reject(Object.assign(new Error('Body JSON tidak valid.'), { statusCode: 400 }));
      }
    });
    req.on('error', reject);
  });
}

function parseByteRange(rangeHeader, total) {
  if (!rangeHeader || total <= 0) return null;
  const m = String(rangeHeader).trim().match(/^bytes=(\d*)-(\d*)$/i);
  if (!m || (!m[1] && !m[2])) return { invalid: true };
  let start;
  let end;
  if (!m[1]) {
    const suffix = parseInt(m[2], 10);
    if (!Number.isFinite(suffix) || suffix <= 0) return { invalid: true };
    start = Math.max(0, total - suffix);
    end = total - 1;
  } else {
    start = parseInt(m[1], 10);
    end = m[2] ? Math.min(total - 1, parseInt(m[2], 10)) : total - 1;
  }
  if (!Number.isFinite(start) || !Number.isFinite(end) || start < 0 || start >= total || end < start) {
    return { invalid: true };
  }
  return { invalid: false, start, end };
}

function openUrlInBrowser(url) {
  try {
    const child = spawn('cmd.exe', ['/c', 'start', '', url], {
      detached: true,
      stdio: 'ignore',
      windowsHide: true,
    });
    child.unref();
  } catch {}
}

function startStandaloneHttp() {
  const port = parsePort();
  const host = '127.0.0.1';
  const server = http.createServer(async (req, res) => {
    const u = new URL(req.url || '/', `http://${host}:${port}`);
    const pathname = u.pathname;
    const method = (req.method || 'GET').toUpperCase();

    const sendJson = (result) => {
      const body = JSON.stringify(result.body);
      res.writeHead(result.status, {
        'Content-Type': 'application/json; charset=utf-8',
        'Cache-Control': 'no-store',
      });
      res.end(body);
    };

    // Proteksi lokal CSRF & DNS-rebinding: tolak Host non-loopback & Origin lintas-situs pada mutasi
    const hostHdr = String(req.headers.host || '').toLowerCase();
    const allowedHosts = new Set([`${host}:${port}`, `localhost:${port}`, host, 'localhost']);
    if (hostHdr && !allowedHosts.has(hostHdr)) {
      return sendJson({ status: 403, body: { ok: false, error: 'Host header tidak diizinkan.' } });
    }
    if (['POST', 'PUT', 'DELETE', 'PATCH'].includes(method)) {
      const originHdr = String(req.headers.origin || '').toLowerCase();
      if (originHdr && originHdr !== `http://${host}:${port}` && originHdr !== `http://localhost:${port}`) {
        return sendJson({ status: 403, body: { ok: false, error: 'Cross-origin request ditolak oleh proteksi CSRF lokal.' } });
      }
      const secFetchSite = String(req.headers['sec-fetch-site'] || '').toLowerCase();
      if (secFetchSite === 'cross-site') {
        return sendJson({ status: 403, body: { ok: false, error: 'Permintaan cross-site ditolak oleh proteksi CSRF lokal.' } });
      }
    }

    try {
      if (method === 'GET' && pathname === '/') {
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
        res.end(loadHTML());
        return;
      }
      if (method === 'GET' && pathname === '/healthz') {
        return sendJson({
          status: 200,
          body: {
            ok: true,
            service: 'agy-blender-demo',
            version: PLUGIN_META.version || '0.31.0',
            port,
          },
        });
      }
      if (method === 'GET' && pathname === '/favicon.ico') {
        const icoPath = path.join(PLUGIN_ROOT, 'assets', 'agy-blender-demo.ico');
        if (existsSync(icoPath)) {
          res.writeHead(200, { 'Content-Type': 'image/x-icon', 'Cache-Control': 'public, max-age=86400' });
          res.end(readFileSync(icoPath));
          return;
        }
        res.writeHead(404);
        res.end();
        return;
      }
      if (method === 'GET' && pathname === '/logo.png') {
        const pngPath = path.join(PLUGIN_ROOT, 'assets', 'logo.png');
        if (existsSync(pngPath)) {
          res.writeHead(200, { 'Content-Type': 'image/png', 'Cache-Control': 'public, max-age=86400' });
          res.end(readFileSync(pngPath));
          return;
        }
        res.writeHead(404);
        res.end();
        return;
      }
      if (method === 'GET' && pathname === '/preload.js') {
        res.writeHead(200, { 'Content-Type': 'application/javascript; charset=utf-8' });
        res.end('/* standalone browser mode */\n');
        return;
      }
      if (method === 'GET' && pathname === '/api/overview') {
        return sendJson(handleGetOverview());
      }
      if (method === 'POST' && pathname === '/api/refresh') {
        return sendJson(handleRefresh());
      }
      if (method === 'GET' && pathname === '/api/settings') {
        return sendJson(handleGetSettings());
      }
      if (method === 'PUT' && pathname === '/api/settings') {
        return sendJson(handlePutSettings(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/preset') {
        return sendJson(handleApplyPreset(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/reset') {
        return sendJson(handleResetSettings());
      }
      if (method === 'POST' && pathname === '/api/project-preview') {
        return sendJson(handleProjectPreviewJson(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/project-video') {
        return sendJson(handleProjectVideoJson(await readRequestJson(req)));
      }
      if ((method === 'GET' || method === 'HEAD') && pathname === '/api/video') {
        const settings = loadSettings();
        const outDir = resolveOutputDir(settings);
        const slug = String(u.searchParams.get('project') || '').trim();
        const pDir = resolveSafeProjectDir(outDir, slug);
        if (!pDir) return sendJson({ status: 400, body: { ok: false, error: 'Invalid project' } });
        const mp4Path = path.join(pDir, 'exports', `${slug}_turntable.mp4`);
        if (!existsSync(mp4Path) || !isPathInsideReal(pDir, mp4Path, false)) return sendJson({ status: 404, body: { ok: false, error: 'Video MP4 tidak ditemukan.' } });
        const st = statSync(mp4Path);
        const total = st.size;
        if (method === 'HEAD') {
          res.writeHead(200, {
            'Accept-Ranges': 'bytes',
            'Content-Length': total,
            'Content-Type': 'video/mp4',
            'Cache-Control': 'no-cache',
          });
          res.end();
          return;
        }
        const range = req.headers.range;
        if (range) {
          const parsed = parseByteRange(range, total);
          if (!parsed || parsed.invalid) {
            res.writeHead(416, {
              'Content-Range': `bytes */${total}`,
              'Accept-Ranges': 'bytes',
            });
            res.end();
            return;
          }
          const { start, end } = parsed;
          const chunkSize = end - start + 1;
          res.writeHead(206, {
            'Content-Range': `bytes ${start}-${end}/${total}`,
            'Accept-Ranges': 'bytes',
            'Content-Length': chunkSize,
            'Content-Type': 'video/mp4',
            'Cache-Control': 'no-cache',
          });
          const stream = createReadStream(mp4Path, { start, end });
          stream.on('error', () => { try { res.end(); } catch {} });
          stream.pipe(res);
          return;
        }
        res.writeHead(200, {
          'Accept-Ranges': 'bytes',
          'Content-Length': total,
          'Content-Type': 'video/mp4',
          'Cache-Control': 'no-cache',
        });
        const stream = createReadStream(mp4Path);
        stream.on('error', () => { try { res.end(); } catch {} });
        stream.pipe(res);
        return;
      }
      if (method === 'GET' && pathname === '/api/preview') {
        const settings = loadSettings();
        const outDir = resolveOutputDir(settings);
        const pDir = resolveSafeProjectDir(outDir, u.searchParams.get('project') || '');
        if (!pDir) return sendJson({ status: 400, body: { ok: false, error: 'Invalid project' } });
        const resolved = resolveSafePreviewFile(pDir, u.searchParams.get('file') || 'renders/contact_sheet.png');
        if (!resolved) return sendJson({ status: 404, body: { ok: false, error: 'Preview not found' } });
        const mimeMap = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp' };
        res.writeHead(200, {
          'Content-Type': mimeMap[resolved.ext] || 'image/png',
          'Content-Length': resolved.size,
          'Cache-Control': 'no-cache',
        });
        const stream = createReadStream(resolved.full);
        stream.on('error', () => { try { res.end(); } catch {} });
        stream.pipe(res);
        return;
      }
      if (method === 'GET' && pathname === '/api/calibration') {
        return sendJson(handleGetCalibration());
      }
      if (method === 'PUT' && pathname === '/api/calibration') {
        return sendJson(handlePutCalibration(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/calibration/reset') {
        return sendJson(handleResetCalibration());
      }
      if (method === 'GET' && pathname === '/api/config/export') {
        return sendJson(handleExportConfig());
      }
      if (method === 'POST' && pathname === '/api/config/import') {
        return sendJson(handleImportConfig(await readRequestJson(req)));
      }
      if (method === 'GET' && pathname === '/api/update-check') {
        return sendJson(await handleUpdateCheck(u.searchParams.get('force') === '1'));
      }
      if (method === 'POST' && pathname === '/api/update-apply') {
        return sendJson(await handleUpdateApply(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/sync-runtime') {
        return sendJson(handleSyncRuntime(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/pick-blend') {
        return sendJson(await handlePickBlendFile());
      }
      if (method === 'POST' && pathname === '/api/projects/import-blend') {
        return sendJson(await handleImportBlend(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/check') {
        return sendJson(await handleCheckProject(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/export-glb') {
        return sendJson(await handleExportGlb(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/export-srt') {
        return sendJson(await handleExportSrt(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/render-hq') {
        return sendJson(await handleRenderHq(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/render-turntable') {
        return sendJson(await handleRenderTurntable(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/render-sheet') {
        return sendJson(await handleRenderSheet(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/create-sample') {
        return sendJson(await handleCreateSampleDemo(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/plan-get') {
        return sendJson(handleGetProjectPlan(await readRequestJson(req)));
      }
      if (method === 'PUT' && pathname === '/api/projects/plan') {
        return sendJson(handlePutProjectPlan(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/export-zip') {
        return sendJson(await handleExportZip(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/chapters') {
        return sendJson(handleGetProjectChapters(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/delete') {
        return sendJson(handleDeleteProject(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/launch') {
        return sendJson(handleLaunchProject(await readRequestJson(req)));
      }
      if (method === 'POST' && pathname === '/api/projects/open-folder') {
        return sendJson(handleOpenFolder(await readRequestJson(req)));
      }
      sendJson({ status: 404, body: { ok: false, error: 'Endpoint tidak ditemukan.' } });
    } catch (err) {
      const code = Number.isInteger(err?.statusCode) ? err.statusCode : 500;
      sendJson({ status: code, body: { ok: false, error: String(err?.message || err) } });
    }
  });

  process.on('uncaughtException', (err) => {
    console.error('[Blender Demo Studio] Guarded uncaughtException:', err?.message || err);
  });

  server.on('error', (err) => {
    if (err && err.code === 'EADDRINUSE' && !strictPort) {
      const url = `http://${host}:${port}/`;
      if (openBrowser) {
        console.log(`[Blender Demo Studio] Sudah aktif di ${url} — membuka browser...`);
        openUrlInBrowser(url);
      } else {
        console.log(`[Blender Demo Studio] Sudah berjalan di ${url}.`);
      }
      process.exit(0);
    }
    console.error(`[Blender Demo Studio] Gagal memulai server:`, err?.message || err);
    process.exit(1);
  });

  server.listen(port, host, () => {
    standaloneServerActive = true;
    const url = `http://${host}:${port}/`;
    console.log('==============================================================');
    console.log(`  Blender Demo Studio v${PLUGIN_META.version || '0.31.0'} (Standalone Mode)`);
    console.log(`  URL      : ${url}`);
    console.log(`  Settings : ${USER_SETTINGS_PATH}`);
    console.log('  Tekan Ctrl+C di jendela ini untuk menutup studio.');
    console.log('==============================================================');
    if (openBrowser) {
      openUrlInBrowser(url);
    }
  });
}

(async () => {
  if (!forceStandalone) {
    try {
      await startSidecarMode();
      return;
    } catch (err) {
      const code = err?.code || '';
      if (code !== 'ERR_MODULE_NOT_FOUND' && !String(err?.message || '').includes('sidecar_sdk')) {
        console.error('[Blender Demo Studio] Sidecar startup error:', err);
        process.exit(1);
      }
    }
  }
  startStandaloneHttp();
})();
