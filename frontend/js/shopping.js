// js/shopping.js
import Alpine from 'alpinejs';
import { api } from './api.js';

const SAVED_LIST = 'hearth.shopping.list';
const REFRESH_MS = 15000;

const remembered = () => { try { return Number(localStorage.getItem(SAVED_LIST)) || null; } catch { return null; } };
const remember = id => { try { localStorage.setItem(SAVED_LIST, id); } catch { /* storage unavailable */ } };

export default () => ({
  lists: [],
  selectedId: remembered(), // this device remembers which list you were on
  newItem: '',
  newListName: '',
  showNewList: false,
  renaming: false,
  renameValue: '',

  get current() { return this.lists.find(l => l.id === this.selectedId) ?? null; },
  get sortedItems() {
    // unchecked first, each group in the order they were added
    return [...(this.current?.items ?? [])].sort((a, b) => a.is_checked - b.is_checked || a.id - b.id);
  },
  get checkedCount() { return (this.current?.items ?? []).filter(i => i.is_checked).length; },
  openCount(list) { return list.items.filter(i => !i.is_checked).length; },

  async init() {
    await this.load();
    this.$watch('activeTab', tab => tab === 'shopping' && this.load());
    // Pick up items other people add, for example from the store
    setInterval(() => {
      if (this.$data.activeTab === 'shopping' && !document.hidden) this.load();
    }, REFRESH_MS);
  },

  async load() {
    try { this.lists = await api('/shopping/lists'); }
    catch (e) { return console.error('Failed to load shopping lists:', e); }
    if (!this.current) this.selectedId = this.lists[0]?.id ?? null;
  },

  select(id) {
    this.selectedId = id;
    this.renaming = false;
    remember(id);
  },

  // ---- Lists ----
  async createList() {
    try {
      const list = await api('/shopping/lists', { method: 'POST', body: { name: this.newListName } });
      this.lists.push(list);
      this.select(list.id);
      this.newListName = '';
      this.showNewList = false;
    } catch (e) { alert(e.message); }
  },

  startRename() {
    this.renameValue = this.current.name;
    this.renaming = true;
  },

  async saveRename() {
    try {
      const list = await api(`/shopping/lists/${this.selectedId}`, { method: 'PUT', body: { name: this.renameValue } });
      this.current.name = list.name;
      this.renaming = false;
    } catch (e) { alert(e.message); }
  },

  async deleteList() {
    const { id, name, items } = this.current;
    if (!confirm(`Delete "${name}" and its ${items.length} item(s)?`)) return;
    try {
      await api(`/shopping/lists/${id}`, { method: 'DELETE' });
      this.lists = this.lists.filter(l => l.id !== id);
      this.select(this.lists[0]?.id ?? null);
    } catch (e) { alert(e.message); }
  },

  // ---- Items ----
  async addItem() {
    try {
      const item = await api(`/shopping/lists/${this.selectedId}/items`, {
        method: 'POST',
        body: { name: this.newItem, added_by_user_id: +Alpine.store('family').activeUserId || null },
      });
      this.current.items.push(item);
      this.newItem = '';
    } catch (e) { alert(e.message); }
  },

  async toggle(item) {
    item.is_checked = !item.is_checked; // instant on screen, then synced
    try {
      await api(`/shopping/items/${item.id}`, { method: 'PATCH', body: { is_checked: item.is_checked } });
    } catch (e) {
      item.is_checked = !item.is_checked;
      alert(e.message);
    }
  },

  async removeItem(item) {
    try {
      await api(`/shopping/items/${item.id}`, { method: 'DELETE' });
      this.current.items = this.current.items.filter(i => i.id !== item.id);
    } catch (e) { alert(e.message); }
  },

  async clearChecked() {
    try {
      await api(`/shopping/lists/${this.selectedId}/clear-checked`, { method: 'POST' });
      this.current.items = this.current.items.filter(i => !i.is_checked);
    } catch (e) { alert(e.message); }
  },
});
