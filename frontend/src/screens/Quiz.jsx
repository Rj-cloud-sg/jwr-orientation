import { useEffect, useState } from "react";
import { getQuiz, submitAttempt, ApiError } from "../api.js";

export default function Quiz({ scenarioId, token, onDone, onCancel, onExpired }) {
  const [quiz, setQuiz] = useState(null);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState({}); // { q1: "B", ... }
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getQuiz(scenarioId, token)
      .then((data) => !cancelled && setQuiz(data))
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) onExpired();
        else setError(err.message);
      });
    return () => { cancelled = true; };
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
      <fieldset>
        <legend>{question.prompt}</legend>
        {Object.entries(question.options).map(([letter, text]) => (
          <label key={letter} className={chosen === letter ? "option chosen" : "option"}>
            <input
              type="radio"
              name={question.id}
              checked={chosen === letter}
              onChange={() => setAnswers({ ...answers, [question.id]: letter })}
            />
            <span><strong>{letter}.</strong> {text}</span>
          </label>
        ))}
      </fieldset>
      {error && <p role="alert" className="error">{error}</p>}
      <div className="nav">
        <button type="button" className="secondary" disabled={index === 0}
          onClick={() => setIndex(index - 1)}>Back</button>
        {isLast ? (
          <button type="button" className="primary" disabled={!chosen || busy}
            onClick={handleSubmit}>{busy ? "Submitting..." : "Submit"}</button>
        ) : (
          <button type="button" className="primary" disabled={!chosen}
            onClick={() => setIndex(index + 1)}>Next</button>
        )}
      </div>
    </main>
  );
}
