/**
 * CareFlow AI — Backend API Client
 */

const API_BASE = import.meta.env.VITE_API_URL || '';

export class ApiClient {
  constructor(baseUrl) {
    this.baseUrl = baseUrl;
  }

  async request(endpoint, options = {}) {
    const { method = 'GET', body, headers = {} } = options;
    const token = sessionStorage.getItem('careflow_access_token');
    const tenantId = sessionStorage.getItem('careflow_tenant_id') || 'demo-facility';
    const identityHeaders = token
      ? { Authorization: `Bearer ${token}` }
      : { 'X-Actor-Id': 'local-admin', 'X-Actor-Role': 'admin', 'X-Tenant-Id': tenantId };

    const config = {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...identityHeaders,
        ...headers,
      },
    };

    if (body) {
      config.body = JSON.stringify(body);
    }

    try {
      const response = await fetch(`${this.baseUrl}${endpoint}`, config);

      if (!response.ok) {
        if (response.status === 401 && token) {
          sessionStorage.removeItem('careflow_access_token');
          window.dispatchEvent(new CustomEvent('careflow:authentication-required'));
        }
        const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
        const detail = error.detail;
        const message = typeof detail === 'string'
          ? detail : detail?.message || `HTTP ${response.status}`;
        const requestError = new Error(message);
        requestError.status = response.status;
        requestError.detail = detail;
        throw requestError;
      }

      return await response.json();
    } catch (error) {
      if (error.name === 'TypeError' && error.message.includes('fetch')) {
        throw new Error('Backend server is not running. Start it with: cd backend && uvicorn main:app --reload');
      }
      throw error;
    }
  }

  setAccessToken(token) {
    if (token) sessionStorage.setItem('careflow_access_token', token);
    else sessionStorage.removeItem('careflow_access_token');
  }

  setTenant(tenantId) {
    sessionStorage.setItem('careflow_tenant_id', tenantId);
  }

  // Health check
  async healthCheck() {
    return this.request('/health');
  }

  async readinessCheck() {
    return this.request('/health/ready');
  }

  async getDemoStatus() {
    return this.request('/api/demo');
  }

  async resetDemo() {
    return this.request('/api/demo/reset', { method: 'POST' });
  }

  async getSession() {
    return this.request('/api/session');
  }

  async syncOfflineDraft(draft) {
    return this.request('/api/offline/sync', { method: 'POST', body: draft });
  }

  async listOfflineSyncRecords(limit = 50) {
    return this.request(`/api/offline/records?limit=${limit}`);
  }

  async listReviewQueue(limit = 100) {
    return this.request(`/api/reviews/queue?limit=${limit}`);
  }

  async getReviewRecord(recordId) {
    return this.request(`/api/reviews/records/${encodeURIComponent(recordId)}`);
  }

  async decideReviewRecord(recordId, decision) {
    return this.request(`/api/reviews/records/${encodeURIComponent(recordId)}/decisions`, {
      method: 'POST', body: decision,
    });
  }

  async resolveReviewConflict(conflictId, resolution) {
    return this.request(`/api/reviews/conflicts/${encodeURIComponent(conflictId)}/resolve`, {
      method: 'POST', body: resolution,
    });
  }

  async assignReviewRecord(recordId, assignment) {
    return this.request(`/api/reviews/records/${encodeURIComponent(recordId)}/assignment`, {
      method: 'PUT', body: assignment,
    });
  }

  async getReviewWorkload() {
    return this.request('/api/reviews/workload');
  }

  async getReviewSlaPolicy() {
    return this.request('/api/reviews/sla-policy');
  }

  async updateReviewSlaPolicy(priority, policy) {
    return this.request(`/api/reviews/sla-policy/${encodeURIComponent(priority)}`, {
      method: 'PUT', body: policy,
    });
  }

  async scanReviewEscalations() {
    return this.request('/api/reviews/escalations/scan', { method: 'POST' });
  }

  async listReviewNotifications(status = 'unread') {
    return this.request(`/api/reviews/notifications?status=${encodeURIComponent(status)}`);
  }

  async markReviewNotificationRead(notificationId) {
    return this.request(`/api/reviews/notifications/${encodeURIComponent(notificationId)}/read`, {
      method: 'POST',
    });
  }

  // Voice Documentation
  async transcribeAudio(audioBlob, locale = 'de') {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.webm');
    const token = sessionStorage.getItem('careflow_access_token');
    const tenantId = sessionStorage.getItem('careflow_tenant_id') || 'demo-facility';
    const headers = token
      ? { Authorization: `Bearer ${token}` }
      : { 'X-Actor-Id': 'local-admin', 'X-Actor-Role': 'admin', 'X-Tenant-Id': tenantId };

    const response = await fetch(`${this.baseUrl}/api/voice/transcribe?language=${encodeURIComponent(locale)}`, {
      method: 'POST',
      body: formData,
      headers,
    });

    if (!response.ok) {
      if (response.status === 401 && token) {
        sessionStorage.removeItem('careflow_access_token');
        window.dispatchEvent(new CustomEvent('careflow:authentication-required'));
      }
      const error = await response.json().catch(() => ({ detail: 'Transcription failed' }));
      throw new Error(error.detail || 'Transcription failed');
    }
    return response.json();
  }

  async structureVoiceNotes(documentation) {
    return this.request('/api/voice/structure', {
      method: 'POST',
      body: documentation,
    });
  }

  // Documentation Quality
  async auditDocumentation(documentation) {
    return this.request('/api/quality/audit', {
      method: 'POST',
      body: documentation,
    });
  }

  async generateHandover(entries, locale = 'de') {
    return this.request('/api/quality/handover', {
      method: 'POST',
      body: { entries, locale },
    });
  }

  // Clinical AI evaluation and interoperability
  async evaluateGrounding(documentation) {
    return this.request('/api/clinical/evaluate', {
      method: 'POST',
      body: documentation,
    });
  }

  async runClinicalBenchmark(cases) {
    return this.request('/api/clinical/benchmark', {
      method: 'POST',
      body: { cases },
    });
  }

  async listEvaluationDatasets() {
    return this.request('/api/evaluations/datasets');
  }

  async createEvaluationRun(datasetVersion) {
    return this.request('/api/evaluations/runs', {
      method: 'POST',
      body: { dataset_version: datasetVersion },
    });
  }

  async listEvaluationRuns(limit = 25) {
    return this.request(`/api/evaluations/runs?limit=${limit}`);
  }

  async listAuditEvents(limit = 25) {
    return this.request(`/api/audit/events?limit=${limit}`, {
      headers: { 'X-Actor-Role': 'reviewer', 'X-Actor-Id': 'local-reviewer' },
    });
  }

  async verifyAuditChain() {
    return this.request('/api/audit/verify', {
      headers: { 'X-Actor-Role': 'reviewer', 'X-Actor-Id': 'local-reviewer' },
    });
  }

  async recordAuditEvent(event) {
    return this.request('/api/audit/events', {
      method: 'POST',
      body: event,
      headers: { 'X-Actor-Role': 'nurse', 'X-Actor-Id': 'local-nurse' },
    });
  }

  async exportFhir(documentation) {
    return this.request('/api/fhir/export', {
      method: 'POST',
      body: documentation,
    });
  }

  async validateFhir(bundle) {
    return this.request('/api/fhir/validate', {
      method: 'POST',
      body: { bundle },
    });
  }

  async listConnectors() {
    return this.request('/api/integrations/connectors');
  }

  async listIntegrationMappings() {
    return this.request('/api/integrations/mappings');
  }

  async saveIntegrationMapping(connectorKey, resourceType, mappings) {
    return this.request(`/api/integrations/mappings/${encodeURIComponent(connectorKey)}`, {
      method: 'PUT',
      body: { resource_type: resourceType, mappings },
    });
  }

  async listDeliveries(limit = 50) {
    return this.request(`/api/integrations/deliveries?limit=${limit}`);
  }

  async enqueueDelivery(connectorKey, idempotencyKey, bundle) {
    return this.request('/api/integrations/deliveries', {
      method: 'POST',
      body: { connector_key: connectorKey, idempotency_key: idempotencyKey, bundle },
    });
  }

  async dispatchDelivery(deliveryId) {
    return this.request(`/api/integrations/deliveries/${deliveryId}/dispatch`, { method: 'POST' });
  }

  async retryDelivery(deliveryId) {
    return this.request(`/api/integrations/deliveries/${deliveryId}/retry`, { method: 'POST' });
  }

  // Safety Monitor
  async analyzeSafety(vitals, medications, lateGraceMinutes = 60) {
    return this.request('/api/safety/analyze', {
      method: 'POST',
      body: { vitals, medications, late_grace_minutes: lateGraceMinutes },
    });
  }

  // SIS Care Planning
  async generateCarePlan(transcript, locale = 'de', residentReference = null) {
    return this.request('/api/sis/generate', {
      method: 'POST',
      body: { transcript, locale, resident_reference: residentReference },
    });
  }

  async evaluateCarePlan(carePlan) {
    return this.request('/api/sis/evaluate', {
      method: 'POST',
      body: { care_plan: carePlan },
    });
  }

  // Shift Scheduling
  async generateSchedule(staffData, constraints) {
    return this.request('/api/shift/generate', {
      method: 'POST',
      body: { staff: staffData, constraints },
    });
  }

  async optimizeSchedule(schedule, overrides) {
    return this.request('/api/shift/optimize', {
      method: 'POST',
      body: { schedule, overrides },
    });
  }
}

export const api = new ApiClient(API_BASE);
