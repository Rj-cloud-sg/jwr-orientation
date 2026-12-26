// The frame around every screen: logo, top menu, sign out and footer.
const LINKS = [
  ["hub", "Employee hub"],
  ["orientation", "Orientation"],
  ["progress", "My progress"],
  ["simulations", "Simulations"],
  ["resources", "Resources"],
];

// Which menu item is underlined for a page that is not in the menu itself.
const PARENT = {
  module: "orientation", care: "resources", policies: "resources",
  compliance: "resources", "in-service": "resources", videos: "resources",
};

// Without onNavigate (sign-in and HR screens) only the logo and footer show.
export default function Shell({ page, onNavigate, onLogout, children }) {
  const current = PARENT[page] ?? page;
  const logo = <img src="/brand/logo.png" alt="JWR Health Services" />;
  return (
    <>
      <header className="mast">
        <div className="mast-in">
          {onNavigate ? (
            <button type="button" className="brand" aria-label="JWR Health Services home" onClick={() => onNavigate("hub")}>{logo}</button>
          ) : (
            <div className="brand">{logo}</div>
          )}
          {onNavigate && (
            <>
              <nav aria-label="Main">
                {LINKS.map(([id, label]) => (
                  <button key={id} type="button" aria-current={current === id ? "page" : undefined} onClick={() => onNavigate(id)}>
                    {label}
                  </button>
                ))}
              </nav>
              <button type="button" className="signout" onClick={onLogout}>Sign out</button>
            </>
          )}
        </div>
      </header>
      {children}
      <footer className="foot">
        <span>JWR Health Services · Johnson with Riley</span>
        <span>Demo · Fictional people and AI-generated images</span>
      </footer>
    </>
  );
}
