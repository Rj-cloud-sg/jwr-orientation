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

const MODULE = {
  id: "orientation-1", track: "orientation", title: "Welcome", order: 1,
  items: [
    { id: "welcome", type: "lesson", title: "About us", body: ["Para one.", "Para two."] },
    { id: "intro-video", type: "video", title: "Video", src: "/media/sample.mp4", transcript: "Spoken words." },
    { id: "check", type: "quiz", title: "Check", scenario_id: "scenario-1" },
  ],
};

// Module progress as the server reports it: `done` lists finished item ids,
// and everything after the first unfinished item is locked.
function moduleProgress(done, draft = null) {
  let open = true;
  const items = MODULE.items.map((it) => {
    const st = { item_id: it.id, type: it.type, title: it.title, done: done.includes(it.id), locked: !open, draft: null };
    if (it.type === "quiz") st.draft = draft;
    if (!st.done) open = false;
    return st;
  });
  const quizPassed = done.includes("check") ? 1 : 0;
  return {
    module_id: "orientation-1", track: "orientation", title: "Welcome", order: 1,
    items_done: done.length, items_total: 3, quizzes_passed: quizPassed, quizzes_total: 1,
    complete: done.length === 3, items,
  };
}

function progressFor(done) {
  const { items, ...mod } = moduleProgress(done);
  const next = items.find((i) => !i.done);
  return {
    tracks: [{ track: "orientation", quizzes_passed: mod.quizzes_passed, quizzes_total: 1, percent: mod.quizzes_passed * 100, modules: [mod] }],
    resume: next ? { module_id: "orientation-1", item_id: next.item_id } : null,
  };
}
const PROGRESS = progressFor([]);

// What GET /me/signoff returns; a test changes it to try another sign-off state.
let signoff = { state: "not_ready", can_acknowledge: false };

function mockFetch(handler) {
  globalThis.fetch = vi.fn(async (url, opts) => {
    const asked = url === "/me/signoff" && (opts?.method ?? "GET") === "GET" ? { body: signoff } : handler(url, opts);
    const { status = 200, body = {} } = asked;
    return { ok: status < 400, status, json: async () => body };
  });
}

async function logIn(user) {
  await user.type(screen.getByLabelText("Employee number"), "DEMO-1");
  await user.type(screen.getByLabelText("Access code"), "654321");
  await user.click(screen.getByRole("button", { name: "Sign in" }));
}

beforeEach(() => {
  sessionStorage.clear();
  signoff = { state: "not_ready", can_acknowledge: false };
});
afterEach(() => vi.restoreAllMocks());

describe("login", () => {
  it("logs a caregiver in and shows where to continue", async () => {
    mockFetch((url) => (url === "/me/progress" ? { body: PROGRESS } : { body: { access_token: "tok-1" } }));
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    expect(await screen.findByRole("button", { name: "Continue: Welcome" })).toBeInTheDocument();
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
    mockFetch((url) => (url === "/me/progress" ? { body: PROGRESS } : { body: { access_token: "t" } }));
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Sign out" }));
    expect(screen.getByLabelText("Employee number")).toBeInTheDocument();
    expect(sessionStorage.getItem("jwr-session")).toBeNull();
  });
});

describe("hub", () => {
  it("shows a progress bar per track and the modules", async () => {
    mockFetch((url) => (url === "/me/progress" ? { body: progressFor(["welcome"]) } : { body: { access_token: "tok-1" } }));
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Orientation" }));
    const bar = await screen.findByRole("progressbar", { name: "Orientation" });
    expect(bar).toHaveAttribute("aria-valuenow", "0");
    expect(screen.getByText(/0 of 1 quizzes passed/)).toBeInTheDocument();
    expect(screen.getByText("In progress")).toBeInTheDocument();
    expect(screen.getByText(/1 of 3 steps done/)).toBeInTheDocument();
    const call = fetch.mock.calls.find(([u]) => u === "/me/progress");
    expect(call[1].headers.Authorization).toBe("Bearer tok-1");
  });

  it("says when everything is finished", async () => {
    signoff = { state: "approved", can_acknowledge: false };
    mockFetch((url) => (url === "/me/progress" ? { body: progressFor(["welcome", "intro-video", "check"]) } : { body: { access_token: "t" } }));
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    expect(await screen.findByText("All done")).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "100");
    expect(screen.queryByRole("button", { name: /Continue/ })).not.toBeInTheDocument();
  });
});

describe("orientation sign-off", () => {
  const FINISHED = progressFor(["welcome", "intro-video", "check"]);
  const handler = (url, opts = {}) => {
    if (url === "/me/progress") return { body: FINISHED };
    if (url === "/me/signoff/acknowledge" && opts.method === "POST") {
      return { body: { state: "waiting", can_acknowledge: false } };
    }
    return { body: { access_token: "tok-1" } };
  };

  it("shows nothing about sign-off until orientation is finished", async () => {
    mockFetch(handler);
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await screen.findByRole("progressbar");
    expect(screen.queryByText("Orientation sign-off")).not.toBeInTheDocument();
  });

  it("lets a finished learner acknowledge, then shows that the review is pending", async () => {
    signoff = { state: "ready", can_acknowledge: true };
    mockFetch(handler);
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    const button = await screen.findByRole("button", { name: "Acknowledge" });
    expect(button).toBeDisabled(); // not until the box is ticked
    await user.click(screen.getByLabelText(/I have finished orientation/));
    await user.click(button);
    expect(await screen.findByText("Waiting for review")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Acknowledge" })).not.toBeInTheDocument();
    expect(screen.queryByText("All done")).not.toBeInTheDocument();
    const post = fetch.mock.calls.find(([u]) => u === "/me/signoff/acknowledge");
    expect(post[1].method).toBe("POST");
    expect(post[1].headers.Authorization).toBe("Bearer tok-1");
  });

  it("asks for a fresh acknowledgment after coaching", async () => {
    signoff = { state: "coaching", can_acknowledge: true, comment: "Practice handoffs", safety_flags: ["Missed a hazard."] };
    mockFetch(handler);
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    expect(await screen.findByText(/asked for more coaching/)).toBeInTheDocument();
    expect(screen.getByText("Practice handoffs", { exact: false })).toBeInTheDocument();
    expect(screen.getByText("Missed a hazard.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Acknowledge" })).toBeInTheDocument();
  });

  it("shows the server's message when the acknowledgment is refused", async () => {
    signoff = { state: "ready", can_acknowledge: true };
    mockFetch((url, opts) =>
      url === "/me/signoff/acknowledge"
        ? { status: 409, body: { detail: "There is nothing to acknowledge right now." } }
        : handler(url, opts));
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByLabelText(/I have finished orientation/));
    await user.click(screen.getByRole("button", { name: "Acknowledge" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("There is nothing to acknowledge right now.");
  });

  it("says training is open once the supervisor approved", async () => {
    signoff = { state: "approved", can_acknowledge: false };
    mockFetch(handler);
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    expect(await screen.findByText(/Training is now open/)).toBeInTheDocument();
    expect(screen.getByText("All done")).toBeInTheDocument();
  });
});

// A small fake of the server for walking through a module.
function moduleBackend({ done = [], draft = null, results = NOT_STARTED, result } = {}) {
  const state = { done: [...done], draft };
  return {
    state,
    handler(url, opts = {}) {
      const method = opts.method ?? "GET";
      if (url === "/login") return { body: { access_token: "tok-1" } };
      if (url === "/me/progress") return { body: progressFor(state.done) };
      if (url === "/modules/orientation-1") return { body: MODULE };
      if (url === "/me/modules/orientation-1/progress") return { body: moduleProgress(state.done, state.draft) };
      if (url === "/me/results") return { body: results };
      const complete = url.match(/^\/me\/modules\/orientation-1\/items\/(.+)\/complete$/);
      if (complete && method === "POST") {
        state.done.push(complete[1]);
        return { body: moduleProgress(state.done, state.draft) };
      }
      if (url === "/me/modules/orientation-1/items/check/draft" && method === "PUT") {
        state.draft = JSON.parse(opts.body).answers;
        return { status: 204 };
      }
      if (url === "/scenarios/scenario-1/quiz") return { body: QUIZ };
      if (url === "/attempts") {
        if (result.passed) state.done.push("check");
        state.draft = null;
        return { body: result };
      }
      return { status: 404, body: {} };
    },
  };
}

describe("module", () => {
  it("reads, watches, then unlocks the quiz", async () => {
    const backend = moduleBackend();
    mockFetch(backend.handler);
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Continue: Welcome" }));

    // Continue opens the resume item directly.
    expect(await screen.findByRole("heading", { name: "About us" })).toBeInTheDocument();
    expect(screen.getByText("Para two.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "I've read this" }));

    // On to the video, which has its transcript.
    expect(await screen.findByRole("heading", { name: "Video" })).toBeInTheDocument();
    expect(screen.getByText("Spoken words.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "I've watched this" }));

    expect(backend.state.done).toEqual(["welcome", "intro-video"]);
    const post = fetch.mock.calls.find(([u]) => u.endsWith("/items/welcome/complete"));
    expect(post[1].method).toBe("POST");
    expect(post[1].headers.Authorization).toBe("Bearer tok-1");

    // Then the quiz opens.
    expect(await screen.findByText("Question 1 of 2")).toBeInTheDocument();
  });

  it("shows locked steps as disabled", async () => {
    mockFetch(moduleBackend().handler);
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Orientation" }));
    await user.click(await screen.findByRole("button", { name: "Open Welcome" }));
    expect(await screen.findByRole("button", { name: /About us/ })).toBeEnabled();
    expect(screen.getByRole("button", { name: /Video/ })).toBeDisabled();
    expect(screen.getByRole("button", { name: /Check/ })).toBeDisabled();
    expect(screen.getByText(/Steps unlock in order/)).toBeInTheDocument();
  });

  it("keeps the best score and badge on the quiz step", async () => {
    mockFetch(moduleBackend({ done: ["welcome", "intro-video", "check"], results: STARTED }).handler);
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Orientation" }));
    await user.click(await screen.findByRole("button", { name: "Open Welcome" }));
    expect(await screen.findByText(/Best score 5\/5 · latest 3\/5 · 3 tries/)).toBeInTheDocument();
    expect(screen.getByText("Perfect Score!")).toBeInTheDocument();
    expect(screen.getByText("Module complete")).toBeInTheDocument();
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

  it("saves each answer as a draft, submits, and shows the review", async () => {
    const backend = moduleBackend({ done: ["welcome", "intro-video"], result: RESULT });
    mockFetch(backend.handler);
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Continue: Welcome" }));

    const next = await screen.findByRole("button", { name: "Next" });
    expect(next).toBeDisabled(); // nothing chosen yet
    await user.click(screen.getByLabelText(/b1/));
    expect(await screen.findByText("Your answers are saved.")).toBeInTheDocument();
    expect(backend.state.draft).toEqual({ q1: "B" });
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

    // Not passed: the quiz step is still not done, and "Try again" starts fresh.
    await user.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("Question 1 of 2")).toBeInTheDocument();
    expect(screen.getByLabelText(/b1/)).not.toBeChecked();
  });

  it("picks up a saved draft at the first unanswered question", async () => {
    mockFetch(moduleBackend({ done: ["welcome", "intro-video"], draft: { q1: "B" } }).handler);
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Orientation" }));
    await user.click(await screen.findByRole("button", { name: "Open Welcome" }));
    await user.click(await screen.findByRole("button", { name: /Check.*Answers saved/ }));

    expect(await screen.findByText("Question 2 of 2")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Back" }));
    expect(screen.getByLabelText(/b1/)).toBeChecked();
  });

  it("goes back to login if the token has expired", async () => {
    mockFetch((url) => {
      if (url === "/login") return { body: { access_token: "old" } };
      if (url === "/me/progress") return { body: PROGRESS };
      return { status: 401, body: { detail: "Invalid or expired token" } };
    });
    const user = userEvent.setup();
    render(<App />);
    await logIn(user);
    await user.click(await screen.findByRole("button", { name: "Continue: Welcome" }));
    expect(await screen.findByLabelText("Employee number")).toBeInTheDocument();
  });
});
