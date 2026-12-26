import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";

const ROWS = [
  { learner_id: 1, employee_number: "E-1", full_name: "Done Person", scenario_id: "scenario-1",
    attempts: 2, best_correct: 5, best_total: 5, latest_correct: 4, latest_total: 5,
    passed: true, perfect: true, last_attempt_at: "2026-12-08T01:16:42Z", started: true },
  { learner_id: 2, employee_number: "E-2", full_name: "New Person", scenario_id: "scenario-1",
    attempts: 0, best_correct: null, best_total: null, latest_correct: null, latest_total: null,
    passed: false, perfect: false, last_attempt_at: null, started: false },
];
const STATS = [
  { question_id: "q3", prompt: "Third?", answered: 4, missed: 3, miss_rate: 0.75 },
  { question_id: "q1", prompt: "First?", answered: 4, missed: 0, miss_rate: 0 },
];

let calls;
function backend(overrides = {}) {
  calls = [];
  globalThis.fetch = vi.fn(async (url, opts = {}) => {
    calls.push({ url, ...opts });
    const key = `${opts.method || "GET"} ${url}`;
    const handlers = {
      "POST /hr/login": () => ({ body: { access_token: "hr-tok" } }),
      "GET /hr/summary": () => ({ body: ROWS }),
      "GET /hr/flags": () => ({ body: [] }),
      "POST /hr/learners": () => ({ status: 201, body: { id: 3, employee_number: "E-3", full_name: "Third Person", access_code: "ABCD2345" } }),
      "POST /hr/learners/2/reset-code": () => ({ body: { id: 2, employee_number: "E-2", full_name: "New Person", access_code: "WXYZ6789" } }),
      "GET /hr/scenarios/scenario-1/question-stats": () => ({ body: STATS }),
      ...overrides,
    };
    const { status = 200, body = {} } = (handlers[key] || (() => ({ status: 404, body: {} })))();
    return { ok: status < 400, status, json: async () => body };
  });
}

async function openDashboard(user) {
  render(<App />);
  await user.click(screen.getByRole("tab", { name: "HR" }));
  await user.type(screen.getByLabelText("Username"), "hr-demo");
  await user.type(screen.getByLabelText("Password"), "pw");
  await user.click(screen.getByRole("button", { name: "Sign in" }));
  await screen.findByText("HR dashboard");
}

beforeEach(() => sessionStorage.clear());
afterEach(() => vi.restoreAllMocks());

describe("HR dashboard", () => {
  it("lists started and not-started people with their status", async () => {
    backend();
    const user = userEvent.setup();
    await openDashboard(user);
    const done = (await screen.findByText("Done Person")).closest("tr");
    expect(within(done).getByText("All passed")).toBeInTheDocument();
    expect(within(done).getByText("1 of 1")).toBeInTheDocument();
    const fresh = screen.getByText("New Person").closest("tr");
    expect(within(fresh).getByText("Not started")).toBeInTheDocument();
    expect(calls.find((c) => c.url === "/hr/summary").headers.Authorization).toBe("Bearer hr-tok");
  });

  it("shows one line per person and opens their quizzes", async () => {
    const second = { ...ROWS[1], learner_id: 1, employee_number: "E-1", full_name: "Done Person", scenario_id: "gift", title: "A gift" };
    backend({ "GET /hr/summary": () => ({ body: [ROWS[0], second, ROWS[1]] }) });
    const user = userEvent.setup();
    await openDashboard(user);
    const line = (await screen.findByText("Done Person")).closest("tr"); // found once, though they have two rows
    expect(within(line).getByText("1 of 2")).toBeInTheDocument();
    expect(within(line).getByText("In progress")).toBeInTheDocument();
    expect(screen.queryByText("A gift")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Quizzes for Done Person" }));
    const quiz = screen.getByText("scenario-1").closest("tr"); // no title: falls back to the id
    expect(within(quiz).getByText("Perfect")).toBeInTheDocument();
    expect(within(quiz).getByText("5/5")).toBeInTheDocument();
    expect(within(screen.getByText("A gift").closest("tr")).getByText("Not started")).toBeInTheDocument();
  });

  it("asks the server for one track and shows only what it returns", async () => {
    backend({ "GET /hr/summary?track=training": () => ({ body: [ROWS[0]] }) });
    const user = userEvent.setup();
    await openDashboard(user);
    expect(await screen.findByText("New Person")).toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText("Track"), "training");
    await vi.waitFor(() => expect(screen.queryByText("New Person")).not.toBeInTheDocument());
    expect(screen.getByText("Done Person")).toBeInTheDocument();
    expect(calls.some((c) => c.url === "/hr/summary?track=training")).toBe(true);

    await user.selectOptions(screen.getByLabelText("Track"), "");
    expect(await screen.findByText("New Person")).toBeInTheDocument(); // back to every track
  });

  it("lists who is waiting for review and approves one", async () => {
    let waiting = [{ learner_id: 1, employee_number: "E-1", full_name: "Done Person", acknowledged_at: "2026-12-21T15:00:00Z" }];
    backend({
      "GET /hr/signoffs": () => ({ body: waiting }),
      "POST /hr/learners/1/signoff/approve": () => { waiting = []; return { body: { state: "approved" } }; },
    });
    const user = userEvent.setup();
    await openDashboard(user);
    await user.click(screen.getByRole("tab", { name: "Reviews" }));
    expect(await screen.findByText("Done Person")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Approve Done Person" }));
    expect(await screen.findByText("No one is waiting for review.")).toBeInTheDocument();
    const post = calls.find((c) => c.url === "/hr/learners/1/signoff/approve");
    expect(post.method).toBe("POST");
    expect(post.headers.Authorization).toBe("Bearer hr-tok");
  });

  it("sends a waiting person for coaching", async () => {
    let waiting = [{ learner_id: 1, employee_number: "E-1", full_name: null, acknowledged_at: "2026-12-21T15:00:00Z" }];
    backend({
      "GET /hr/signoffs": () => ({ body: waiting }),
      "POST /hr/learners/1/signoff/coaching": () => { waiting = []; return { body: { state: "coaching" } }; },
    });
    const user = userEvent.setup();
    await openDashboard(user);
    await user.click(screen.getByRole("tab", { name: "Reviews" }));
    await user.click(await screen.findByRole("button", { name: "Send E-1 for coaching" })); // no name: uses the number
    const send = screen.getByRole("button", { name: "Send for coaching" });
    expect(send).toBeDisabled(); // a comment is required
    await user.type(screen.getByLabelText("What should E-1 practice?"), "Handoffs");
    await user.click(send);
    expect(await screen.findByText("No one is waiting for review.")).toBeInTheDocument();
    const post = calls.find((c) => c.url === "/hr/learners/1/signoff/coaching");
    expect(JSON.parse(post.body)).toEqual({ comment: "Handoffs" });
  });

  it("shows the server's message and refreshes when a review is refused", async () => {
    backend({
      "GET /hr/signoffs": () => ({ body: [{ learner_id: 1, employee_number: "E-1", full_name: "Done Person", acknowledged_at: "2026-12-21T15:00:00Z" }] }),
      "POST /hr/learners/1/signoff/approve": () => ({ status: 409, body: { detail: "This learner is not waiting for review." } }),
    });
    const user = userEvent.setup();
    await openDashboard(user);
    await user.click(screen.getByRole("tab", { name: "Reviews" }));
    await user.click(await screen.findByRole("button", { name: "Approve Done Person" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("This learner is not waiting for review.");
    expect(calls.filter((c) => c.url === "/hr/signoffs").length).toBe(2); // loaded again after the refusal
  });

  it("keeps Approve off until the person's safety flag is reviewed", async () => {
    let flags = [{ id: 7, learner_id: 1, employee_number: "E-1", full_name: "Done Person", description: "Missed a hazard.", created_at: "2026-12-26T15:00:00Z" }];
    backend({
      "GET /hr/signoffs": () => ({ body: [{ learner_id: 1, employee_number: "E-1", full_name: "Done Person", acknowledged_at: "2026-12-26T15:00:00Z" }] }),
      "GET /hr/flags": () => ({ body: flags }),
      "POST /hr/flags/7/review": () => { flags = []; return { status: 204 }; },
    });
    const user = userEvent.setup();
    await openDashboard(user);
    await user.click(screen.getByRole("tab", { name: "Reviews" }));
    expect(await screen.findByText("Missed a hazard.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Approve Done Person" })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: /Mark reviewed: Done Person/ }));
    expect(await screen.findByText("No safety flags to review.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Approve Done Person" })).toBeEnabled();
  });

  it("adds a person and shows the code once", async () => {
    backend();
    const user = userEvent.setup();
    await openDashboard(user);
    await user.click(screen.getByRole("tab", { name: "Add person" }));
    await user.type(screen.getByLabelText("Employee number"), "E-3");
    await user.type(screen.getByLabelText("Full name"), "Third Person");
    await user.click(screen.getByRole("button", { name: "Add person and make code" }));

    expect(await screen.findByLabelText("Access code")).toHaveTextContent("ABCD2345");
    const post = calls.find((c) => c.method === "POST" && c.url === "/hr/learners");
    expect(JSON.parse(post.body)).toEqual({ employee_number: "E-3", full_name: "Third Person" });

    await user.click(screen.getByRole("button", { name: "Done" }));
    expect(screen.queryByLabelText("Access code")).not.toBeInTheDocument();
  });

  it("rejects a bad employee number before sending anything", async () => {
    backend();
    const user = userEvent.setup();
    await openDashboard(user);
    await user.click(screen.getByRole("tab", { name: "Add person" }));
    await user.type(screen.getByLabelText("Employee number"), "has space");
    await user.type(screen.getByLabelText("Full name"), "Someone");
    await user.click(screen.getByRole("button", { name: "Add person and make code" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("letters, numbers and dashes");
    expect(calls.some((c) => c.url === "/hr/learners")).toBe(false);
  });

  it("shows the server's message for a duplicate employee number", async () => {
    backend({ "POST /hr/learners": () => ({ status: 409, body: { detail: "That employee number already exists" } }) });
    const user = userEvent.setup();
    await openDashboard(user);
    await user.click(screen.getByRole("tab", { name: "Add person" }));
    await user.type(screen.getByLabelText("Employee number"), "E-1");
    await user.type(screen.getByLabelText("Full name"), "Dup");
    await user.click(screen.getByRole("button", { name: "Add person and make code" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("already exists");
  });

  it("needs a second click to reset a code, then shows the new one", async () => {
    backend();
    const user = userEvent.setup();
    await openDashboard(user);
    const row = (await screen.findByText("New Person")).closest("tr");
    await user.click(within(row).getByRole("button", { name: "Reset code" }));
    expect(calls.some((c) => c.url.endsWith("/reset-code"))).toBe(false); // not yet
    await user.click(within(row).getByRole("button", { name: /Confirm reset/ }));
    expect(await screen.findByLabelText("Access code")).toHaveTextContent("WXYZ6789");
    expect(calls.some((c) => c.url === "/hr/learners/2/reset-code")).toBe(true);
  });

  it("shows the most-missed questions with percentages", async () => {
    backend();
    const user = userEvent.setup();
    await openDashboard(user);
    await screen.findByText("Done Person");
    await user.click(screen.getByRole("tab", { name: "Questions" }));
    expect(await screen.findByText("Missed by 3 of 4 (75%)")).toBeInTheDocument();
    const items = screen.getAllByRole("listitem");
    expect(items[0]).toHaveTextContent("Third?");
  });

  it("goes back to login when the token has expired", async () => {
    backend({ "GET /hr/summary": () => ({ status: 401, body: { detail: "Invalid or expired token" } }) });
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole("tab", { name: "HR" }));
    await user.type(screen.getByLabelText("Username"), "hr-demo");
    await user.type(screen.getByLabelText("Password"), "pw");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByLabelText("Employee number")).toBeInTheDocument(); // back on the login screen
  });
});
