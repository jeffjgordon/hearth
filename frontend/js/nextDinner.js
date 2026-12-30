// js/nextDinner.js
import { api } from './api.js';
import { formatDay, nextSaturday } from './dates.js';

export default () => ({
  pick: null,      // null = no rotation set up yet
  loaded: false,   // avoids flashing the "set up" prompt before the first load

  get when() { return this.pick ? formatDay(this.pick.day) : ''; },

  async init() { await this.load(); },

  async load() {
    const day = nextSaturday();
    try {
      const picks = await api(`/dinner/?start=${day}&end=${day}`);
      this.pick = picks[0] ?? null;
    } catch (e) { console.error('Failed to load next dinner:', e); }
    this.loaded = true;
  },
});
