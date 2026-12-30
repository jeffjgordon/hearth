// js/chores.js
import Alpine from 'alpinejs';
import { api } from './api.js';

const ADULT_ROLES = ['adult', 'parent'];
const blankChore = () => ({
  title: '', description: '', chore_type: 'pool', assigned_user_id: null, frequency: 'daily', point_value: 10, daily_limit: null,
});

export default () => ({
  chores: [],
  archivedChores: [],
  showArchived: false,
  filter: 'assigned',
  filters: [
    { id: 'all', label: 'All Chores' },
    { id: 'pool', label: 'Shared Pool 🌐' },
    { id: 'assigned', label: 'My Assigned 👤' },
  ],
  newChore: blankChore(), // the form: a new chore, or the one being edited
  editingId: null,
  busy: false,

  get isAdult() { return ADULT_ROLES.includes((Alpine.store('family').active?.role ?? '').toLowerCase()); },
  get isEditing() { return this.editingId !== null; },

  get filtered() {
    const { activeUserId } = Alpine.store('family');
    if (this.filter === 'pool') return this.chores.filter(c => c.chore_type === 'pool');
    if (this.filter === 'assigned')
      return this.chores.filter(c => c.chore_type === 'assigned' && c.assigned_user_id == activeUserId);
    return this.chores;
  },

  async init() {
    await this.load();
    // Streaks and limits are per person, and only adults can edit, so react when the profile changes
    this.$watch('$store.family.activeUserId', () => {
      if (!this.isAdult) this.cancelEdit();
      this.load();
    });
  },

  async load() {
    const id = Alpine.store('family').activeUserId;
    const [active, archived] = await Promise.all([
      api(`/chores/${id ? `?user_id=${id}` : ''}`),
      api('/chores/?archived=true'),
    ]);
    this.chores = active;
    this.archivedChores = archived;
  },

  // Runs a change, reloads the lists, and reports any error
  async run(change) {
    try {
      await change();
      await this.load();
    } catch (e) { alert(e.message); }
  },

  // ---- Create and edit (one form for both) ----
  startEdit(chore) {
    const { title, description, chore_type, frequency, point_value, assigned_user_id, daily_limit } = chore;
    this.editingId = chore.id;
    this.newChore = { title, description: description ?? '', chore_type, frequency, point_value, assigned_user_id, daily_limit };
    this.$nextTick(() => this.$refs.form.scrollIntoView({ behavior: 'smooth', block: 'center' }));
  },

  cancelEdit() {
    this.editingId = null;
    this.newChore = blankChore();
  },

  async save() {
    const chore = { ...this.newChore };
    if (chore.chore_type === 'pool') chore.assigned_user_id = null;
    if (chore.frequency !== 'repeatable') chore.daily_limit = null;
    const url = this.isEditing ? `/chores/${this.editingId}` : '/chores/';
    try {
      await api(url, { method: this.isEditing ? 'PUT' : 'POST', body: chore });
      if (this.isEditing) this.cancelEdit();
      else Object.assign(this.newChore, { title: '', description: '', chore_type: 'pool', assigned_user_id: null });
      await this.load();
    } catch (e) { alert(`Failed to save chore: ${e.message}`); }
  },

  // ---- Archive, restore, delete ----
  async archive(chore) {
    if (!confirm(`Archive "${chore.title}"? It leaves the list, but its history is kept and you can restore it.`)) return;
    await this.run(() => api(`/chores/${chore.id}/archive`, { method: 'POST' }));
    if (this.editingId === chore.id) this.cancelEdit();
  },

  restore(chore) {
    return this.run(() => api(`/chores/${chore.id}/restore`, { method: 'POST' }));
  },

  async destroy(chore) {
    if (!confirm(`Permanently delete "${chore.title}"? This can't be undone.`)) return;
    await this.run(() => api(`/chores/${chore.id}`, { method: 'DELETE' }));
  },

  // ---- Completing ----
  async complete(chore) {
    if (this.busy) return;
    this.busy = true;
    const family = Alpine.store('family');
    try {
      const log = await api(`/chores/${chore.id}/complete`, { method: 'POST', body: { user_id: +family.activeUserId } });
      const bonus = log.points_awarded - chore.point_value;
      confetti({ particleCount: bonus > 0 ? 160 : 80, spread: bonus > 0 ? 100 : 70, origin: { y: 0.6 } });

      const pts = document.getElementById(`user-points-${family.activeUserId}`);
      pts?.classList.add('animate-pop');
      setTimeout(() => pts?.classList.remove('animate-pop'), 400);

      await Promise.all([family.load(), this.load()]);
    } catch (e) { alert(e.message); }
    finally { this.busy = false; }
  },
});
