import { useState, useCallback } from "react";
import Login from "./screens/Login.jsx";
import Hub from "./screens/Hub.jsx";
import Module from "./screens/Module.jsx";
import HrDashboard from "./screens/hr/HrDashboard.jsx";
import { loadSession, saveSession, clearSession } from "./session.js";

// One page; which screen shows depends on state, not on the URL.
export default function App() {
  const [session, setSession] = useState(() => loadSession());
  const [view, setView] = useState({ name: "hub" }); // hub | module

  function handleLoggedIn(next) {
    saveSession(next);
    setSession(next);
    setView({ name: "hub" });
  }

  // useCallback keeps the same function between renders so screens' effects
  // don't re-run (and refetch) every time App re-renders.
  const handleLogout = useCallback(() => {
    clearSession();
    setSession(null);
    setView({ name: "hub" });
  }, []);

  if (!session) return <Login onLoggedIn={handleLoggedIn} />;

  if (session.role === "hr") {
    return <HrDashboard token={session.token} onLogout={handleLogout} onExpired={handleLogout} />;
  }

  if (view.name === "module") {
    return (
      <Module
        key={`${view.moduleId}-${view.opened}`}
        moduleId={view.moduleId}
        startItemId={view.itemId}
        token={session.token}
        onHub={() => setView({ name: "hub" })}
        onExpired={handleLogout}
      />
    );
  }

  return (
    <Hub
      token={session.token}
      onOpenModule={(moduleId, itemId) => setView({ name: "module", moduleId, itemId, opened: Date.now() })}
      onLogout={handleLogout}
      onExpired={handleLogout}
    />
  );
}
