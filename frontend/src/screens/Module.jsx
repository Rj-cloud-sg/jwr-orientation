import { useCallback, useEffect, useRef, useState } from "react";
import { getModule, getModuleProgress, getMyResults, completeItem, saveDraft, ApiError } from "../api.js";
import Quiz from "./Quiz.jsx";
import Results from "./Results.jsx";

const TYPE_NAMES = { lesson: "Reading", video: "Video", quiz: "Quiz" };

// One module: its items in order, and whichever item is open. The server
// decides what is done and what is locked; this screen only shows it.
export default function Module({ moduleId, startItemId, token, onHub, onExpired }) {
  const [module, setModule] = useState(null);
  const [progress, setProgress] = useState(null);
  const [scores, setScores] = useState({}); // scenario_id -> best/latest/badge row
  const [openId, setOpenId] = useState(startItemId ?? null);
  const [result, setResult] = useState(null); // last quiz result, shown until they move on
  const [quizKey, setQuizKey] = useState(0); // bump for a fresh quiz on "Try again"
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [draftNote, setDraftNote] = useState("");
  const saving = useRef(Promise.resolve()); // drafts are sent one at a time, in order

  const fail = useCallback((err) => {
    if (err instanceof ApiError && err.status === 401) onExpired();
    else setError(err.message);
  }, [onExpired]);

  const byScenario = (rows) => Object.fromEntries(rows.map((r) => [r.scenario_id, r]));

  const refreshProgress = useCallback(
    () => Promise.all([getModuleProgress(moduleId, token), getMyResults(token)])
      .then(([prog, rows]) => {
        setProgress(prog);
        setScores(byScenario(rows));
      })
      .catch(fail),
    [moduleId, token, fail]
  );

  useEffect(() => {
    let cancelled = false;
    Promise.all([getModule(moduleId, token), getModuleProgress(moduleId, token), getMyResults(token)])
      .then(([mod, prog, rows]) => {
        if (cancelled) return;
        setModule(mod);
        setProgress(prog);
        setScores(byScenario(rows));
      })
      .catch((err) => !cancelled && fail(err));
    return () => { cancelled = true; };
  }, [moduleId, token, fail]);

  if (error && !module) {
    return (
      <main className="card">
        <p role="alert" className="error">{error}</p>
        <button type="button" className="secondary" onClick={onHub}>Back to home</button>
      </main>
    );
  }
  if (!module || !progress) return <main className="card"><p>Loading...</p></main>;

  const statusOf = (itemId) => progress.items.find((i) => i.item_id === itemId);
  const index = module.items.findIndex((i) => i.id === openId);
  const item = index >= 0 ? module.items[index] : null;
  const status = item && statusOf(item.id);

  function backToList() {
    setOpenId(null);
    setResult(null);
    setError("");
    setDraftNote("");
  }

  async function markDone() {
    setBusy(true);
    setError("");
    try {
      const next = await completeItem(moduleId, item.id, token);
      setProgress(next);
      // Straight on to the next step, which has just unlocked.
      setOpenId(index + 1 < module.items.length ? module.items[index + 1].id : null);
    } catch (err) {
      fail(err);
    } finally {
      setBusy(false);
    }
  }

  // Keep the screen's copy of a quiz's saved draft in step with what was just sent
  // (or cleared), so leaving and reopening the quiz in the same visit resumes it.
  function setDraftLocally(itemId, draft) {
    setProgress((p) => ({
      ...p,
      items: p.items.map((i) => (i.item_id === itemId ? { ...i, draft } : i)),
    }));
  }

  function handleAnswersChange(answers) {
    const itemId = item.id;
    setDraftLocally(itemId, answers);
    saving.current = saving.current
      .then(() => saveDraft(moduleId, itemId, answers, token))
      .then(() => setDraftNote("Your answers are saved."))
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) onExpired();
        else setDraftNote("We couldn't save your answers just now. Keep going; we'll try again.");
      });
  }

  // ----- the list of items -----
  if (!item || !status) {
    return (
      <main className="card">
        <p className="progress">{progress.items_done} of {progress.items_total} steps done</p>
        <h1>{module.title}</h1>
        {progress.complete && <p><span className="pill ok">Module complete</span></p>}
        <ol className="items">
          {module.items.map((it) => {
            const st = statusOf(it.id);
            const score = it.type === "quiz" && scores[it.scenario_id];
            return (
              <li key={it.id}>
                <button
                  type="button"
                  className={st.done ? "item done" : "item"}
                  disabled={st.locked}
                  onClick={() => setOpenId(it.id)}
                >
                  <span className="type">{TYPE_NAMES[it.type] ?? it.type}</span>
                  <span className="title">{it.title}</span>
                  <span className="state">
                    {st.locked ? "Locked" : st.done ? "Done" : st.draft ? "Answers saved" : "Ready"}
                  </span>
                </button>
                {score && score.started && (
                  <p className="note score">
                    Best score {score.best_correct}/{score.best_total} · latest {score.latest_correct}/{score.latest_total} · {score.attempts} {score.attempts === 1 ? "try" : "tries"}
                    {score.perfect && <span className="badge">Perfect Score!</span>}
                  </p>
                )}
              </li>
            );
          })}
        </ol>
        {module.items.some((it) => statusOf(it.id).locked) && (
          <p className="note">Steps unlock in order. Finish the earlier steps and chapters to open the next.</p>
        )}
        <button type="button" className="secondary" onClick={onHub}>Back to home</button>
      </main>
    );
  }

  // ----- a quiz result -----
  if (result) {
    return (
      <Results
        result={result}
        onRetry={() => { setResult(null); setQuizKey((k) => k + 1); }}
        onHome={backToList}
        homeLabel="Back to module"
      />
    );
  }

  // ----- a quiz -----
  if (item.type === "quiz") {
    return (
      <Quiz
        key={`${item.id}-${quizKey}`}
        scenarioId={item.scenario_id}
        token={token}
        initialAnswers={status.draft ?? {}}
        onAnswersChange={handleAnswersChange}
        saveNote={draftNote}
        onDone={(res) => {
          setResult(res);
          setDraftNote("");
          setDraftLocally(item.id, null); // submitting clears the saved draft on the server
          refreshProgress();
        }}
        onCancel={backToList}
        onExpired={onExpired}
      />
    );
  }

  // ----- a reading or a video -----
  return (
    <main className="card">
      <p className="progress">Step {index + 1} of {module.items.length} · {TYPE_NAMES[item.type] ?? item.type}</p>
      <h1>{item.title}</h1>

      {item.type === "lesson" && item.body?.map((para, i) => <p key={i} className="para">{para}</p>)}

      {item.type === "video" && (
        <>
          {item.src && (
            <video className="video" controls preload="metadata" src={item.src}>
              Your browser can't play this video. The transcript below has the same words.
            </video>
          )}
          {item.transcript && (
            <details open={!item.src}>
              <summary>Transcript</summary>
              <p>{item.transcript}</p>
            </details>
          )}
        </>
      )}

      {error && <p role="alert" className="error">{error}</p>}
      <div className="nav">
        <button type="button" className="secondary" onClick={backToList}>Back to module</button>
        {status.done ? (
          index + 1 < module.items.length ? (
            <button type="button" className="primary" onClick={() => setOpenId(module.items[index + 1].id)}>
              Next step
            </button>
          ) : (
            <button type="button" className="primary" onClick={backToList}>Finish</button>
          )
        ) : (
          <button type="button" className="primary" disabled={busy} onClick={markDone}>
            {busy ? "Saving..." : item.type === "video" ? "I've watched this" : "I've read this"}
          </button>
        )}
      </div>
    </main>
  );
}
