import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiClient } from '../../src/services/api.js';


describe('ApiClient', () => {
  beforeEach(() => {
    sessionStorage.clear();
  });

  it('sends a tenant-scoped development identity', async () => {
    sessionStorage.setItem('careflow_tenant_id', 'pilot-tenant');
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: 'ok' }),
    });
    const client = new ApiClient('');

    await client.getDemoStatus();

    expect(fetch).toHaveBeenCalledWith('/api/demo', expect.objectContaining({
      headers: expect.objectContaining({
        'X-Actor-Id': 'local-admin',
        'X-Actor-Role': 'admin',
        'X-Tenant-Id': 'pilot-tenant',
      }),
    }));
  });

  it('prefers a bearer token and clears it after a 401', async () => {
    sessionStorage.setItem('careflow_access_token', 'expired-token');
    global.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 401,
      json: async () => ({ detail: 'Expired' }),
    });
    const client = new ApiClient('');

    await expect(client.getSession()).rejects.toThrow('Expired');

    expect(sessionStorage.getItem('careflow_access_token')).toBeNull();
    expect(fetch.mock.calls[0][1].headers.Authorization).toBe('Bearer expired-token');
  });

  it('posts the pilot reset without accepting a request body', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ scenario_version: 'dexter-pilot-v1' }),
    });
    const client = new ApiClient('');

    await client.resetDemo();

    expect(fetch.mock.calls[0][1].method).toBe('POST');
    expect(fetch.mock.calls[0][1].body).toBeUndefined();
  });
});
