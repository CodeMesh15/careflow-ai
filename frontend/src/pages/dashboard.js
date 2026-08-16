import { i18n } from '../i18n/i18n.js';
import { showToast } from '../components/toast.js';
import { api } from '../services/api.js';


const COPY = {
  de: {
    eyebrow: 'Synthetischer Pilotmandant',
    title: 'Klinische KI-Operationen',
    subtitle: 'Entwurf, Evidenzpruefung, Fachreview und Sandbox-Uebergabe',
    reset: 'Pilotdaten zuruecksetzen',
    resetting: 'Pilotdaten werden aufgebaut ...',
    resetConfirm: 'Synthetische Pilotdaten dieses Mandanten zuruecksetzen?',
    resetDone: 'Pilotdaten wurden reproduzierbar aufgebaut.',
    resetFailed: 'Pilotdaten konnten nicht zurueckgesetzt werden.',
    openInbox: 'Review-Inbox',
    readiness: 'Systembereitschaft',
    workflow: 'Pilotdurchlauf',
    workspaces: 'Arbeitsbereiche',
    api: 'API',
    database: 'Datenbank',
    schema: 'Schema',
    auth: 'Identitaet',
    ready: 'Bereit',
    unavailable: 'Nicht erreichbar',
    capture: 'Erfassung',
    review: 'Fachreview',
    evidence: 'Evaluation',
    delivery: 'Uebergabe',
    records: 'Datensaetze',
    pending: 'offen',
    conflicts: 'Konflikt',
    overdue: 'ueberfaellig',
    runs: 'Regression',
    delivered: 'zugestellt',
    voice: 'Sprachdokumentation',
    quality: 'Qualitaetszentrum',
    sis: 'SIS-Planung',
    safety: 'Ausnahmen',
    reviewInbox: 'Review-Operationen',
    integrations: 'Integrations-Hub',
    clinical: 'Clinical AI Lab',
    staffing: 'Dienstplanung',
    synthetic: 'Nur synthetische Daten',
  },
  en: {
    eyebrow: 'Synthetic pilot tenant',
    title: 'Clinical AI operations',
    subtitle: 'Draft, evidence validation, professional review, and sandbox delivery',
    reset: 'Reset pilot data',
    resetting: 'Building pilot data ...',
    resetConfirm: 'Reset this tenant\'s synthetic pilot data?',
    resetDone: 'Pilot data rebuilt reproducibly.',
    resetFailed: 'Pilot data could not be reset.',
    openInbox: 'Review inbox',
    readiness: 'System readiness',
    workflow: 'Pilot run',
    workspaces: 'Workspaces',
    api: 'API',
    database: 'Database',
    schema: 'Schema',
    auth: 'Identity',
    ready: 'Ready',
    unavailable: 'Unavailable',
    capture: 'Capture',
    review: 'Professional review',
    evidence: 'Evaluation',
    delivery: 'Delivery',
    records: 'records',
    pending: 'pending',
    conflicts: 'conflict',
    overdue: 'overdue',
    runs: 'regression',
    delivered: 'delivered',
    voice: 'Voice documentation',
    quality: 'Quality center',
    sis: 'SIS planning',
    safety: 'Exceptions',
    reviewInbox: 'Review operations',
    integrations: 'Integration hub',
    clinical: 'Clinical AI lab',
    staffing: 'Shift planning',
    synthetic: 'Synthetic data only',
  },
};

const icon = (name) => {
  const paths = {
    reset: '<path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 3v6h6"/>',
    review: '<path d="M4 4h16v16H4z"/><path d="M8 9h8M8 13h5"/><path d="m14 17 2 2 4-4"/>',
    capture: '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M5 10v2a7 7 0 0 0 14 0v-2"/>',
    evidence: '<path d="M9 3h6M8 3v4l-4 8a4 4 0 0 0 3.6 6h8.8a4 4 0 0 0 3.6-6l-4-8V3"/><path d="M7 14h10"/>',
    delivery: '<path d="M20 7 9 18l-5-5"/><path d="M4 4h16v16H4z"/>',
    grid: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>',
  };
  return `<svg viewBox="0 0 24 24" aria-hidden="true">${paths[name] || paths.grid}</svg>`;
};

export function renderDashboard() {
  const c = COPY[i18n.locale] || COPY.de;
  return `
    <div class="operations-dashboard">
      <section class="operations-heading">
        <div>
          <div class="operations-eyebrow"><span></span>${c.eyebrow}</div>
          <h2>${c.title}</h2>
          <p>${c.subtitle}</p>
        </div>
        <div class="operations-actions">
          <button class="btn btn-secondary" id="pilot-reset" type="button">${icon('reset')}<span>${c.reset}</span></button>
          <a class="btn btn-primary" href="#/review-inbox">${icon('review')}<span>${c.openInbox}</span></a>
        </div>
      </section>

      <section class="readiness-section" aria-labelledby="readiness-title">
        <div class="section-line">
          <h3 id="readiness-title">${c.readiness}</h3>
          <span class="safety-boundary">${c.synthetic}</span>
        </div>
        <div class="readiness-grid" id="readiness-grid">
          ${readinessItem(c.api, '...')}
          ${readinessItem(c.database, '...')}
          ${readinessItem(c.schema, '...')}
          ${readinessItem(c.auth, '...')}
        </div>
      </section>

      <section class="pilot-section" aria-labelledby="pilot-title">
        <div class="section-line"><h3 id="pilot-title">${c.workflow}</h3><span id="scenario-version">...</span></div>
        <div class="pilot-flow" id="pilot-flow">
          ${stage('capture', c.capture, '...', c.records, '#/voice-doc')}
          ${stage('review', c.review, '...', c.pending, '#/review-inbox')}
          ${stage('evidence', c.evidence, '...', c.runs, '#/clinical-lab')}
          ${stage('delivery', c.delivery, '...', c.delivered, '#/integration-hub')}
        </div>
        <div class="exception-strip" id="exception-strip" hidden></div>
      </section>

      <section class="workspace-section" aria-labelledby="workspace-title">
        <div class="section-line"><h3 id="workspace-title">${c.workspaces}</h3></div>
        <nav class="workspace-grid" aria-label="${c.workspaces}">
          ${workspace(c.voice, '#/voice-doc')}
          ${workspace(c.quality, '#/quality-center')}
          ${workspace(c.sis, '#/sis-planner')}
          ${workspace(c.safety, '#/safety-monitor')}
          ${workspace(c.reviewInbox, '#/review-inbox')}
          ${workspace(c.integrations, '#/integration-hub')}
          ${workspace(c.clinical, '#/clinical-lab')}
          ${workspace(c.staffing, '#/shift-scheduler')}
        </nav>
      </section>
    </div>
  `;
}

function readinessItem(label, value, state = 'checking') {
  return `<div class="readiness-item" data-state="${state}"><span>${label}</span><strong>${value}</strong></div>`;
}

function stage(kind, label, value, unit, href) {
  return `<a class="pilot-stage" href="${href}" data-stage="${kind}">
    <span class="pilot-stage-icon">${icon(kind)}</span>
    <span class="pilot-stage-copy"><small>${label}</small><strong>${value}</strong><em>${unit}</em></span>
  </a>`;
}

function workspace(label, href) {
  return `<a class="workspace-link" href="${href}"><span>${label}</span><b aria-hidden="true">→</b></a>`;
}

export async function initDashboard() {
  const reset = document.getElementById('pilot-reset');
  if (!reset) return;
  reset.addEventListener('click', resetPilot);
  await loadOperationalState();
}

async function resetPilot() {
  const c = COPY[i18n.locale] || COPY.de;
  if (!window.confirm(c.resetConfirm)) return;
  const button = document.getElementById('pilot-reset');
  const original = button.innerHTML;
  button.disabled = true;
  button.innerHTML = `<span class="spinner spinner-small"></span><span>${c.resetting}</span>`;
  try {
    await api.resetDemo();
    showToast(c.resetDone, 'success');
    await loadOperationalState();
  } catch (error) {
    showToast(`${c.resetFailed} ${error.message}`, 'error');
  } finally {
    button.disabled = false;
    button.innerHTML = original;
  }
}

async function loadOperationalState() {
  const c = COPY[i18n.locale] || COPY.de;
  const [readinessResult, demoResult] = await Promise.allSettled([
    api.readinessCheck(),
    api.getDemoStatus(),
  ]);

  const readinessGrid = document.getElementById('readiness-grid');
  if (readinessGrid && readinessResult.status === 'fulfilled') {
    const data = readinessResult.value;
    readinessGrid.innerHTML = [
      readinessItem(c.api, `v${data.version}`, 'ready'),
      readinessItem(c.database, data.checks.database, data.checks.database),
      readinessItem(c.schema, data.schema.current || c.unavailable, data.checks.schema),
      readinessItem(c.auth, data.runtime.auth_mode, 'ready'),
    ].join('');
  } else if (readinessGrid) {
    readinessGrid.innerHTML = [
      readinessItem(c.api, c.unavailable, 'failed'),
      readinessItem(c.database, '—', 'failed'),
      readinessItem(c.schema, '—', 'failed'),
      readinessItem(c.auth, '—', 'failed'),
    ].join('');
  }

  if (demoResult.status !== 'fulfilled') return;
  const demo = demoResult.value;
  const counts = demo.counts;
  document.getElementById('scenario-version').textContent = demo.scenario_version;
  updateStage('capture', counts.records, c.records);
  updateStage('review', counts.pending_review, c.pending);
  updateStage('evidence', counts.evaluation_runs, c.runs);
  updateStage('delivery', counts.delivered, c.delivered);
  const exceptions = document.getElementById('exception-strip');
  exceptions.hidden = false;
  exceptions.innerHTML = `
    <span><b>${counts.open_conflicts}</b> ${c.conflicts}</span>
    <span><b>${counts.overdue_assignments}</b> ${c.overdue}</span>
    <span><b>${counts.audit_events}</b> audit events</span>
  `;
}

function updateStage(kind, value, unit) {
  const target = document.querySelector(`[data-stage="${kind}"] .pilot-stage-copy`);
  if (!target) return;
  target.querySelector('strong').textContent = value;
  target.querySelector('em').textContent = unit;
}
