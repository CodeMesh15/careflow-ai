import { i18n } from '../i18n/i18n.js';
import { api } from '../services/api.js';
import { showToast } from '../components/toast.js';

const copy = {
  de: {
    title: 'SIS-Assistent', subtitle: 'Bewohnergespräch in einen quellenbasierten SIS-Entwurf überführen.',
    input: 'Gesprächsgrundlage', result: 'SIS-Entwurf', resident: 'Bewohner-Referenz', transcript: 'Gespräch / Anamnese',
    sample: 'Beispiel laden', generate: 'SIS-Entwurf erstellen', evaluate: 'Entwurf prüfen', copy: 'Kopieren',
    empty: 'Noch kein Entwurf.', missing: 'Klärungsbedarf', evidence: 'Quellbeleg', measures: 'Explizite Maßnahmen',
    risks: 'Risiken', questions: 'Offene Fragen', score: 'Vollständigkeit', ready: 'Freigabebereit',
    review: 'Prüfen', incomplete: 'Unvollständig', human: 'Fachliche Freigabe erforderlich', required: 'Gesprächstext eingeben.',
    created: 'SIS-Entwurf erstellt.', copied: 'SIS-Entwurf kopiert.',
  },
  en: {
    title: 'SIS Assistant', subtitle: 'Turn a resident conversation into a source-grounded SIS draft.',
    input: 'Conversation source', result: 'SIS draft', resident: 'Resident reference', transcript: 'Conversation / assessment',
    sample: 'Load example', generate: 'Create SIS draft', evaluate: 'Evaluate draft', copy: 'Copy',
    empty: 'No draft yet.', missing: 'Needs assessment', evidence: 'Source evidence', measures: 'Explicit measures',
    risks: 'Risks', questions: 'Open questions', score: 'Completeness', ready: 'Ready',
    review: 'Review', incomplete: 'Incomplete', human: 'Professional approval required', required: 'Enter conversation text.',
    created: 'SIS draft created.', copied: 'SIS draft copied.',
  },
};

let currentPlan = null;
let currentEvaluation = null;
function c() { return copy[i18n.locale] || copy.de; }
function escapeHtml(value) {
  return String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');
}

export function renderSisPlanner() {
  const text = c();
  return `<section class='workflow-page sis-page'>
    <header class='workflow-header'>
      <div><span class='workflow-kicker'>STRUCTURED INFORMATION COLLECTION</span><h2>${text.title}</h2><p>${text.subtitle}</p></div>
      <span class='review-state'>${text.human}</span>
    </header>
    <div class='sis-layout'>
      <section class='workflow-panel'>
        <div class='panel-heading'><h3>${text.input}</h3><button class='text-action' id='sis-sample' type='button'>${text.sample}</button></div>
        <label class='field'><span>${text.resident}</span><input id='sis-resident' maxlength='100'></label>
        <label class='field'><span>${text.transcript}</span><textarea id='sis-transcript' rows='13'></textarea></label>
        <button class='btn btn-primary' id='sis-generate' type='button'>${text.generate}</button>
      </section>
      <section class='workflow-panel result-surface'>
        <div class='panel-heading'><h3>${text.result}</h3><div class='panel-actions'><button class='text-action' id='sis-evaluate' type='button' hidden>${text.evaluate}</button><button class='text-action' id='sis-copy' type='button' hidden>${text.copy}</button></div></div>
        <div class='empty-result' id='sis-empty'>${text.empty}</div>
        <div id='sis-result' hidden></div>
      </section>
    </div>
  </section>`;
}

export function initSisPlanner() {
  const text = c();
  const byId = (id) => document.getElementById(id);
  if (!byId('sis-generate')) return;
  byId('sis-sample').addEventListener('click', () => {
    byId('sis-resident').value = i18n.locale === 'de' ? 'Frau M. / Zi. 14' : 'Ms M. / room 14';
    byId('sis-transcript').value = i18n.locale === 'de'
      ? 'Frau M. ist zu Person und Ort orientiert und spricht klar. Sie geht kurze Strecken mit dem Rollator. Beim Aufstehen berichtet sie Schmerzen im rechten Knie. Ein Kühlpack wurde aufgelegt und gut vertragen. Sie isst selbstständig und benötigt Hilfe beim Duschen. Die Tochter besucht sie zweimal pro Woche. Weitere Schmerzkontrolle im Spätdienst.'
      : 'Ms M. is oriented to person and place and communicates clearly. She walks short distances with a rollator. She reports right knee pain when standing. A cold pack was applied and well tolerated. She eats independently and needs help with showering. Her daughter visits twice a week. Reassess pain during the late shift.';
  });
  byId('sis-generate').addEventListener('click', async () => {
    const transcript = byId('sis-transcript').value.trim();
    if (!transcript) return showToast(text.required, 'warning');
    setBusy(byId('sis-generate'), true);
    try {
      currentPlan = await api.generateCarePlan(transcript, i18n.locale, byId('sis-resident').value.trim() || null);
      currentEvaluation = await api.evaluateCarePlan(currentPlan);
      renderPlan();
      showToast(text.created, 'success');
    } catch (error) { showToast(error.message, 'error'); }
    finally { setBusy(byId('sis-generate'), false); }
  });
  byId('sis-result').addEventListener('input', (event) => {
    const textarea = event.target.closest('[data-sis-domain]');
    if (!textarea || !currentPlan) return;
    const domain = currentPlan.domains[Number(textarea.dataset.sisDomain)];
    domain.content = textarea.value;
    domain.needs_assessment = !textarea.value.trim() || /nicht erwähnt|not mentioned/i.test(textarea.value);
  });
  byId('sis-evaluate').addEventListener('click', async () => {
    if (!currentPlan) return;
    currentEvaluation = await api.evaluateCarePlan(currentPlan);
    renderPlan();
  });
  byId('sis-copy').addEventListener('click', async () => {
    await navigator.clipboard.writeText(planAsText());
    showToast(text.copied, 'success');
  });
  if (currentPlan) renderPlan();
}

function setBusy(button, busy) {
  if (!button.dataset.label) button.dataset.label = button.innerHTML;
  button.disabled = busy;
  button.innerHTML = busy ? "<span class='spinner spinner-small'></span>" : button.dataset.label;
}

function renderPlan() {
  const text = c();
  if (!currentPlan) return;
  document.getElementById('sis-empty').hidden = true;
  document.getElementById('sis-evaluate').hidden = false;
  document.getElementById('sis-copy').hidden = false;
  const result = document.getElementById('sis-result');
  result.hidden = false;
  const levels = { ready: text.ready, review: text.review, incomplete: text.incomplete };
  result.innerHTML = `<div class='sis-score ${currentEvaluation.level}'><div><strong>${currentEvaluation.score}</strong><span>/ 100</span></div><div><b>${levels[currentEvaluation.level]}</b><span>${currentEvaluation.covered_domains}/${currentEvaluation.total_domains} ${text.score}</span></div></div>
    <div class='sis-domains'>${currentPlan.domains.map((domain, index) => `<article class='sis-domain ${domain.needs_assessment ? 'needs-review' : ''}'>
      <header><h4>${escapeHtml(domain.label)}</h4>${domain.needs_assessment ? `<span>${text.missing}</span>` : ''}</header>
      <textarea data-sis-domain='${index}' rows='3'>${escapeHtml(domain.content)}</textarea>
      ${domain.source_quotes.length ? `<details><summary>${text.evidence}</summary>${domain.source_quotes.map((quote) => `<blockquote>${escapeHtml(quote)}</blockquote>`).join('')}</details>` : ''}
    </article>`).join('')}</div>
    <div class='sis-support-grid'>
      <section><h4>${text.risks}</h4><p>${escapeHtml(currentPlan.risk_flags.join(', ') || '-')}</p></section>
      <section><h4>${text.measures}</h4>${currentPlan.draft_measures.length ? `<ul>${currentPlan.draft_measures.map((item) => `<li>${escapeHtml(item.text)}</li>`).join('')}</ul>` : '<p>-</p>'}</section>
      <section><h4>${text.questions}</h4>${currentPlan.open_questions.length ? `<ul>${currentPlan.open_questions.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : '<p>-</p>'}</section>
    </div>`;
}

function planAsText() {
  const text = c();
  const lines = [currentPlan.resident_reference || '', ''];
  currentPlan.domains.forEach((domain) => lines.push(domain.label, domain.content, ''));
  lines.push(text.risks, currentPlan.risk_flags.join(', ') || '-', '', text.human);
  return lines.join('\n');
}
