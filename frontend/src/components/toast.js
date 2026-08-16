/**
 * CareFlow AI — Toast Notification System
 */

const TOAST_DURATION = 4000;

const icons = {
  success: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`,
  error: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>`,
  warning: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>`,
  info: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>`,
};

const colorMap = {
  success: { bg: 'var(--color-success-glow)', border: 'rgba(16, 185, 129, 0.3)', icon: 'var(--color-success)' },
  error: { bg: 'var(--color-error-glow)', border: 'rgba(239, 68, 68, 0.3)', icon: 'var(--color-error)' },
  warning: { bg: 'var(--color-warning-glow)', border: 'rgba(245, 158, 11, 0.3)', icon: 'var(--color-warning)' },
  info: { bg: 'var(--color-primary-glow)', border: 'rgba(6, 182, 212, 0.3)', icon: 'var(--color-primary)' },
};

export function showToast(message, type = 'info', duration = TOAST_DURATION) {
  const container = document.getElementById('toast-container');
  if (!container) return;

  // Style the container
  container.style.cssText = `
    position: fixed;
    top: var(--space-lg);
    right: var(--space-lg);
    z-index: 10000;
    display: flex;
    flex-direction: column;
    gap: var(--space-sm);
    pointer-events: none;
  `;

  const colors = colorMap[type] || colorMap.info;
  const icon = icons[type] || icons.info;

  const toast = document.createElement('div');
  toast.className = 'toast-enter';
  toast.style.cssText = `
    display: flex;
    align-items: center;
    gap: var(--space-md);
    padding: var(--space-md) var(--space-lg);
    background: var(--bg-surface);
    border: 1px solid ${colors.border};
    border-radius: var(--radius-lg);
    box-shadow: var(--shadow-lg);
    pointer-events: auto;
    max-width: 400px;
    backdrop-filter: blur(12px);
  `;

  toast.innerHTML = `
    <span style="color: ${colors.icon}; width: 20px; height: 20px; flex-shrink: 0;">${icon}</span>
    <span style="font-size: var(--font-size-sm); color: var(--text-primary); flex: 1;">${message}</span>
    <button class="toast-close" style="color: var(--text-tertiary); padding: 4px; flex-shrink: 0; cursor: pointer; background: none; border: none;">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
    </button>
  `;

  const dismiss = () => {
    toast.classList.remove('toast-enter');
    toast.classList.add('toast-exit');
    setTimeout(() => toast.remove(), 300);
  };

  toast.querySelector('.toast-close').addEventListener('click', dismiss);

  container.appendChild(toast);

  if (duration > 0) {
    setTimeout(dismiss, duration);
  }
}
