import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import Module from "./screens/Module.jsx";

// A small stateful fake of the server: it remembers the saved draft, like the real one.
function fakeServer() {
  const state = { draft: null };
  globalThis.fetch = vi.fn(async (url, opts = {}) => {
    const json = (body, status = 200) => ({ ok: status < 400, status, json: async () => body });
    if (url === "/modules/m1") {
      return json({ id: "m1", track: "orientation", title: "M1", order: 1,
        items: [{ id: "check", type: "quiz", title: "Check", scenario_id: "s1" }] });
    }
    if (url === "/me/modules/m1/progress") {
      return json({ module_id: "m1", track: "orientation", title: "M1", order: 1, items_done: 0, items_total: 1,
        quizzes_passed: 0, quizzes_total: 1, complete: false,
        items: [{ item_id: "check", type: "quiz", title: "Check", done: false, locked: false, draft: state.draft }] });
    }
    if (url === "/me/results") return json([]);
    if (url === "/scenarios/s1/quiz") {
      return json({ scenario_id: "s1", title: "T", questions: [
        { id: "q1", prompt: "First?", options: { A: "a1", B: "b1" } },
        { id: "q2", prompt: "Second?", options: { A: "a2", B: "b2" } } ] });
    }
    if (url === "/me/modules/m1/items/check/draft" && opts.method === "PUT") {
      state.draft = JSON.parse(opts.body).answers;
      return { ok: true, status: 204, json: async () => { throw new Error("no body"); } };
    }
    if (url === "/attempts" && opts.method === "POST") {
      state.draft = null; // like the real server: submitting clears the draft
      return json({ attempt_id: 1, correct: 1, total: 2, missed: ["q2"], passed: false, perfect: false, review: [] });
    }
    return json({ detail: "not found" }, 404);
  });
  return state;
}

afterEach(() => vi.restoreAllMocks());

describe("leaving a quiz and coming back in the same visit", () => {
  it("picks up the answers that were saved on the server", async () => {
    const server = fakeServer();
    const user = userEvent.setup();
    render(<Module moduleId="m1" startItemId={null} token="t" onHub={() => {}} onExpired={() => {}} />);

    await user.click(await screen.findByRole("button", { name: /Check/ }));
    await user.click(await screen.findByLabelText(/b1/));
    await vi.waitFor(() => expect(server.draft).toEqual({ q1: "B" }));
    await user.click(screen.getByRole("button", { name: /Leave for now/ }));

    await user.click(await screen.findByRole("button", { name: /Check/ }));
    await screen.findByText("Question 2 of 2"); // resumes at the first unanswered question
    await user.click(screen.getByRole("button", { name: "Back" }));
    expect(screen.getByLabelText(/b1/)).toBeChecked();
  });

  it("starts a fresh quiz after submitting, not with the old answers", async () => {
    fakeServer();
    const user = userEvent.setup();
    render(<Module moduleId="m1" startItemId={null} token="t" onHub={() => {}} onExpired={() => {}} />);

    await user.click(await screen.findByRole("button", { name: /Check/ }));
    await user.click(await screen.findByLabelText(/b1/));
    await user.click(screen.getByRole("button", { name: "Next" }));
    await user.click(screen.getByLabelText(/a2/));
    await user.click(screen.getByRole("button", { name: "Submit" }));
    await user.click(await screen.findByRole("button", { name: "Try again" }));

    await screen.findByText("Question 1 of 2");
    expect(screen.getByLabelText(/b1/)).not.toBeChecked();
  });
});
