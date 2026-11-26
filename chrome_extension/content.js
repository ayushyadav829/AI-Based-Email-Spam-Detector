// Runs inside Gmail: colours every email row and shows a banner on opened emails.
(() => {
  // Mail from these well-known senders is shown as "Trusted sender" (green).
  const DEFAULT_TRUSTED = [
    "google.com", "youtube.com", "kaggle.com", "instagram.com", "facebookmail.com", "facebook.com",
    "meta.com", "whatsapp.com", "github.com", "linkedin.com", "microsoft.com", "microsoftonline.com",
    "apple.com", "amazon.com", "amazon.in", "paypal.com", "zoom.us", "slack.com", "notion.so",
    "canva.com", "openai.com", "anthropic.com", "x.com", "twitter.com", "telegram.org",
    "flipkart.com", "swiggy.in", "zomato.com", "paytm.com", "phonepe.com", "naukri.com",
    "coursera.org", "udemy.com", "nptel.ac.in", "hdfcbank.com", "sbi.co.in", "icicibank.com",
    "snapchat.com", "snap.com", "discord.com", "spotify.com", "netflix.com", "pinterest.com", "reddit.com", "redditmail.com", "quora.com", "medium.com", "dropbox.com", "adobe.com", "uber.com", "myntra.com", "jio.com", "airtel.in", "irctc.co.in", "figma.com", "stackoverflow.com", "stackexchange.com", "huggingface.co", "nvidia.com", "unstop.com", "primevideo.com", "hotstar.com", "bookmyshow.com", "cred.club", "razorpay.com"
  ];

  const CFG = { enabled: true, threshold: 0.5, trusted: "" };
  let TRUSTED = DEFAULT_TRUSTED.slice();
  const cache = new Map();
  let timer = null, rafPending = false, lastFail = 0, toastShown = false;

  function rebuildTrusted() {
    const extra = String(CFG.trusted || "").split(/[\s,;]+/)
      .map((s) => s.trim().toLowerCase().replace(/^@/, "")).filter(Boolean);
    TRUSTED = DEFAULT_TRUSTED.concat(extra);
  }
  function trustedDomain(email) {
    if (!email) return null;
    const d = email.toLowerCase().split("@").pop();
    return TRUSTED.some((t) => d === t || d.endsWith("." + t)) ? d : null;
  }

  chrome.storage.sync.get({ enabled: true, threshold: 0.5, trusted: "" }, (v) => {
    Object.assign(CFG, v); rebuildTrusted(); schedule();
  });
  chrome.storage.onChanged.addListener((changes) => {
    for (const k in changes) CFG[k] = changes[k].newValue;
    rebuildTrusted();
    ensureToggle();
    if (!CFG.enabled) clearAll(); else { repaintEverything(); schedule(); }
  });

  function predict(texts) {
    return new Promise((resolve) => {
      try {
        chrome.runtime.sendMessage({ type: "predict", texts }, (r) => {
          void chrome.runtime.lastError;
          resolve(r && r.ok ? r.probs : null);
        });
      } catch (e) { resolve(null); }
    });
  }

  async function scoreTexts(texts) {
    const uniq = [...new Set(texts.filter((t) => !cache.has(t)))];
    if (uniq.length) {
      if (Date.now() - lastFail < 10000) return false;
      const probs = await predict(uniq);
      if (!probs) { lastFail = Date.now(); showToast(); return false; }
      uniq.forEach((t, i) => cache.set(t, probs[i]));
    }
    return true;
  }

  const level = (p) => (p >= CFG.threshold ? "red" : p >= CFG.threshold * 0.6 ? "amber" : "green");
  const pct = (p) => Math.round(p * 1000) / 10;

  // ---------- inbox rows ----------
  const senderOf = (row) => row.querySelector("span[email]")?.getAttribute("email") || "";
  function rowText(row) {
    const subject = row.querySelector(".bog")?.textContent || "";
    const snippet = (row.querySelector(".y2")?.textContent || "").replace(/^\s*-\s*/, "");
    return `Subject: ${subject}\n${snippet}`;
  }
  const rowKey = (row) => rowText(row) + "|" + senderOf(row);

  // Idempotent: only touches the page when something is actually different (no loops, no flicker).
  function paintRow(row) {
    const p = parseFloat(row.dataset.scP);
    if (isNaN(p)) return;
    const trusted = trustedDomain(senderOf(row));
    const lv = trusted ? "green" : level(p);
    const label = trusted ? "Trusted sender"
      : lv === "red" ? `Spam ${pct(p)}%`
      : lv === "amber" ? `Maybe spam ${pct(p)}%`
      : `Safe · ${pct(p)}% spam`;
    if (row.getAttribute("data-sc-lv") !== lv) row.setAttribute("data-sc-lv", lv);
    let badge = row.querySelector(".sc-badge");
    if (!badge) {
      const host = row.querySelector(".y6") || row.querySelector(".bog")?.parentElement;
      if (!host) return;
      badge = document.createElement("span");
      host.prepend(badge);
    }
    const cls = "sc-badge sc-b-" + lv;
    if (badge.className !== cls) badge.className = cls;
    if (badge.textContent !== label) badge.textContent = label;
  }

  // Gmail re-renders rows while scrolling; put our colour back straight away (no network needed).
  function quickRepaint() {
    if (!CFG.enabled) return;
    document.querySelectorAll("tr.zA").forEach((row) => {
      if (row.dataset.scKey === rowKey(row)) paintRow(row);
    });
  }

  async function scanRows() {
    if (!CFG.enabled) return;
    const rows = [...document.querySelectorAll("tr.zA")].filter((r) => r.dataset.scKey !== rowKey(r));
    if (!rows.length) return;
    const texts = rows.map(rowText);
    if (!(await scoreTexts(texts))) return;
    rows.forEach((r, i) => {
      r.dataset.scKey = rowKey(r);
      r.dataset.scP = cache.get(texts[i]);
      paintRow(r);
    });
  }

  // ---------- opened email banner ----------
  function paintBanner(b) {
    const p = parseFloat(b.dataset.scP);
    const trusted = b.dataset.scTrusted;
    const lv = trusted ? "green" : level(p);
    const title = trusted ? `Trusted sender (${trusted})`
      : lv === "red" ? "This email looks like spam"
      : lv === "amber" ? "This email might be spam" : "This email looks safe";
    const sig = lv + "|" + title + "|" + p;
    if (b.dataset.scSig === sig) return;
    b.dataset.scSig = sig;
    b.className = "sc-banner sc-ban-" + lv;
    b.innerHTML = `<strong>${title}</strong><span>${pct(p)}% spam chance by the model</span>` +
      `<div class="sc-bar"><div style="width:${Math.max(2, p * 100)}%"></div></div>` +
      `<button type="button" class="sc-off" title="Turn Spam Checker off">Turn OFF</button>`;
  }

  async function scanOpen() {
    if (!CFG.enabled) return;
    const subject = document.querySelector("h2.hP")?.innerText || "";
    for (const el of document.querySelectorAll(".a3s")) {
      const body = (el.innerText || "").trim();
      if (body.length < 5) continue;
      const text = `Subject: ${subject}\n${body.slice(0, 20000)}`;
      const prev = el.previousElementSibling;
      let banner = prev && prev.classList.contains("sc-banner") ? prev : null;
      if (banner && banner.dataset.scKey === text) continue;
      if (!(await scoreTexts([text]))) return;
      const sender = (el.closest(".adn") || document).querySelector("span.gD[email], span[email]")
        ?.getAttribute("email");
      if (!banner) {
        banner = document.createElement("div");
        el.parentElement.insertBefore(banner, el);
      }
      banner.dataset.scKey = text;
      banner.dataset.scP = cache.get(text);
      banner.dataset.scTrusted = trustedDomain(sender) || "";
      paintBanner(banner);
    }
  }

  function repaintEverything() {
    document.querySelectorAll("tr.zA[data-sc-p]").forEach(paintRow);
    document.querySelectorAll(".sc-banner").forEach(paintBanner);
  }

  function clearAll() {
    document.querySelectorAll(".sc-badge, .sc-banner").forEach((e) => e.remove());
    document.querySelectorAll("tr.zA").forEach((r) => { r.removeAttribute("data-sc-lv"); delete r.dataset.scKey; });
  }

  function showToast() {
    if (toastShown) return;
    toastShown = true;
    const t = document.createElement("div");
    t.className = "sc-toast";
    t.textContent = "Spam Checker: start the local server first (python api_server.py), then refresh Gmail.";
    document.body.appendChild(t);
    setTimeout(() => { t.remove(); toastShown = false; }, 8000);
  }

  // ---------- on/off button inside Gmail ----------
  function ensureToggle() {
    let t = document.getElementById("sc-toggle");
    if (!t) {
      t = document.createElement("button");
      t.id = "sc-toggle";
      t.type = "button";
      t.title = "Turn Spam Checker on or off";
      t.addEventListener("click", () => chrome.storage.sync.set({ enabled: !CFG.enabled }));
      document.body.appendChild(t);
    }
    const label = CFG.enabled ? "\u25CF Spam Checker: ON" : "\u25CB Spam Checker: OFF";
    const cls = CFG.enabled ? "on" : "off";
    if (t.textContent !== label) t.textContent = label;
    if (t.className !== cls) t.className = cls;
  }

  document.addEventListener("click", (e) => {
    if (e.target && e.target.classList && e.target.classList.contains("sc-off")) {
      chrome.storage.sync.set({ enabled: false });
    }
  });

  function schedule() {
    clearTimeout(timer);
    timer = setTimeout(() => { ensureToggle(); scanRows(); scanOpen(); }, 400);
  }

  new MutationObserver(() => {
    if (!rafPending) {
      rafPending = true;
      requestAnimationFrame(() => { rafPending = false; quickRepaint(); });
    }
    schedule();
  }).observe(document.body, { childList: true, subtree: true });
})();
