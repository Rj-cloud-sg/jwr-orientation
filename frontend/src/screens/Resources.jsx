import { CARE, PROMISE, QUICK_LINKS } from "../content/academy.js";

export function Resources({ onNavigate }) {
  return (
    <main className="page">
      <p className="eyebrow">JWR CARE Academy</p>
      <h1>JWR Resource Center</h1>
      <p className="note">Find guides, blank forms and policy references. Check with your supervisor for the approved procedures.</p>
      <div className="quick">
        <button type="button" onClick={() => onNavigate("care")}>CARE guide</button>
        {QUICK_LINKS.map(([page, label]) => (
          <button key={page} type="button" onClick={() => onNavigate(page)}>{label}</button>
        ))}
      </div>
    </main>
  );
}

export function CareGuide() {
  return (
    <main className="page">
      <p className="eyebrow">JWR Health Services</p>
      <h1>The JWR CARE standard</h1>
      <p className="note">Family, Trust and Care guide who we are. CARE describes how we put those values into practice.</p>
      <div className="care">
        {CARE.map((c) => (
          <section key={c.letter} className="panel">
            <span className="letter" aria-hidden="true">{c.letter}</span>
            <h2>{c.title}</h2>
            <p>{c.text}</p>
            <p className="note">{c.example}</p>
            <p><strong>{c.ask}</strong></p>
          </section>
        ))}
      </div>
      <section className="panel">
        <h2>Johnson with Riley · A family company</h2>
        <p>We are two families coming together as one. Our purpose is to provide consistent, person-centered care with patience, kindness, respect and attention to detail.</p>
        <p><strong>Family</strong> · Treat clients and coworkers with dignity, kindness and compassion.</p>
        <p><strong>Trust</strong> · Be honest, dependable, prepared and accountable.</p>
        <p><strong>Care</strong> · Understand individual client needs and provide thoughtful, person-centered assistance.</p>
      </section>
      <section className="promise"><h3>The JWR Promise</h3><p>{PROMISE}</p></section>
    </main>
  );
}
