export default function Home({ onStart, onLogout }) {
  return (
    <main className="card">
      <h1>Welcome</h1>
      <p>Ready when you are. You can try as many times as you like.</p>
      <button type="button" className="primary" onClick={() => onStart("scenario-1")}>
        Start the quiz
      </button>
      <button type="button" className="secondary" onClick={onLogout}>Sign out</button>
    </main>
  );
}
