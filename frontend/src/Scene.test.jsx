import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import Quiz from "./screens/Quiz.jsx";

const QUIZ = {
  scenario_id: "s1", title: "T",
  questions: [
    { id: "q1", prompt: "What first?", options: { A: "Wrong one", B: "Right one", C: "Other wrong" },
      image: { src: "/media/room.svg", alt: "A kitchen" }, clues: [
        { id: "c1", x: 10, y: 20, label: "Pill bottle", text: "The name on the label is wrong." },
        { id: "c2", x: 50, y: 50, label: "Loose rug", text: "The rug could cause a fall." },
      ],
      instant_feedback: true },
    { id: "q2", prompt: "Plain?", options: { A: "a", B: "b" }, instant_feedback: false },
  ],
};

function fakeServer() {
  const calls = [];
  globalThis.fetch = vi.fn(async (url, opts = {}) => {
    const json = (body, status = 200) => ({ ok: status < 400, status, json: async () => body });
    if (url === "/scenarios/s1/quiz") return json(QUIZ);
    if (url === "/scenarios/s1/questions/q1/check") {
      const option = JSON.parse(opts.body).option;
      calls.push(option);
      return option === "B"
        ? json({ correct: true, message: "Because it is safe." })
        : json({ correct: false, message: "That skips a step." });
    }
    return json({ detail: "not found" }, 404);
  });
  return calls;
}

afterEach(() => vi.restoreAllMocks());

function open(extra = {}) {
  return render(<Quiz scenarioId="s1" token="t" onDone={() => {}} onExpired={() => {}} {...extra} />);
}

describe("scene questions", () => {
  it("shows the picture with its alt text and the choices", async () => {
    fakeServer();
    open();
    expect(await screen.findByAltText("A kitchen")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Right one/ })).toBeInTheDocument();
  });

  it("coaches on a wrong choice, lets the learner choose again, and only then moves on", async () => {
    const calls = fakeServer();
    const user = userEvent.setup();
    open();
    await user.click(await screen.findByRole("button", { name: /Wrong one/ }));
    expect(await screen.findByText(/That skips a step/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Next" })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: /Right one/ }));
    expect(await screen.findByText(/Because it is safe/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Next" })).toBeEnabled();
    expect(calls).toEqual(["A", "B"]);
  });

  it("keeps the FIRST choice as the answer, even after the right one is found", async () => {
    fakeServer();
    const saved = [];
    const user = userEvent.setup();
    open({ onAnswersChange: (a) => saved.push(a) });
    await user.click(await screen.findByRole("button", { name: /Wrong one/ }));
    await screen.findByText(/That skips a step/);
    await user.click(screen.getByRole("button", { name: /Right one/ }));
    await screen.findByText(/Because it is safe/);
    expect(saved).toEqual([{ q1: "A" }]); // one save, holding the first choice
  });

  it("shows what a clue says when it is chosen, and counts the clues looked at", async () => {
    const calls = fakeServer();
    const user = userEvent.setup();
    open();
    expect(await screen.findByText(/Clues looked at: 0 of 2/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Pill bottle" }));
    expect(screen.getByText(/The name on the label is wrong/)).toBeInTheDocument();
    expect(screen.getByText(/Clues looked at: 1 of 2/)).toBeInTheDocument();
    expect(calls).toEqual([]); // looking at a clue is not an answer
    expect(screen.getByRole("button", { name: "Next" })).toBeDisabled();
  });

  it("a plain question in the same quiz still works with radio buttons", async () => {
    fakeServer();
    const user = userEvent.setup();
    open();
    await user.click(await screen.findByRole("button", { name: /Right one/ }));
    await user.click(await screen.findByRole("button", { name: "Next" }));
    await user.click(screen.getByLabelText(/b$/));
    expect(screen.getByRole("button", { name: "Submit" })).toBeEnabled();
  });

  it("treats a question answered before leaving as worked through", async () => {
    fakeServer();
    open({ initialAnswers: { q1: "A" } });
    await screen.findByText("Question 2 of 2"); // resumes at the first unanswered question
  });
});
