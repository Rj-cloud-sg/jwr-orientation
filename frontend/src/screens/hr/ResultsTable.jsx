import { useState } from "react";

function status(row) {
  if (!row.started) return { label: "Not started", cls: "pill idle" };
  if (row.passed) return { label: "Passed", cls: "pill ok" };
  return { label: "Not passed", cls: "pill warn" };
}

const score = (correct, total) => (correct === null ? "-" : `${correct}/${total}`);

export default function ResultsTable({ rows, onReset }) {
  const [confirmingId, setConfirmingId] = useState(null);

  if (rows.length === 0) return <p>No people added yet. Use "Add person" to start.</p>;

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th scope="col">Name</th>
            <th scope="col">Employee #</th>
            <th scope="col">Scenario</th>
            <th scope="col">Status</th>
            <th scope="col">Best</th>
            <th scope="col">Latest</th>
            <th scope="col">Tries</th>
            <th scope="col">Last try</th>
            <th scope="col"><span className="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const st = status(row);
            const key = `${row.learner_id}-${row.scenario_id}`;
            return (
              <tr key={key}>
                <th scope="row">{row.full_name || "(no name)"}</th>
                <td>{row.employee_number}</td>
                <td>{row.scenario_id}</td>
                <td>
                  <span className={st.cls}>{st.label}</span>
                  {row.perfect && <span className="pill gold">Perfect</span>}
                </td>
                <td>{score(row.best_correct, row.best_total)}</td>
                <td>{score(row.latest_correct, row.latest_total)}</td>
                <td>{row.attempts}</td>
                <td>{row.last_attempt_at ? new Date(row.last_attempt_at).toLocaleString() : "-"}</td>
                <td>
                  {confirmingId === row.learner_id ? (
                    <>
                      <button type="button" className="small danger"
                        onClick={() => { setConfirmingId(null); onReset(row); }}>
                        Confirm reset for {row.full_name || row.employee_number}
                      </button>
                      <button type="button" className="small secondary"
                        onClick={() => setConfirmingId(null)}>Cancel</button>
                    </>
                  ) : (
                    <button type="button" className="small secondary"
                      onClick={() => setConfirmingId(row.learner_id)}>
                      Reset code
                    </button>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
