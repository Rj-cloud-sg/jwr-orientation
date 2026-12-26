import { useEffect, useState } from "react";
import { getProgress, getSignoff, ApiError } from "./api.js";

// The start page and the orientation page both need the learner's progress and sign-off,
// so loading them lives in one place.
export function useLearnerProgress(token, onExpired) {
  const [progress, setProgress] = useState(null);
  const [signoff, setSignoff] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false; // the learner may leave the page before the server answers
    Promise.all([getProgress(token), getSignoff(token)])
      .then(([nextProgress, nextSignoff]) => {
        if (cancelled) return;
        setProgress(nextProgress);
        setSignoff(nextSignoff);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) onExpired();
        else setError(err.message);
      });
    return () => { cancelled = true; };
  }, [token, onExpired]);

  return { progress, signoff, setSignoff, error };
}
