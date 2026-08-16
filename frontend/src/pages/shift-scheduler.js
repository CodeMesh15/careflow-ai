import { i18n } from '../i18n/i18n.js';
import { api } from '../services/api.js';
import { showToast } from '../components/toast.js';

const copy = {
  de: {
    title: 'Dienstplanung', subtitle: 'Verfügbarkeit, Qualifikation und faire Verteilung gemeinsam prüfen.',
    team: 'Team', shifts: 'Schichtbedarf', result: 'Planungsergebnis', sample: 'Beispiel laden',
    name: 'Name', qualifications: 'Qualifikationen', available: 'Verfügbare Schichten', addStaff: 'Mitarbeiter hinzufügen',
    shift: 'Schicht', required: 'Personalbedarf', requiredQual: 'Pflichtqualifikationen', addShift: 'Schicht hinzufügen',
    generate: 'Dienstplan erzeugen', noData: 'Noch keine Planungsdaten.', score: 'Planungswert',
    covered: 'Abgedeckt', review: 'Prüfen', uncovered: 'Offene Positionen', fairness: 'Verteilungsdifferenz',
    assigned: 'Zugeordnet', missingQual: 'Fehlende Qualifikation', remove: 'Entfernen', done: 'Dienstplan erstellt.',
    human: 'Manuelle Prüfung und Freigabe erforderlich',
  },
  en: {
    title: 'Shift Planning', subtitle: 'Review availability, qualifications, and workload fairness together.',
    team: 'Team', shifts: 'Shift demand', result: 'Schedule result', sample: 'Load example',
    name: 'Name', qualifications: 'Qualifications', available: 'Available shifts', addStaff: 'Add staff member',
    shift: 'Shift', required: 'Required staff', requiredQual: 'Required qualifications', addShift: 'Add shift',
    generate: 'Generate schedule', noData: 'No planning data yet.', score: 'Schedule score',
    covered: 'Covered', review: 'Review', uncovered: 'Open positions', fairness: 'Assignment difference',
    assigned: 'Assigned', missingQual: 'Missing qualification', remove: 'Remove', done: 'Schedule generated.',
    human: 'Manual review and approval required',
  },
};

let staff = [];
let shifts = [];
let schedule = null;
function c() { return copy[i18n.locale] || copy.de; }
function escapeHtml(value) {
  return String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');
}
function list(value) { return value.split(',').map((item) => item.trim()).filter(Boolean); }

export function renderShiftScheduler() {
  const text = c();
  return `<section class='workflow-page shift-page'>
    <header class='workflow-header'>
      <div><span class='workflow-kicker'>QUALIFICATION-AWARE SCHEDULING</span><h2>${text.title}</h2><p>${text.subtitle}</p></div>
      <span class='review-state'>${text.human}</span>
    </header>
    <section class='workflow-panel shift-input-panel'>
      <div class='panel-heading'><h3>${text.team} &amp; ${text.shifts}</h3><button class='text-action' id='shift-sample' type='button'>${text.sample}</button></div>
      <div class='shift-editors'>
        <div class='shift-editor'>
          <h4>${text.team}</h4>
          <div class='shift-form staff-form'>
            <label class='field'><span>${text.name}</span><input id='staff-name'></label>
            <label class='field'><span>${text.qualifications}</span><input id='staff-qualifications' placeholder='registered_nurse, wound_care'></label>
            <label class='field'><span>${text.available}</span><input id='staff-available' placeholder='early, late, night'></label>
            <button class='btn btn-secondary compact-action' id='staff-add' type='button'>${text.addStaff}</button>
          </div>
          <div class='planning-list' id='staff-list'></div>
        </div>
        <div class='shift-editor'>
          <h4>${text.shifts}</h4>
          <div class='shift-form requirement-form'>
            <label class='field'><span>${text.shift}</span><input id='shift-label'></label>
            <label class='field'><span>${text.required}</span><input id='shift-required' type='number' min='1' value='2'></label>
            <label class='field'><span>${text.requiredQual}</span><input id='shift-qualifications' placeholder='registered_nurse'></label>
            <button class='btn btn-secondary compact-action' id='shift-add' type='button'>${text.addShift}</button>
          </div>
          <div class='planning-list' id='shift-list'></div>
        </div>
      </div>
      <button class='btn btn-primary' id='schedule-generate' type='button'>${text.generate}</button>
    </section>
    <section class='workflow-panel schedule-result-panel'>
      <div class='panel-heading'><h3>${text.result}</h3></div>
      <div class='empty-result' id='schedule-empty'>${text.noData}</div>
      <div id='schedule-result' hidden></div>
    </section>
  </section>`;
}

export function initShiftScheduler() {
  const text = c();
  const byId = (id) => document.getElementById(id);
  if (!byId('schedule-generate')) return;
  byId('shift-sample').addEventListener('click', () => { loadSample(); renderPlanningData(); });
  byId('staff-add').addEventListener('click', () => {
    const name = byId('staff-name').value.trim();
    if (!name) return showToast(text.name, 'warning');
    staff.push({ id: `staff-${Date.now()}`, name, qualifications: list(byId('staff-qualifications').value), available_shifts: list(byId('staff-available').value), preferred_shifts: [], max_assignments: 5 });
    ['staff-name', 'staff-qualifications', 'staff-available'].forEach((id) => { byId(id).value = ''; });
    renderPlanningData();
  });
  byId('shift-add').addEventListener('click', () => {
    const label = byId('shift-label').value.trim();
    if (!label) return showToast(text.shift, 'warning');
    const id = label.toLowerCase().replace(/\s+/g, '-');
    shifts.push({ id: id.replace(/[^a-z0-9-]/g, '') || `shift-${Date.now()}`, label, required_staff: Number(byId('shift-required').value) || 1, required_qualifications: list(byId('shift-qualifications').value) });
    byId('shift-label').value = ''; byId('shift-qualifications').value = '';
    renderPlanningData();
  });
  byId('staff-list').addEventListener('click', (event) => remove(event, staff));
  byId('shift-list').addEventListener('click', (event) => remove(event, shifts));
  byId('schedule-generate').addEventListener('click', async () => {
    if (!staff.length || !shifts.length) return showToast(text.noData, 'warning');
    setBusy(byId('schedule-generate'), true);
    try {
      schedule = await api.generateSchedule(staff, { shifts });
      renderSchedule(); showToast(text.done, 'success');
    } catch (error) { showToast(error.message, 'error'); }
    finally { setBusy(byId('schedule-generate'), false); }
  });
  renderPlanningData();
  if (schedule) renderSchedule();
}

function setBusy(button, busy) {
  if (!button.dataset.label) button.dataset.label = button.innerHTML;
  button.disabled = busy;
  button.innerHTML = busy ? "<span class='spinner spinner-small'></span>" : button.dataset.label;
}
function remove(event, collection) {
  const button = event.target.closest('[data-remove]');
  if (!button) return;
  collection.splice(Number(button.dataset.remove), 1); renderPlanningData();
}
function loadSample() {
  staff = [
    { id: 'anna', name: 'Anna Weber', qualifications: ['registered_nurse', 'wound_care'], available_shifts: ['early', 'late'], preferred_shifts: ['early'], max_assignments: 2 },
    { id: 'ben', name: 'Ben Koch', qualifications: ['care_assistant'], available_shifts: ['early', 'late', 'night'], preferred_shifts: ['late'], max_assignments: 2 },
    { id: 'cem', name: 'Cem Yilmaz', qualifications: ['registered_nurse', 'medication'], available_shifts: ['late', 'night'], preferred_shifts: ['night'], max_assignments: 2 },
    { id: 'daria', name: 'Daria Nowak', qualifications: ['care_assistant'], available_shifts: ['early', 'night'], preferred_shifts: ['early'], max_assignments: 2 },
  ];
  shifts = [
    { id: 'early', label: i18n.locale === 'de' ? 'Frühdienst' : 'Early shift', required_staff: 2, required_qualifications: ['registered_nurse'] },
    { id: 'late', label: i18n.locale === 'de' ? 'Spätdienst' : 'Late shift', required_staff: 2, required_qualifications: ['registered_nurse'] },
    { id: 'night', label: i18n.locale === 'de' ? 'Nachtdienst' : 'Night shift', required_staff: 2, required_qualifications: ['registered_nurse'] },
  ];
}
function renderPlanningData() {
  const text = c();
  const staffTarget = document.getElementById('staff-list');
  const shiftTarget = document.getElementById('shift-list');
  if (!staffTarget || !shiftTarget) return;
  staffTarget.innerHTML = staff.length ? staff.map((item, index) => `<div class='planning-row'><div><strong>${escapeHtml(item.name)}</strong><span>${escapeHtml(item.qualifications.join(', ') || '-')}</span></div><small>${escapeHtml(item.available_shifts.join(', '))}</small><button class='icon-action' data-remove='${index}' title='${text.remove}' aria-label='${text.remove}'>×</button></div>`).join('') : `<div class='list-empty'>${text.noData}</div>`;
  shiftTarget.innerHTML = shifts.length ? shifts.map((item, index) => `<div class='planning-row'><div><strong>${escapeHtml(item.label)}</strong><span>${item.required_staff} ${text.required}</span></div><small>${escapeHtml(item.required_qualifications.join(', ') || '-')}</small><button class='icon-action' data-remove='${index}' title='${text.remove}' aria-label='${text.remove}'>×</button></div>`).join('') : `<div class='list-empty'>${text.noData}</div>`;
}
function renderSchedule() {
  const text = c();
  document.getElementById('schedule-empty').hidden = true;
  const target = document.getElementById('schedule-result'); target.hidden = false;
  target.innerHTML = `<div class='metric-strip schedule-metrics'>
    <div><strong>${schedule.score}</strong><span>${text.score}</span></div>
    <div><strong>${schedule.uncovered_positions}</strong><span>${text.uncovered}</span></div>
    <div><strong>${schedule.fairness_gap}</strong><span>${text.fairness}</span></div>
  </div><div class='schedule-grid'>${schedule.assignments.map((item) => `<article class='schedule-shift ${item.status}'>
    <header><div><h4>${escapeHtml(item.label)}</h4><span>${item.assigned_staff.length}/${item.required_staff}</span></div><b>${item.status === 'covered' ? text.covered : text.review}</b></header>
    <div class='assigned-list'>${item.assigned_staff.map((member) => `<div><strong>${escapeHtml(member.name)}</strong><span>${escapeHtml(member.qualifications.join(', '))}</span></div>`).join('')}</div>
    ${item.missing_qualifications.length ? `<p class='missing-qualification'>${text.missingQual}: ${escapeHtml(item.missing_qualifications.join(', '))}</p>` : ''}
  </article>`).join('')}</div>`;
}
