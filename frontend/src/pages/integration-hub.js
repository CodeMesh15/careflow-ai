import { i18n } from '../i18n/i18n.js';
import { api } from '../services/api.js';
import { showToast } from '../components/toast.js';

const copy = {
  de: {
    title: 'Integration Hub', subtitle: 'FHIR-Exporte, Feldzuordnungen und Zustellnachweise je Einrichtung steuern.',
    boundary: 'Sandbox aktiv · Partnerzugänge benötigen Freigabe und Zugangsdaten',
    connectors: 'Konnektoren', mappings: 'Feldzuordnung', queue: 'Zustellwarteschlange',
    active: 'Aktiv', disabled: 'Nicht verbunden', sandbox: 'Sandbox', partner: 'Partner',
    source: 'CareFlow-Feld', target: 'Zielfeld', save: 'Zuordnung speichern',
    resource: 'Ressource', enqueue: 'FHIR-Testexport einreihen', refresh: 'Aktualisieren',
    queued: 'Wartend', delivered: 'Zugestellt', failed: 'Fehlgeschlagen',
    reconciliation_required: 'Abgleich nötig', attempts: 'Versuche', receipt: 'Nachweis',
    dispatch: 'Zustellen', retry: 'Erneut einreihen', empty: 'Noch keine Zustellungen.',
    created: 'Export wurde sicher eingereiht.', sent: 'Zustellversuch abgeschlossen.',
    mapped: 'Feldzuordnung gespeichert.', error: 'Aktion konnte nicht abgeschlossen werden.',
    payloads: 'Exporte', success: 'Erfolgsquote', attention: 'Klärfälle', encrypted: 'AES-GCM geschützt',
  },
  en: {
    title: 'Integration Hub', subtitle: 'Operate facility-scoped FHIR exports, field mappings, and delivery receipts.',
    boundary: 'Sandbox active · partner access requires approval and credentials',
    connectors: 'Connectors', mappings: 'Field mapping', queue: 'Delivery queue',
    active: 'Active', disabled: 'Not connected', sandbox: 'Sandbox', partner: 'Partner',
    source: 'CareFlow field', target: 'Target field', save: 'Save mapping',
    resource: 'Resource', enqueue: 'Enqueue FHIR test export', refresh: 'Refresh',
    queued: 'Queued', delivered: 'Delivered', failed: 'Failed',
    reconciliation_required: 'Reconciliation required', attempts: 'Attempts', receipt: 'Receipt',
    dispatch: 'Dispatch', retry: 'Requeue', empty: 'No deliveries yet.',
    created: 'Export securely queued.', sent: 'Delivery attempt completed.',
    mapped: 'Field mapping saved.', error: 'The action could not be completed.',
    payloads: 'Exports', success: 'Success rate', attention: 'Needs attention', encrypted: 'AES-GCM protected',
  },
};

let connectors = [];
let mappings = [];
let deliveries = [];
const text = () => copy[i18n.locale] || copy.de;
const escapeHtml = (value) => String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');

export function renderIntegrationHub() {
  const t = text();
  return `<section class='workflow-page integration-page'>
    <header class='workflow-header'>
      <div><span class='workflow-kicker'>INTEROPERABILITY OPERATIONS</span><h2>${t.title}</h2><p>${t.subtitle}</p></div>
      <span class='review-state'>${t.boundary}</span>
    </header>
    <div class='integration-metrics metric-strip'>
      <div><strong id='integration-total'>0</strong><span>${t.payloads}</span></div>
      <div><strong id='integration-success'>0%</strong><span>${t.success}</span></div>
      <div><strong id='integration-attention'>0</strong><span>${t.attention}</span></div>
      <div><strong>AES-256</strong><span>${t.encrypted}</span></div>
    </div>
    <section class='integration-band'>
      <div class='panel-heading'><h3>${t.connectors}</h3><button class='btn btn-secondary' id='integration-refresh' type='button'>${t.refresh}</button></div>
      <div class='connector-grid' id='connector-grid'></div>
    </section>
    <div class='integration-columns'>
      <section class='integration-band mapping-editor'>
        <div class='panel-heading'><h3>${t.mappings}</h3><span id='mapping-version'></span></div>
        <label class='field'><span>${t.resource}</span><select id='mapping-resource'><option>Composition</option><option>Observation</option><option>MedicationStatement</option></select></label>
        <label class='field'><span>${t.source}</span><input id='mapping-source' value='resident_reference'></label>
        <label class='field'><span>${t.target}</span><input id='mapping-target' value='Composition.subject.reference'></label>
        <button class='btn btn-primary' id='mapping-save' type='button'>${t.save}</button>
        <div class='mapping-list' id='mapping-list'></div>
      </section>
      <section class='integration-band queue-create'>
        <div class='panel-heading'><h3>FHIR R4 Sandbox</h3><span class='connector-mode'>SANDBOX</span></div>
        <pre class='integration-preview'>{ "resourceType": "Bundle", "type": "document" }</pre>
        <button class='btn btn-primary' id='delivery-enqueue' type='button'>${t.enqueue}</button>
      </section>
    </div>
    <section class='integration-band delivery-section'>
      <div class='panel-heading'><h3>${t.queue}</h3><span id='queue-tenant'></span></div>
      <div class='delivery-table' id='delivery-table'></div>
    </section>
  </section>`;
}

export function initIntegrationHub() {
  if (!document.getElementById('integration-refresh')) return;
  document.getElementById('integration-refresh').addEventListener('click', loadAll);
  document.getElementById('mapping-save').addEventListener('click', saveMapping);
  document.getElementById('delivery-enqueue').addEventListener('click', enqueueSample);
  document.getElementById('delivery-table').addEventListener('click', handleDeliveryAction);
  loadAll();
}

async function loadAll() {
  try {
    const [connectorResult, mappingResult, deliveryResult] = await Promise.all([
      api.listConnectors(), api.listIntegrationMappings(), api.listDeliveries(),
    ]);
    connectors = connectorResult.connectors;
    mappings = mappingResult.mappings;
    deliveries = deliveryResult.deliveries;
    document.getElementById('queue-tenant').textContent = deliveryResult.tenant_id;
    renderState();
  } catch (error) {
    showToast(error.message || text().error, 'error');
  }
}

function renderState() {
  const t = text();
  document.getElementById('connector-grid').innerHTML = connectors.map((connector) => `
    <article class='connector-row ${connector.status}'>
      <div><strong>${escapeHtml(connector.name)}</strong><span>${escapeHtml(connector.type)}</span></div>
      <span class='connector-mode'>${connector.mode === 'sandbox' ? t.sandbox : t.partner}</span>
      <b>${connector.status === 'active' ? t.active : t.disabled}</b>
    </article>`).join('');
  document.getElementById('mapping-list').innerHTML = mappings.length ? mappings.map((mapping) => `
    <div><strong>${escapeHtml(mapping.resource_type)}</strong><span>v${mapping.version} · ${escapeHtml(Object.keys(mapping.mappings).join(', '))}</span></div>`).join('') : '';
  const delivered = deliveries.filter((row) => row.status === 'delivered').length;
  const attention = deliveries.filter((row) => ['failed', 'reconciliation_required'].includes(row.status)).length;
  document.getElementById('integration-total').textContent = deliveries.length;
  document.getElementById('integration-success').textContent = deliveries.length ? `${Math.round(delivered / deliveries.length * 100)}%` : '0%';
  document.getElementById('integration-attention').textContent = attention;
  document.getElementById('delivery-table').innerHTML = deliveries.length ? deliveries.map(deliveryRow).join('') : `<div class='list-empty'>${t.empty}</div>`;
}

function deliveryRow(delivery) {
  const t = text();
  const receipt = delivery.receipts[0];
  const action = delivery.status === 'queued'
    ? `<button class='btn btn-secondary delivery-action' data-action='dispatch' data-id='${delivery.id}'>${t.dispatch}</button>`
    : ['failed', 'reconciliation_required'].includes(delivery.status)
      ? `<button class='btn btn-secondary delivery-action' data-action='retry' data-id='${delivery.id}'>${t.retry}</button>` : '';
  return `<div class='delivery-row'>
    <span class='delivery-status ${delivery.status}'>${escapeHtml(t[delivery.status] || delivery.status)}</span>
    <div><strong>${escapeHtml(delivery.connector_key)}</strong><small>${escapeHtml(delivery.idempotency_key)}</small></div>
    <div><span>${t.attempts}: ${delivery.attempt_count}/${delivery.max_attempts}</span><small>${receipt ? `${t.receipt}: ${receipt.response_code || receipt.error_code || receipt.status}` : t.receipt + ': —'}</small></div>
    <code>${delivery.payload_hash.slice(0, 12)}…</code>
    ${action}
  </div>`;
}

async function saveMapping() {
  const source = document.getElementById('mapping-source').value.trim();
  const target = document.getElementById('mapping-target').value.trim();
  if (!source || !target) return showToast(text().error, 'warning');
  try {
    const result = await api.saveIntegrationMapping(
      'sandbox-fhir', document.getElementById('mapping-resource').value, { [source]: target },
    );
    document.getElementById('mapping-version').textContent = `v${result.version}`;
    showToast(text().mapped, 'success');
    await loadAll();
  } catch (error) { showToast(error.message || text().error, 'error'); }
}

async function enqueueSample() {
  const id = crypto.randomUUID();
  const bundle = {
    resourceType: 'Bundle', type: 'document', id: `careflow-${id}`,
    timestamp: new Date().toISOString(),
    entry: [{ resource: { resourceType: 'Composition', status: 'preliminary', title: 'CareFlow reviewed export' } }],
  };
  try {
    await api.enqueueDelivery('sandbox-fhir', `ui-${id}`, bundle);
    showToast(text().created, 'success');
    await loadAll();
  } catch (error) { showToast(error.message || text().error, 'error'); }
}

async function handleDeliveryAction(event) {
  const button = event.target.closest('.delivery-action');
  if (!button) return;
  button.disabled = true;
  try {
    if (button.dataset.action === 'dispatch') await api.dispatchDelivery(button.dataset.id);
    else await api.retryDelivery(button.dataset.id);
    showToast(text().sent, 'success');
    await loadAll();
  } catch (error) {
    showToast(error.message || text().error, 'error');
    button.disabled = false;
  }
}
