import { useEffect, useState } from "react";
import { getQuiz } from "../api.js";

// Proof screen: shows that the token works by fetching a protected route.
export default function Home({ session, onLogout }) {
  const [quiz, setQuiz] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (session.role !== "learner") return;
    let cancelled = false;
    getQuiz("scenario-1", session.token)
      .then((data) => !cancelled && setQuiz(data))
      .catch((err) => !cancelled && setError(err.message));
    return () => {
      cancelled = true; // ignore a late response after leaving the screen
    };
  }, [session]);

  return (
    <main className="card">
      <h1>{session.role === "hr" ? "HR dashboard" : "Welcome"}</h1>
      <p>You are signed in as <strong>{session.role}</strong>.</p>
      {session.role === "learner" && !quiz && !error && <p>Loading quiz...</p>}
      {quiz && <p>Loaded quiz with {quiz.questions.length} questions.</p>}
      {error && <p role="alert" className="error">{error}</p>}
      <button type="button" onClick={onLogout}>Sign out</button>
    </main>
  );
}
