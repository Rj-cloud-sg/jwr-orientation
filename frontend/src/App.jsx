import { useState, useCallback } from "react";
import Login from "./screens/Login.jsx";
import Hub from "./screens/Hub.jsx";
import Module from "./screens/Module.jsx";
import Orientation from "./screens/Orientation.jsx";
import Progress from "./screens/Progress.jsx";
import InfoPage from "./screens/InfoPage.jsx";
import { Resources, CareGuide } from "./screens/Resources.jsx";
import Shell from "./components/Shell.jsx";
import HrDashboard from "./screens/hr/HrDashboard.jsx";
import { loadSession, saveSession, clearSession } from "./session.js";

// One page; which screen shows depends on state, not on the URL.
export default function App() {
  const [session, setSession] = useState(() => loadSession());
  const [view, setView] = useState({ name: "hub" }); // hub, module, or another page name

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

  if (!session) return <Shell><Login onLoggedIn={handleLoggedIn} /></Shell>;

  if (session.role === "hr") {
    return <Shell><HrDashboard token={session.token} onLogout={handleLogout} onExpired={handleLogout} /></Shell>;
  }

  const { token } = session;
  const goTo = (name) => setView({ name });
  const openModule = (moduleId, itemId) => setView({ name: "module", moduleId, itemId, opened: Date.now() });

  function screen() {
    switch (view.name) {
      case "module":
        return (
          <Module
            key={`${view.moduleId}-${view.opened}`}
            moduleId={view.moduleId}
            startItemId={view.itemId}
            token={token}
            onHub={() => goTo("hub")}
            onExpired={handleLogout}
          />
        );
      case "orientation":
        return <Orientation token={token} onOpenModule={openModule} onNavigate={goTo} onExpired={handleLogout} />;
      case "progress":
        return <Progress token={token} onExpired={handleLogout} />;
      case "resources":
        return <Resources onNavigate={goTo} />;
      case "care":
        return <CareGuide />;
      case "hub":
        return <Hub token={token} onOpenModule={openModule} onNavigate={goTo} onExpired={handleLogout} />;
      default:
        return <InfoPage key={view.name} page={view.name} />; // the pages listed in content/academy.js
    }
  }

  return <Shell page={view.name} onNavigate={goTo} onLogout={handleLogout}>{screen()}</Shell>;
}
