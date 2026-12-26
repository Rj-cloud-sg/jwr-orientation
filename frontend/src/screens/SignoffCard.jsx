import { useState } from "react";
import { acknowledgeOrientation, ApiError } from "../api.js";

// The learner's orientation sign-off. The server decides the state; this card only shows it
// and offers the one action that fits: acknowledge, wait for review, or start training.
export default function SignoffCard({ token, signoff, onChanged, onExpired }) {
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (signoff.state === "not_ready") return null;

  async function acknowledge() {
    setBusy(true);
    setError("");
    try {
      onChanged(await acknowledgeOrientation(token));
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) onExpired();
      else setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="scenario" aria-labelledby="signoff-heading">
      <h2 id="signoff-heading">Orientation sign-off</h2>
      {error && <p role="alert" className="error">{error}</p>}

      {signoff.safety_flags?.length > 0 && (
        <div className="coach">
          <strong>Talk these through with your supervisor</strong>
          <ul>{signoff.safety_flags.map((text, i) => <li key={i}>{text}</li>)}</ul>
        </div>
      )}

      {signoff.state === "approved" && (
        <p><span className="pill ok">Approved</span> Your supervisor approved your orientation. Training is now open to you.</p>
      )}

      {signoff.state === "waiting" && (
        <p><span className="pill warn">Waiting for review</span> You have acknowledged orientation. Your supervisor will review it next.</p>
      )}

      {(signoff.state === "ready" || signoff.state === "coaching") && (
        <>
          {signoff.state === "coaching" && (
            <>
              <p><span className="pill warn">Coaching</span> Your supervisor asked for more coaching. When you have finished it, acknowledge again.</p>
              {signoff.comment && <p className="coach"><strong>From your supervisor:</strong> {signoff.comment}</p>}
            </>
          )}
          <label>
            <input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />{" "}
            I have finished orientation and I understand it.
          </label>
          <p>
            <button type="button" className="primary" disabled={!confirmed || busy} onClick={acknowledge}>
              Acknowledge
            </button>
          </p>
        </>
      )}
    </section>
  );
}
