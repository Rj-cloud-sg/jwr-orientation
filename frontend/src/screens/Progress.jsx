import { useEffect, useState } from "react";
import { getMyResults, ApiError } from "../api.js";

const percent = (correct, total) => (total ? `${Math.round((100 * correct) / total)}%` : "-");

function status(row) {
  if (row.passed) return ["pill ok", "Passed"];
  return row.started ? ["pill warn", "Try again"] : ["pill idle", "Not started"];
}

// The learner's own quiz history, in course order. The server only ever sends their own rows.
export default function Progress({ token, onExpired }) {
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

  const passed = rows ? rows.filter((r) => r.passed).length : 0;
  const perfect = rows ? rows.filter((r) => r.perfect).length : 0;

  return (
    <main className="page">
      <p className="eyebrow">JWR CARE Academy</p>
      <h1>My progress</h1>
      {rows?.[0]?.full_name && <p className="note">{rows[0].full_name}</p>}
      {error && <p role="alert" className="error">{error}</p>}
      {!rows && !error && <p>Loading your results...</p>}
      {rows && (
        <>
          <dl className="scores">
            <div><dt>Quizzes passed</dt><dd>{passed} of {rows.length}</dd></div>
            <div><dt>Perfect scores</dt><dd>{perfect}</dd></div>
          </dl>
          <section className="panel">
            <h2>Quiz history</h2>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Module</th><th scope="col">Chapter</th><th scope="col">Status</th>
                    <th scope="col">Tries</th><th scope="col">Latest</th><th scope="col">Best</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => {
                    const [cls, label] = status(r);
                    return (
                      <tr key={r.scenario_id}>
                        <td>{r.module_order ?? "-"}</td>
                        <th scope="row">{r.title ?? r.scenario_id}</th>
                        <td><span className={cls}>{label}</span></td>
                        <td>{r.attempts}</td>
                        <td>{percent(r.latest_correct, r.latest_total)}</td>
                        <td>{percent(r.best_correct, r.best_total)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </main>
  );
}
