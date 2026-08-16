/**
 * CareFlow AI — i18n (Internationalization) Engine
 * Lightweight translation system with DE/EN support
 */

import de from './de.json';
import en from './en.json';

const translations = { de, en };
const STORAGE_KEY = 'careflow-language';

class I18n {
  constructor() {
    this.currentLocale = this._loadSavedLocale();
    this.listeners = new Set();
  }

  _loadSavedLocale() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved && translations[saved]) return saved;
    } catch (e) { /* localStorage not available */ }
    return 'de'; // Default to German (Dexter's market)
  }

  get locale() {
    return this.currentLocale;
  }

  set locale(newLocale) {
    if (!translations[newLocale]) {
      console.warn(`[i18n] Unknown locale: ${newLocale}`);
      return;
    }
    this.currentLocale = newLocale;
    try {
      localStorage.setItem(STORAGE_KEY, newLocale);
    } catch (e) { /* ignore */ }
    document.documentElement.lang = newLocale === 'de' ? 'de-DE' : 'en';
    this._notify();
  }

  /**
   * Get translation by dot-notation key
   * @param {string} key - e.g. 'dashboard.welcome'
   * @param {object} params - optional interpolation params { name: 'John' }
   * @returns {string}
   */
  t(key, params = {}) {
    const keys = key.split('.');
    let value = translations[this.currentLocale];

    for (const k of keys) {
      if (value && typeof value === 'object' && k in value) {
        value = value[k];
      } else {
        console.warn(`[i18n] Missing key: ${key} for locale: ${this.currentLocale}`);
        return key; // Fallback to key itself
      }
    }

    if (typeof value !== 'string') return key;

    // Simple interpolation: replace {param} with values
    return value.replace(/\{(\w+)\}/g, (_, param) => {
      return params[param] !== undefined ? params[param] : `{${param}}`;
    });
  }

  /**
   * Toggle between DE and EN
   */
  toggle() {
    this.locale = this.currentLocale === 'de' ? 'en' : 'de';
  }

  /**
   * Subscribe to locale changes
   * @param {Function} callback
   * @returns {Function} unsubscribe function
   */
  onChange(callback) {
    this.listeners.add(callback);
    return () => this.listeners.delete(callback);
  }

  _notify() {
    this.listeners.forEach(cb => cb(this.currentLocale));
  }
}

// Singleton
export const i18n = new I18n();

// Shorthand
export const t = (key, params) => i18n.t(key, params);
