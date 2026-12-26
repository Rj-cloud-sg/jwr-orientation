import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";
import { AREAS, PAGES, QUICK_LINKS } from "./content/academy.js";

const OWN_SCREENS = ["hub", "orientation", "resources", "care"]; // pages with their own component

beforeEach(() => {
  sessionStorage.setItem("jwr-session", JSON.stringify({ token: "t", role: "learner" }));
  globalThis.fetch = vi.fn(async (url) => ({
    ok: true, status: 200,
    json: async () => (url === "/me/signoff" ? { state: "not_ready", can_acknowledge: false } : { tracks: [], resume: null }),
  }));
});
afterEach(() => { vi.restoreAllMocks(); sessionStorage.clear(); });

describe("academy pages", () => {
  it("has a page behind every card and quick link", () => {
    const targets = [...AREAS.map((a) => a.page), ...QUICK_LINKS.map(([page]) => page)];
    for (const page of targets) expect(OWN_SCREENS.includes(page) || page in PAGES, page).toBe(true);
  });

  it("opens a card's page and marks unfinished parts as coming soon", async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: /Care simulations/ }));
    expect(screen.getByRole("heading", { name: "Tuesday with Alex" })).toBeInTheDocument();
    expect(screen.getAllByText("Coming soon")).toHaveLength(3);
    expect(screen.getByRole("button", { name: "Simulations" })).toHaveAttribute("aria-current", "page");
  });

  it("reaches the CARE guide from Resources", async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: "Resources" }));
    await user.click(screen.getByRole("button", { name: "CARE guide" }));
    expect(screen.getByRole("heading", { name: "Accountable" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Resources" })).toHaveAttribute("aria-current", "page");
  });

  it("hides the menu on the sign-in screen", () => {
    sessionStorage.clear();
    render(<App />);
    expect(screen.queryByRole("navigation")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Employee number")).toBeInTheDocument();
  });
});
