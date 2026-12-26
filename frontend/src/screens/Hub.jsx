import SignoffCard from "./SignoffCard.jsx";
import { AREAS, PROMISE, QUICK_LINKS } from "../content/academy.js";
import { useLearnerProgress } from "../useLearnerProgress.js";

// The learner's start page: where to pick up, the sign-off, and a card for each area.
export default function Hub({ token, onOpenModule, onNavigate, onExpired }) {
  const { progress, signoff, setSignoff, error } = useLearnerProgress(token, onExpired);

  const orientation = progress?.tracks.find((t) => t.track === "orientation");
  const modules = progress ? progress.tracks.flatMap((t) => t.modules) : [];
  const resume = progress?.resume;
  const resumeModule = resume && modules.find((m) => m.module_id === resume.module_id);
  const allDone = progress && modules.length > 0 && !resume && signoff?.state === "approved";

  function labelFor(area) {
    return area.page === "training" && signoff?.state === "approved" ? "Approved" : area.label;
  }

  return (
    <main className="page">
      <section className="cover">
        <img src="/brand/welcome.jpg" alt="" />
        <div className="cover-text">
          <p className="eyebrow">Employee learning center</p>
          <h1>JWR <em>CARE</em> Academy</h1>
          {!progress && !error && <p>Loading your progress...</p>}
          {progress && modules.length === 0 && <p>There is nothing assigned to you yet.</p>}
          {orientation && (
            <>
              <div className="bar" role="progressbar" aria-label="Orientation"
                aria-valuemin={0} aria-valuemax={100} aria-valuenow={orientation.percent}>
                <div style={{ width: `${orientation.percent}%` }} />
              </div>
              <p className="note">{orientation.quizzes_passed} of {orientation.quizzes_total} quizzes passed</p>
            </>
          )}
          {resumeModule && (
            <button type="button" className="gold" onClick={() => onOpenModule(resume.module_id, resume.item_id)}>
              Continue: {resumeModule.title}
            </button>
          )}
          {allDone && <p><span className="pill ok">All done</span> You have finished everything assigned to you.</p>}
        </div>
      </section>

      {error && <p role="alert" className="error">{error}</p>}
      {signoff && <SignoffCard token={token} signoff={signoff} onChanged={setSignoff} onExpired={onExpired} />}

      <h2>Learning center</h2>
      <div className="areas">
        {AREAS.map((area) => (
          <button key={area.page} type="button" className="area" onClick={() => onNavigate(area.page)}>
            {area.image && <img src={`/brand/${area.image}.jpg`} alt="" />}
            <span className="area-copy">
              {area.label && <span className="pill idle">{labelFor(area)}</span>}
              <strong>{area.title}</strong>
              {area.text}
            </span>
          </button>
        ))}
      </div>

      <h2>Updates and resources</h2>
      <div className="quick">
        {QUICK_LINKS.map(([page, label]) => (
          <button key={page} type="button" onClick={() => onNavigate(page)}>{label}</button>
        ))}
      </div>

      <section className="promise"><h3>The JWR Promise</h3><p>{PROMISE}</p></section>
    </main>
  );
}
