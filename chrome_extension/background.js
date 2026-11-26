// Talks to the local Python server so the Gmail page never calls localhost directly.
const API = "http://127.0.0.1:8000";

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === "predict") {
    fetch(API + "/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texts: msg.texts })
    })
      .then((r) => r.json())
      .then((d) => sendResponse({ ok: Array.isArray(d.probs), probs: d.probs }))
      .catch((e) => sendResponse({ ok: false, error: String(e) }));
    return true; // keep the message channel open for the async reply
  }
});
