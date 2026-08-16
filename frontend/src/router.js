/**
 * CareFlow AI — Client-side Router
 * Hash-based routing for single-page navigation
 */

class Router {
  constructor() {
    this.routes = new Map();
    this.currentRoute = null;
    this.container = null;
    this.onNavigate = null;

    window.addEventListener('hashchange', () => this._handleRoute());
  }

  /**
   * Register a route
   * @param {string} path - route path (e.g., 'dashboard', 'voice-doc')
   * @param {Function} handler - function that returns HTML string or renders to container
   */
  register(path, handler) {
    this.routes.set(path, handler);
    return this;
  }

  /**
   * Set the container element for rendering
   */
  setContainer(element) {
    this.container = element;
    return this;
  }

  /**
   * Navigate to a path
   */
  navigate(path) {
    window.location.hash = `#/${path}`;
  }

  /**
   * Get current path from hash
   */
  getCurrentPath() {
    const hash = window.location.hash.slice(2) || 'dashboard';
    return hash;
  }

  /**
   * Initialize router — call after all routes are registered
   */
  start() {
    this._handleRoute();
  }

  /**
   * Force re-render the current page (e.g., after language change)
   */
  forceRerender() {
    this._handleRoute(true);
  }

  async _handleRoute(force = false) {
    const path = this.getCurrentPath();
    const handler = this.routes.get(path);

    if (!handler) {
      // Fallback to dashboard
      this.navigate('dashboard');
      return;
    }

    if (this.currentRoute === path && !force) return;

    // Page exit animation
    if (this.container && this.container.firstChild) {
      this.container.firstChild.classList.add('page-exit-active');
      await new Promise(r => setTimeout(r, 150));
    }

    this.currentRoute = path;

    if (this.container) {
      const result = await handler();
      if (typeof result === 'string') {
        this.container.innerHTML = `<div class="page-enter">${result}</div>`;
      }

      // Page enter animation
      requestAnimationFrame(() => {
        const page = this.container.firstChild;
        if (page) {
          page.classList.remove('page-enter');
          page.classList.add('page-enter-active');
        }
      });
    }

    // Notify shell to update active nav state
    if (this.onNavigate) {
      this.onNavigate(path);
    }
  }
}

export const router = new Router();
