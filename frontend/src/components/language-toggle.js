/**
 * CareFlow AI — Language Toggle Component
 */

import { i18n } from '../i18n/i18n.js';

export function createLanguageToggle() {
  const wrapper = document.createElement('div');
  wrapper.className = 'lang-toggle-wrapper';
  wrapper.innerHTML = `
    <button class="lang-toggle" id="lang-toggle" title="Toggle Language / Sprache wechseln">
      <span class="lang-flag" id="lang-flag">${i18n.locale === 'de' ? '🇩🇪' : '🇬🇧'}</span>
      <span class="lang-code" id="lang-code">${i18n.locale.toUpperCase()}</span>
    </button>
  `;

  const style = document.createElement('style');
  style.textContent = `
    .lang-toggle {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      background: var(--bg-elevated);
      border: 1px solid var(--border-default);
      border-radius: var(--radius-full);
      font-size: var(--font-size-xs);
      font-weight: 600;
      color: var(--text-secondary);
      cursor: pointer;
      transition: all var(--transition-fast);
      white-space: nowrap;
    }

    .lang-toggle:hover {
      background: var(--bg-hover);
      border-color: var(--border-strong);
      color: var(--text-primary);
    }

    .lang-flag {
      font-size: 14px;
      line-height: 1;
    }

    .lang-code {
      letter-spacing: 0.05em;
    }
  `;
  document.head.appendChild(style);

  // Click handler
  wrapper.querySelector('#lang-toggle').addEventListener('click', () => {
    i18n.toggle();
  });

  // React to locale changes
  i18n.onChange((locale) => {
    const flag = wrapper.querySelector('#lang-flag');
    const code = wrapper.querySelector('#lang-code');
    if (flag) flag.textContent = locale === 'de' ? '🇩🇪' : '🇬🇧';
    if (code) code.textContent = locale.toUpperCase();
  });

  return wrapper;
}
