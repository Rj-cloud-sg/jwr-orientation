import { useState, useCallback } from "react";
import Login from "./screens/Login.jsx";
import Home from "./screens/Home.jsx";
import Quiz from "./screens/Quiz.jsx";
import Results from "./screens/Results.jsx";
import HrDashboard from "./screens/hr/HrDashboard.jsx";
import { loadSession, saveSession, clearSession } from "./session.js";

// One page; which screen shows depends on state, not on the URL.
export default function App() {
  const [session, setSession] = useState(() => loadSession());
  const [view, setView] = useState({ name: "home" }); // home | quiz | results

  function handleLoggedIn(next) {
    saveSession(next);
    setSession(next);
    setView({ name: "home" });
  }

  // useCallback keeps the same function between renders so Quiz's effect
  // doesn't re-run (and refetch) every time App re-renders.
  const handleLogout = useCallback(() => {
    clearSession();
    setSession(null);
    setView({ name: "home" });
  }, []);

  if (!session) return <Login onLoggedIn={handleLoggedIn} />;

  if (session.role === "hr") {
    return <HrDashboard token={session.token} onLogout={handleLogout} onExpired={handleLogout} />;
  }

  if (view.name === "quiz") {
    return (
      <Quiz
        key={view.attempt} // new key = fresh quiz state on "Try again"
        scenarioId={view.scenarioId}
        token={session.token}
        onDone={(result) => setView({ name: "results", scenarioId: view.scenarioId, result })}
        onCancel={() => setView({ name: "home" })}
        onExpired={handleLogout}
      />
    );
  }

  if (view.name === "results") {
    return (
      <Results
        result={view.result}
        onRetry={() => setView({ name: "quiz", scenarioId: view.scenarioId, attempt: Date.now() })}
        onHome={() => setView({ name: "home" })}
      />
    );
  }

  return (
    <Home
      token={session.token}
      onStart={(scenarioId) => setView({ name: "quiz", scenarioId, attempt: Date.now() })}
      onLogout={handleLogout}
      onExpired={handleLogout}
    />
  );
}
