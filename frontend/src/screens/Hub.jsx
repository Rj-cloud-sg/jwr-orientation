import { useEffect, useState } from "react";
import { getProgress, getSignoff, ApiError } from "../api.js";
import SignoffCard from "./SignoffCard.jsx";

const TRACK_NAMES = { orientation: "Orientation", training: "Training" };
export const trackName = (track) => TRACK_NAMES[track] ?? track;

// The learner's start page: one progress bar per track, where to pick up,
// and the modules in order.
export default function Hub({ token, onOpenModule, onLogout, onExpired }) {
  const [progress, setProgress] = useState(null);
  const [signoff, setSignoff] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    getProgress(token)
      .then((data) => !cancelled && setProgress(data))
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) onExpired();
        else setError(err.message);
      });
    return () => { cancelled = true; };
  }, [token, onExpired]);

  useEffect(() => {
    let cancelled = false;
    getSignoff(token)
      .then((data) => !cancelled && setSignoff(data))
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) onExpired();
        else setError(err.message);
      });
    return () => { cancelled = true; };
  }, [token, onExpired]);

  const modules = progress ? progress.tracks.flatMap((t) => t.modules) : [];
  const resumeModule = progress?.resume && modules.find((m) => m.module_id === progress.resume.module_id);

  return (
    <main className="card">
      <h1>Welcome</h1>
      {error && <p role="alert" className="error">{error}</p>}
      {!progress && !error && <p>Loading your progress...</p>}

      {progress && progress.tracks.length === 0 && <p>There is nothing assigned to you yet.</p>}

      {resumeModule && (
        <button
          type="button"
          className="primary continue"
          onClick={() => onOpenModule(progress.resume.module_id, progress.resume.item_id)}
        >
          Continue: {resumeModule.title}
        </button>
      )}
      {progress && progress.tracks.length > 0 && !progress.resume && signoff?.state === "approved" && (
        <p><span className="pill ok">All done</span> You have finished everything assigned to you.</p>
      )}

      {signoff && <SignoffCard token={token} signoff={signoff} onChanged={setSignoff} onExpired={onExpired} />}

      {progress && progress.tracks.map((track) => (
        <section key={track.track} className="scenario">
          <h2 id={`track-${track.track}`}>{trackName(track.track)}</h2>
          <div
            className="bar"
            role="progressbar"
            aria-labelledby={`track-${track.track}`}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={track.percent}
          >
            <div style={{ width: `${track.percent}%` }} />
          </div>
          <p className="note">
            {track.percent}% · {track.quizzes_passed} of {track.quizzes_total} quizzes passed
          </p>

          <ul className="modules">
            {track.modules.map((m) => (
              <li key={m.module_id}>
                <div>
                  <strong>{m.title}</strong>
                  <p className="note">
                    {m.complete ? (
                      <span className="pill ok">Complete</span>
                    ) : m.items_done === 0 ? (
                      <span className="pill idle">Not started</span>
                    ) : (
                      <span className="pill warn">In progress</span>
                    )}
                    {m.items_done} of {m.items_total} steps done
                  </p>
                </div>
                <button
                  type="button"
                  className="small"
                  aria-label={`Open ${m.title}`}
                  onClick={() => onOpenModule(m.module_id)}
                >
                  Open
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}

      <button type="button" className="secondary" onClick={onLogout}>Sign out</button>
    </main>
  );
}
