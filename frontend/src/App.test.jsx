import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";

function mockFetch(handler) {
  globalThis.fetch = vi.fn(async (url, opts) => {
    const { status = 200, body = {} } = handler(url, opts);
    return { ok: status < 400, status, json: async () => body };
  });
}

beforeEach(() => sessionStorage.clear());
afterEach(() => vi.restoreAllMocks());

describe("login", () => {
  it("logs a caregiver in and loads the quiz with the token", async () => {
    mockFetch((url) =>
      url === "/login"
        ? { body: { access_token: "tok-1" } }
        : { body: { questions: [{}, {}, {}] } }
    );
    const user = userEvent.setup();
    render(<App />);

    await user.type(screen.getByLabelText("Employee number"), "DEMO-1");
    await user.type(screen.getByLabelText("Access code"), "654321");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText(/Loaded quiz with 3 questions/)).toBeInTheDocument();
    const quizCall = fetch.mock.calls.find(([u]) => u === "/scenarios/scenario-1/quiz");
    expect(quizCall[1].headers.Authorization).toBe("Bearer tok-1");
  });

  it("shows the server's error on a bad login", async () => {
    mockFetch(() => ({ status: 401, body: { detail: "Invalid credentials" } }));
    const user = userEvent.setup();
    render(<App />);

    await user.type(screen.getByLabelText("Employee number"), "DEMO-1");
    await user.type(screen.getByLabelText("Access code"), "wrong");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid credentials");
  });

  it("uses the HR endpoint on the HR tab", async () => {
    mockFetch(() => ({ body: { access_token: "hr-tok" } }));
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole("tab", { name: "HR" }));
    await user.type(screen.getByLabelText("Username"), "hr-demo");
    await user.type(screen.getByLabelText("Password"), "password1");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => expect(screen.getByText("HR dashboard")).toBeInTheDocument());
    expect(fetch.mock.calls[0][0]).toBe("/hr/login");
  });

  it("signs out and returns to the login screen", async () => {
    mockFetch(() => ({ body: { access_token: "t", questions: [] } }));
    const user = userEvent.setup();
    render(<App />);
    await user.type(screen.getByLabelText("Employee number"), "DEMO-1");
    await user.type(screen.getByLabelText("Access code"), "654321");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await user.click(await screen.findByRole("button", { name: "Sign out" }));
    expect(screen.getByLabelText("Employee number")).toBeInTheDocument();
    expect(sessionStorage.getItem("jwr-session")).toBeNull();
  });
});
