import { useEffect, useState } from "react";
import { checkChoice, getQuiz, submitAttempt, ApiError } from "../api.js";

// initialAnswers: a saved draft to pick up from. onAnswersChange is told each
// time an answer is chosen, so the caller can save it.
export default function Quiz({
  scenarioId, token, initialAnswers = {}, onAnswersChange, saveNote,
  onDone, onCancel, onExpired,
}) {
  const [quiz, setQuiz] = useState(null);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState(initialAnswers); // { q1: "B", ... }
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  // Scene questions: which ones the learner has worked through, and what the coaching said.
  const [solved, setSolved] = useState(() => new Set(Object.keys(initialAnswers)));
  const [feedback, setFeedback] = useState({}); // { q1: { correct, message } }
  const [seen, setSeen] = useState(() => new Set()); // clues looked at, as "q1:clue-1"
  const [openClue, setOpenClue] = useState(null); // the clue text on show

  useEffect(() => {
    let cancelled = false;
    getQuiz(scenarioId, token)
      .then((data) => {
        if (cancelled) return;
        setQuiz(data);
        // Resume at the first question without a saved answer.
        const firstOpen = data.questions.findIndex((q) => !(q.id in initialAnswers));
        setIndex(firstOpen === -1 ? data.questions.length - 1 : firstOpen);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) onExpired();
        else setError(err.message);
      });
    return () => { cancelled = true; };
    // initialAnswers is only read when the quiz first loads.
  }, [scenarioId, token, onExpired]);

  if (error) {
    return (
      <main className="card">
        <p role="alert" className="error">{error}</p>
        <button type="button" onClick={onCancel}>Back</button>
      </main>
    );
  }
  if (!quiz) return <main className="card"><p>Loading quiz...</p></main>;

  const question = quiz.questions[index];
  const isLast = index === quiz.questions.length - 1;
  const chosen = answers[question.id];

  function choose(questionId, letter) {
    const next = { ...answers, [questionId]: letter };
    setAnswers(next);
    onAnswersChange?.(next);
  }

  // A scene question tells the learner at once whether a choice is right. Only the FIRST
  // choice is kept as their answer; choosing again just lets them work out the right one.
  async function pick(letter) {
    if (!(question.id in answers)) choose(question.id, letter);
    setBusy(true);
    setError("");
    try {
      const result = await checkChoice(scenarioId, question.id, letter, token);
      setFeedback((f) => ({ ...f, [question.id]: result }));
      if (result.correct) setSolved((s) => new Set(s).add(question.id));
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) onExpired();
      else setError(err.message);
    }
    setBusy(false);
  }

  // Looking at a clue is only context. It is never an answer and is not saved.
  function look(clue) {
    setSeen((s) => new Set(s).add(`${question.id}:${clue.id}`));
    setOpenClue({ questionId: question.id, label: clue.label, text: clue.text });
  }
  const looked = (q) => (q.clues ?? []).filter((c) => seen.has(`${q.id}:${c.id}`)).length;

  const scene = question.instant_feedback;
  const canMove = Boolean(chosen) && (!scene || solved.has(question.id));
  const note = feedback[question.id];

  async function handleSubmit() {
    setBusy(true);
    setError("");
    try {
      const result = await submitAttempt(scenarioId, answers, token);
      onDone(result);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) onExpired();
      else setError(err.message);
      setBusy(false);
    }
  }

  return (
    <main className="card">
      <p className="progress">Question {index + 1} of {quiz.questions.length}</p>
      {scene ? (
        <div role="group" aria-labelledby={`prompt-${question.id}`}>
          <p id={`prompt-${question.id}`} className="prompt">{question.prompt}</p>
          {question.image && (
            <div className="scene">
              <img src={question.image.src} alt={question.image.alt} />
              {/* Markers are a shortcut for mouse and touch. The list below is the accessible way. */}
              {(question.clues ?? []).map((clue, n) => (
                <button key={clue.id} type="button" className="marker" tabIndex={-1} aria-hidden="true"
                  style={{ left: `${clue.x}%`, top: `${clue.y}%` }}
                  onClick={() => look(clue)}>{n + 1}</button>
              ))}
            </div>
          )}
          {question.clues?.length > 0 && (
            <div className="clues">
              <p className="note">Look around the room. Clues looked at: {looked(question)} of {question.clues.length}</p>
              <ul className="clue-list">
                {question.clues.map((clue) => (
                  <li key={clue.id}>
                    <button type="button" className="secondary small" onClick={() => look(clue)}>{clue.label}</button>
                  </li>
                ))}
              </ul>
              {openClue && openClue.questionId === question.id && (
                <p role="status" className="clue-text"><strong>{openClue.label}.</strong> {openClue.text}</p>
              )}
            </div>
          )}
          <div className="choices">
            {Object.entries(question.options).map(([letter, text]) => (
              <button key={letter} type="button" className="choice"
                disabled={busy || solved.has(question.id)}
                onClick={() => pick(letter)}>
                <strong>{letter}.</strong> {text}
              </button>
            ))}
          </div>
          {note && (
            <p role="status" className={note.correct ? "coach right" : "coach"}>
              <strong>{note.correct ? "That's right. " : "Not quite. "}</strong>{note.message}
            </p>
          )}
          {!note && solved.has(question.id) && (
            <p role="status" className="coach right">You already worked through this one.</p>
          )}
        </div>
      ) : (
        <fieldset>
          <legend>{question.prompt}</legend>
          {Object.entries(question.options).map(([letter, text]) => (
            <label key={letter} className={chosen === letter ? "option chosen" : "option"}>
              <input
                type="radio"
                name={question.id}
                checked={chosen === letter}
                onChange={() => choose(question.id, letter)}
              />
              <span><strong>{letter}.</strong> {text}</span>
            </label>
          ))}
        </fieldset>
      )}
      {error && <p role="alert" className="error">{error}</p>}
      {saveNote && <p className="note" role="status">{saveNote}</p>}
      <div className="nav">
        <button type="button" className="secondary" disabled={index === 0}
          onClick={() => setIndex(index - 1)}>Back</button>
        {isLast ? (
          <button type="button" className="primary" disabled={!canMove || busy}
            onClick={handleSubmit}>{busy ? "Submitting..." : "Submit"}</button>
        ) : (
          <button type="button" className="primary" disabled={!canMove}
            onClick={() => setIndex(index + 1)}>Next</button>
        )}
      </div>
      {onCancel && (
        <button type="button" className="secondary link" onClick={onCancel}>
          {onAnswersChange ? "Leave for now (your answers are kept)" : "Leave the quiz"}
        </button>
      )}
    </main>
  );
}
