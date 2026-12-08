import { useState } from "react";

// Shows a freshly made access code. The server never stores the plain code,
// so this is the only time it can be seen.
export default function CodeReveal({ title, name, employeeNumber, code, onDismiss }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
    } catch {
      /* clipboard blocked: the code is on screen to read out or write down */
    }
  }

  return (
    <section className="reveal" role="status">
      <h2>{title}</h2>
      <p>{name} ({employeeNumber})</p>
      <p className="code" aria-label="Access code">{code}</p>
      <p>Hand this over now. It cannot be shown again.</p>
      <div className="nav">
        <button type="button" className="secondary" onClick={copy}>
          {copied ? "Copied" : "Copy code"}
        </button>
        <button type="button" className="primary" onClick={onDismiss}>Done</button>
      </div>
    </section>
  );
}
