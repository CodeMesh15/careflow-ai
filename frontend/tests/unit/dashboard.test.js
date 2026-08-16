import { beforeEach, describe, expect, it } from 'vitest';

import { renderDashboard } from '../../src/pages/dashboard.js';


describe('operational dashboard', () => {
  beforeEach(() => {
    localStorage.setItem('careflow-locale', 'en');
    document.body.innerHTML = renderDashboard();
  });

  it('exposes the pilot workflow and safety boundary', () => {
    expect(document.querySelectorAll('.pilot-stage')).toHaveLength(4);
    expect(document.querySelector('.safety-boundary').textContent).toMatch(/synthet/i);
    expect(document.getElementById('pilot-reset')).not.toBeNull();
  });

  it('links every operational stage to a working workspace', () => {
    const destinations = [...document.querySelectorAll('.pilot-stage')].map((item) => item.hash);
    expect(destinations).toEqual([
      '#/voice-doc',
      '#/review-inbox',
      '#/clinical-lab',
      '#/integration-hub',
    ]);
  });
});
