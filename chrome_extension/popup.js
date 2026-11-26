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
fetch("http://127.0.0.1:8000/health")
  .then((r) => r.json())
  .then((d) => { $("status").className = "status ok"; $("status").textContent = "Server running · " + d.model; })
  .catch(() => {
    $("status").className = "status bad";
    $("status").textContent = "Server not running. Run: python api_server.py";
  });
