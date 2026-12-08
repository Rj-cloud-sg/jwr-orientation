// The login token lives in sessionStorage: it survives a page refresh but is
// gone when the tab closes. Storage can throw (private windows), so every call
// is wrapped and the app still works without it.
const KEY = "jwr-session";

export function loadSession() {
  try {
    const raw = sessionStorage.getItem(KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveSession(session) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(session));
  } catch {
    /* ignore: the app just won't survive a refresh */
  }
}

export function clearSession() {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}
