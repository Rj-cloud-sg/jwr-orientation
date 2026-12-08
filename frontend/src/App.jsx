import { useState } from "react";
import Login from "./screens/Login.jsx";
import Home from "./screens/Home.jsx";
import { loadSession, saveSession, clearSession } from "./session.js";

// One page; which screen shows depends on state, not on the URL.
export default function App() {
  const [session, setSession] = useState(() => loadSession());

  function handleLoggedIn(next) {
    saveSession(next);
    setSession(next);
  }

  function handleLogout() {
    clearSession();
    setSession(null);
  }

  return session ? (
    <Home session={session} onLogout={handleLogout} />
  ) : (
    <Login onLoggedIn={handleLoggedIn} />
  );
}
