import { i18n } from '../i18n/i18n.js';
import { api } from '../services/api.js';
import { showToast } from '../components/toast.js';

const labels = {
  de: {
    title: 'Qualitätszentrum', subtitle: 'Dokumentationsqualität prüfen und Schichtübergaben priorisieren.',
    auditTab: 'Dokumentationsaudit', handoverTab: 'Schichtübergabe', auditInput: 'Zu prüfender Eintrag',
    auditResult: 'Prüfergebnis', loadExample: 'Beispiel laden', resident: 'Bewohner-Referenz',
    observation: 'Beobachtung', actions: 'Maßnahmen', response: 'Reaktion / Ergebnis',
    followUp: 'Weiteres Vorgehen', risks: 'Hinweise / Risiken', time: 'Zeitpunkt', runAudit: 'Qualität prüfen',
    emptyAudit: 'Das Ergebnis zeigt Vollständigkeit, Objektivität, Verständlichkeit, Zeitnähe, Individualisierung und Nachvollziehbarkeit.',
    ready: 'Freigabebereit', review: 'Prüfen', critical: 'Kritisch', recommendations: 'Vor Freigabe bearbeiten',
    humanReview: 'Fachliche Freigabe bleibt erforderlich', queue: 'Übergabe-Einträge', report: 'Priorisierte Übergabe',
    addEntry: 'Eintrag hinzufügen', sampleShift: 'Beispielschicht laden', generate: 'Übergabe erstellen',
    noEntries: 'Noch keine Einträge in dieser Schicht.', urgent: 'Dringend', watch: 'Beobachten', routine: 'Routine',
    unresolved: 'offene Aufgaben', remove: 'Entfernen', copied: 'Übergabe kopiert.', copy: 'Kopieren',
    required: 'Bitte Bewohner und Beobachtung eingeben.', created: 'Prüfung abgeschlossen.', handoverCreated: 'Übergabe erstellt.',
  },
  en: {
    title: 'Quality Center', subtitle: 'Audit documentation quality and prioritize shift handovers.',
    auditTab: 'Documentation audit', handoverTab: 'Shift handover', auditInput: 'Entry to audit',
    auditResult: 'Audit result', loadExample: 'Load example', resident: 'Resident reference',
    observation: 'Observation', actions: 'Actions', response: 'Response / outcome',
    followUp: 'Follow-up', risks: 'Flags / risks', time: 'Documented at', runAudit: 'Run quality check',
    emptyAudit: 'The result covers completeness, objectivity, clarity, timeliness, individualisation, and traceability.',
    ready: 'Ready for approval', review: 'Review', critical: 'Critical', recommendations: 'Resolve before approval',
    humanReview: 'Clinical approval remains required', queue: 'Handover entries', report: 'Prioritized handover',
    addEntry: 'Add entry', sampleShift: 'Load sample shift', generate: 'Generate handover',
    noEntries: 'No entries in this shift yet.', urgent: 'Urgent', watch: 'Watch', routine: 'Routine',
    unresolved: 'open actions', remove: 'Remove', copied: 'Handover copied.', copy: 'Copy',
    required: 'Enter a resident and observation.', created: 'Audit complete.', handoverCreated: 'Handover created.',
  },
};

let entries = [];
let currentHandover = null;

function l() {
  return labels[i18n.locale] || labels.de;
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function localDateTimeValue(date = new Date()) {
  const shifted = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return shifted.toISOString().slice(0, 16);
}

function riskList(value) {
  return value.split(',').map((item) => item.trim()).filter(Boolean);
}

function setBusy(button, busy, message) {
  if (!button.dataset.label) button.dataset.label = button.innerHTML;
  button.disabled = busy;
  button.innerHTML = busy ? `<span class='spinner spinner-small'></span>${message}` : button.dataset.label;
}

export function renderQualityCenter() {
  const c = l();
  return `
    <section class='quality-page'>
      <header class='quality-header'>
        <div><span class='quality-kicker'>QUALITY &amp; SAFETY</span><h2>${c.title}</h2><p>${c.subtitle}</p></div>
        <span class='quality-review-label'>${c.humanReview}</span>
      </header>

      <div class='quality-tabs' role='tablist'>
        <button class='quality-tab active' data-quality-view='audit' role='tab' aria-selected='true'>${c.auditTab}</button>
        <button class='quality-tab' data-quality-view='handover' role='tab' aria-selected='false'>${c.handoverTab}</button>
      </div>

      <div id='quality-audit-view' class='quality-view'>
        <section class='quality-panel'>
          <div class='quality-panel-heading'><h3>${c.auditInput}</h3><button class='text-action' id='qa-example' type='button'>${c.loadExample}</button></div>
          <div class='quality-form-grid'>
            <label class='field'><span>${c.resident}</span><input id='qa-resident' maxlength='100'></label>
            <label class='field'><span>${c.time}</span><input id='qa-time' type='datetime-local' value='${localDateTimeValue()}'></label>
          </div>
          <label class='field'><span>${c.observation}</span><textarea id='qa-observation' rows='4'></textarea></label>
          <div class='quality-form-grid quality-text-grid'>
            <label class='field'><span>${c.actions}</span><textarea id='qa-actions' rows='3'></textarea></label>
            <label class='field'><span>${c.response}</span><textarea id='qa-response' rows='3'></textarea></label>
            <label class='field'><span>${c.followUp}</span><textarea id='qa-follow-up' rows='3'></textarea></label>
            <label class='field'><span>${c.risks}</span><input id='qa-risks' placeholder='Sturzrisiko, Schmerz'></label>
          </div>
          <button class='btn btn-primary quality-primary-action' id='qa-run' type='button'>${c.runAudit}</button>
        </section>

        <section class='quality-panel quality-result-panel'>
          <div class='quality-panel-heading'><h3>${c.auditResult}</h3><span class='quality-level' id='qa-level' hidden></span></div>
          <div class='quality-empty' id='qa-empty'><div class='quality-empty-mark'>✓</div><p>${c.emptyAudit}</p></div>
          <div id='qa-result' hidden>
            <div class='quality-score-row'>
              <div class='quality-score' id='qa-score'><strong>0</strong><span>/ 100</span></div>
              <div class='quality-score-copy'><strong id='qa-score-label'>${c.review}</strong><p>${c.humanReview}</p></div>
            </div>
            <div class='quality-checks' id='qa-checks'></div>
            <div class='quality-recommendations' id='qa-recommendations'></div>
          </div>
        </section>
      </div>

      <div id='quality-handover-view' class='quality-view' hidden>
        <section class='quality-panel handover-input-panel'>
          <div class='quality-panel-heading'><h3>${c.queue}</h3><button class='text-action' id='handover-sample' type='button'>${c.sampleShift}</button></div>
          <div class='handover-entry-form'>
            <label class='field'><span>${c.resident}</span><input id='handover-resident' maxlength='100'></label>
            <label class='field handover-observation'><span>${c.observation}</span><input id='handover-observation' maxlength='6000'></label>
            <label class='field'><span>${c.followUp}</span><input id='handover-follow-up' maxlength='6000'></label>
            <label class='field'><span>${c.risks}</span><input id='handover-risks' maxlength='500'></label>
            <button class='btn btn-secondary' id='handover-add' type='button'>${c.addEntry}</button>
          </div>
          <div class='handover-queue' id='handover-queue'></div>
          <button class='btn btn-primary quality-primary-action' id='handover-generate' type='button'>${c.generate}</button>
        </section>

        <section class='quality-panel handover-report-panel'>
          <div class='quality-panel-heading'><h3>${c.report}</h3><button class='text-action' id='handover-copy' type='button' hidden>${c.copy}</button></div>
          <div class='quality-empty' id='handover-empty'><div class='quality-empty-mark'>↗</div><p>${c.noEntries}</p></div>
          <div id='handover-result' hidden>
            <div class='handover-summary'><strong id='handover-total'>0</strong><span id='handover-unresolved'></span></div>
            <div class='handover-groups' id='handover-groups'></div>
          </div>
        </section>
      </div>
    </section>`;
}

export function initQualityCenter() {
  const c = l();
  const byId = (id) => document.getElementById(id);
  if (!byId('quality-audit-view')) return;

  document.querySelectorAll('[data-quality-view]').forEach((tab) => {
    tab.addEventListener('click', () => {
      const view = tab.dataset.qualityView;
      document.querySelectorAll('[data-quality-view]').forEach((item) => {
        const selected = item === tab;
        item.classList.toggle('active', selected);
        item.setAttribute('aria-selected', String(selected));
      });
      byId('quality-audit-view').hidden = view !== 'audit';
      byId('quality-handover-view').hidden = view !== 'handover';
    });
  });

  byId('qa-example').addEventListener('click', () => {
    byId('qa-resident').value = i18n.locale === 'de' ? 'Frau M. / Zi. 14' : 'Ms M. / room 14';
    byId('qa-observation').value = i18n.locale === 'de'
      ? 'Frau M. berichtet Schmerzen im rechten Knie beim Aufstehen.'
      : 'Ms M. reports pain in her right knee when standing up.';
    byId('qa-actions').value = i18n.locale === 'de'
      ? 'Kühlpack wurde für zehn Minuten aufgelegt.'
      : 'A cold pack was applied for ten minutes.';
    byId('qa-response').value = i18n.locale === 'de'
      ? 'Maßnahme wurde gut vertragen.'
      : 'The intervention was well tolerated.';
    byId('qa-follow-up').value = i18n.locale === 'de'
      ? 'Weitere Kontrolle im Spätdienst.'
      : 'Reassess during the late shift.';
    byId('qa-risks').value = i18n.locale === 'de' ? 'Schmerz' : 'Pain';
  });

  byId('qa-run').addEventListener('click', async () => {
    if (!byId('qa-resident').value.trim() || !byId('qa-observation').value.trim()) {
      showToast(c.required, 'warning');
      return;
    }
    const button = byId('qa-run');
    setBusy(button, true, '...');
    try {
      const result = await api.auditDocumentation(readAuditForm());
      renderAuditResult(result);
      showToast(c.created, 'success');
    } catch (error) {
      showToast(error.message, 'error');
    } finally {
      setBusy(button, false);
    }
  });

  byId('handover-add').addEventListener('click', () => {
    const resident = byId('handover-resident').value.trim();
    const observation = byId('handover-observation').value.trim();
    if (!resident || !observation) {
      showToast(c.required, 'warning');
      return;
    }
    entries.push({
      resident_reference: resident,
      documented_at: new Date().toISOString(),
      observation,
      actions: '', response: '',
      follow_up: byId('handover-follow-up').value.trim(),
      risk_flags: riskList(byId('handover-risks').value),
    });
    ['handover-resident', 'handover-observation', 'handover-follow-up', 'handover-risks'].forEach((id) => { byId(id).value = ''; });
    renderQueue();
  });

  byId('handover-sample').addEventListener('click', () => {
    entries = sampleEntries();
    renderQueue();
  });

  byId('handover-queue').addEventListener('click', (event) => {
    const button = event.target.closest('[data-remove-entry]');
    if (!button) return;
    entries.splice(Number(button.dataset.removeEntry), 1);
    renderQueue();
  });

  byId('handover-generate').addEventListener('click', async () => {
    if (!entries.length) {
      showToast(c.noEntries, 'warning');
      return;
    }
    const button = byId('handover-generate');
    setBusy(button, true, '...');
    try {
      currentHandover = await api.generateHandover(entries, i18n.locale);
      renderHandover(currentHandover);
      showToast(c.handoverCreated, 'success');
    } catch (error) {
      showToast(error.message, 'error');
    } finally {
      setBusy(button, false);
    }
  });

  byId('handover-copy').addEventListener('click', async () => {
    await navigator.clipboard.writeText(handoverAsText(currentHandover));
    showToast(c.copied, 'success');
  });

  renderQueue();
  if (currentHandover) renderHandover(currentHandover);
}

function readAuditForm() {
  const byId = (id) => document.getElementById(id);
  return {
    resident_reference: byId('qa-resident').value.trim() || null,
    documented_at: byId('qa-time').value ? new Date(byId('qa-time').value).toISOString() : null,
    observation: byId('qa-observation').value.trim(),
    actions: byId('qa-actions').value.trim(),
    response: byId('qa-response').value.trim(),
    follow_up: byId('qa-follow-up').value.trim(),
    risk_flags: riskList(byId('qa-risks').value),
    locale: i18n.locale,
  };
}

function sampleEntries() {
  const now = new Date().toISOString();
  if (i18n.locale === 'de') {
    return [
      { resident_reference: 'Herr K. / Zi. 08', documented_at: now, observation: 'Sturz im Badezimmer, ansprechbar.', actions: 'Vitalzeichen kontrolliert.', response: 'Klagt über Hüftschmerz.', follow_up: 'Arzt informieren und engmaschig beobachten.', risk_flags: ['Sturzrisiko', 'Schmerz'] },
      { resident_reference: 'Frau M. / Zi. 14', documented_at: now, observation: 'Schmerzen im rechten Knie beim Aufstehen.', actions: 'Kühlpack aufgelegt.', response: 'Gut vertragen.', follow_up: 'Kontrolle im Spätdienst.', risk_flags: ['Schmerz'] },
      { resident_reference: 'Frau S. / Zi. 21', documented_at: now, observation: 'Frühstück vollständig gegessen und 300 ml getrunken.', actions: '', response: '', follow_up: '', risk_flags: [] },
    ];
  }
  return [
    { resident_reference: 'Mr K. / room 08', documented_at: now, observation: 'Fall in bathroom, resident responsive.', actions: 'Vital signs checked.', response: 'Reports hip pain.', follow_up: 'Notify physician and observe closely.', risk_flags: ['Fall risk', 'Pain'] },
    { resident_reference: 'Ms M. / room 14', documented_at: now, observation: 'Right knee pain when standing.', actions: 'Cold pack applied.', response: 'Well tolerated.', follow_up: 'Reassess on late shift.', risk_flags: ['Pain'] },
    { resident_reference: 'Ms S. / room 21', documented_at: now, observation: 'Finished breakfast and drank 300 ml.', actions: '', response: '', follow_up: '', risk_flags: [] },
  ];
}

function renderAuditResult(result) {
  const c = l();
  const levelLabels = { ready: c.ready, review: c.review, critical: c.critical };
  document.getElementById('qa-empty').hidden = true;
  document.getElementById('qa-result').hidden = false;
  const level = document.getElementById('qa-level');
  level.hidden = false;
  level.className = `quality-level ${result.level}`;
  level.textContent = levelLabels[result.level];
  document.querySelector('#qa-score strong').textContent = result.score;
  document.getElementById('qa-score').style.setProperty('--score', result.score);
  document.getElementById('qa-score-label').textContent = levelLabels[result.level];

  document.getElementById('qa-checks').innerHTML = result.checks.map((check) => `
    <div class='quality-check ${check.status}'>
      <span class='quality-check-icon'>${check.status === 'pass' ? '✓' : check.status === 'warn' ? '!' : '×'}</span>
      <div><strong>${escapeHtml(check.label)}</strong><p>${escapeHtml(check.message)}</p></div>
      <span class='quality-check-points'>${check.points}/${check.max_points}</span>
    </div>`).join('');

  const recommendations = document.getElementById('qa-recommendations');
  recommendations.hidden = !result.recommendations.length;
  recommendations.innerHTML = result.recommendations.length
    ? `<strong>${c.recommendations}</strong><ul>${result.recommendations.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>`
    : '';
}

function renderQueue() {
  const c = l();
  const queue = document.getElementById('handover-queue');
  if (!queue) return;
  queue.innerHTML = entries.length ? entries.map((entry, index) => `
    <article class='queue-item'>
      <div class='queue-item-main'><strong>${escapeHtml(entry.resident_reference)}</strong><p>${escapeHtml(entry.observation)}</p></div>
      <div class='queue-item-meta'>${entry.risk_flags.map((risk) => `<span>${escapeHtml(risk)}</span>`).join('')}</div>
      <button class='queue-remove' data-remove-entry='${index}' type='button' title='${c.remove}' aria-label='${c.remove}'>×</button>
    </article>`).join('') : `<div class='queue-empty'>${c.noEntries}</div>`;
}

function renderHandover(result) {
  const c = l();
  const config = [
    ['urgent', c.urgent], ['watch', c.watch], ['routine', c.routine],
  ];
  const total = result.urgent.length + result.watch.length + result.routine.length;
  document.getElementById('handover-empty').hidden = true;
  document.getElementById('handover-result').hidden = false;
  document.getElementById('handover-copy').hidden = false;
  document.getElementById('handover-total').textContent = `${total} ${c.queue}`;
  document.getElementById('handover-unresolved').textContent = `${result.unresolved_count} ${c.unresolved}`;
  document.getElementById('handover-groups').innerHTML = config.map(([key, title]) => `
    <section class='handover-group ${key}'>
      <header><h4>${title}</h4><span>${result[key].length}</span></header>
      <div>${result[key].length ? result[key].map((item) => handoverCard(item)).join('') : '<p class="handover-none">–</p>'}</div>
    </section>`).join('');
}

function handoverCard(item) {
  const c = l();
  return `
    <article class='handover-card'>
      <div class='handover-card-heading'><strong>${escapeHtml(item.resident_reference)}</strong><time>${formatTime(item.documented_at)}</time></div>
      <p>${escapeHtml(item.observation)}</p>
      ${item.follow_up ? `<div class='handover-follow-up'><span>${c.followUp}</span>${escapeHtml(item.follow_up)}</div>` : ''}
      <div class='handover-risks'>${item.risk_flags.map((risk) => `<span>${escapeHtml(risk)}</span>`).join('')}</div>
    </article>`;
}

function formatTime(value) {
  if (!value) return '';
  return new Date(value).toLocaleTimeString(i18n.locale === 'de' ? 'de-DE' : 'en-US', { hour: '2-digit', minute: '2-digit' });
}

function handoverAsText(result) {
  const c = l();
  const lines = [];
  [['urgent', c.urgent], ['watch', c.watch], ['routine', c.routine]].forEach(([key, title]) => {
    lines.push(title.toUpperCase());
    result[key].forEach((item) => {
      lines.push(`${item.resident_reference}: ${item.observation}`);
      if (item.follow_up) lines.push(`${c.followUp}: ${item.follow_up}`);
      if (item.risk_flags.length) lines.push(`${c.risks}: ${item.risk_flags.join(', ')}`);
    });
    lines.push('');
  });
  lines.push(c.humanReview);
  return lines.join('\n');
}
