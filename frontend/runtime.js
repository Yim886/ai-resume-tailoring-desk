/*
 * runtime.js - connects the Resume Tailoring Desk page to our own backend.
 *
 * The page was first built to run on claude.ai, where it reached Claude through
 * `window.claude.use(name)`. This file provides the same interface, so the page
 * itself barely changes:
 *
 *   use("sample")    -> calls POST /api/generate on our FastAPI backend (streamed)
 *   use("downloads") -> saves files with a normal browser download
 *   anything else    -> null: the page falls back to saving data in this browser
 *                       (localStorage) and hides the job-board search tab
 */
(() => {
  "use strict";

  const ACCESS_KEY = "rtd.accessCode";

  function fail(code, message) {
    const err = new Error(message);
    err.code = code;
    return err;
  }

  /* Read the backend's NDJSON stream: one JSON event per line. */
  async function readEvents(res, onEvent) {
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let nl;
      while ((nl = buffer.indexOf("\n")) >= 0) {
        const line = buffer.slice(0, nl).trim();
        buffer = buffer.slice(nl + 1);
        if (line) onEvent(JSON.parse(line));
      }
    }
    if (buffer.trim()) onEvent(JSON.parse(buffer));
  }

  /*
   * sample(prompt, opts) -> { text, truncated, modelTierApplied }
   * opts: { modelTier: "quick" | "default" | "complex", signal, onText({ text }) }
   * Errors carry a `code` the page already understands:
   * cancelled, rate_limited, not_granted, plus network / server_error / refused.
   */
  async function sample(prompt, opts = {}) {
    const tier = opts.modelTier || "default";

    for (let attempt = 0; attempt < 3; attempt++) {
      const headers = { "Content-Type": "application/json" };
      const code = localStorage.getItem(ACCESS_KEY);
      if (code) headers["X-Access-Code"] = code;

      let res;
      try {
        res = await fetch("api/generate", {
          method: "POST",
          headers,
          body: JSON.stringify({ prompt, model_tier: tier }),
          signal: opts.signal,
        });
      } catch (e) {
        if (e?.name === "AbortError") throw fail("cancelled", "Stopped.");
        throw fail("network", "Couldn't reach the server. Check your connection and try again.");
      }

      // The deployment can require an access code so strangers can't spend the API credits.
      if (res.status === 401) {
        localStorage.removeItem(ACCESS_KEY);
        const entered = window.prompt(
          attempt === 0 ? "Enter the access code for this app." : "That code didn't work. Enter the access code again."
        );
        if (!entered) throw fail("not_granted", "An access code is needed to use the AI features.");
        localStorage.setItem(ACCESS_KEY, entered.trim());
        continue;
      }

      if (!res.ok) {
        let body = {};
        try { body = await res.json(); } catch { /* not JSON */ }
        const fallback = res.status === 429 ? "rate_limited" : "server_error";
        throw fail(body.code || fallback, body.message || `The server answered with an error (${res.status}).`);
      }

      let text = "";
      let done = null;
      try {
        await readEvents(res, (ev) => {
          if (ev.type === "delta") {
            text += ev.text;
            opts.onText?.({ text });
          } else if (ev.type === "done") {
            done = ev;
          } else if (ev.type === "error") {
            throw fail(ev.code || "server_error", ev.message || "The AI service returned an error.");
          }
        });
      } catch (e) {
        if (e?.name === "AbortError") throw fail("cancelled", "Stopped.");
        throw e?.code ? e : fail("network", "The connection dropped before the answer finished. Try again.");
      }
      if (!done) throw fail("network", "The connection dropped before the answer finished. Try again.");

      return { text, truncated: !!done.truncated, modelTierApplied: tier };
    }
    throw fail("not_granted", "The access code was not accepted.");
  }

  /* save({ filename, data }): data is a Blob (Word file) or a string (HTML). */
  const downloads = {
    async save({ filename, data }) {
      const blob = data instanceof Blob
        ? data
        : new Blob([data], { type: /\.html?$/i.test(filename) ? "text/html" : "application/octet-stream" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    },
  };

  window.claude = {
    async use(name) {
      if (name === "sample") return sample;
      if (name === "downloads") return downloads;
      return null;
    },
  };
})();
