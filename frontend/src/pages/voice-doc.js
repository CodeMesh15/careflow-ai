import { i18n } from '../i18n/i18n.js';
import { api } from '../services/api.js';
import { showToast } from '../components/toast.js';
import { offlineDraftCount, saveOfflineDraft, syncOfflineDrafts } from '../services/offline-queue.js';

const copy = {
  de: {
    title: 'Sprachdokumentation', subtitle: 'Pflegebeobachtung erfassen, strukturieren und fachlich freigeben.',
    draft: 'Entwurf', capture: '1. Erfassen', structure: '2. Strukturieren', review: '3. Pruefen',
    resident: 'Bewohner-Referenz', residentHint: 'z. B. Zimmer 14 / Frau M.', category: 'Dokumentationsart',
    time: 'Zeitpunkt', transcript: 'Diktat / Transkript', transcriptHint: 'Sprechen oder Text eingeben ...',
    record: 'Aufnahme starten', stop: 'Aufnahme stoppen', upload: 'Audiodatei', example: 'Beispiel laden',
    create: 'Dokumentation erstellen', privacy: 'Keine automatische Speicherung. Vor Freigabe fachlich pruefen.',
    result: 'Strukturierter Pflegebericht', empty: 'Nach der Strukturierung erscheint der pruefbare Entwurf hier.',
    observation: 'Beobachtung', actions: 'Massnahmen', response: 'Reaktion / Ergebnis', followUp: 'Weiteres Vorgehen',
    risks: 'Hinweise / Risiken', confidence: 'Konfidenz', engine: 'Verarbeitung', required: 'Menschliche Pruefung erforderlich',
    grounding: 'Quellentreue', unsupported: 'nicht belegt', fhir: 'FHIR JSON',
    copy: 'Kopieren', download: 'Herunterladen', approve: 'Fachlich freigeben', reset: 'Neuer Eintrag',
    approved: 'Freigegeben', processing: 'Wird verarbeitet ...', quality: 'Dokumentationsqualität', ready: 'Freigabebereit', review: 'Prüfen', critical: 'Kritisch', micDenied: 'Mikrofonzugriff wurde nicht erlaubt.',
    noTranscript: 'Bitte zuerst ein Diktat aufnehmen oder Text eingeben.', backendError: 'Backend nicht erreichbar.',
    transcribed: 'Audio wurde transkribiert.', created: 'Entwurf wurde erstellt.', copied: 'Bericht wurde kopiert.',
    approvedToast: 'Dokumentation wurde fachlich freigegeben.', reviewBeforeApprove: 'Nicht belegte Inhalte vor der Freigabe korrigieren.', fhirExported: 'FHIR-Entwurf wurde validiert und heruntergeladen.', exampleText: 'Frau M. klagt ueber Schmerzen im rechten Knie. Kuehlpack wurde fuer zehn Minuten aufgelegt. Massnahme gut vertragen. Weitere Kontrolle im Spaetdienst.',
    saveOffline: 'Offline speichern', syncOffline: 'Synchronisieren', offlineReady: 'Offline bereit',
    queuedOffline: 'Entwurf verschluesselt gespeichert.', syncedOffline: 'Offline-Entwuerfe synchronisiert.', pending: 'ausstehend',
    categories: { general: 'Pflegebericht', wound: 'Wunde', medication: 'Medikation', mobility: 'Mobilitaet', nutrition: 'Ernaehrung', vitals: 'Vitalwerte', incident: 'Ereignis' },
  },
  en: {
    title: 'Voice Documentation', subtitle: 'Capture, structure, and clinically approve a nursing observation.',
    draft: 'Draft', capture: '1. Capture', structure: '2. Structure', review: '3. Review',
    resident: 'Resident reference', residentHint: 'e.g. room 14 / Ms M.', category: 'Document type',
    time: 'Documented at', transcript: 'Dictation / transcript', transcriptHint: 'Speak or enter text ...',
    record: 'Start recording', stop: 'Stop recording', upload: 'Audio file', example: 'Load example',
    create: 'Create documentation', privacy: 'Not saved automatically. Clinical review is required before approval.',
    result: 'Structured nursing report', empty: 'The editable draft will appear here after structuring.',
    observation: 'Observation', actions: 'Actions', response: 'Response / outcome', followUp: 'Follow-up',
    risks: 'Flags / risks', confidence: 'Confidence', engine: 'Processing', required: 'Human review required',
    grounding: 'Groundedness', unsupported: 'unsupported', fhir: 'FHIR JSON',
    copy: 'Copy', download: 'Download', approve: 'Clinically approve', reset: 'New entry',
    approved: 'Approved', processing: 'Processing ...', quality: 'Documentation quality', ready: 'Ready', review: 'Review', critical: 'Critical', micDenied: 'Microphone access was not allowed.',
    noTranscript: 'Record a dictation or enter text first.', backendError: 'Backend is unavailable.',
    transcribed: 'Audio was transcribed.', created: 'Draft created.', copied: 'Report copied.',
    approvedToast: 'Documentation clinically approved.', reviewBeforeApprove: 'Resolve unsupported content before approval.', fhirExported: 'FHIR draft validated and downloaded.', exampleText: 'Ms M. reports pain in her right knee. A cold pack was applied for ten minutes. The intervention was well tolerated. Reassess during the late shift.',
    saveOffline: 'Save offline', syncOffline: 'Synchronize', offlineReady: 'Offline ready',
    queuedOffline: 'Draft stored in encrypted form.', syncedOffline: 'Offline drafts synchronized.', pending: 'pending',
    categories: { general: 'Nursing report', wound: 'Wound', medication: 'Medication', mobility: 'Mobility', nutrition: 'Nutrition', vitals: 'Vital signs', incident: 'Incident' },
  },
};

const microphoneIcon = `<svg viewBox='0 0 24 24' aria-hidden='true'><path d='M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z'/><path d='M19 10v2a7 7 0 0 1-14 0v-2M12 19v3'/></svg>`;
const uploadIcon = `<svg viewBox='0 0 24 24' aria-hidden='true'><path d='M12 16V4m0 0L7 9m5-5 5 5'/><path d='M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4'/></svg>`;
const sparkleIcon = `<svg viewBox='0 0 24 24' aria-hidden='true'><path d='m12 3 1.5 4.5L18 9l-4.5 1.5L12 15l-1.5-4.5L6 9l4.5-1.5L12 3Z'/><path d='m19 15 .8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15Z'/></svg>`;

let activeCleanup = null;
let currentDocument = null;
let currentAudit = null;
let currentGrounding = null;

function text() {
  return copy[i18n.locale] || copy.de;
}

function options(c) {
  return Object.entries(c.categories).map(([value, label]) => `<option value='${value}'>${label}</option>`).join('');
}

function localDateTimeValue(date = new Date()) {
  const shifted = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return shifted.toISOString().slice(0, 16);
}

export function renderVoiceDoc() {
  const c = text();
  return `
    <section class='voice-page'>
      <header class='voice-page-header'>
        <div>
          <span class='voice-kicker'>TASK 1 / AI SCRIBE</span>
          <h2>${c.title}</h2>
          <p>${c.subtitle}</p>
        </div>
        <span class='voice-status' id='document-status'><span></span>${c.draft}</span>
      </header>

      <ol class='voice-steps' aria-label='Workflow'>
        <li class='active'><span>1</span>${c.capture}</li>
        <li><span>2</span>${c.structure}</li>
        <li><span>3</span>${c.review}</li>
      </ol>

      <div class='voice-workspace'>
        <section class='voice-panel capture-panel' aria-labelledby='capture-heading'>
          <div class='panel-heading'>
            <div><span class='panel-index'>01</span><h3 id='capture-heading'>${c.capture}</h3></div>
            <button class='text-action' id='load-example' type='button'>${c.example}</button>
          </div>

          <div class='form-grid'>
            <label class='field'><span>${c.resident}</span><input id='resident-reference' maxlength='100' placeholder='${c.residentHint}' autocomplete='off'></label>
            <label class='field'><span>${c.category}</span><select id='document-category'>${options(c)}</select></label>
            <label class='field field-wide'><span>${c.time}</span><input id='documented-at' type='datetime-local' value='${localDateTimeValue()}'></label>
          </div>

          <div class='recorder' id='recorder'>
            <button class='record-button' id='record-button' type='button' title='${c.record}' aria-label='${c.record}'>${microphoneIcon}</button>
            <div class='recorder-copy'>
              <strong id='record-label'>${c.record}</strong>
              <span id='record-time'>00:00</span>
            </div>
            <div class='waveform' aria-hidden='true'>${Array.from({ length: 18 }, (_, i) => `<i style='--bar:${(i % 6) + 1}'></i>`).join('')}</div>
            <button class='btn btn-secondary btn-sm upload-button' id='upload-button' type='button'>${uploadIcon}${c.upload}</button>
            <input id='audio-file' type='file' accept='audio/*,video/webm' hidden>
          </div>

          <label class='field transcript-field'>
            <span>${c.transcript}</span>
            <textarea id='transcript' rows='8' maxlength='12000' placeholder='${c.transcriptHint}'></textarea>
            <small><span id='transcript-count'>0</span> / 12,000</small>
          </label>

          <div class='offline-queue-bar'>
            <div><span class='offline-indicator' id='offline-indicator'></span><strong id='offline-state'>${c.offlineReady}</strong><small><span id='offline-count'>0</span> ${c.pending}</small></div>
            <button class='btn btn-secondary btn-sm' id='offline-save' type='button'>${c.saveOffline}</button>
            <button class='btn btn-secondary btn-sm' id='offline-sync' type='button'>${c.syncOffline}</button>
          </div>
          <button class='btn btn-primary create-button' id='structure-button' type='button'>${sparkleIcon}<span>${c.create}</span></button>
          <p class='privacy-note'><span>i</span>${c.privacy}</p>
        </section>

        <section class='voice-panel review-panel' aria-labelledby='review-heading'>
          <div class='panel-heading'>
            <div><span class='panel-index'>02</span><h3 id='review-heading'>${c.result}</h3></div>
            <span class='review-required'>${c.required}</span>
          </div>

          <div class='review-empty' id='review-empty'>
            <div>${sparkleIcon}</div><p>${c.empty}</p>
          </div>

          <div class='review-content' id='review-content' hidden>
            <div class='result-meta'>
              <div><span>${c.confidence}</span><strong id='result-confidence'>--</strong></div>
              <div><span>${c.engine}</span><strong id='result-engine'>--</strong></div>
              <div><span>${c.quality}</span><strong id='result-quality'>--</strong></div>
              <div><span>${c.grounding}</span><strong id='result-grounding'>--</strong></div>
            </div>
            <div class='inline-audit' id='inline-audit' hidden></div>
            <label class='field'><span>${c.observation}</span><textarea id='result-observation' rows='4'></textarea></label>
            <label class='field'><span>${c.actions}</span><textarea id='result-actions' rows='3'></textarea></label>
            <label class='field'><span>${c.response}</span><textarea id='result-response' rows='3'></textarea></label>
            <label class='field'><span>${c.followUp}</span><textarea id='result-follow-up' rows='3'></textarea></label>
            <label class='field'><span>${c.risks}</span><input id='result-risks' placeholder='-'></label>
            <div class='review-actions'>
              <button class='btn btn-secondary' id='copy-result' type='button'>${c.copy}</button>
              <button class='btn btn-secondary' id='download-result' type='button'>${c.download}</button>
              <button class='btn btn-secondary' id='fhir-result' type='button'>${c.fhir}</button>
              <button class='btn btn-primary' id='approve-result' type='button'>${c.approve}</button>
            </div>
            <button class='text-action reset-action' id='reset-document' type='button'>${c.reset}</button>
          </div>
        </section>
      </div>
    </section>`;
}

export function initVoiceDoc() {
  if (activeCleanup) activeCleanup();
  currentDocument = null;
  currentAudit = null;
  currentGrounding = null;
  const c = text();
  const byId = (id) => document.getElementById(id);
  const elements = {
    resident: byId('resident-reference'), category: byId('document-category'), time: byId('documented-at'),
    transcript: byId('transcript'), count: byId('transcript-count'), record: byId('record-button'),
    recordLabel: byId('record-label'), recordTime: byId('record-time'), recorder: byId('recorder'),
    upload: byId('upload-button'), file: byId('audio-file'), structure: byId('structure-button'),
    empty: byId('review-empty'), content: byId('review-content'), status: byId('document-status'),
  };
  if (!elements.transcript) return;

  let mediaRecorder = null;
  let stream = null;
  let recognition = null;
  let timer = null;
  let startedAt = null;
  let chunks = [];
  let beforeDictation = '';

  const updateCount = () => { elements.count.textContent = elements.transcript.value.length.toLocaleString(); };
  const updateOfflineState = async () => {
    const count = await offlineDraftCount();
    byId('offline-count').textContent = count;
    byId('offline-indicator').classList.toggle('offline', !navigator.onLine);
    byId('offline-state').textContent = navigator.onLine ? c.offlineReady : 'Offline';
  };
  const synchronize = async () => {
    setBusy(byId('offline-sync'), true, c.processing);
    const result = await syncOfflineDrafts(api);
    await updateOfflineState();
    setBusy(byId('offline-sync'), false);
    if (result.synced) showToast(c.syncedOffline, 'success');
  };
  elements.transcript.addEventListener('input', updateCount);
  byId('offline-save').addEventListener('click', async () => {
    const transcript = elements.transcript.value.trim();
    if (transcript.length < 3) return showToast(c.noTranscript, 'warning');
    await saveOfflineDraft({
      resident_reference: elements.resident.value.trim() || null,
      transcript,
      documented_at: elements.time.value ? new Date(elements.time.value).toISOString() : null,
      category: elements.category.value,
      locale: i18n.locale,
      review_state: 'capture',
    });
    showToast(c.queuedOffline, 'success');
    await updateOfflineState();
  });
  byId('offline-sync').addEventListener('click', synchronize);
  window.addEventListener('online', synchronize);
  window.addEventListener('offline', updateOfflineState);
  updateOfflineState();

  const stopTracks = () => {
    if (stream) stream.getTracks().forEach((track) => track.stop());
    stream = null;
  };

  const setRecordingUi = (recording) => {
    elements.recorder.classList.toggle('is-recording', recording);
    elements.record.classList.toggle('recording-pulse', recording);
    elements.record.setAttribute('aria-label', recording ? c.stop : c.record);
    elements.record.setAttribute('title', recording ? c.stop : c.record);
    elements.recordLabel.textContent = recording ? c.stop : c.record;
  };

  const stopRecording = () => {
    if (recognition) {
      try { recognition.stop(); } catch (_) { /* already stopped */ }
    }
    if (mediaRecorder && mediaRecorder.state !== 'inactive') mediaRecorder.stop();
    clearInterval(timer);
    timer = null;
    setRecordingUi(false);
  };

  const transcribeBlob = async (blob) => {
    setBusy(elements.upload, true, c.processing);
    try {
      const result = await api.transcribeAudio(blob, i18n.locale);
      elements.transcript.value = [elements.transcript.value.trim(), result.transcript].filter(Boolean).join(' ');
      updateCount();
      showToast(c.transcribed, 'success');
    } catch (error) {
      showToast(error.message || c.backendError, 'error');
    } finally {
      setBusy(elements.upload, false);
    }
  };

  const startRecording = async () => {
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      chunks = [];
      beforeDictation = elements.transcript.value.trim();
      mediaRecorder = new MediaRecorder(stream);
      mediaRecorder.addEventListener('dataavailable', (event) => { if (event.data.size) chunks.push(event.data); });
      mediaRecorder.addEventListener('stop', async () => {
        stopTracks();
        const blob = new Blob(chunks, { type: mediaRecorder.mimeType || 'audio/webm' });
        if (!recognition && blob.size) await transcribeBlob(blob);
      }, { once: true });
      mediaRecorder.start();

      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.lang = i18n.locale === 'de' ? 'de-DE' : 'en-US';
        recognition.continuous = true;
        recognition.interimResults = true;
        let finalText = '';
        recognition.onresult = (event) => {
          let interim = '';
          for (let i = event.resultIndex; i < event.results.length; i += 1) {
            const value = event.results[i][0].transcript;
            if (event.results[i].isFinal) finalText += `${value} `;
            else interim += value;
          }
          elements.transcript.value = [beforeDictation, finalText.trim(), interim.trim()].filter(Boolean).join(' ');
          updateCount();
        };
        recognition.onerror = (event) => {
          if (!['no-speech', 'aborted'].includes(event.error)) showToast(event.error, 'warning');
        };
        recognition.start();
      }

      startedAt = Date.now();
      elements.recordTime.textContent = '00:00';
      timer = setInterval(() => { elements.recordTime.textContent = formatDuration(Date.now() - startedAt); }, 500);
      setRecordingUi(true);
    } catch (_) {
      stopTracks();
      showToast(c.micDenied, 'error');
    }
  };

  elements.record.addEventListener('click', () => {
    if (mediaRecorder && mediaRecorder.state === 'recording') stopRecording();
    else startRecording();
  });

  elements.upload.addEventListener('click', () => elements.file.click());
  elements.file.addEventListener('change', () => {
    const [file] = elements.file.files;
    if (file) transcribeBlob(file);
    elements.file.value = '';
  });

  byId('load-example').addEventListener('click', () => {
    elements.resident.value = i18n.locale === 'de' ? 'Frau M. / Zi. 14' : 'Ms M. / room 14';
    elements.transcript.value = c.exampleText;
    updateCount();
    elements.transcript.focus();
  });

  elements.structure.addEventListener('click', async () => {
    const transcript = elements.transcript.value.trim();
    if (transcript.length < 3) {
      showToast(c.noTranscript, 'warning');
      elements.transcript.focus();
      return;
    }
    setBusy(elements.structure, true, c.processing);
    try {
      currentDocument = await api.structureVoiceNotes({
        transcript,
        resident_reference: elements.resident.value.trim() || null,
        documented_at: elements.time.value ? new Date(elements.time.value).toISOString() : null,
        category: elements.category.value,
        locale: i18n.locale,
      });
      renderResult(currentDocument, elements);
      [currentAudit, currentGrounding] = await Promise.all([api.auditDocumentation({
        resident_reference: currentDocument.resident_reference,
        documented_at: currentDocument.documented_at,
        observation: currentDocument.observation,
        actions: currentDocument.actions,
        response: currentDocument.response,
        follow_up: currentDocument.follow_up,
        risk_flags: currentDocument.risk_flags,
        locale: i18n.locale,
      }), api.evaluateGrounding({
        source_transcript: currentDocument.source_transcript,
        observation: currentDocument.observation,
        actions: currentDocument.actions,
        response: currentDocument.response,
        follow_up: currentDocument.follow_up,
        risk_flags: currentDocument.risk_flags,
      })]);
      renderInlineAudit(currentAudit);
      renderGrounding(currentGrounding);
      document.querySelectorAll('.voice-steps li').forEach((step) => step.classList.add('active'));
      showToast(c.created, 'success');
    } catch (error) {
      showToast(error.message || c.backendError, 'error');
    } finally {
      setBusy(elements.structure, false);
    }
  });

  byId('copy-result').addEventListener('click', async () => {
    await navigator.clipboard.writeText(documentAsText(readEditedDocument()));
    showToast(c.copied, 'success');
  });
  byId('download-result').addEventListener('click', () => downloadDocument(readEditedDocument()));
  byId('fhir-result').addEventListener('click', async () => {
    const result = await api.exportFhir(readEditedDocument());
    if (!result.validation.valid) return showToast(result.validation.issues[0]?.message || 'FHIR validation failed', 'error');
    downloadJson(result.bundle, 'careflow-fhir-document.json', 'application/fhir+json');
    showToast(c.fhirExported, 'success');
  });
  byId('approve-result').addEventListener('click', async () => {
    const edited = readEditedDocument();
    [currentAudit, currentGrounding] = await Promise.all([api.auditDocumentation({
      resident_reference: edited.resident_reference, documented_at: edited.documented_at,
      observation: edited.observation, actions: edited.actions, response: edited.response,
      follow_up: edited.follow_up, risk_flags: edited.risk_flags, locale: i18n.locale,
    }), api.evaluateGrounding({
      source_transcript: edited.source_transcript, observation: edited.observation, actions: edited.actions,
      response: edited.response, follow_up: edited.follow_up, risk_flags: edited.risk_flags,
    })]);
    renderInlineAudit(currentAudit);
    renderGrounding(currentGrounding);
    if (currentAudit.level === 'critical' || currentGrounding.unsupported_fields > 0) {
      showToast(c.reviewBeforeApprove, 'warning');
      return;
    }
    currentDocument = { ...edited, status: 'approved' };
    elements.status.classList.add('approved');
    elements.status.innerHTML = `<span></span>${c.approved}`;
    byId('approve-result').disabled = true;
    byId('approve-result').textContent = c.approved;
    showToast(c.approvedToast, 'success');
  });
  byId('reset-document').addEventListener('click', () => {
    currentDocument = null;
    currentAudit = null;
    currentGrounding = null;
    elements.transcript.value = '';
    elements.resident.value = '';
    elements.time.value = localDateTimeValue();
    elements.empty.hidden = false;
    elements.content.hidden = true;
    byId('inline-audit').hidden = true;
    byId('result-grounding').textContent = '--';
    elements.status.classList.remove('approved');
    elements.status.innerHTML = `<span></span>${c.draft}`;
    byId('approve-result').disabled = false;
    byId('approve-result').textContent = c.approve;
    document.querySelectorAll('.voice-steps li').forEach((step, index) => step.classList.toggle('active', index === 0));
    updateCount();
  });

  activeCleanup = () => {
    clearInterval(timer);
    if (recognition) {
      try { recognition.abort(); } catch (_) { /* already stopped */ }
    }
    if (mediaRecorder && mediaRecorder.state !== 'inactive') mediaRecorder.stop();
    stopTracks();
    window.removeEventListener('online', synchronize);
    window.removeEventListener('offline', updateOfflineState);
    activeCleanup = null;
  };
}

function setBusy(button, busy, label) {
  if (!button.dataset.label) button.dataset.label = button.innerHTML;
  button.disabled = busy;
  button.classList.toggle('is-busy', busy);
  button.innerHTML = busy ? `<span class='spinner spinner-small'></span>${label}` : button.dataset.label;
}

function formatDuration(milliseconds) {
  const total = Math.floor(milliseconds / 1000);
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`;
}

function renderResult(result, elements) {
  elements.empty.hidden = true;
  elements.content.hidden = false;
  document.getElementById('result-observation').value = result.observation;
  document.getElementById('result-actions').value = result.actions;
  document.getElementById('result-response').value = result.response;
  document.getElementById('result-follow-up').value = result.follow_up;
  document.getElementById('result-risks').value = result.risk_flags.join(', ');
  document.getElementById('result-confidence').textContent = `${Math.round(result.confidence * 100)}%`;
  document.getElementById('result-engine').textContent = result.engine.replaceAll('-', ' ');
}

function renderInlineAudit(audit) {
  const c = text();
  const labelsByLevel = { ready: c.ready, review: c.review, critical: c.critical };
  const quality = document.getElementById('result-quality');
  quality.textContent = `${audit.score}% · ${labelsByLevel[audit.level]}`;
  quality.className = `audit-${audit.level}`;
  const container = document.getElementById('inline-audit');
  container.hidden = false;
  container.className = `inline-audit ${audit.level}`;
  container.innerHTML = audit.recommendations.length
    ? `<strong>${escapeHtml(c.quality)}</strong><ul>${audit.recommendations.slice(0, 3).map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>`
    : `<strong>${escapeHtml(c.ready)}</strong><p>${escapeHtml(c.required)}</p>`;
}

function renderGrounding(result) {
  const c = text();
  const target = document.getElementById('result-grounding');
  target.textContent = `${Math.round(result.groundedness * 100)}%${result.unsupported_fields ? ` · ${result.unsupported_fields} ${c.unsupported}` : ''}`;
  target.className = result.unsupported_fields ? 'audit-critical' : result.review_required ? 'audit-review' : 'audit-ready';
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function readEditedDocument() {
  if (!currentDocument) return null;
  return {
    ...currentDocument,
    observation: document.getElementById('result-observation').value.trim(),
    actions: document.getElementById('result-actions').value.trim(),
    response: document.getElementById('result-response').value.trim(),
    follow_up: document.getElementById('result-follow-up').value.trim(),
    risk_flags: document.getElementById('result-risks').value.split(',').map((item) => item.trim()).filter(Boolean),
  };
}

function documentAsText(documentData) {
  const c = text();
  const locale = i18n.locale === 'de' ? 'de-DE' : 'en-US';
  const risks = documentData.risk_flags.length ? documentData.risk_flags.join(', ') : '-';
  return [
    documentData.title,
    `${c.resident}: ${documentData.resident_reference || '-'}`,
    `${c.time}: ${new Date(documentData.documented_at).toLocaleString(locale)}`,
    '',
    `${c.observation}\n${documentData.observation}`,
    '',
    `${c.actions}\n${documentData.actions}`,
    '',
    `${c.response}\n${documentData.response}`,
    '',
    `${c.followUp}\n${documentData.follow_up}`,
    '',
    `${c.risks}\n${risks}`,
    '',
    `${c.required}.`,
  ].join('\n');
}

function downloadDocument(documentData) {
  const blob = new Blob([documentAsText(documentData)], { type: 'text/plain;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  const stamp = new Date(documentData.documented_at).toISOString().slice(0, 10);
  link.href = url;
  link.download = `pflegebericht-${stamp}.txt`;
  link.click();
  URL.revokeObjectURL(url);
}

function downloadJson(value, filename, type = 'application/json') {
  const url = URL.createObjectURL(new Blob([JSON.stringify(value, null, 2)], { type }));
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
