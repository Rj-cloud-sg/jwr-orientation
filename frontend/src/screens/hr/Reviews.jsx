import { useCallback, useEffect, useState } from "react";
import { approveSignoff, getOpenFlags, getWaitingSignoffs, requestCoaching, reviewFlag, ApiError } from "../../api.js";

const nameOf = (person) => person.full_name || person.employee_number;
const day = (date) => new Date(date).toLocaleDateString();

// Safety flags to review, and learners waiting for a decision. The server checks every decision
// (it refuses to approve anyone with an open flag); the lists are loaded again after each one.
export default function Reviews({ token, onExpired }) {
  const [waiting, setWaiting] = useState(null);
  const [flags, setFlags] = useState([]);
  const [coaching, setCoaching] = useState(null); // { id, comment } while the comment box is open
  const [error, setError] = useState("");

  const fail = useCallback(
    (err) => {
      if (err instanceof ApiError && err.status === 401) onExpired();
      else setError(err.message);
    },
    [onExpired]
  );

  const load = useCallback(
    () =>
      Promise.all([getWaitingSignoffs(token), getOpenFlags(token)])
        .then(([nextWaiting, nextFlags]) => {
          setWaiting(nextWaiting);
          setFlags(nextFlags);
        })
        .catch(fail),
    [token, fail]
  );

  useEffect(() => {
    load();
  }, [load]);

  async function decide(action) {
    setError("");
    try {
      await action();
      setCoaching(null);
    } catch (err) {
      fail(err);
    }
    load(); // show what is really waiting now, even if the decision was refused
  }

  function sendForCoaching(event, person) {
    event.preventDefault();
    decide(() => requestCoaching(person.learner_id, coaching.comment, token));
  }

  if (!waiting) return error ? <p role="alert" className="error">{error}</p> : <p>Loading...</p>;

  return (
    <>
      {error && <p role="alert" className="error">{error}</p>}

      <h2>Safety flags</h2>
      <p className="note">An unsafe answer on a safety question. Talk it through with the person, then mark it reviewed. Passing a later try does not clear it.</p>
      {flags.length === 0 ? (
        <p>No safety flags to review.</p>
      ) : (
        <ul className="review">
          {flags.map((flag) => (
            <li key={flag.id}>
              <p><strong>{nameOf(flag)}</strong> · {day(flag.created_at)}</p>
              <p>{flag.description}</p>
              <button type="button" className="small" aria-label={`Mark reviewed: ${nameOf(flag)}, ${flag.description}`}
                onClick={() => decide(() => reviewFlag(flag.id, token))}>
                Discussed, mark reviewed
              </button>
            </li>
          ))}
        </ul>
      )}

      <h2>Waiting for review</h2>
      {waiting.length === 0 ? (
        <p>No one is waiting for review.</p>
      ) : (
        <ul className="review">
          {waiting.map((person) => {
            const name = nameOf(person);
            const id = person.learner_id;
            const hasFlag = flags.some((flag) => flag.learner_id === id);
            return (
              <li key={id}>
                <p><strong>{name}</strong> · {person.employee_number} · acknowledged {day(person.acknowledged_at)}</p>
                {hasFlag && <p className="note">Review this person's safety flags before approving.</p>}
                {coaching?.id === id ? (
                  <form onSubmit={(e) => sendForCoaching(e, person)}>
                    <label>
                      What should {name} practice?
                      <textarea value={coaching.comment} maxLength={400} rows={3} autoFocus
                        onChange={(e) => setCoaching({ id, comment: e.target.value })} />
                    </label>
                    <button type="submit" className="small" disabled={!coaching.comment.trim()}>Send for coaching</button>
                    <button type="button" className="small secondary" onClick={() => setCoaching(null)}>Cancel</button>
                  </form>
                ) : (
                  <>
                    <button type="button" className="small" aria-label={`Approve ${name}`} disabled={hasFlag}
                      onClick={() => decide(() => approveSignoff(id, token))}>Approve</button>
                    <button type="button" className="small secondary" aria-label={`Send ${name} for coaching`}
                      onClick={() => setCoaching({ id, comment: "" })}>Needs coaching</button>
                  </>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </>
  );
}
