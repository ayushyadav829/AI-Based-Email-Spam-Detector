const $ = (id) => document.getElementById(id);
chrome.storage.sync.get({ enabled: true, threshold: 0.5, trusted: "" }, (v) => {
  $("trusted").value = v.trusted;
  $("enabled").checked = v.enabled;
  $("thr").value = Math.round(v.threshold * 100);
  $("tv").textContent = $("thr").value + "%";
});
$("enabled").addEventListener("change", (e) => chrome.storage.sync.set({ enabled: e.target.checked }));
$("thr").addEventListener("input", (e) => {
  $("tv").textContent = e.target.value + "%";
  chrome.storage.sync.set({ threshold: e.target.value / 100 });
});
$("trusted").addEventListener("input", (e) => chrome.storage.sync.set({ trusted: e.target.value }));
const ONLINE = "https://ai-email-spam-detector-qjsw.onrender.com";
const LOCAL = "http://127.0.0.1:8000";
function ping(base, ms) {
  const c = new AbortController();
  const t = setTimeout(() => c.abort(), ms);
  return fetch(base + "/health", { signal: c.signal }).then((r) => r.json()).finally(() => clearTimeout(t));
}
function ok(label, d) { $("status").className = "status ok"; $("status").textContent = label + " · " + (d.model || "ready"); }
ping(ONLINE, 60000)
  .then((d) => ok("Online server running", d))
  .catch(() => ping(LOCAL, 3000)
    .then((d) => ok("Local server running", d))
    .catch(() => {
      $("status").className = "status bad";
      $("status").textContent = "No server reachable. Open the Render link once, or run start_server.bat";
    }));
