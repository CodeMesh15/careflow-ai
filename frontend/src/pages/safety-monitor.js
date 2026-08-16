import { i18n } from '../i18n/i18n.js';
import { api } from '../services/api.js';
import { showToast } from '../components/toast.js';

const copy = {
  de: {
    title: 'Sicherheitsmonitor', subtitle: 'Vitalwert- und Medikationsausnahmen für die fachliche Prüfung bündeln.',
    inputs: 'Ereignisse', results: 'Prüfliste', vitals: 'Vitalwerte', medications: 'Medikation',
    resident: 'Bewohner-Referenz', type: 'Vitalwert', value: 'Wert', medication: 'Medikament',
    status: 'Status', add: 'Hinzufügen', sample: 'Beispieldaten laden', analyze: 'Ausnahmen prüfen',
    noData: 'Noch keine Ereignisse.', noResult: 'Noch keine Prüfung.', critical: 'Kritisch', warning: 'Prüfen',
    clear: 'Keine Ausnahme', total: 'Ausnahmen', threshold: 'Schwellenwert', trend: 'Trendabweichung',
    remove: 'Entfernen', done: 'Sicherheitsprüfung abgeschlossen.', human: 'Entscheidungsunterstützung · fachliche Prüfung erforderlich',
  },
  en: {
    title: 'Safety Monitor', subtitle: 'Collect vital-sign and medication exceptions for professional review.',
    inputs: 'Events', results: 'Review queue', vitals: 'Vital signs', medications: 'Medication',
    resident: 'Resident reference', type: 'Vital sign', value: 'Value', medication: 'Medication',
    status: 'Status', add: 'Add', sample: 'Load sample data', analyze: 'Analyze exceptions',
    noData: 'No events yet.', noResult: 'No analysis yet.', critical: 'Critical', warning: 'Review',
    clear: 'No exception', total: 'Exceptions', threshold: 'Threshold', trend: 'Trend deviation',
    remove: 'Remove', done: 'Safety analysis complete.', human: 'Decision support · professional review required',
  },
};

const vitalConfig = {
  systolic_bp: ['Systolic BP', 'mmHg'], diastolic_bp: ['Diastolic BP', 'mmHg'],
  pulse: ['Pulse', 'bpm'], spo2: ['SpO2', '%'], temperature: ['Temperature', 'C'], glucose: ['Glucose', 'mg/dL'],
};
let vitals = [];
let medications = [];

function c() { return copy[i18n.locale] || copy.de; }
function escapeHtml(value) {
  return String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');
}

export function renderSafetyMonitor() {
  const text = c();
  return `<section class='workflow-page safety-page'>
    <header class='workflow-header'>
      <div><span class='workflow-kicker'>EXCEPTION MONITORING</span><h2>${text.title}</h2><p>${text.subtitle}</p></div>
      <span class='review-state'>${text.human}</span>
    </header>
    <div class='safety-layout'>
      <section class='workflow-panel'>
        <div class='panel-heading'><h3>${text.inputs}</h3><button class='text-action' id='safety-sample' type='button'>${text.sample}</button></div>
        <div class='event-editor'>
          <h4>${text.vitals}</h4>
          <div class='event-form vital-form'>
            <label class='field'><span>${text.resident}</span><input id='vital-resident' value='Frau M. / Zi. 14'></label>
            <label class='field'><span>${text.type}</span><select id='vital-type'>${Object.entries(vitalConfig).map(([key, value]) => `<option value='${key}'>${value[0]}</option>`).join('')}</select></label>
            <label class='field'><span>${text.value}</span><input id='vital-value' type='number' step='0.1'></label>
            <button class='btn btn-secondary compact-action' id='vital-add' type='button'>${text.add}</button>
          </div>
          <div class='event-list' id='vital-list'></div>
        </div>
        <div class='event-editor'>
          <h4>${text.medications}</h4>
          <div class='event-form medication-form'>
            <label class='field'><span>${text.resident}</span><input id='med-resident' value='Frau M. / Zi. 14'></label>
            <label class='field'><span>${text.medication}</span><input id='med-name'></label>
            <label class='field'><span>${text.status}</span><select id='med-status'><option value='given'>given</option><option value='omitted'>omitted</option><option value='refused'>refused</option><option value='delayed'>delayed</option><option value='not_available'>not available</option></select></label>
            <button class='btn btn-secondary compact-action' id='med-add' type='button'>${text.add}</button>
          </div>
          <div class='event-list' id='med-list'></div>
        </div>
        <button class='btn btn-primary' id='safety-analyze' type='button'>${text.analyze}</button>
      </section>
      <section class='workflow-panel result-surface'>
        <div class='panel-heading'><h3>${text.results}</h3></div>
        <div class='empty-result' id='safety-empty'>${text.noResult}</div>
        <div id='safety-result' hidden></div>
      </section>
    </div>
  </section>`;
}

export function initSafetyMonitor() {
  const text = c();
  const byId = (id) => document.getElementById(id);
  if (!byId('safety-analyze')) return;
  byId('vital-add').addEventListener('click', () => {
    const type = byId('vital-type').value;
    const value = Number(byId('vital-value').value);
    if (!byId('vital-resident').value.trim() || !Number.isFinite(value)) return showToast(text.noData, 'warning');
    vitals.push({ resident_reference: byId('vital-resident').value.trim(), observed_at: new Date().toISOString(), vital_type: type, value, unit: vitalConfig[type][1] });
    byId('vital-value').value = '';
    renderEvents();
  });
  byId('med-add').addEventListener('click', () => {
    if (!byId('med-resident').value.trim() || !byId('med-name').value.trim()) return showToast(text.noData, 'warning');
    const now = new Date();
    medications.push({
      resident_reference: byId('med-resident').value.trim(), medication_name: byId('med-name').value.trim(),
      scheduled_at: now.toISOString(), administered_at: byId('med-status').value === 'given' ? now.toISOString() : null,
      status: byId('med-status').value, note: '',
    });
    byId('med-name').value = '';
    renderEvents();
  });
  byId('safety-sample').addEventListener('click', () => { loadSample(); renderEvents(); });
  byId('vital-list').addEventListener('click', (event) => removeEvent(event, vitals));
  byId('med-list').addEventListener('click', (event) => removeEvent(event, medications));
  byId('safety-analyze').addEventListener('click', async () => {
    if (!vitals.length && !medications.length) return showToast(text.noData, 'warning');
    setBusy(byId('safety-analyze'), true);
    try {
      renderAnalysis(await api.analyzeSafety(vitals, medications));
      showToast(text.done, 'success');
    } catch (error) { showToast(error.message, 'error'); }
    finally { setBusy(byId('safety-analyze'), false); }
  });
  renderEvents();
}

function setBusy(button, busy) {
  if (!button.dataset.label) button.dataset.label = button.innerHTML;
  button.disabled = busy;
  button.innerHTML = busy ? "<span class='spinner spinner-small'></span>" : button.dataset.label;
}

function removeEvent(event, collection) {
  const button = event.target.closest('[data-remove]');
  if (!button) return;
  collection.splice(Number(button.dataset.remove), 1);
  renderEvents();
}

function loadSample() {
  const base = Date.now() - 5 * 60 * 60 * 1000;
  vitals = [70, 72, 68, 71, 110].map((value, index) => ({
    resident_reference: 'Frau M. / Zi. 14', observed_at: new Date(base + index * 60 * 60 * 1000).toISOString(),
    vital_type: 'pulse', value, unit: 'bpm',
  }));
  vitals.push({ resident_reference: 'Herr K. / Zi. 08', observed_at: new Date().toISOString(), vital_type: 'spo2', value: 87, unit: '%' });
  const now = new Date();
  const hourAgo = new Date(now.getTime() - 60 * 60 * 1000);
  medications = [
    { resident_reference: 'Frau M. / Zi. 14', medication_name: 'Demo medication A', scheduled_at: hourAgo.toISOString(), administered_at: hourAgo.toISOString(), status: 'given', note: '' },
    { resident_reference: 'Frau M. / Zi. 14', medication_name: 'Demo medication A', scheduled_at: now.toISOString(), administered_at: now.toISOString(), status: 'given', note: '' },
    { resident_reference: 'Herr K. / Zi. 08', medication_name: 'Demo medication B', scheduled_at: now.toISOString(), administered_at: null, status: 'refused', note: '' },
  ];
}

function renderEvents() {
  const text = c();
  const vitalTarget = document.getElementById('vital-list');
  const medTarget = document.getElementById('med-list');
  if (!vitalTarget || !medTarget) return;
  vitalTarget.innerHTML = vitals.length ? vitals.map((item, index) => `<div class='event-row'><strong>${escapeHtml(item.resident_reference)}</strong><span>${escapeHtml(vitalConfig[item.vital_type][0])}</span><b>${item.value} ${item.unit}</b><button class='icon-action' data-remove='${index}' title='${text.remove}' aria-label='${text.remove}'>×</button></div>`).join('') : `<div class='list-empty'>${text.noData}</div>`;
  medTarget.innerHTML = medications.length ? medications.map((item, index) => `<div class='event-row'><strong>${escapeHtml(item.resident_reference)}</strong><span>${escapeHtml(item.medication_name)}</span><b>${escapeHtml(item.status)}</b><button class='icon-action' data-remove='${index}' title='${text.remove}' aria-label='${text.remove}'>×</button></div>`).join('') : `<div class='list-empty'>${text.noData}</div>`;
}

function renderAnalysis(result) {
  const text = c();
  document.getElementById('safety-empty').hidden = true;
  const target = document.getElementById('safety-result');
  target.hidden = false;
  const summaryLabel = result.summary.clear ? text.clear : `${result.summary.total} ${text.total}`;
  target.innerHTML = `<div class='safety-summary ${result.summary.clear ? 'clear' : ''}'>
    <strong>${summaryLabel}</strong><span>${result.summary.critical} ${text.critical} · ${result.summary.warning} ${text.warning}</span>
  </div><div class='exception-list'>${result.exceptions.map((item) => `<article class='exception-row ${item.severity}'>
    <div class='exception-heading'><strong>${escapeHtml(item.resident_reference)}</strong><span>${item.severity === 'critical' ? text.critical : text.warning}</span></div>
    <h4>${escapeHtml(item.label)}${item.value !== null ? ` · ${escapeHtml(item.value)} ${escapeHtml(item.unit || '')}` : ''}</h4>
    <p>${escapeHtml(item.reason)}</p><small>${escapeHtml(item.source)}</small>
  </article>`).join('')}</div>`;
}
