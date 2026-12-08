import { useEffect, useState } from "react";
import { getMyResults, ApiError } from "../api.js";

export default function Home({ token, onStart, onLogout, onExpired }) {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    getMyResults(token)
      .then((data) => !cancelled && setRows(data))
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) onExpired();
        else setError(err.message);
      });
    return () => { cancelled = true; };
  }, [token, onExpired]);

  return (
    <main className="card">
      <h1>Welcome</h1>
      {error && <p role="alert" className="error">{error}</p>}
      {!rows && !error && <p>Loading your results...</p>}

      {rows && rows.length === 0 && <p>There are no scenarios available yet.</p>}
      {rows && rows.map((row) => (
        <section key={row.scenario_id} className="scenario">
          <h2>{row.scenario_id}</h2>
          {!row.started ? (
            <p>You haven't tried this one yet. You can try as many times as you like.</p>
          ) : (
            <>
              <p>
                <span className={row.passed ? "pill ok" : "pill warn"}>
                  {row.passed ? "Passed" : "Not passed yet"}
                </span>
                {row.perfect && <span className="badge">Perfect Score!</span>}
              </p>
              <dl className="scores">
                <div><dt>Best score</dt><dd>{row.best_correct}/{row.best_total}</dd></div>
                <div><dt>Latest score</dt><dd>{row.latest_correct}/{row.latest_total}</dd></div>
                <div><dt>Tries</dt><dd>{row.attempts}</dd></div>
              </dl>
              <p className="note">Your best score and badge are kept even if a later try scores lower.</p>
            </>
          )}
          <button type="button" className="primary" onClick={() => onStart(row.scenario_id)}>
            {row.started ? "Try again" : "Start the quiz"}
          </button>
        </section>
      ))}

      <button type="button" className="secondary" onClick={onLogout}>Sign out</button>
    </main>
  );
}
