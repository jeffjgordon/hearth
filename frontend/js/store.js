// js/store.js
import { api } from './api.js';

const LOCKED_ROLES = ['adult', 'parent'];

export default {
  users: [],
  activeUserId: null,
  pendingUserId: null, // set while an adult profile waits for its PIN

  async load() {
    this.users = await api('/users/');
    this.activeUserId ??= this.users[0]?.id ?? null;
  },

  get active() {
    return this.users.find(u => u.id == this.activeUserId);
  },
  get pendingUser() {
    return this.users.find(u => u.id == this.pendingUserId);
  },

  getUserName(id) {
    return this.users.find(u => u.id == id)?.name ?? 'Unknown';
  },

  // Kids switch instantly; adult profiles ask for a PIN first.
  select(id) {
    const user = this.users.find(u => u.id == id);
    if (!user) return;
    if (LOCKED_ROLES.includes((user.role || '').toLowerCase())) this.pendingUserId = user.id;
    else this.activeUserId = user.id;
  },

  async unlock(pin) {
    try {
      await api(`/users/${this.pendingUserId}/verify-pin`, { method: 'POST', body: { pin_code: pin } });
    } catch {
      return false;
    }
    this.activeUserId = this.pendingUserId;
    this.pendingUserId = null;
    return true;
  },

  cancelSwitch() {
    this.pendingUserId = null;
  },
};
