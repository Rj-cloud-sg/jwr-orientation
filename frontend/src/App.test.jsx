import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";

const QUIZ = {
  scenario_id: "scenario-1",
  title: "T",
  questions: [
    { id: "q1", prompt: "First?", options: { A: "a1", B: "b1" } },
    { id: "q2", prompt: "Second?", options: { A: "a2", B: "b2" } },
  ],
};

const NOT_STARTED = [{
  learner_id: 1, employee_number: "E-1", full_name: "N", scenario_id: "scenario-1", attempts: 0,
  best_correct: null, best_total: null, latest_correct: null, latest_total: null,
  passed: false, perfect: false, last_attempt_at: null, started: false,
}];
const STARTED = [{
  ...NOT_STARTED[0], attempts: 3, best_correct: 5, best_total: 5, latest_correct: 3, latest_total: 5,
  passed: true, perfect: true, last_attempt_at: "2026-12-08T01:16:42Z", started: true,
}];

function mockFetch(handler) {
  globalThis.fetch = vi.fn(async (url, opts) => {
    const { status = 200, body = {} } = handler(url, opts);
    return { ok: status < 400, status, json: async () => body };
  });
}

async function logIn(user) {
  await user.type(screen.getByLabelText("Employee number"), "DEMO-1");
  await user.type(screen.getByLabelText("Access code"), "654321");
  await user.click(screen.getByRole("button", { name: "Sign in" }));
}

beforeEach(() => sessionStorage.clear());
afterEach(() => vi.restoreAllMocks());

describe("login", () => {
  it("logs a caregiver in and shows the start button", async () => {
    mockFetch((url) => (url === "/me/results" ? { body: NOT_STARTED } : { body: { access_token: "tok-1" } }));
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    expect(await screen.findByRole("button", { name: "Start the quiz" })).toBeInTheDocument();
  });

  it("shows the server's error on a bad login", async () => {
    mockFetch(() => ({ status: 401, body: { detail: "Invalid credentials" } }));
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid credentials");
  });

  it("uses the HR endpoint on the HR tab", async () => {
    mockFetch((url) => (url === "/hr/summary" ? { body: [] } : { body: { access_token: "hr-tok" } }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole("tab", { name: "HR" }));
    await user.type(screen.getByLabelText("Username"), "hr-demo");
    await user.type(screen.getByLabelText("Password"), "password1");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("HR dashboard")).toBeInTheDocument();
    expect(fetch.mock.calls[0][0]).toBe("/hr/login");
  });

  it("signs out and returns to the login screen", async () => {
    mockFetch((url) => (url === "/me/results" ? { body: NOT_STARTED } : { body: { access_token: "t" } }));
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Sign out" }));
    expect(screen.getByLabelText("Employee number")).toBeInTheDocument();
    expect(sessionStorage.getItem("jwr-session")).toBeNull();
  });
});

describe("my results", () => {
  it("shows best, latest, tries and the badge for a learner who has tried", async () => {
    mockFetch((url) => (url === "/me/results" ? { body: STARTED } : { body: { access_token: "tok-1" } }));
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    expect(await screen.findByText("Perfect Score!")).toBeInTheDocument();
    expect(screen.getByText("Passed")).toBeInTheDocument();
    expect(screen.getByText("5/5")).toBeInTheDocument(); // best
    expect(screen.getByText("3/5")).toBeInTheDocument(); // latest: lower, but best is kept
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
    const call = fetch.mock.calls.find(([u]) => u === "/me/results");
    expect(call[1].headers.Authorization).toBe("Bearer tok-1");
  });

  it("invites a new learner to start", async () => {
    mockFetch((url) => (url === "/me/results" ? { body: NOT_STARTED } : { body: { access_token: "t" } }));
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    expect(await screen.findByText(/haven't tried this one yet/)).toBeInTheDocument();
  });
});

describe("quiz", () => {
  const RESULT = {
    attempt_id: 1, correct: 1, total: 2, missed: ["q2"], passed: false, perfect: false,
    review: [{
      question_id: "q2", prompt: "Second?", your_answer: "A", your_answer_text: "a2",
      correct_answer: "B", correct_answer_text: "b2", explanation: "Because.",
    }],
  };

  function quizBackend(url) {
    if (url === "/login") return { body: { access_token: "tok-1" } };
    if (url === "/me/results") return { body: NOT_STARTED };
    if (url === "/scenarios/scenario-1/quiz") return { body: QUIZ };
    if (url === "/attempts") return { body: RESULT };
    return { status: 404, body: {} };
  }

  it("walks through questions, submits answers, and shows the review", async () => {
    mockFetch(quizBackend);
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Start the quiz" }));

    const next = await screen.findByRole("button", { name: "Next" });
    expect(next).toBeDisabled(); // nothing chosen yet
    await user.click(screen.getByLabelText(/b1/));
    await user.click(next);
    await user.click(screen.getByLabelText(/a2/));
    await user.click(screen.getByRole("button", { name: "Submit" }));

    expect(await screen.findByText("1 of 2 correct")).toBeInTheDocument();
    expect(screen.getByText("Because.")).toBeInTheDocument();

    const post = fetch.mock.calls.find(([u]) => u === "/attempts");
    expect(JSON.parse(post[1].body)).toEqual({
      scenario_id: "scenario-1",
      answers: { q1: "B", q2: "A" },
    });
    expect(post[1].headers.Authorization).toBe("Bearer tok-1");
  });

  it("goes back to login if the token has expired", async () => {
    mockFetch((url) => {
      if (url === "/login") return { body: { access_token: "old" } };
      if (url === "/me/results") return { body: NOT_STARTED };
      return { status: 401, body: { detail: "Invalid or expired token" } };
    });
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Start the quiz" }));
    expect(await screen.findByLabelText("Employee number")).toBeInTheDocument();
  });
});
