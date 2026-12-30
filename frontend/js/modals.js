// js/modals.js
import Alpine from 'alpinejs';
import { api } from './api.js';

const blankUser = () => ({ name: '', role: 'child', pin_code: '' });

export default () => ({
  showAddUser: false,
  newUser: blankUser(),
  enteredPin: '',

  async createUser() {
    const { name, role, pin_code } = this.newUser;
    try {
      await api('/users/', {
        method: 'POST',
        body: {
          username: name.toLowerCase().replace(/\s+/g, '_'),
          name,
          role,
          points_balance: 0,
          cash_earned: 0,
          pin_code: role === 'adult' ? pin_code : null,
        },
      });
      this.newUser = blankUser();
      this.showAddUser = false;
      await Alpine.store('family').load();
    } catch (e) { alert(`Failed to create user: ${e.message}`); }
  },

  async submitPin() {
    const unlocked = await Alpine.store('family').unlock(this.enteredPin);
    if (!unlocked) alert('Incorrect PIN code!');
    this.enteredPin = '';
  },

  cancelPin() {
    this.enteredPin = '';
    Alpine.store('family').cancelSwitch();
  },
});
