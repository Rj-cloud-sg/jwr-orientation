import { useCallback, useEffect, useState } from "react";
import { getWaitingSignoffs, approveSignoff, requestCoaching, ApiError } from "../../api.js";

// Learners who acknowledged orientation and are waiting for an HR user to approve or send them
// for coaching. The server checks every decision; the list is refreshed after each one.
export default function Reviews({ token, onExpired }) {
  const [waiting, setWaiting] = useState(null);
  const [error, setError] = useState("");

  const fail = useCallback(
    (err) => {
      if (err instanceof ApiError && err.status === 401) onExpired();
      else setError(err.message);
    },
    [onExpired]
  );

  const load = useCallback(() => getWaitingSignoffs(token).then(setWaiting).catch(fail), [token, fail]);

  useEffect(() => {
    load();
  }, [load]);

  async function decide(action, person) {
    setError("");
    try {
      await action(person.learner_id, token);
    } catch (err) {
      fail(err);
    }
    load(); // show what is really waiting now, even if the decision was refused
  }

  if (!waiting) return error ? <p role="alert" className="error">{error}</p> : <p>Loading...</p>;

  return (
    <>
      {error && <p role="alert" className="error">{error}</p>}
      {waiting.length === 0 ? (
        <p>No one is waiting for review.</p>
      ) : (
        <table>
          <thead>
            <tr><th>Person</th><th>Employee number</th><th>Acknowledged</th><th>Decision</th></tr>
          </thead>
          <tbody>
            {waiting.map((person) => {
              const name = person.full_name || person.employee_number;
              return (
                <tr key={person.learner_id}>
                  <td>{name}</td>
                  <td>{person.employee_number}</td>
                  <td>{new Date(person.acknowledged_at).toLocaleDateString()}</td>
                  <td>
                    <button type="button" className="small" aria-label={`Approve ${name}`}
                      onClick={() => decide(approveSignoff, person)}>Approve</button>
                    <button type="button" className="small secondary" aria-label={`Send ${name} for coaching`}
                      onClick={() => decide(requestCoaching, person)}>Needs coaching</button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </>
  );
}
