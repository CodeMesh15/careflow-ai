import { i18n } from '../i18n/i18n.js';
import { api } from '../services/api.js';
import { showToast } from '../components/toast.js';

const copy = {
  de: {
    title: 'Prüfpostfach', subtitle: 'Prüfaufträge verteilen, Fristen überwachen und Pflegenotizen fachlich entscheiden.',
    boundary: 'Rollenbasiert · SLA überwacht · revisionssicher',
    mine: 'Meine Aufträge', unassigned: 'Unverteilt', overdue: 'Überfällig', conflicts: 'Konflikte',
    complete: 'Abgeschlossen', all: 'Alle', refresh: 'Aktualisieren',
    notifications: 'Meldungen', sla: 'SLA-Ziele', workload: 'Auslastung',
    assigned: 'Zugewiesen', urgent: 'Dringend', high: 'Hoch', normal: 'Normal', low: 'Niedrig',
    empty: 'Keine Einträge in dieser Ansicht.', select: 'Eintrag zur Prüfung auswählen.',
    version: 'Version', resident: 'Bewohner-Referenz', category: 'Dokumentationsart',
    transcript: 'Transkript', locale: 'Sprache', note: 'Prüfvermerk',
    notePlaceholder: 'Begründung oder Rückfrage dokumentieren',
    approve: 'Freigeben', requestChanges: 'Änderung anfordern', reject: 'Ablehnen',
    server: 'Serverfassung', offline: 'Offline-Fassung', base: 'Ausgangsversion',
    keepServer: 'Serverfassung behalten', acceptOffline: 'Offline-Fassung übernehmen',
    history: 'Entscheidungsverlauf', noHistory: 'Noch keine Entscheidung.',
    pending_review: 'Offen', changes_requested: 'Änderung angefordert',
    approved: 'Freigegeben', rejected: 'Abgelehnt', conflictLabel: 'Versionskonflikt',
    ownership: 'Verantwortung und Frist', assignee: 'Zuständig', priority: 'Priorität',
    due: 'Fällig am', claim: 'Mir zuweisen', updateAssignment: 'Zuweisung aktualisieren',
    assignmentSaved: 'Zuweisung gespeichert.', claimFirst: 'Auftrag vor der Entscheidung übernehmen.',
    saved: 'Entscheidung gespeichert.', resolved: 'Konflikt wurde aufgelöst.',
    changed: 'Der Eintrag wurde geändert. Ansicht aktualisiert.', error: 'Aktion konnte nicht abgeschlossen werden.',
    reviewer: 'Prüfer', noNotifications: 'Keine ungelesenen Meldungen.',
    review_assigned: 'Neuer Prüfauftrag', review_overdue: 'Prüffrist überschritten',
    markRead: 'Gelesen', policySave: 'Speichern', policySaved: 'SLA-Ziel gespeichert.', minutes: 'Minuten',
    noWorkload: 'Keine aktiven Zuweisungen.', completedAssignment: 'Auftrag abgeschlossen',
  },
  en: {
    title: 'Review Inbox', subtitle: 'Distribute review work, monitor deadlines, and clinically decide care notes.',
    boundary: 'Role gated · SLA monitored · audit recorded',
    mine: 'My queue', unassigned: 'Unassigned', overdue: 'Overdue', conflicts: 'Conflicts',
    complete: 'Completed', all: 'All', refresh: 'Refresh',
    notifications: 'Notifications', sla: 'SLA targets', workload: 'Workload',
    assigned: 'Assigned', urgent: 'Urgent', high: 'High', normal: 'Normal', low: 'Low',
    empty: 'No records in this view.', select: 'Select an item for review.',
    version: 'Version', resident: 'Resident reference', category: 'Documentation type',
    transcript: 'Transcript', locale: 'Language', note: 'Review note',
    notePlaceholder: 'Record the rationale or requested correction',
    approve: 'Approve', requestChanges: 'Request changes', reject: 'Reject',
    server: 'Server version', offline: 'Offline version', base: 'Base version',
    keepServer: 'Keep server version', acceptOffline: 'Accept offline version',
    history: 'Decision history', noHistory: 'No decision yet.',
    pending_review: 'Pending', changes_requested: 'Changes requested',
    approved: 'Approved', rejected: 'Rejected', conflictLabel: 'Version conflict',
    ownership: 'Ownership and deadline', assignee: 'Assignee', priority: 'Priority',
    due: 'Due at', claim: 'Assign to me', updateAssignment: 'Update assignment',
    assignmentSaved: 'Assignment saved.', claimFirst: 'Claim the assignment before deciding.',
    saved: 'Decision recorded.', resolved: 'Conflict resolved.',
    changed: 'The record changed. The view was refreshed.', error: 'The action could not be completed.',
    reviewer: 'Reviewer', noNotifications: 'No unread notifications.',
    review_assigned: 'New review assignment', review_overdue: 'Review deadline exceeded',
    markRead: 'Mark read', policySave: 'Save', policySaved: 'SLA target saved.', minutes: 'minutes',
    noWorkload: 'No active assignments.', completedAssignment: 'Assignment completed',
  },
};

let queue = { items: [], counts: {}, actor_id: '', actor_role: '' };
let workload = { reviewers: [] };
let notifications = { notifications: [], unread_count: 0 };
let policies = [];
let sessionActor = { actor_id: '', role: '' };
let filter = 'mine';
let selectedItem = null;
let detail = null;

const text = () => copy[i18n.locale] || copy.de;
const escapeHtml = (value) => String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');
const itemKey = (item) => item.kind === 'conflict' ? `conflict:${item.conflict_id}` : `draft:${item.record_id}`;
const formatDate = (value) => value ? new Intl.DateTimeFormat(i18n.locale, {
  dateStyle: 'medium', timeStyle: 'short',
}).format(new Date(value)) : '—';
const localDateTime = (value) => {
  if (!value) return '';
  const date = new Date(value);
  const offset = date.getTimezoneOffset() * 60000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 16);
};

export function renderReviewInbox() {
  const t = text();
  return `<section class='workflow-page review-page'>
    <header class='workflow-header'>
      <div><span class='workflow-kicker'>CLINICAL REVIEW OPERATIONS</span><h2>${t.title}</h2><p>${t.subtitle}</p></div>
      <span class='review-state'>${t.boundary}</span>
    </header>
    <div class='metric-strip review-metrics'>
      <div><strong id='review-mine'>0</strong><span>${t.mine}</span></div>
      <div><strong id='review-unassigned'>0</strong><span>${t.unassigned}</span></div>
      <div><strong id='review-overdue'>0</strong><span>${t.overdue}</span></div>
      <div><strong id='review-conflicts'>0</strong><span>${t.conflicts}</span></div>
    </div>
    <section class='review-ops-panel' id='review-notification-panel' hidden></section>
    <section class='review-ops-panel' id='review-sla-panel' hidden></section>
    <section class='workload-band'>
      <div class='panel-heading'><h3>${t.workload}</h3><span id='workload-total'></span></div>
      <div class='workload-list' id='workload-list'></div>
    </section>
    <div class='review-toolbar'>
      <div class='workflow-tabs' id='review-filters'>
        <button class='workflow-tab active' type='button' data-filter='mine'>${t.mine}</button>
        <button class='workflow-tab' type='button' data-filter='unassigned'>${t.unassigned}</button>
        <button class='workflow-tab' type='button' data-filter='overdue'>${t.overdue}</button>
        <button class='workflow-tab' type='button' data-filter='conflicts'>${t.conflicts}</button>
        <button class='workflow-tab' type='button' data-filter='complete'>${t.complete}</button>
        <button class='workflow-tab' type='button' data-filter='all'>${t.all}</button>
      </div>
      <div class='review-toolbar-actions'>
        <button class='btn btn-secondary' id='review-sla-toggle' type='button'>${t.sla}</button>
        <button class='btn btn-secondary' id='review-notification-toggle' type='button'>${t.notifications} <span id='notification-count'>0</span></button>
        <button class='btn btn-secondary' id='review-refresh' type='button'>${t.refresh}</button>
      </div>
    </div>
    <div class='review-layout'>
      <section class='review-queue' aria-label='${t.title}'><div id='review-list'></div></section>
      <section class='review-detail' id='review-detail'><div class='review-detail-empty'>${t.select}</div></section>
    </div>
  </section>`;
}

export function initReviewInbox() {
  const filters = document.getElementById('review-filters');
  if (!filters) return;
  filters.addEventListener('click', (event) => {
    const button = event.target.closest('[data-filter]');
    if (!button) return;
    filter = button.dataset.filter;
    filters.querySelectorAll('.workflow-tab').forEach((tab) => tab.classList.toggle('active', tab === button));
    renderQueue();
    selectVisibleItem();
  });
  document.getElementById('review-refresh').addEventListener('click', loadOperations);
  document.getElementById('review-notification-toggle').addEventListener('click', () => togglePanel('review-notification-panel'));
  document.getElementById('review-sla-toggle').addEventListener('click', () => togglePanel('review-sla-panel'));
  document.getElementById('review-list').addEventListener('click', (event) => {
    const row = event.target.closest('[data-item-key]');
    if (row) selectItem(queue.items.find((item) => itemKey(item) === row.dataset.itemKey));
  });
  document.getElementById('review-detail').addEventListener('click', handleDetailAction);
  document.getElementById('review-notification-panel').addEventListener('click', handleNotification);
  document.getElementById('review-sla-panel').addEventListener('click', handlePolicySave);
  loadOperations();
}

function togglePanel(id) {
  const panel = document.getElementById(id);
  panel.hidden = !panel.hidden;
}

async function loadOperations() {
  try {
    await api.scanReviewEscalations();
    const [queueResult, workloadResult, policyResult, notificationResult, actorResult] = await Promise.all([
      api.listReviewQueue(), api.getReviewWorkload(), api.getReviewSlaPolicy(),
      api.listReviewNotifications(), api.getSession(),
    ]);
    queue = queueResult;
    workload = workloadResult;
    policies = policyResult.policies;
    notifications = notificationResult;
    sessionActor = actorResult;
    updateMetrics();
    renderWorkload();
    renderNotifications();
    renderPolicies();
    renderQueue();
    await selectVisibleItem();
  } catch (error) {
    showToast(error.message || text().error, 'error');
  }
}

function updateMetrics() {
  document.getElementById('review-mine').textContent = queue.counts.mine || 0;
  document.getElementById('review-unassigned').textContent = queue.counts.unassigned || 0;
  document.getElementById('review-overdue').textContent = queue.counts.overdue || 0;
  document.getElementById('review-conflicts').textContent = queue.counts.conflicts || 0;
  document.getElementById('notification-count').textContent = notifications.unread_count || 0;
}

function renderWorkload() {
  const t = text();
  document.getElementById('workload-total').textContent = `${workload.total_assigned || 0} ${t.assigned}`;
  document.getElementById('workload-list').innerHTML = workload.reviewers.length
    ? workload.reviewers.map((row) => `<div class='workload-row'>
        <strong>${escapeHtml(row.assignee_id)}</strong>
        <span>${row.assigned} ${t.assigned}</span>
        <span class='${row.overdue ? 'overdue' : ''}'>${row.overdue} ${t.overdue}</span>
        <small>${t.urgent}: ${row.urgent} · ${t.high}: ${row.high}</small>
      </div>`).join('') : `<div class='list-empty'>${t.noWorkload}</div>`;
}

function renderNotifications() {
  const t = text();
  document.getElementById('review-notification-panel').innerHTML = `
    <div class='panel-heading'><h3>${t.notifications}</h3><span>${notifications.unread_count || 0}</span></div>
    <div class='notification-list'>${notifications.notifications.length
      ? notifications.notifications.map((row) => `<div class='notification-row'>
          <div><strong>${escapeHtml(t[row.kind] || row.kind)}</strong>
          <small>${escapeHtml(row.record_id.slice(0, 12))} · ${formatDate(row.created_at)}</small></div>
          <button class='text-action' type='button' data-notification-id='${row.notification_id}' data-record-id='${row.record_id}'>${t.markRead}</button>
        </div>`).join('') : `<div class='list-empty'>${t.noNotifications}</div>`}
    </div>`;
}

function renderPolicies() {
  const t = text();
  const editable = sessionActor.role === 'admin';
  document.getElementById('review-sla-panel').innerHTML = `
    <div class='panel-heading'><h3>${t.sla}</h3><span>${escapeHtml(queue.tenant_id || '')}</span></div>
    <div class='sla-grid'>${policies.map((policy) => `<label class='field'>
      <span>${escapeHtml(t[policy.priority] || policy.priority)}</span>
      <div><input type='number' min='15' max='10080' value='${policy.target_minutes}'
        data-policy-input='${policy.priority}' ${editable ? '' : 'disabled'}>
      <span>${t.minutes}</span></div>
      ${editable ? `<button class='btn btn-secondary btn-sm' type='button' data-policy-save='${policy.priority}' data-version='${policy.version}'>${t.policySave}</button>` : ''}
    </label>`).join('')}</div>`;
}

function filteredItems() {
  if (filter === 'mine') return queue.items.filter((item) => item.assignment?.status === 'assigned'
    && item.assignment.assignee_id === queue.actor_id);
  if (filter === 'unassigned') return queue.items.filter((item) => item.kind === 'draft'
    && ['pending_review', 'changes_requested'].includes(item.status)
    && item.assignment?.status !== 'assigned');
  if (filter === 'overdue') return queue.items.filter((item) => item.assignment?.overdue);
  if (filter === 'conflicts') return queue.items.filter((item) => item.kind === 'conflict');
  if (filter === 'complete') return queue.items.filter((item) => item.kind === 'draft'
    && ['approved', 'rejected'].includes(item.status));
  return queue.items;
}

function renderQueue() {
  const t = text();
  const items = filteredItems();
  document.getElementById('review-list').innerHTML = items.length ? items.map((item) => {
    const summary = item.kind === 'conflict' ? item.offline_summary : item.summary;
    const assignment = item.assignment;
    const status = item.kind === 'conflict' ? t.conflictLabel : statusLabel(item.status);
    return `<button class='review-queue-row ${item.kind} ${assignment?.overdue ? 'overdue' : ''}
      ${selectedItem && itemKey(item) === itemKey(selectedItem) ? 'selected' : ''}'
      type='button' data-item-key='${itemKey(item)}'>
      <div class='review-row-badges'><span class='review-row-status ${item.kind === 'conflict' ? 'conflict' : item.status}'>${escapeHtml(status)}</span>
      ${assignment ? `<span class='priority-badge ${assignment.priority}'>${escapeHtml(t[assignment.priority])}</span>` : ''}</div>
      <strong>${escapeHtml(summary.resident_reference || '—')}</strong>
      <p>${escapeHtml(summary.transcript_excerpt || '—')}</p>
      <small>${assignment ? escapeHtml(assignment.assignee_id) : t.unassigned} · ${assignment ? formatDate(assignment.due_at) : formatDate(item.submitted_at)}</small>
    </button>`;
  }).join('') : `<div class='list-empty'>${t.empty}</div>`;
}

function statusLabel(status) {
  return text()[status] || status;
}

async function selectVisibleItem() {
  const visible = filteredItems();
  const previous = selectedItem ? itemKey(selectedItem) : null;
  const next = visible.find((item) => itemKey(item) === previous) || visible[0];
  if (next) await selectItem(next);
  else {
    selectedItem = null;
    detail = null;
    document.getElementById('review-detail').innerHTML = `<div class='review-detail-empty'>${text().select}</div>`;
  }
}

async function selectItem(item) {
  if (!item) return;
  selectedItem = item;
  renderQueue();
  document.getElementById('review-detail').innerHTML = '<div class="review-detail-empty">...</div>';
  try {
    detail = await api.getReviewRecord(item.record_id);
    renderDetail();
  } catch (error) {
    showToast(error.message || text().error, 'error');
  }
}

function payloadMarkup(payload, heading) {
  const t = text();
  return `<div class='review-payload'>
    ${heading ? `<h4>${heading}</h4>` : ''}
    <dl>
      <div><dt>${t.resident}</dt><dd>${escapeHtml(payload.resident_reference || '—')}</dd></div>
      <div><dt>${t.category}</dt><dd>${escapeHtml(payload.category || '—')}</dd></div>
      <div><dt>${t.locale}</dt><dd>${escapeHtml(payload.locale || '—')}</dd></div>
    </dl>
    <label>${t.transcript}</label>
    <p class='review-transcript'>${escapeHtml(payload.transcript || '—')}</p>
  </div>`;
}

function assignmentMarkup() {
  const t = text();
  const assignment = detail.assignment;
  if (['approved', 'rejected'].includes(detail.status)) {
    return `<section class='assignment-panel completed'><strong>${t.completedAssignment}</strong>
      <span>${assignment ? escapeHtml(assignment.assignee_id) : '—'}</span></section>`;
  }
  const assignee = assignment?.assignee_id || queue.actor_id;
  return `<section class='assignment-panel'>
    <div class='panel-heading'><h4>${t.ownership}</h4><span>${assignment ? `v${assignment.version}` : t.unassigned}</span></div>
    <div class='assignment-fields'>
      <label class='field'><span>${t.assignee}</span><input id='assignment-assignee' maxlength='120' value='${escapeHtml(assignee)}'
        ${sessionActor.role === 'reviewer' ? 'readonly' : ''}></label>
      <label class='field'><span>${t.priority}</span><select id='assignment-priority'>
        ${['urgent', 'high', 'normal', 'low'].map((priority) => {
          const policy = policies.find((row) => row.priority === priority);
          return `<option value='${priority}' ${(assignment?.priority || 'normal') === priority ? 'selected' : ''}>${t[priority]} · ${policy?.target_minutes || '—'} ${t.minutes}</option>`;
        }).join('')}
      </select></label>
      <label class='field'><span>${t.due}</span><input id='assignment-due' type='datetime-local' value='${localDateTime(assignment?.due_at)}'></label>
      <button class='btn btn-secondary compact-action' type='button' data-assignment-save>
        ${assignment?.status === 'assigned' ? t.updateAssignment : t.claim}
      </button>
    </div>
  </section>`;
}

function renderDetail() {
  const t = text();
  const conflict = selectedItem.kind === 'conflict'
    ? detail.conflicts.find((item) => item.conflict_id === selectedItem.conflict_id) : null;
  const reviewerOwns = queue.actor_role === 'admin'
    || (detail.assignment?.status === 'assigned' && detail.assignment.assignee_id === queue.actor_id);
  const disabled = reviewerOwns ? '' : 'disabled';
  const controls = conflict && conflict.status === 'open'
    ? `<div class='review-actions conflict-actions'>
        <button class='btn btn-secondary' type='button' data-resolution='keep_server' ${disabled}>${t.keepServer}</button>
        <button class='btn btn-primary' type='button' data-resolution='accept_offline' ${disabled}>${t.acceptOffline}</button>
      </div>`
    : `<div class='review-actions'>
        <button class='btn btn-secondary review-reject' type='button' data-decision='reject' ${disabled}>${t.reject}</button>
        <button class='btn btn-secondary' type='button' data-decision='request_changes' ${disabled}>${t.requestChanges}</button>
        <button class='btn btn-primary' type='button' data-decision='approve' ${disabled}>${t.approve}</button>
      </div>`;
  const content = conflict
    ? `<div class='conflict-meta'><span>${t.base}: v${conflict.base_version}</span><span>${t.version}: v${detail.version}</span></div>
       <div class='conflict-compare'>${payloadMarkup(detail.payload, t.server)}${payloadMarkup(conflict.payload, t.offline)}</div>`
    : payloadMarkup(detail.payload, '');
  document.getElementById('review-detail').innerHTML = `
    <div class='review-detail-heading'>
      <div><span class='review-row-status ${conflict ? 'conflict' : detail.status}'>${conflict ? t.conflictLabel : statusLabel(detail.status)}</span>
      <h3>${escapeHtml(detail.payload.resident_reference || detail.client_id)}</h3></div>
      <span>${t.version} ${detail.version}</span>
    </div>
    ${content}
    ${assignmentMarkup()}
    <label class='field review-note'><span>${t.note}</span><textarea id='review-note' maxlength='2000' placeholder='${t.notePlaceholder}'></textarea></label>
    ${controls}
    <section class='review-history'><h4>${t.history}</h4>
      ${detail.decisions.length ? detail.decisions.map((decision) => `<div>
        <span class='review-history-mark'></span><div><strong>${escapeHtml(decision.action)}</strong>
        <p>${escapeHtml(decision.note || '—')}</p><small>${t.reviewer}: ${escapeHtml(decision.actor_id)} · v${decision.record_version} · ${formatDate(decision.created_at)}</small></div>
      </div>`).join('') : `<div class='list-empty'>${t.noHistory}</div>`}
    </section>`;
}

async function handleDetailAction(event) {
  const assignmentButton = event.target.closest('[data-assignment-save]');
  if (assignmentButton) return saveAssignment(assignmentButton);
  const button = event.target.closest('[data-decision], [data-resolution]');
  if (!button || !detail || !selectedItem) return;
  if (button.disabled) return showToast(text().claimFirst, 'warning');
  button.disabled = true;
  const note = document.getElementById('review-note')?.value.trim() || '';
  try {
    if (button.dataset.decision) {
      await api.decideReviewRecord(detail.record_id, {
        expected_version: detail.version, action: button.dataset.decision, note,
      });
      showToast(text().saved, 'success');
    } else {
      await api.resolveReviewConflict(selectedItem.conflict_id, {
        expected_server_version: detail.version, resolution: button.dataset.resolution, note,
      });
      showToast(text().resolved, 'success');
    }
    await loadOperations();
  } catch (error) {
    if (error.status === 409) {
      showToast(text().changed, 'warning');
      await loadOperations();
    } else {
      showToast(error.status === 403 ? text().claimFirst : error.message || text().error, 'error');
      button.disabled = false;
    }
  }
}

async function saveAssignment(button) {
  if (!detail) return;
  button.disabled = true;
  const dueValue = document.getElementById('assignment-due').value;
  try {
    await api.assignReviewRecord(detail.record_id, {
      assignee_id: document.getElementById('assignment-assignee').value.trim(),
      priority: document.getElementById('assignment-priority').value,
      due_at: dueValue ? new Date(dueValue).toISOString() : null,
      expected_assignment_version: detail.assignment?.version || 0,
    });
    showToast(text().assignmentSaved, 'success');
    filter = 'mine';
    document.querySelectorAll('#review-filters .workflow-tab').forEach((tab) => tab.classList.toggle('active', tab.dataset.filter === filter));
    await loadOperations();
  } catch (error) {
    showToast(error.status === 409 ? text().changed : error.message || text().error, 'error');
    button.disabled = false;
  }
}

async function handleNotification(event) {
  const button = event.target.closest('[data-notification-id]');
  if (!button) return;
  button.disabled = true;
  try {
    await api.markReviewNotificationRead(button.dataset.notificationId);
    const item = queue.items.find((row) => row.record_id === button.dataset.recordId);
    await loadOperations();
    if (item) {
      filter = 'all';
      document.querySelectorAll('#review-filters .workflow-tab').forEach((tab) => tab.classList.toggle('active', tab.dataset.filter === filter));
      await selectItem(queue.items.find((row) => itemKey(row) === itemKey(item)) || queue.items.find((row) => row.record_id === item.record_id));
    }
  } catch (error) {
    showToast(error.message || text().error, 'error');
    button.disabled = false;
  }
}

async function handlePolicySave(event) {
  const button = event.target.closest('[data-policy-save]');
  if (!button) return;
  button.disabled = true;
  const input = document.querySelector(`[data-policy-input='${button.dataset.policySave}']`);
  try {
    await api.updateReviewSlaPolicy(button.dataset.policySave, {
      target_minutes: Number(input.value), expected_version: Number(button.dataset.version),
    });
    showToast(text().policySaved, 'success');
    await loadOperations();
  } catch (error) {
    showToast(error.status === 409 ? text().changed : error.message || text().error, 'error');
    button.disabled = false;
  }
}
