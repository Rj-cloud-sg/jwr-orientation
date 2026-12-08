export default function Home({ session, onStart, onLogout }) {
  const isHr = session.role === "hr";
  return (
    <main className="card">
      <h1>{isHr ? "HR dashboard" : "Welcome"}</h1>
      <p>You are signed in as <strong>{session.role}</strong>.</p>
      {isHr ? (
        <p>The results table is coming soon.</p>
      ) : (
        <button type="button" className="primary" onClick={() => onStart("scenario-1")}>
          Start the quiz
        </button>
      )}
      <button type="button" className="secondary" onClick={onLogout}>Sign out</button>
    </main>
  );
}
