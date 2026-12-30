// js/approvals.js
import Alpine from 'alpinejs';
import { api } from './api.js';

export default {
  requests: [],
  get pendingCount() { return this.requests.filter(r => r.status === 'pending').length; },

  async load() { this.requests = await api('/rewards/requests'); },

  async review(id, status) {
    try {
      await api(`/rewards/requests/${id}`, {
        method: 'PATCH',
        body: { status, reviewer_user_id: +Alpine.store('family').activeUserId },
      });
      await Promise.all([this.load(), Alpine.store('family').load()]);
    } catch (e) { alert(e.message); }
  },
};
