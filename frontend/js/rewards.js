// js/rewards.js
import Alpine from 'alpinejs';
import { api } from './api.js';

const ADULT_ROLES = ['adult', 'parent'];
const blankReward = () => ({ title: '', description: '', point_cost: 50 });

export default () => ({
  rewards: [],
  archivedRewards: [],
  showArchived: false,
  newReward: blankReward(), // the form: a new reward, or the one being edited
  editingId: null,

  get isAdult() { return ADULT_ROLES.includes((Alpine.store('family').active?.role ?? '').toLowerCase()); },
  get isEditing() { return this.editingId !== null; },

  async init() {
    await this.load();
    // Only adults can edit, so drop an edit in progress if the profile changes to a child
    this.$watch('$store.family.activeUserId', () => { if (!this.isAdult) this.cancelEdit(); });
  },

  async load() {
    const [active, archived] = await Promise.all([api('/rewards/'), api('/rewards/?archived=true')]);
    this.rewards = active;
    this.archivedRewards = archived;
  },

  // Runs a change, then reloads this tab and the approvals queue (which shows reward titles)
  async run(change) {
    try {
      await change();
      await Promise.all([this.load(), Alpine.store('approvals').load()]);
    } catch (e) { alert(e.message); }
  },

  // ---- Create and edit (one form for both) ----
  startEdit(reward) {
    this.editingId = reward.id;
    this.newReward = { title: reward.title, description: reward.description ?? '', point_cost: reward.point_cost };
    this.$nextTick(() => this.$refs.form.scrollIntoView({ behavior: 'smooth', block: 'center' }));
  },

  cancelEdit() {
    this.editingId = null;
    this.newReward = blankReward();
  },

  save() {
    const url = this.isEditing ? `/rewards/${this.editingId}` : '/rewards/';
    return this.run(async () => {
      await api(url, { method: this.isEditing ? 'PUT' : 'POST', body: this.newReward });
      if (this.isEditing) this.cancelEdit();
      else Object.assign(this.newReward, { title: '', description: '' });
    });
  },

  // ---- Archive, restore, delete ----
  async archive(reward) {
    if (!confirm(`Archive "${reward.title}"? It leaves the catalog, but past requests keep it and you can restore it.`)) return;
    await this.run(() => api(`/rewards/${reward.id}/archive`, { method: 'POST' }));
    if (this.editingId === reward.id) this.cancelEdit();
  },

  restore(reward) {
    return this.run(() => api(`/rewards/${reward.id}/restore`, { method: 'POST' }));
  },

  async destroy(reward) {
    if (!confirm(`Permanently delete "${reward.title}"? This can't be undone.`)) return;
    await this.run(() => api(`/rewards/${reward.id}`, { method: 'DELETE' }));
  },

  // ---- Requesting ----
  async request(reward) {
    const family = Alpine.store('family');
    if (!family.active) return alert('Select a profile first.');
    if (family.active.points_balance < reward.point_cost)
      return alert(`You need ${reward.point_cost} points, but you only have ${family.active.points_balance}.`);
    try {
      await api('/rewards/request', { method: 'POST', body: { reward_id: reward.id, user_id: +family.activeUserId } });
      alert(`Requested "${reward.title}"! An adult can now approve it.`);
      await Alpine.store('approvals').load();
    } catch (e) { alert(e.message); }
  },
});
