const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

async function requestAuth(endpoint, payload) {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Authentication failed (${res.status})`);
  }
  return data;
}

export function signupStudent({ name, email, rollNo, password }) {
  return requestAuth('/api/auth/signup', {
    name,
    email,
    roll_no: rollNo,
    password,
  });
}

export function loginStudent({ email, password }) {
  return requestAuth('/api/auth/login', {
    email,
    password,
  });
}
