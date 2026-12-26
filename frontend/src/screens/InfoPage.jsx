import { PAGES } from "../content/academy.js";

// Draws any information page from the PAGES list. Adding a page means adding content, not code.
export default function InfoPage({ page }) {
  const { title, intro, sections } = PAGES[page];
  return (
    <main className="page">
      <p className="eyebrow">JWR CARE Academy</p>
      <h1>{title}</h1>
      <p className="note">{intro}</p>
      {sections.map((s) => (
        <section key={s.title} className="panel">
          <h2>{s.title}</h2>
          {s.pill && <span className="pill warn">{s.pill}</span>}
          {s.text && <p>{s.text}</p>}
          {s.items && <ul>{s.items.map((item) => <li key={item}>{item}</li>)}</ul>}
          {s.link && <p><a href={s.link[0]} target="_blank" rel="noreferrer">{s.link[1]}</a></p>}
        </section>
      ))}
    </main>
  );
}
