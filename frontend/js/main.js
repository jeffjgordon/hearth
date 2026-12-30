// js/main.js
import Alpine from 'https://cdn.jsdelivr.net/npm/alpinejs@3.14.1/dist/module.esm.js';
import family from './store.js';
import approvals from './approvals.js';
import calendar from './calendar.js';
import chores from './chores.js';
import modals from './modals.js';
import rewards from './rewards.js';
import nextDinner from './nextDinner.js';
import rotation from './rotation.js';
import shopping from './shopping.js';

window.Alpine = Alpine;
Alpine.store('family', family);
Alpine.store('approvals', approvals);


Alpine.data('calendar', calendar);
Alpine.data('chores', chores);
Alpine.data('userModals', modals);
Alpine.data('rewards', rewards);
Alpine.data('nextDinner', nextDinner);
Alpine.data('dinnerRotation', rotation);
Alpine.data('shopping', shopping);


async function loadPartials() {
  await Promise.all([...document.querySelectorAll('[data-include]')].map(async el => {
    const res = await fetch(el.dataset.include);
    if (!res.ok) throw new Error(`Missing partial: ${el.dataset.include}`);
    el.outerHTML = await res.text();
  }));
}

await Promise.all([loadPartials(), Alpine.store('family').load(), Alpine.store('approvals').load()]);
Alpine.start();
