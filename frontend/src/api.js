// All talking to FastAPI goes through here, so screens never build URLs or
// headers themselves.
export class ApiError extends Error {
  constructor(status, detail) {
    super(detail);
    this.status = status;
  }
}

async function request(path, { method = "GET", body, token } = {}) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(path, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!res.ok) {
    let detail = "Something went wrong";
    try {
      const data = await res.json();
      if (typeof data.detail === "string") detail = data.detail;
      else if (Array.isArray(data.detail)) detail = "Please check what you entered.";
    } catch {
      /* body was not JSON */
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return null; // e.g. saving a draft: nothing to read
  return res.json();
}

export const loginLearner = (employee_number, access_code) =>
  request("/login", { method: "POST", body: { employee_number, access_code } });

export const loginHr = (username, password) =>
  request("/hr/login", { method: "POST", body: { username, password } });

export const getQuiz = (scenarioId, token) =>
  request(`/scenarios/${scenarioId}/quiz`, { token });

export const checkChoice = (scenarioId, questionId, option, token) =>
  request(`/scenarios/${scenarioId}/questions/${questionId}/check`, {
    method: "POST",
    body: { option },
    token,
  });

export const submitAttempt = (scenarioId, answers, token) =>
  request("/attempts", {
    method: "POST",
    body: { scenario_id: scenarioId, answers },
    token,
  });

// track is "orientation", "training", or empty for everything. The server does the filtering.
export const getSummary = (token, track = "") =>
  request(track ? `/hr/summary?track=${encodeURIComponent(track)}` : "/hr/summary", { token });

export const addLearner = (employee_number, full_name, token) =>
  request("/hr/learners", { method: "POST", body: { employee_number, full_name }, token });

export const resetCode = (learnerId, token) =>
  request(`/hr/learners/${learnerId}/reset-code`, { method: "POST", token });

export const getQuestionStats = (scenarioId, token) =>
  request(`/hr/scenarios/${scenarioId}/question-stats`, { token });

export const getMyResults = (token) => request("/me/results", { token });

// Tracks, modules and saved progress
export const getProgress = (token) => request("/me/progress", { token });

export const getModule = (moduleId, token) => request(`/modules/${moduleId}`, { token });

export const getModuleProgress = (moduleId, token) =>
  request(`/me/modules/${moduleId}/progress`, { token });

export const completeItem = (moduleId, itemId, token) =>
  request(`/me/modules/${moduleId}/items/${itemId}/complete`, { method: "POST", token });

export const saveDraft = (moduleId, itemId, answers, token) =>
  request(`/me/modules/${moduleId}/items/${itemId}/draft`, { method: "PUT", body: { answers }, token });

// Orientation sign-off: the learner acknowledges, an HR user approves or sends for coaching
export const getSignoff = (token) => request("/me/signoff", { token });

export const acknowledgeOrientation = (token) =>
  request("/me/signoff/acknowledge", { method: "POST", token });

export const getWaitingSignoffs = (token) => request("/hr/signoffs", { token });

export const approveSignoff = (learnerId, token) =>
  request(`/hr/learners/${learnerId}/signoff/approve`, { method: "POST", token });

export const requestCoaching = (learnerId, comment, token) =>
  request(`/hr/learners/${learnerId}/signoff/coaching`, { method: "POST", body: { comment }, token });

// Safety flags: unsafe answers HR must review before approving
export const getOpenFlags = (token) => request("/hr/flags", { token });

export const reviewFlag = (flagId, token) =>
  request(`/hr/flags/${flagId}/review`, { method: "POST", token });
