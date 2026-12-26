import { useCallback, useEffect, useState } from "react";
import { getSummary, resetCode, ApiError } from "../../api.js";
import ResultsTable from "./ResultsTable.jsx";
import AddPerson from "./AddPerson.jsx";
import QuestionStats from "./QuestionStats.jsx";
import CodeReveal from "./CodeReveal.jsx";
import Reviews from "./Reviews.jsx";

export default function HrDashboard({ token, onLogout, onExpired }) {
  const [tab, setTab] = useState("results");
  const [rows, setRows] = useState(null);
  const [track, setTrack] = useState(""); // "" = every track
  const [error, setError] = useState("");
  const [reveal, setReveal] = useState(null);

  const fail = useCallback(
    (err) => {
      if (err instanceof ApiError && err.status === 401) onExpired();
      else setError(err.message);
    },
    [onExpired]
  );

  const refresh = useCallback(
    () => getSummary(token, track).then(setRows).catch(fail),
    [token, track, fail]
  );

  useEffect(() => {
    refresh();
  }, [refresh]);

  function handleAdded(created) {
    setReveal({
      title: "Person added",
      name: created.full_name,
      employeeNumber: created.employee_number,
      code: created.access_code,
    });
    setTab("results");
    refresh();
  }

  async function handleReset(row) {
    setError("");
    try {
      const made = await resetCode(row.learner_id, token);
      setReveal({
        title: "New access code",
        name: made.full_name,
        employeeNumber: made.employee_number,
        code: made.access_code,
      });
    } catch (err) {
      fail(err);
    }
  }

  // Each quiz once, with its title: [id, title]
  const quizzes = rows ? [...new Map(rows.map((r) => [r.scenario_id, r.title ?? r.scenario_id]))] : [];
  const tabs = [
    ["results", "Results"],
    ["reviews", "Reviews"],
    ["add", "Add person"],
    ["questions", "Questions"],
  ];

  return (
    <main className="card wide">
      <div className="topbar">
        <h1>HR dashboard</h1>
        <button type="button" className="secondary" onClick={onLogout}>Sign out</button>
      </div>

      <div className="tabs" role="tablist">
        {tabs.map(([id, label]) => (
          <button key={id} type="button" role="tab" aria-selected={tab === id}
            className={tab === id ? "tab active" : "tab"} onClick={() => setTab(id)}>
            {label}
          </button>
        ))}
      </div>

      {reveal && <CodeReveal {...reveal} onDismiss={() => setReveal(null)} />}
      {error && <p role="alert" className="error">{error}</p>}

      {tab === "results" && (
        <p>
          <label>
            Track{" "}
            <select value={track} onChange={(e) => setTrack(e.target.value)}>
              <option value="">All tracks</option>
              <option value="orientation">Orientation</option>
              <option value="training">Training</option>
            </select>
          </label>
        </p>
      )}

      {tab === "results" &&
        (rows ? <ResultsTable rows={rows} onReset={handleReset} /> : !error && <p>Loading...</p>)}
      {tab === "reviews" && <Reviews token={token} onExpired={onExpired} />}
      {tab === "add" && <AddPerson token={token} onAdded={handleAdded} onExpired={onExpired} />}
      {tab === "questions" && rows && (
        <QuestionStats token={token} quizzes={quizzes} onExpired={onExpired} />
      )}
    </main>
  );
}
