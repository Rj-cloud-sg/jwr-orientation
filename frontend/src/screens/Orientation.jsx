import { TOPICS } from "../content/academy.js";
import { useLearnerProgress } from "../useLearnerProgress.js";

const TRACK_NAMES = { orientation: "Orientation", training: "Training" };

const SIGNOFF_LABELS = {
  ready: ["pill warn", "Ready for you"],
  waiting: ["pill warn", "Waiting for review"],
  coaching: ["pill warn", "Coaching"],
  approved: ["pill ok", "Approved"],
};

function moduleStatus(m) {
  if (m.complete) return ["pill ok", "Complete"];
  if (m.locked) return ["pill idle", "Locked"];
  return m.items_done === 0 ? ["pill idle", "Not started"] : ["pill warn", "In progress"];
}

// Orientation modules sit under topics; any other track is one plain list.
function groupsFor(track) {
  if (track.track !== "orientation") return [{ title: "", modules: track.modules }];
  return TOPICS
    .map(([title, from, to]) => ({ title, modules: track.modules.filter((m) => m.order >= from && m.order <= to) }))
    .filter((group) => group.modules.length > 0);
}

export default function Orientation({ token, onOpenModule, onNavigate, onExpired }) {
  const { progress, signoff, error } = useLearnerProgress(token, onExpired);
  const [signoffClass, signoffLabel] = SIGNOFF_LABELS[signoff?.state] ?? ["pill idle", "Locked"];

  return (
    <main className="page">
      <p className="eyebrow">Required course</p>
      <h1>JWR Employee Orientation</h1>
      <p className="note">Finish each module to open the next. Score at least 80% on each quiz, then complete your supervisor review.</p>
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

          {groupsFor(track).map((group) => (
            <div key={group.title}>
              {group.title && <h3 className="topic">{group.title}</h3>}
              <ul className="modules">
                {group.modules.map((m) => {
                  const [cls, label] = moduleStatus(m);
                  return (
                    <li key={m.module_id}>
                      <span className="number" aria-hidden="true">{m.order}</span>
                      <div className="grow">
                        <strong>{m.title}</strong>
                        <p className="note"><span className={cls}>{label}</span>{m.items_done} of {m.items_total} steps done</p>
                      </div>
                      <button type="button" className="small" disabled={m.locked} aria-label={`Open ${m.title}`}
                        onClick={() => onOpenModule(m.module_id)}>
                        Open
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}

          {track.track === "orientation" && signoff && (
            <ul className="modules">
              <li>
                <span className="number" aria-hidden="true">✓</span>
                <div className="grow">
                  <strong>Acknowledgment and supervisor review</strong>
                  <p className="note"><span className={signoffClass}>{signoffLabel}</span></p>
                </div>
                {signoff.state !== "not_ready" && (
                  <button type="button" className="small" onClick={() => onNavigate("hub")}>View</button>
                )}
              </li>
            </ul>
          )}
        </section>
      ))}
    </main>
  );
}
