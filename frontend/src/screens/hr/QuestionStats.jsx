import { useEffect, useState } from "react";
import { getQuestionStats, ApiError } from "../../api.js";

export default function QuestionStats({ token, quizzes, onExpired }) {
  const [scenarioId, setScenarioId] = useState(quizzes[0]?.[0]);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!scenarioId) return;
    let cancelled = false;
    setStats(null);
    getQuestionStats(scenarioId, token)
      .then((data) => !cancelled && setStats(data))
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) onExpired();
        else setError(err.message);
      });
    return () => { cancelled = true; };
  }, [scenarioId, token, onExpired]);

  if (!scenarioId) return <p>No quizzes yet.</p>;

  return (
    <div>
      <h2>Most-missed questions</h2>
      <p className="note">Counts each person's first attempt only, before they have seen the review.</p>
      {quizzes.length > 1 && (
        <label>
          Quiz
          <select value={scenarioId} onChange={(e) => setScenarioId(e.target.value)}>
            {quizzes.map(([id, title]) => <option key={id} value={id}>{title}</option>)}
          </select>
        </label>
      )}
      {error && <p role="alert" className="error">{error}</p>}
      {!stats && !error && <p>Loading...</p>}
      {stats && (
        <ol className="stats">
          {stats.map((s) => {
            const pct = s.miss_rate === null ? null : Math.round(s.miss_rate * 100);
            return (
              <li key={s.question_id}>
                <p><strong>{s.prompt}</strong></p>
                {pct === null ? (
                  <p>No answers yet</p>
                ) : (
                  <>
                    <div className="bar" aria-hidden="true"><div style={{ width: `${pct}%` }} /></div>
                    <p>Missed by {s.missed} of {s.answered} ({pct}%)</p>
                  </>
                )}
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}
