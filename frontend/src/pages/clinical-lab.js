import { i18n } from '../i18n/i18n.js';
import { api } from '../services/api.js';
import { showToast } from '../components/toast.js';

const copy = {
  de: {
    title: 'Clinical AI Lab', subtitle: 'Quellentreue, Modellgüte und FHIR-Export prüfen.',
    grounding: 'Quellenprüfung', benchmark: 'Benchmark', fhir: 'FHIR Export', source: 'Quelldiktat',
    observation: 'Beobachtung', actions: 'Maßnahmen', response: 'Reaktion', followUp: 'Weiteres Vorgehen',
    risks: 'Risiken', load: 'Beispiel laden', evaluate: 'Quellentreue prüfen', result: 'Evidenzprüfung',
    groundedness: 'Quellentreue', supported: 'Belegt', unsupported: 'Nicht belegt', missing: 'Fehlend',
    runBenchmark: 'Synthetischen Benchmark ausführen', cases: 'Testfälle', precision: 'Präzision',
    recall: 'Recall', f1: 'F1', avgGrounding: 'Mittlere Quellentreue', benchmarkResult: 'Benchmark-Ergebnis',
    export: 'FHIR-Dokument erzeugen', validation: 'Strukturvalidierung', valid: 'Gültig', invalid: 'Fehlerhaft',
    download: 'FHIR JSON herunterladen', human: 'Menschliche Freigabe erforderlich', empty: 'Noch kein Ergebnis.',
    sourceQuote: 'Quelle', done: 'Prüfung abgeschlossen.', exported: 'FHIR-Entwurf erstellt.',
    dataset: 'Datensatz', datasetHash: 'Prüfsumme', regression: 'Regression', passed: 'Bestanden', failed: 'Fehlgeschlagen',
    runHistory: 'Laufhistorie', auditChain: 'Audit-Kette', verify: 'Kette prüfen', refresh: 'Aktualisieren',
    noRuns: 'Noch keine gespeicherten Läufe.', duration: 'Dauer', chainValid: 'Integrität bestätigt', chainInvalid: 'Integritätsfehler',
    tenant: 'Einrichtung',
    limitationProbe: 'Limitationsprofil', knownErrors: 'Fehlerfaelle',
    limitationsFound: 'Bekannte Grenzen beobachtet',
    encrypted: 'verschlüsselt',
  },
  en: {
    title: 'Clinical AI Lab', subtitle: 'Evaluate source grounding, model quality, and FHIR export.',
    grounding: 'Source grounding', benchmark: 'Benchmark', fhir: 'FHIR export', source: 'Source dictation',
    observation: 'Observation', actions: 'Actions', response: 'Response', followUp: 'Follow-up',
    risks: 'Risk flags', load: 'Load example', evaluate: 'Evaluate grounding', result: 'Evidence review',
    groundedness: 'Groundedness', supported: 'Supported', unsupported: 'Unsupported', missing: 'Missing',
    runBenchmark: 'Run synthetic benchmark', cases: 'Test cases', precision: 'Precision',
    recall: 'Recall', f1: 'F1', avgGrounding: 'Average groundedness', benchmarkResult: 'Benchmark result',
    export: 'Generate FHIR document', validation: 'Structural validation', valid: 'Valid', invalid: 'Invalid',
    download: 'Download FHIR JSON', human: 'Human approval required', empty: 'No result yet.',
    sourceQuote: 'Source', done: 'Evaluation complete.', exported: 'FHIR draft created.',
    dataset: 'Dataset', datasetHash: 'Checksum', regression: 'Regression', passed: 'Passed', failed: 'Failed',
    runHistory: 'Run history', auditChain: 'Audit chain', verify: 'Verify chain', refresh: 'Refresh',
    noRuns: 'No persisted runs yet.', duration: 'Duration', chainValid: 'Integrity verified', chainInvalid: 'Integrity failure',
    tenant: 'Tenant',
    limitationProbe: 'Limitation probe', knownErrors: 'error cases',
    limitationsFound: 'Known limitations observed',
    encrypted: 'encrypted',
  },
};

let currentFhir = null;

function c() { return copy[i18n.locale] || copy.de; }
function escapeHtml(value) {
  return String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');
}

export function renderClinicalLab() {
  const text = c();
  return `
    <section class='workflow-page clinical-lab-page'>
      <header class='workflow-header'>
        <div><span class='workflow-kicker'>EVALUATION &amp; INTEROPERABILITY</span><h2>${text.title}</h2><p>${text.subtitle}</p></div>
        <span class='review-state'>${text.human}</span>
      </header>
      <div class='workflow-tabs' role='tablist'>
        <button class='workflow-tab active' data-lab-tab='grounding' role='tab' aria-selected='true'>${text.grounding}</button>
        <button class='workflow-tab' data-lab-tab='benchmark' role='tab' aria-selected='false'>${text.benchmark}</button>
        <button class='workflow-tab' data-lab-tab='fhir' role='tab' aria-selected='false'>${text.fhir}</button>
      </div>

      <div class='lab-view' data-lab-view='grounding'>
        <section class='workflow-panel'>
          <div class='panel-heading'><h3>${text.source}</h3><button class='text-action' id='lab-example' type='button'>${text.load}</button></div>
          <label class='field'><span>${text.source}</span><textarea id='lab-source' rows='5'></textarea></label>
          <div class='two-column-fields'>
            <label class='field'><span>${text.observation}</span><textarea id='lab-observation' rows='3'></textarea></label>
            <label class='field'><span>${text.actions}</span><textarea id='lab-actions' rows='3'></textarea></label>
            <label class='field'><span>${text.response}</span><textarea id='lab-response' rows='3'></textarea></label>
            <label class='field'><span>${text.followUp}</span><textarea id='lab-follow-up' rows='3'></textarea></label>
          </div>
          <label class='field'><span>${text.risks}</span><input id='lab-risks'></label>
          <button class='btn btn-primary' id='lab-evaluate' type='button'>${text.evaluate}</button>
        </section>
        <section class='workflow-panel result-surface'>
          <div class='panel-heading'><h3>${text.result}</h3></div>
          <div class='empty-result' id='lab-evaluation-empty'>${text.empty}</div>
          <div id='lab-evaluation-result' hidden></div>
        </section>
      </div>

      <div class='lab-view single-view' data-lab-view='benchmark' hidden>
        <section class='workflow-panel'>
          <div class='panel-heading'><h3>${text.benchmarkResult}</h3><button class='btn btn-primary' id='lab-benchmark' type='button'>${text.runBenchmark}</button></div>
          <div class='evaluation-dataset'>
            <label class='field'><span>${text.dataset}</span><select id='lab-dataset'><option>Loading...</option></select></label>
            <div id='lab-dataset-meta'></div>
          </div>
          <div id='lab-benchmark-result' hidden></div>
          <div class='evaluation-operations'>
            <section class='evaluation-section'>
              <div class='panel-heading'><h4>${text.runHistory}</h4><button class='text-action' id='lab-runs-refresh' type='button'>${text.refresh}</button></div>
              <div class='evaluation-history' id='lab-run-history'>${text.noRuns}</div>
            </section>
            <section class='evaluation-section'>
              <div class='panel-heading'><h4>${text.auditChain}</h4><button class='text-action' id='lab-audit-verify' type='button'>${text.verify}</button></div>
              <div id='lab-audit-status'>${text.empty}</div>
              <div class='audit-events' id='lab-audit-events'></div>
            </section>
          </div>
        </section>
      </div>

      <div class='lab-view' data-lab-view='fhir' hidden>
        <section class='workflow-panel'>
          <div class='panel-heading'><h3>${text.fhir}</h3><button class='text-action' id='fhir-example' type='button'>${text.load}</button></div>
          <label class='field'><span>${text.source}</span><textarea id='fhir-source' rows='4'></textarea></label>
          <label class='field'><span>${text.observation}</span><textarea id='fhir-observation' rows='3'></textarea></label>
          <div class='two-column-fields'>
            <label class='field'><span>${text.actions}</span><input id='fhir-actions'></label>
            <label class='field'><span>${text.followUp}</span><input id='fhir-follow-up'></label>
          </div>
          <button class='btn btn-primary' id='fhir-export' type='button'>${text.export}</button>
        </section>
        <section class='workflow-panel result-surface'>
          <div class='panel-heading'><h3>${text.validation}</h3><button class='text-action' id='fhir-download' type='button' hidden>${text.download}</button></div>
          <div class='empty-result' id='fhir-empty'>${text.empty}</div>
          <div id='fhir-result' hidden></div>
        </section>
      </div>
    </section>`;
}

export function initClinicalLab() {
  const text = c();
  const byId = (id) => document.getElementById(id);
  if (!byId('lab-evaluate')) return;
  document.querySelectorAll('[data-lab-tab]').forEach((tab) => tab.addEventListener('click', () => {
    document.querySelectorAll('[data-lab-tab]').forEach((item) => {
      const active = item === tab;
      item.classList.toggle('active', active);
      item.setAttribute('aria-selected', String(active));
    });
    document.querySelectorAll('[data-lab-view]').forEach((view) => { view.hidden = view.dataset.labView !== tab.dataset.labTab; });
  }));

  byId('lab-example').addEventListener('click', loadGroundingExample);
  byId('fhir-example').addEventListener('click', loadFhirExample);
  byId('lab-evaluate').addEventListener('click', async () => {
    const payload = readGroundingForm();
    if (!payload.source_transcript.trim()) return showToast(text.source, 'warning');
    setBusy(byId('lab-evaluate'), true);
    try {
      renderGrounding(await api.evaluateGrounding(payload));
      showToast(text.done, 'success');
    } catch (error) { showToast(error.message, 'error'); }
    finally { setBusy(byId('lab-evaluate'), false); }
  });
  byId('lab-benchmark').addEventListener('click', async () => {
    setBusy(byId('lab-benchmark'), true);
    try {
      renderBenchmark(await api.createEvaluationRun(byId('lab-dataset').value));
      await refreshEvaluationHistory();
      await refreshAuditStatus();
    }
    catch (error) { showToast(error.message, 'error'); }
    finally { setBusy(byId('lab-benchmark'), false); }
  });
  byId('lab-runs-refresh').addEventListener('click', refreshEvaluationHistory);
  byId('lab-audit-verify').addEventListener('click', refreshAuditStatus);
  byId('fhir-export').addEventListener('click', async () => {
    setBusy(byId('fhir-export'), true);
    try {
      currentFhir = await api.exportFhir(readFhirForm());
      renderFhir(currentFhir);
      await api.recordAuditEvent({
        aggregate_type: 'fhir_document',
        aggregate_id: currentFhir.bundle.id || `draft-${Date.now()}`,
        action: 'fhir.exported',
        metadata: {
          validator: currentFhir.validation.validator,
          valid: currentFhir.validation.valid,
          issue_count: currentFhir.validation.issue_count,
        },
      });
      showToast(text.exported, 'success');
    } catch (error) { showToast(error.message, 'error'); }
    finally { setBusy(byId('fhir-export'), false); }
  });
  byId('fhir-download').addEventListener('click', downloadFhir);
  loadEvaluationWorkspace();
}

function setBusy(button, busy) {
  if (!button.dataset.label) button.dataset.label = button.innerHTML;
  button.disabled = busy;
  button.innerHTML = busy ? "<span class='spinner spinner-small'></span>" : button.dataset.label;
}

function loadGroundingExample() {
  const de = i18n.locale === 'de';
  const values = de ? {
    source: 'Frau M. berichtet Schmerzen im rechten Knie beim Aufstehen. Ein Kühlpack wurde zehn Minuten aufgelegt. Die Maßnahme wurde gut vertragen. Weitere Kontrolle im Spätdienst.',
    observation: 'Frau M. berichtet Schmerzen im rechten Knie beim Aufstehen.', actions: 'Ein Kühlpack wurde zehn Minuten aufgelegt.',
    response: 'Die Maßnahme wurde gut vertragen.', follow: 'Weitere Kontrolle im Spätdienst.', risks: 'Schmerz',
  } : {
    source: 'Ms M. reports right knee pain when standing. A cold pack was applied for ten minutes. The intervention was well tolerated. Reassess during the late shift.',
    observation: 'Ms M. reports right knee pain when standing.', actions: 'A cold pack was applied for ten minutes.',
    response: 'The intervention was well tolerated.', follow: 'Reassess during the late shift.', risks: 'Schmerz',
  };
  ['source', 'observation', 'actions', 'response'].forEach((key) => { document.getElementById(`lab-${key}`).value = values[key]; });
  document.getElementById('lab-follow-up').value = values.follow;
  document.getElementById('lab-risks').value = values.risks;
}

function readGroundingForm() {
  return {
    source_transcript: document.getElementById('lab-source').value,
    observation: document.getElementById('lab-observation').value,
    actions: document.getElementById('lab-actions').value,
    response: document.getElementById('lab-response').value,
    follow_up: document.getElementById('lab-follow-up').value,
    risk_flags: document.getElementById('lab-risks').value.split(',').map((item) => item.trim()).filter(Boolean),
  };
}

function renderGrounding(result) {
  const text = c();
  document.getElementById('lab-evaluation-empty').hidden = true;
  const target = document.getElementById('lab-evaluation-result');
  target.hidden = false;
  target.innerHTML = `
    <div class='metric-strip'>
      <div><strong>${Math.round(result.groundedness * 100)}%</strong><span>${text.groundedness}</span></div>
      <div><strong>${result.supported_fields}</strong><span>${text.supported}</span></div>
      <div><strong>${result.unsupported_fields}</strong><span>${text.unsupported}</span></div>
      <div><strong>${result.missing_fields}</strong><span>${text.missing}</span></div>
    </div>
    <div class='evidence-list'>${result.evidence.map((item) => `
      <article class='evidence-row ${item.status}'>
        <div><strong>${escapeHtml(item.field)}</strong><span>${Math.round(item.support_score * 100)}%</span></div>
        <p>${escapeHtml(item.value || '-')}</p>
        ${item.source_quote ? `<blockquote><b>${text.sourceQuote}:</b> ${escapeHtml(item.source_quote)}</blockquote>` : ''}
      </article>`).join('')}</div>`;
}

function renderBenchmark(result) {
  const text = c();
  const target = document.getElementById('lab-benchmark-result');
  target.hidden = false;
  const metrics = result.metrics;
  const challengeSlices = Object.entries(metrics.slices || {}).filter(([name]) => name !== 'standard');
  const sliceReport = challengeSlices.length ? `<div class='challenge-slices'>
    <div class='panel-heading'><h3>${text.limitationProbe}</h3></div>
    ${challengeSlices.map(([name, slice]) => `<div>
      <strong>${escapeHtml(name.replaceAll('_', ' '))}</strong>
      <span>${slice.cases_with_error}/${slice.case_count} ${text.knownErrors}</span>
    </div>`).join('')}
  </div>` : '';
  target.innerHTML = `<div class='metric-strip benchmark-metrics'>
    <div><strong>${result.case_count}</strong><span>${text.cases}</span></div>
    <div><strong>${Math.round(metrics.risk_precision * 100)}%</strong><span>${text.precision}</span></div>
    <div><strong>${Math.round(metrics.risk_recall * 100)}%</strong><span>${text.recall}</span></div>
    <div><strong>${Math.round(metrics.risk_f1 * 100)}%</strong><span>${text.f1}</span></div>
    <div><strong>${Math.round(metrics.average_groundedness * 100)}%</strong><span>${text.avgGrounding}</span></div>
  </div><div class='regression-banner ${challengeSlices.length ? 'observed' : result.regression.passed ? 'passed' : 'failed'}'>
    <strong>${challengeSlices.length ? text.limitationsFound : `${text.regression}: ${result.regression.passed ? text.passed : text.failed}`}</strong>
    <span>${challengeSlices.length ? `${result.case_count} ${text.cases} &middot; ${challengeSlices.length} slices` : `${result.regression.checks.filter((check) => check.passed).length}/${result.regression.checks.length} checks`} &middot; ${result.duration_ms} ms</span>
  </div>${sliceReport}`;
}

async function loadEvaluationWorkspace() {
  try {
    const [datasets, runs] = await Promise.all([api.listEvaluationDatasets(), api.listEvaluationRuns()]);
    renderDatasets(datasets.datasets, datasets.tenant_id);
    renderRunHistory(runs.runs);
    await refreshAuditStatus();
  } catch (error) { showToast(error.message, 'error'); }
}

function renderDatasets(datasets, tenantId) {
  const select = document.getElementById('lab-dataset');
  select.innerHTML = datasets.map((dataset) => `<option value='${escapeHtml(dataset.version)}'>${escapeHtml(dataset.version)} (${dataset.case_count})</option>`).join('');
  const renderMeta = () => {
    const dataset = datasets.find((item) => item.version === select.value) || datasets[0];
    document.getElementById('lab-dataset-meta').innerHTML = dataset ? `<strong>${dataset.case_count} ${c().cases}</strong><span>${escapeHtml(dataset.purpose)} &middot; ${c().tenant} ${escapeHtml(tenantId)} &middot; DE / EN &middot; ${c().datasetHash} ${escapeHtml(dataset.dataset_hash.slice(0, 12))}...</span>` : '';
  };
  select.addEventListener('change', renderMeta);
  renderMeta();
}

async function refreshEvaluationHistory() {
  try { renderRunHistory((await api.listEvaluationRuns()).runs); }
  catch (error) { showToast(error.message, 'error'); }
}

function renderRunHistory(runs) {
  const target = document.getElementById('lab-run-history');
  if (!runs.length) { target.innerHTML = `<p class='list-empty'>${c().noRuns}</p>`; return; }
  target.innerHTML = runs.map((run) => `<div class='evaluation-run'>
    <span class='run-status ${run.status}'>${escapeHtml(run.status)}</span>
    <div><strong>${escapeHtml(run.dataset_version)}</strong><small>${new Date(run.created_at).toLocaleString()} &middot; ${run.duration_ms} ms</small></div>
    <div><strong>${Math.round(run.metrics.risk_f1 * 100)}%</strong><small>${c().f1}</small></div>
  </div>`).join('');
}

async function refreshAuditStatus() {
  const button = document.getElementById('lab-audit-verify');
  setBusy(button, true);
  try {
    const [verification, events] = await Promise.all([api.verifyAuditChain(), api.listAuditEvents(5)]);
    document.getElementById('lab-audit-status').innerHTML = `<div class='audit-chain-status ${verification.valid ? 'valid' : 'invalid'}'>
      <strong>${verification.valid ? c().chainValid : c().chainInvalid}</strong>
      <span>${verification.event_count} events &middot; ${verification.encrypted_event_count} ${c().encrypted} &middot; ${escapeHtml(verification.algorithm)}</span>
      <code>${escapeHtml(verification.head_hash.slice(0, 16))}...</code>
    </div>`;
    document.getElementById('lab-audit-events').innerHTML = events.events.map((event) => `<div><strong>${escapeHtml(event.action)}</strong><span>#${event.sequence} &middot; ${escapeHtml(event.actor_role)}${event.encryption_version ? ` &middot; AES-GCM v${event.encryption_version}` : ''}</span></div>`).join('');
  } catch (error) { showToast(error.message, 'error'); }
  finally { setBusy(button, false); }
}

function loadFhirExample() {
  loadGroundingExample();
  document.getElementById('fhir-source').value = document.getElementById('lab-source').value;
  document.getElementById('fhir-observation').value = document.getElementById('lab-observation').value;
  document.getElementById('fhir-actions').value = document.getElementById('lab-actions').value;
  document.getElementById('fhir-follow-up').value = document.getElementById('lab-follow-up').value;
}

function readFhirForm() {
  return {
    resident_reference: 'demo-resident-14', documented_at: new Date().toISOString(),
    title: 'Nursing documentation draft', source_transcript: document.getElementById('fhir-source').value,
    observation: document.getElementById('fhir-observation').value,
    actions: document.getElementById('fhir-actions').value, response: '',
    follow_up: document.getElementById('fhir-follow-up').value, risk_flags: [],
  };
}

function renderFhir(result) {
  const text = c();
  document.getElementById('fhir-empty').hidden = true;
  document.getElementById('fhir-download').hidden = false;
  const target = document.getElementById('fhir-result');
  target.hidden = false;
  target.innerHTML = `<div class='validation-banner ${result.validation.valid ? 'valid' : 'invalid'}'>
    <strong>${result.validation.valid ? text.valid : text.invalid}</strong>
    <span>${result.validation.issue_count} issues · ${escapeHtml(result.validation.validator)}</span>
  </div><pre class='json-preview'>${escapeHtml(JSON.stringify(result.bundle, null, 2))}</pre>`;
}

function downloadFhir() {
  if (!currentFhir) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(currentFhir.bundle, null, 2)], { type: 'application/fhir+json' }));
  const link = document.createElement('a');
  link.href = url; link.download = 'careflow-fhir-document.json'; link.click(); URL.revokeObjectURL(url);
}
