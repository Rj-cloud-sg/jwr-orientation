import { Fragment, useState } from "react";

function quizStatus(row) {
  if (!row.started) return ["pill idle", "Not started"];
  return row.passed ? ["pill ok", "Passed"] : ["pill warn", "Not passed"];
}

function personStatus(person) {
  if (person.passed === person.rows.length) return ["pill ok", "All passed"];
  return person.rows.some((r) => r.started) ? ["pill warn", "In progress"] : ["pill idle", "Not started"];
}

const score = (correct, total) => (correct === null ? "-" : `${correct}/${total}`);

// The server sends one row per person and quiz. Gather them so each person is one line.
export function groupByPerson(rows) {
  const people = new Map();
  for (const row of rows) {
    if (!people.has(row.learner_id)) people.set(row.learner_id, { ...row, rows: [], passed: 0 });
    const person = people.get(row.learner_id);
    person.rows.push(row);
    if (row.passed) person.passed += 1;
  }
  return [...people.values()];
}

function QuizRows({ person }) {
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Quiz</th><th scope="col">Status</th><th scope="col">Best</th>
          <th scope="col">Latest</th><th scope="col">Tries</th><th scope="col">Last try</th>
        </tr>
      </thead>
      <tbody>
        {person.rows.map((row) => {
          const [cls, label] = quizStatus(row);
          return (
            <tr key={row.scenario_id}>
              <th scope="row">{row.title ?? row.scenario_id}</th>
              <td>
                <span className={cls}>{label}</span>
                {row.perfect && <span className="pill gold">Perfect</span>}
              </td>
              <td>{score(row.best_correct, row.best_total)}</td>
              <td>{score(row.latest_correct, row.latest_total)}</td>
              <td>{row.attempts}</td>
              <td>{row.last_attempt_at ? new Date(row.last_attempt_at).toLocaleString() : "-"}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

export default function ResultsTable({ rows, onReset }) {
  const [openId, setOpenId] = useState(null); // whose quizzes are showing
  const [confirmingId, setConfirmingId] = useState(null);

  if (rows.length === 0) return <p>No results to show. Use "Add person" to add someone.</p>;

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th scope="col">Name</th>
            <th scope="col">Employee #</th>
            <th scope="col">Status</th>
            <th scope="col">Quizzes passed</th>
            <th scope="col"><span className="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          {groupByPerson(rows).map((person) => {
            const id = person.learner_id;
            const name = person.full_name || person.employee_number;
            const [cls, label] = personStatus(person);
            const open = openId === id;
            return (
              <Fragment key={id}>
                <tr>
                  <th scope="row">{person.full_name || "(no name)"}</th>
                  <td>{person.employee_number}</td>
                  <td><span className={cls}>{label}</span></td>
                  <td>{person.passed} of {person.rows.length}</td>
                  <td>
                    <button type="button" className="small" aria-expanded={open} aria-label={`Quizzes for ${name}`}
                      onClick={() => setOpenId(open ? null : id)}>
                      {open ? "Hide quizzes" : "Show quizzes"}
                    </button>
                    {confirmingId === id ? (
                      <>
                        <button type="button" className="small danger"
                          onClick={() => { setConfirmingId(null); onReset(person); }}>
                          Confirm reset for {name}
                        </button>
                        <button type="button" className="small secondary" onClick={() => setConfirmingId(null)}>Cancel</button>
                      </>
                    ) : (
                      <button type="button" className="small secondary" onClick={() => setConfirmingId(id)}>Reset code</button>
                    )}
                  </td>
                </tr>
                {open && <tr><td colSpan={5} className="detail"><QuizRows person={person} /></td></tr>}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
