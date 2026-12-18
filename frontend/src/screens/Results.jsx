export default function Results({ result, onRetry, onHome, homeLabel = "Home" }) {
  return (
    <main className="card">
      <h1>
        {result.correct} of {result.total} correct
      </h1>
      {result.perfect && <p className="badge">Perfect Score!</p>}
      <p>{result.passed ? "You passed." : "Not passed yet. You can try again as many times as you like."}</p>

      {result.review.length > 0 && (
        <>
          <h2>What you missed</h2>
          <ul className="review">
            {result.review.map((item) => (
              <li key={item.question_id}>
                <p><strong>{item.prompt}</strong></p>
                <p>Your answer: {item.your_answer}. {item.your_answer_text}</p>
                <p>Correct answer: {item.correct_answer}. {item.correct_answer_text}</p>
                <p className="why">{item.explanation}</p>
              </li>
            ))}
          </ul>
        </>
      )}
      <div className="nav">
        <button type="button" className="secondary" onClick={onHome}>{homeLabel}</button>
        <button type="button" className="primary" onClick={onRetry}>Try again</button>
      </div>
    </main>
  );
}
