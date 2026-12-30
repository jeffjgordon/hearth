// js/calendar.js
import Alpine from 'alpinejs';
import { api } from './api.js';

const blankForm = calendarIds => ({ title: '', description: '', start_time: '', end_time: '', calendar_ids: calendarIds });
const blankFeed = () => ({ name: '', feed_url: '', color: '#0ea5e9' });
const toInput = iso => iso.slice(0, 16); // API datetime -> <input type="datetime-local"> value
const toDate = iso => iso.slice(0, 10);  // FullCalendar range string -> YYYY-MM-DD
const DINNER_COLOR = '#8b5cf6';          // violet, reserved for Saturday dinners
const HIDDEN_KEY = 'hearth.calendar.hidden';

const loadHidden = () => { try { return JSON.parse(localStorage.getItem(HIDDEN_KEY)) ?? []; } catch { return []; } };
const saveHidden = ids => { try { localStorage.setItem(HIDDEN_KEY, JSON.stringify(ids)); } catch { /* storage unavailable */ } };

export default () => {
  let cal; // FullCalendar instance, kept outside the reactive object

  return {
    calendars: [],
    hidden: loadHidden(), // calendars switched off on this device ('dinner' = Saturday dinners)
    records: [],
    form: blankForm([]),
    editingId: null,
    dinner: null,        // { day, userId, scheduledId, isOverride, selected } while the pick editor is open
    feedEvent: null,     // details of a clicked event from a connected calendar (read-only)
    feedProblems: [],    // connected calendars that couldn't be refreshed
    showNewCategory: false,
    newCategory: { name: '', color: '#a855f7' },
    showNewFeed: false,
    newFeed: blankFeed(),
    savingFeed: false,

    get isEditing() { return this.editingId !== null; },
    get choices() { return this.calendars.filter(c => c.kind !== 'feed'); }, // what an event can be tagged with
    get dinnerLabel() {
      return this.dinner
        ? new Date(`${this.dinner.day}T00:00`).toLocaleDateString(undefined, { weekday: 'long', month: 'long', day: 'numeric' })
        : '';
    },
    isShown(id) { return !this.hidden.includes(id); },
    calendarName(id) { return this.calendars.find(c => c.id === id)?.name ?? 'a calendar'; },
    defaultCalendars() {
      const family = this.calendars.find(c => c.kind === 'family');
      return family ? [family.id] : [];
    },

    async init() {
      cal = new FullCalendar.Calendar(this.$refs.calendar, {
        initialView: 'dayGridMonth',
        headerToolbar: { left: 'prev,next today', center: 'title', right: 'dayGridMonth,timeGridWeek,listDay' },
        buttonText: { today: 'Today', dayGridMonth: 'Month', timeGridWeek: 'Week', listDay: 'Agenda' },
        height: 'auto',
        eventSources: [
          { events: () => this.fetchEvents() },
          { events: info => this.fetchDinners(info) },
          { events: info => this.fetchFeedEvents(info) },
        ],
        eventClick: ({ event }) => {
          const kind = event.extendedProps.kind;
          if (kind === 'dinner') this.openDinner(event);
          else if (kind === 'feed') this.openFeedEvent(event);
          else this.startEdit(event.id);
        },
      });
      cal.render();

      // Re-measure when the tab becomes visible, and pick up newly added people
      this.$watch('activeTab', tab => {
        if (tab !== 'calendar') return;
        this.$nextTick(() => cal.updateSize());
        this.loadCalendars();
      });
      await this.loadCalendars();
    },

    async loadCalendars() {
      try { this.calendars = await api('/calendars/'); }
      catch (e) { return console.error('Failed to load calendars:', e); }
      if (!this.isEditing && !this.form.calendar_ids.length) this.form.calendar_ids = this.defaultCalendars();
    },

    async fetchEvents() {
      this.records = await api('/events/');
      return this.records
        .filter(e => e.calendar_ids.some(id => this.isShown(id)))
        .map(e => ({ id: e.id, title: e.title, start: e.start_time, end: e.end_time, color: e.color }));
    },

    async fetchDinners({ startStr, endStr }) {
      if (!this.isShown('dinner')) return [];
      const picks = await api(`/dinner/?start=${toDate(startStr)}&end=${toDate(endStr)}`);
      const family = Alpine.store('family');
      return picks.map(p => ({
        id: `dinner-${p.day}`,
        title: `🍽️ ${family.getUserName(p.user_id)}'s pick${p.is_override ? ' (covering)' : ''}`,
        start: p.day,
        allDay: true,
        color: DINNER_COLOR,
        extendedProps: { kind: 'dinner', day: p.day, userId: p.user_id, scheduledId: p.scheduled_user_id, isOverride: p.is_override },
      }));
    },

    // Events from connected outside calendars (Google, school, sports). Read-only.
    async fetchFeedEvents({ startStr, endStr }) {
      try {
        const { events, errors } = await api(`/calendars/feeds/events?start=${toDate(startStr)}&end=${toDate(endStr)}`);
        this.feedProblems = errors;
        return events
          .filter(e => this.isShown(e.calendar_id))
          .map(e => ({
            id: e.id,
            title: e.title,
            start: e.start,
            end: e.end,
            allDay: e.all_day,
            color: e.color,
            editable: false,
            extendedProps: { kind: 'feed', calendarId: e.calendar_id, location: e.location, description: e.description },
          }));
      } catch (e) {
        console.error('Failed to load connected calendars:', e);
        return [];
      }
    },

    refresh() { cal.refetchEvents(); },

    // ---- Legend ----
    toggle(id) {
      this.hidden = this.isShown(id) ? [...this.hidden, id] : this.hidden.filter(h => h !== id);
      saveHidden(this.hidden);
      this.refresh();
    },

    async addCategory() {
      try {
        const created = await api('/calendars/', { method: 'POST', body: this.newCategory });
        this.calendars.push(created);
        this.newCategory = { name: '', color: '#a855f7' };
        this.showNewCategory = false;
      } catch (e) { alert(e.message); }
    },

    async addFeed() {
      this.savingFeed = true;
      try {
        // The server tries the address before saving it, so a bad one is reported here
        const created = await api('/calendars/', { method: 'POST', body: this.newFeed });
        this.calendars.push(created);
        this.newFeed = blankFeed();
        this.showNewFeed = false;
        this.refresh();
      } catch (e) { alert(e.message); }
      finally { this.savingFeed = false; }
    },

    // ---- Event form ----
    toggleChoice(id) {
      const ids = this.form.calendar_ids;
      this.form.calendar_ids = ids.includes(id) ? ids.filter(i => i !== id) : [...ids, id];
    },

    startEdit(id) {
      const e = this.records.find(r => r.id == id);
      if (!e) return;
      this.dinner = null;
      this.feedEvent = null;
      this.editingId = e.id;
      this.form = {
        title: e.title,
        description: e.description ?? '',
        start_time: toInput(e.start_time),
        end_time: toInput(e.end_time),
        calendar_ids: [...e.calendar_ids],
      };
      this.$nextTick(() => this.$refs.form.scrollIntoView({ behavior: 'smooth', block: 'center' }));
    },

    cancelEdit() {
      this.editingId = null;
      this.form = blankForm(this.defaultCalendars());
    },

    async save() {
      if (!this.form.calendar_ids.length) return alert('Pick at least one calendar.');
      const url = this.isEditing ? `/events/${this.editingId}` : '/events/';
      try {
        await api(url, { method: this.isEditing ? 'PUT' : 'POST', body: this.form });
        this.cancelEdit();
        this.refresh();
      } catch (e) { alert(`Failed to save event: ${e.message}`); }
    },

    async remove() {
      if (!confirm(`Delete "${this.form.title}"?`)) return;
      try {
        await api(`/events/${this.editingId}`, { method: 'DELETE' });
        this.cancelEdit();
        this.refresh();
      } catch (e) { alert(`Failed to delete event: ${e.message}`); }
    },

    // ---- Connected calendar event (read-only) ----
    openFeedEvent(event) {
      const { calendarId, location, description } = event.extendedProps;
      const day = { weekday: 'long', month: 'long', day: 'numeric' };
      const time = { hour: 'numeric', minute: '2-digit' };
      let when = event.start.toLocaleDateString(undefined, day);
      if (!event.allDay) {
        when += `, ${event.start.toLocaleTimeString(undefined, time)}`;
        if (event.end) when += ` – ${event.end.toLocaleTimeString(undefined, time)}`;
      }
      this.cancelEdit();
      this.dinner = null;
      this.feedEvent = { title: event.title, when, location, description, source: this.calendarName(calendarId) };
    },

    closeFeedEvent() { this.feedEvent = null; },

    // ---- Dinner pick editor ----
    openDinner({ extendedProps: p }) {
      this.cancelEdit();
      this.feedEvent = null;
      this.dinner = { day: p.day, userId: p.userId, scheduledId: p.scheduledId, isOverride: p.isOverride, selected: p.userId };
      this.$nextTick(() => this.$refs.dinner.scrollIntoView({ behavior: 'smooth', block: 'center' }));
    },

    closeDinner() { this.dinner = null; },

    async saveDinner() {
      try {
        await api(`/dinner/${this.dinner.day}`, { method: 'PUT', body: { user_id: this.dinner.selected } });
        this.closeDinner();
        this.$dispatch('dinner-changed');
      } catch (e) { alert(`Failed to change pick: ${e.message}`); }
    },

    async resetDinner() {
      try {
        await api(`/dinner/${this.dinner.day}`, { method: 'DELETE' });
        this.closeDinner();
        this.$dispatch('dinner-changed');
      } catch (e) { alert(`Failed to reset pick: ${e.message}`); }
    },
  };
};
