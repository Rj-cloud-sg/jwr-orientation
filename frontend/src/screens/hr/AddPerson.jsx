import { useState } from "react";
import { addLearner, ApiError } from "../../api.js";

const EMPLOYEE_NUMBER = /^[A-Za-z0-9-]+$/;

export default function AddPerson({ token, onAdded, onExpired }) {
  const [employeeNumber, setEmployeeNumber] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const number = employeeNumber.trim();
    const name = fullName.trim();
    // Check the obvious things here for a friendly message; the server checks again.
    if (!EMPLOYEE_NUMBER.test(number)) {
      setError("Employee number can only use letters, numbers and dashes.");
      return;
    }
    if (!name) {
      setError("Please enter the person's name.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const created = await addLearner(number, name, token);
      setEmployeeNumber("");
      setFullName("");
      onAdded(created);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) onExpired();
      else setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <h2>Add a person</h2>
      <label>
        Employee number
        <input value={employeeNumber} onChange={(e) => setEmployeeNumber(e.target.value)} />
      </label>
      <label>
        Full name
        <input value={fullName} onChange={(e) => setFullName(e.target.value)} />
      </label>
      {error && <p role="alert" className="error">{error}</p>}
      <button type="submit" className="primary" disabled={busy}>
        {busy ? "Adding..." : "Add person and make code"}
      </button>
    </form>
  );
}
