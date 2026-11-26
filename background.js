// Tries the online (Render) server first; if it is unreachable, falls back to the local Python server.
const ONLINE = "https://ai-email-spam-detector-qjsw.onrender.com";
const LOCAL = "http://127.0.0.1:8000";
const ONLINE_TIMEOUT_MS = 70000; // free Render server can take ~50s to wake up

async function post(base, texts, timeoutMs) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const r = await fetch(base + "/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texts }),
      signal: ctrl.signal
    });
    if (!r.ok) throw new Error("HTTP " + r.status);
    const d = await r.json();
    if (!Array.isArray(d.probs)) throw new Error("bad response");
    return d.probs;
  } finally {
    clearTimeout(t);
  }
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === "predict") {
    (async () => {
      try {
        const probs = await post(ONLINE, msg.texts, ONLINE_TIMEOUT_MS);
        sendResponse({ ok: true, probs, via: "online" });
      } catch (e1) {
        try {
          const probs = await post(LOCAL, msg.texts, 5000);
          sendResponse({ ok: true, probs, via: "local" });
        } catch (e2) {
          sendResponse({ ok: false, error: String(e1) + " | " + String(e2) });
        }
      }
    })();
    return true; // keep the message channel open for the async reply
  }
});
