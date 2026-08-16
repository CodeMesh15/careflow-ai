/**
 * CareFlow AI — Main Entry Point
 * AI-powered nursing care platform
 */

// Styles
import './styles/index.css';
import './styles/layout.css';
import './styles/animations.css';
import './styles/dashboard.css';
import './styles/voice-doc.css';
import './styles/quality-center.css';
import './styles/workflows.css';
import './styles/integration-hub.css';
import './styles/review-inbox.css';

// Core
import { createShell } from './components/shell.js';
import { router } from './router.js';

// Pages
import { renderDashboard, initDashboard } from './pages/dashboard.js';
import { renderVoiceDoc, initVoiceDoc } from './pages/voice-doc.js';
import { renderSisPlanner, initSisPlanner } from './pages/sis-planner.js';
import { renderShiftScheduler, initShiftScheduler } from './pages/shift-scheduler.js';
import { renderQualityCenter, initQualityCenter } from './pages/quality-center.js';
import { renderClinicalLab, initClinicalLab } from './pages/clinical-lab.js';
import { renderSafetyMonitor, initSafetyMonitor } from './pages/safety-monitor.js';
import { renderIntegrationHub, initIntegrationHub } from './pages/integration-hub.js';
import { renderReviewInbox, initReviewInbox } from './pages/review-inbox.js';

// Initialize the app
function init() {
  // 1. Create the shell (sidebar + header)
  createShell();

  // 2. Register routes
  router
    .register('dashboard', () => {
      const html = renderDashboard();
      // Init after DOM update
      setTimeout(() => initDashboard(), 50);
      return html;
    })
    .register('voice-doc', () => {
      const html = renderVoiceDoc();
      setTimeout(() => initVoiceDoc(), 50);
      return html;
    })
    .register('sis-planner', () => {
      const html = renderSisPlanner();
      setTimeout(() => initSisPlanner(), 50);
      return html;
    })
    .register('shift-scheduler', () => {
      const html = renderShiftScheduler();
      setTimeout(() => initShiftScheduler(), 50);
      return html;
    })
    .register('quality-center', () => {
      const html = renderQualityCenter();
      setTimeout(() => initQualityCenter(), 50);
      return html;
    })
    .register('clinical-lab', () => {
      const html = renderClinicalLab();
      setTimeout(() => initClinicalLab(), 50);
      return html;
    })
    .register('safety-monitor', () => {
      const html = renderSafetyMonitor();
      setTimeout(() => initSafetyMonitor(), 50);
      return html;
    })
    .register('integration-hub', () => {
      const html = renderIntegrationHub();
      setTimeout(() => initIntegrationHub(), 50);
      return html;
    })
    .register('review-inbox', () => {
      const html = renderReviewInbox();
      setTimeout(() => initReviewInbox(), 50);
      return html;
    });

  // 3. Start router
  router.start();

}

// Boot
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js'));
}
