import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";
import { AREAS, PAGES, QUICK_LINKS } from "./content/academy.js";

const OWN_SCREENS = ["hub", "progress", "orientation", "resources", "care"]; // pages with their own component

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

  it("groups modules by topic and will not open a locked one", async () => {
    const mod = (order, title, extra) => ({ module_id: `m${order}`, track: "orientation", title, order, items_done: 0,
      items_total: 2, quizzes_passed: 0, quizzes_total: 1, complete: false, locked: false, ...extra });
    globalThis.fetch = vi.fn(async (url) => ({ ok: true, status: 200, json: async () => url === "/me/signoff"
      ? { state: "not_ready", can_acknowledge: false }
      : { resume: null, tracks: [{ track: "orientation", percent: 0, quizzes_passed: 0, quizzes_total: 2,
          modules: [mod(1, "First"), mod(7, "Seventh", { locked: true })] }] } }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: "Orientation" }));
    expect(await screen.findByRole("heading", { name: "Working with clients" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Preparing for work" })).not.toBeInTheDocument(); // no modules in it
    expect(screen.getByRole("button", { name: "Open First" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Open Seventh" })).toBeDisabled();
  });

  it("shows my quiz history with titles and percentages", async () => {
    const base = { learner_id: 1, employee_number: "E", full_name: "Avery Sample", attempts: 2, best_correct: 4, best_total: 5,
      latest_correct: 2, latest_total: 5, passed: true, perfect: false, started: true, module_order: 9 };
    globalThis.fetch = vi.fn(async (url) => ({ ok: true, status: 200, json: async () =>
      url === "/me/results" ? [{ ...base, scenario_id: "gift", title: "A thank-you envelope" }]
        : url === "/me/signoff" ? { state: "not_ready" } : { tracks: [], resume: null } }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: "My progress" }));
    const row = (await screen.findByText("A thank-you envelope")).closest("tr");
    expect(row).toHaveTextContent("9A thank-you envelopePassed240%80%");
    expect(screen.getByText("1 of 1")).toBeInTheDocument();
  });

  it("hides the menu on the sign-in screen", () => {
    sessionStorage.clear();
    render(<App />);
    expect(screen.queryByRole("navigation")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Employee number")).toBeInTheDocument();
  });
});
