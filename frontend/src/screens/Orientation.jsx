import { useLearnerProgress } from "../useLearnerProgress.js";

const TRACK_NAMES = { orientation: "Orientation", training: "Training" };

// Every chapter in order, one section per track.
export default function Orientation({ token, onOpenModule, onExpired }) {
  const { progress, error } = useLearnerProgress(token, onExpired);

  return (
    <main className="page">
      <p className="eyebrow">Required course</p>
      <h1>JWR Employee Orientation</h1>
      <p className="note">Finish each chapter to open the next. After the final assessment, acknowledge your orientation on the employee hub.</p>
      {error && <p role="alert" className="error">{error}</p>}
      {!progress && !error && <p>Loading your progress...</p>}

      {progress && progress.tracks.map((track) => (
        <section key={track.track} className="scenario">
          <h2 id={`track-${track.track}`}>{TRACK_NAMES[track.track] ?? track.track}</h2>
          <div className="bar" role="progressbar" aria-labelledby={`track-${track.track}`}
            aria-valuemin={0} aria-valuemax={100} aria-valuenow={track.percent}>
            <div style={{ width: `${track.percent}%` }} />
          </div>
          <p className="note">{track.percent}% · {track.quizzes_passed} of {track.quizzes_total} quizzes passed</p>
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
                <button type="button" className="small" aria-label={`Open ${m.title}`} onClick={() => onOpenModule(m.module_id)}>
                  Open
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </main>
  );
}
