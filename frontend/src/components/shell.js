/**
 * CareFlow AI — App Shell (Sidebar + Header)
 */

import { i18n, t } from '../i18n/i18n.js';
import { router } from '../router.js';
import { createLanguageToggle } from './language-toggle.js';
import { api } from '../services/api.js';

const navIcons = {
  dashboard: `<svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>`,
  voice: `<svg viewBox="0 0 24 24"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>`,
  sis: `<svg viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>`,
  shift: `<svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>`,
  quality: `<svg viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>`,
  clinical: `<svg viewBox="0 0 24 24"><path d="M9 3h6"/><path d="M10 9h4"/><path d="M10 13h4"/><path d="M8 3v3l-3 5a7 7 0 0 0 6 10h2a7 7 0 0 0 6-10l-3-5V3"/></svg>`,
  safety: `<svg viewBox="0 0 24 24"><path d="M3 12h4l2-5 4 10 2-5h6"/><path d="M12 22C7 19 3 15.5 3 10a5 5 0 0 1 9-3 5 5 0 0 1 9 3c0 5.5-4 9-9 12z"/></svg>`,
  integration: `<svg viewBox="0 0 24 24"><path d="M8 12h8"/><path d="M12 8v8"/><path d="M5 7a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z"/><path d="M19 23a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z"/><path d="M7 5l10 14"/></svg>`,
  review: `<svg viewBox="0 0 24 24"><path d="M4 4h16v16H4z"/><path d="M8 9h8"/><path d="M8 13h5"/><path d="m14 17 2 2 4-4"/></svg>`,
  settings: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`,
  menu: `<svg viewBox="0 0 24 24"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/></svg>`,
};

const logoIcon = `<svg viewBox="0 0 24 24" fill="white"><rect x="3" y="8" width="4" height="10" rx="1"/><rect x="10" y="4" width="4" height="16" rx="1"/><rect x="17" y="10" width="4" height="7" rx="1"/></svg>`;

export function createShell() {
  const app = document.getElementById('app');

  app.innerHTML = `
    <div class="app-shell">
      <aside class="sidebar" id="sidebar">
        <div class="sidebar-header">
          <a href="#/dashboard" class="sidebar-logo">
            <div class="sidebar-logo-icon">${logoIcon}</div>
            <div class="sidebar-logo-text">
              <div class="sidebar-logo-name">CareFlow AI</div>
              <div class="sidebar-logo-tagline" id="sidebar-tagline">${t('app.tagline')}</div>
            </div>
          </a>
        </div>

        <nav class="sidebar-nav" id="sidebar-nav">
          <div class="nav-section-label" data-i18n="nav.modules">${t('nav.modules')}</div>

          <a class="nav-item" data-route="dashboard" href="#/dashboard">
            <span class="nav-item-icon">${navIcons.dashboard}</span>
            <span class="nav-item-label" data-i18n="nav.dashboard">${t('nav.dashboard')}</span>
          </a>

          <a class="nav-item" data-route="voice-doc" href="#/voice-doc">
            <span class="nav-item-icon">${navIcons.voice}</span>
            <span class="nav-item-label" data-i18n="nav.voiceDoc">${t('nav.voiceDoc')}</span>
          </a>

          <a class="nav-item" data-route="sis-planner" href="#/sis-planner">
            <span class="nav-item-icon">${navIcons.sis}</span>
            <span class="nav-item-label" data-i18n="nav.sisPlanner">${t('nav.sisPlanner')}</span>
          </a>

          <a class="nav-item" data-route="shift-scheduler" href="#/shift-scheduler">
            <span class="nav-item-icon">${navIcons.shift}</span>
            <span class="nav-item-label" data-i18n="nav.shiftScheduler">${t('nav.shiftScheduler')}</span>
          </a>

          <a class="nav-item" data-route="quality-center" href="#/quality-center">
            <span class="nav-item-icon">${navIcons.quality}</span>
            <span class="nav-item-label" data-i18n="nav.qualityCenter">${t('nav.qualityCenter')}</span>
          </a>

          <a class="nav-item" data-route="clinical-lab" href="#/clinical-lab">
            <span class="nav-item-icon">${navIcons.clinical}</span>
            <span class="nav-item-label" data-i18n="nav.clinicalLab">${t('nav.clinicalLab')}</span>
          </a>

          <a class="nav-item" data-route="safety-monitor" href="#/safety-monitor">
            <span class="nav-item-icon">${navIcons.safety}</span>
            <span class="nav-item-label" data-i18n="nav.safetyMonitor">${t('nav.safetyMonitor')}</span>
          </a>

          <a class="nav-item" data-route="integration-hub" href="#/integration-hub">
            <span class="nav-item-icon">${navIcons.integration}</span>
            <span class="nav-item-label" data-i18n="nav.integrationHub">${t('nav.integrationHub')}</span>
          </a>

          <a class="nav-item" data-route="review-inbox" href="#/review-inbox">
            <span class="nav-item-icon">${navIcons.review}</span>
            <span class="nav-item-label" data-i18n="nav.reviewInbox">${t('nav.reviewInbox')}</span>
          </a>
        </nav>

        <div class="sidebar-footer" id="sidebar-footer">
          <div class="nav-item" id="sidebar-lang-toggle-area"></div>
        </div>
      </aside>

      <div class="sidebar-overlay" id="sidebar-overlay"></div>

      <main class="main-content">
        <header class="header">
          <div class="header-left">
            <button class="mobile-menu-btn" id="mobile-menu-btn" type="button" aria-label="Navigation">
              ${navIcons.menu}
            </button>
            <h1 class="header-title" id="header-title">${t('nav.dashboard')}</h1>
          </div>
          <div class="header-right" id="header-right">
            <div class="runtime-status" id="runtime-status" role="status" aria-live="polite">
              <span class="status-dot checking"></span>
              <span id="runtime-status-label">API ...</span>
            </div>
          </div>
        </header>

        <div class="page-content" id="page-content"></div>
      </main>
    </div>
  `;

  // Mount language toggle in header
  const headerRight = document.getElementById('header-right');
  const langToggle = createLanguageToggle();
  headerRight.insertBefore(langToggle, headerRight.firstChild);

  // Mobile menu toggle
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebar-overlay');
  const menuBtn = document.getElementById('mobile-menu-btn');

  menuBtn.addEventListener('click', () => {
    sidebar.classList.toggle('open');
    overlay.classList.toggle('visible');
  });

  overlay.addEventListener('click', () => {
    sidebar.classList.remove('open');
    overlay.classList.remove('visible');
  });

  // Close sidebar on nav item click (mobile)
  document.querySelectorAll('.nav-item[data-route]').forEach(item => {
    item.addEventListener('click', () => {
      sidebar.classList.remove('open');
      overlay.classList.remove('visible');
    });
  });

  // Header title map
  const titleMap = {
    'dashboard': 'nav.dashboard',
    'voice-doc': 'nav.voiceDoc',
    'sis-planner': 'nav.sisPlanner',
    'shift-scheduler': 'nav.shiftScheduler',
    'quality-center': 'nav.qualityCenter',
    'clinical-lab': 'nav.clinicalLab',
    'safety-monitor': 'nav.safetyMonitor',
    'integration-hub': 'nav.integrationHub',
    'review-inbox': 'nav.reviewInbox',
  };

  // Update active nav item on route change
  router.onNavigate = (path) => {
    document.querySelectorAll('.nav-item[data-route]').forEach(item => {
      item.classList.toggle('active', item.dataset.route === path);
    });

    const headerTitle = document.getElementById('header-title');
    if (headerTitle && titleMap[path]) {
      headerTitle.textContent = t(titleMap[path]);
    }
  };

  // React to language changes — update all translatable elements
  i18n.onChange(() => {
    // Update sidebar tagline
    const tagline = document.getElementById('sidebar-tagline');
    if (tagline) tagline.textContent = t('app.tagline');

    // Update nav labels
    document.querySelectorAll('[data-i18n]').forEach(el => {
      el.textContent = t(el.dataset.i18n);
    });

    // Update header title
    const headerTitle = document.getElementById('header-title');
    const currentPath = router.getCurrentPath();
    if (headerTitle && titleMap[currentPath]) {
      headerTitle.textContent = t(titleMap[currentPath]);
    }

    // Re-render current page
    router.forceRerender();
  });

  // Set up router container
  router.setContainer(document.getElementById('page-content'));

  updateRuntimeStatus();
  window.addEventListener('online', updateRuntimeStatus);
  window.addEventListener('offline', updateRuntimeStatus);

  return app;
}

async function updateRuntimeStatus() {
  const container = document.getElementById('runtime-status');
  const dot = container?.querySelector('.status-dot');
  const label = document.getElementById('runtime-status-label');
  if (!container || !dot || !label) return;
  dot.className = 'status-dot checking';
  label.textContent = 'API ...';
  if (!navigator.onLine) {
    dot.className = 'status-dot offline';
    label.textContent = 'Offline';
    return;
  }
  try {
    const readiness = await api.readinessCheck();
    dot.className = 'status-dot online';
    label.textContent = `v${readiness.version} ready`;
    container.title = `DB: ${readiness.checks.database} | Schema: ${readiness.checks.schema}`;
  } catch {
    dot.className = 'status-dot offline';
    label.textContent = 'API unavailable';
    container.title = 'Backend readiness check failed';
  }
}
