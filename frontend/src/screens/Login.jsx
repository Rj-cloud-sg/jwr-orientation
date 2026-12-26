import { useState } from "react";
import { loginLearner, loginHr } from "../api.js";

export default function Login({ onLoggedIn }) {
  const [role, setRole] = useState("learner");
  const [first, setFirst] = useState("");
  const [second, setSecond] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const isHr = role === "hr";

  function switchRole(next) {
    setRole(next);
    setFirst("");
    setSecond("");
    setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault(); // stop the browser's own form reload
    setBusy(true);
    setError("");
    try {
      const data = isHr
        ? await loginHr(first, second)
        : await loginLearner(first, second);
      onLoggedIn({ token: data.access_token, role });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page signin">
      <div className="signin-photo">
        <img src="/brand/welcome.jpg" alt="" />
        <p>Building better caregivers. Delivering better care.</p>
      </div>
      <div className="signin-form">
        <h1>JWR CARE Academy</h1>
        <div className="tabs" role="tablist">
          <button type="button" role="tab" aria-selected={!isHr}
            className={!isHr ? "tab active" : "tab"} onClick={() => switchRole("learner")}>
            Caregiver
          </button>
          <button type="button" role="tab" aria-selected={isHr}
            className={isHr ? "tab active" : "tab"} onClick={() => switchRole("hr")}>
            HR
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <label>
            {isHr ? "Username" : "Employee number"}
            <input value={first} onChange={(e) => setFirst(e.target.value)} autoComplete="username" />
          </label>
          <label>
            {isHr ? "Password" : "Access code"}
            <input type="password" value={second} onChange={(e) => setSecond(e.target.value)}
              autoComplete="current-password" />
          </label>
          {error && <p role="alert" className="error">{error}</p>}
          <button type="submit" className="primary" disabled={busy || !first || !second}>
            {busy ? "Signing in..." : "Sign in"}
          </button>
        </form>
      </div>
    </main>
  );
}
