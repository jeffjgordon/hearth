// js/rotation.js
import Alpine from 'alpinejs';
import { api } from './api.js';
import { nextSaturday } from './dates.js';

export default () => ({
  open: false,
  order: [],     // user ids; the first one picks on startsOn
  startsOn: '',
  nextDay: '',

  get available() {
    return Alpine.store('family').users.filter(u => !this.order.includes(u.id));
  },

  async init() { await this.load(); },

  // Default to the current order, rotated so whoever is up next Saturday is first.
  async load() {
    const users = Alpine.store('family').users;
    this.nextDay = nextSaturday();
    this.startsOn = this.nextDay;
    try {
      const [rotation, picks] = await Promise.all([
        api('/dinner/rotation'),
        api(`/dinner/?start=${this.nextDay}&end=${this.nextDay}`),
      ]);
      let order = (rotation?.user_order ?? users.map(u => u.id)).filter(id => users.some(u => u.id === id));
      const i = order.indexOf(picks[0]?.scheduled_user_id);
      if (i > 0) order = [...order.slice(i), ...order.slice(0, i)];
      this.order = order;
    } catch (e) { console.error('Failed to load rotation:', e); }
  },

  move(i, step) {
    const j = i + step;
    if (j < 0 || j >= this.order.length) return;
    this.order.splice(j, 0, this.order.splice(i, 1)[0]);
  },
  remove(i) { this.order.splice(i, 1); },
  add(id) { if (id) this.order.push(Number(id)); },

  async save() {
    if (!this.order.length) return alert('Add at least one person.');
    if (new Date(`${this.startsOn}T00:00`).getDay() !== 6) return alert('The start date must be a Saturday.');
    try {
      await api('/dinner/rotation', { method: 'POST', body: { starts_on: this.startsOn, user_order: this.order } });
      this.open = false;
      this.$dispatch('dinner-changed');
    } catch (e) { alert(`Failed to save rotation: ${e.message}`); }
  },
});
