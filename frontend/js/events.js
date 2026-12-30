import { api } from './api.js';

export default () => ({
  calendarInstance: null,
  events: [],
  newEvent: {
    title: '',
    description: '',
    start_time: '',
    end_time: '',
    color: '#f59e0b'
  },

  async init() {
    await this.loadEvents();
    this.renderCalendar();
  },

  async loadEvents() {
    try {
      const data = await api('/events/');
      // Map database fields to FullCalendar properties
      this.events = data.map(e => ({
        id: e.id,
        title: e.title,
        start: e.start_time,
        end: e.end_time,
        color: e.color,
        extendedProps: { description: e.description }
      }));

      if (this.calendarInstance) {
        this.calendarInstance.removeAllEvents();
        this.calendarInstance.addEventSource(this.events);
      }
    } catch (e) {
      console.error('Failed to load events:', e);
    }
  },

  renderCalendar() {
    const container = document.getElementById('calendar-container');
    if (!container) return;

    this.calendarInstance = new FullCalendar.Calendar(container, {
      initialView: 'dayGridMonth',
      headerToolbar: {
        left: 'prev,next today',
        center: 'title',
        right: 'dayGridMonth,timeGridWeek,listDay'
      },
      buttonText: {
        today: 'Today',
        dayGridMonth: 'Month',
        timeGridWeek: 'Week',
        listDay: 'Agenda'
      },
      events: this.events,
      height: 'auto',
      eventClick: (info) => {
        const desc = info.event.extendedProps.description;
        alert(`${info.event.title}\n${desc ? 'Details: ' + desc : ''}`);
      }
    });

    this.calendarInstance.render();
  },

  async createEvent() {
    try {
      await api('/events/', {
        method: 'POST',
        body: this.newEvent
      });
      this.newEvent = { title: '', description: '', start_time: '', end_time: '', color: '#f59e0b' };
      await this.loadEvents();
    } catch (e) {
      alert(`Failed to create event: ${e.message}`);
    }
  }
});
