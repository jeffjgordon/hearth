// js/dates.js
export const localDate = (d = new Date()) => d.toLocaleDateString('en-CA'); // YYYY-MM-DD, local time

// Today if it's Saturday, otherwise the coming one.
export function nextSaturday(from = new Date()) {
  const d = new Date(from);
  d.setDate(d.getDate() + ((6 - d.getDay()) % 7));
  return localDate(d);
}

export const formatDay = (day, opts = { weekday: 'short', month: 'short', day: 'numeric' }) =>
  new Date(`${day}T00:00`).toLocaleDateString(undefined, opts);
