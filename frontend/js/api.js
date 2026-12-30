// js/api.js
const API = `${location.protocol}//${location.hostname}:8000`;

export async function api(path, { method = 'GET', body } = {}) {
  const res = await fetch(`${API}${path}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    // Validation errors (422) arrive as a list; show their messages
    const message = Array.isArray(err.detail) ? err.detail.map(d => d.msg).join('; ') : err.detail;
    throw new Error(message || `Request failed (${res.status})`);
  }
  return res.status === 204 ? null : res.json();
}
