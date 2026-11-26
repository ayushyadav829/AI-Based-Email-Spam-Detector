"""Run with:  streamlit run app.py"""
import html
import json
import os
import re
import joblib
import pandas as pd
import streamlit as st
from preprocess import clean_text

from trusted import is_trusted
from imap_helper import (PROVIDERS, APP_PASSWORD_HELP, connect, list_folders, fetch_emails)
try:
    import outlook_helper as ms
    MS_OK = True
except ImportError:
    MS_OK = False

st.set_page_config(page_title="Spam checker", page_icon="✉️", layout="centered")

st.session_state.setdefault("dark", False)
DARK = bool(st.session_state.get("dark", False))
_LIGHT = dict(bg="#EEF1F4", bg2="#E4E9F0", card="#FFFFFF", text="#14213D", muted="#52607A", border="#C9D1DC",
              accent="#14213D", accent2="#3A5BA9", btntext="#FFFFFF", red="#C8372D", green="#2E7D5B", amber="#9A6B00",
              redbg="#FBE3E0", greenbg="#E3F4EA", amberbg="#FFF3D6", amberborder="#D9A21B",
              badbg="#F6C9C5", badtx="#8E1F17", goodbg="#C9E8D9", goodtx="#1B5B40", track="#E1E6ED")
_DARK = dict(bg="#0E1420", bg2="#141C2C", card="#172033", text="#E6EBF5", muted="#9AA8C2", border="#2B3A55",
             accent="#4C7DFF", accent2="#8B5CF6", btntext="#FFFFFF", red="#FF7468", green="#4CC38A", amber="#F2C14E",
             redbg="#3A1C1B", greenbg="#143428", amberbg="#3A3114", amberborder="#D9A21B",
             badbg="#5A2723", badtx="#FFB4AC", goodbg="#1E4D3A", goodtx="#A8EBCB", track="#2B3A55")
_VARS = ":root{" + ";".join(f"--{k}:{v}" for k, v in (_DARK if DARK else _LIGHT).items()) + "}"

_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap');
html, body, [class*="css"], .stApp { font-family: 'IBM Plex Sans', sans-serif; }
.stApp { background: var(--bg); color: var(--text); }
#MainMenu, footer, header { visibility: hidden; }
.block-container { max-width: 900px; padding-top: 1.4rem; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp p, .stApp li, .stApp label,
.stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stWidgetLabel"] p,
.stApp [data-testid="stMetricLabel"] p, .stApp [data-testid="stMetricValue"],
.stApp [data-testid="stThumbValue"], .stApp [data-testid="stTickBarMin"], .stApp [data-testid="stTickBarMax"] { color: var(--text); }
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] p { color: var(--muted) !important; }
.hero { display: flex; align-items: center; gap: .9rem; }
.logo { width: 48px; height: 48px; border-radius: 13px; display: grid; place-items: center; font-size: 1.5rem; flex: none;
        background: linear-gradient(135deg, var(--accent), var(--accent2)); box-shadow: 0 4px 14px rgba(0,0,0,.2); }
h1.title { font-family: 'Fraunces', serif; font-size: 2.2rem; margin: 0; padding: 0; color: var(--text); line-height: 1.1; }
.stApp p.sub { color: var(--muted); margin: .15rem 0 0; font-size: 1rem; }
.stTextArea textarea, .stTextInput input { background: var(--card) !important; color: var(--text) !important;
        border: 1.5px solid var(--border) !important; border-radius: 8px !important; font-size: 1rem; }
.stTextArea textarea:focus, .stTextInput input:focus { border-color: var(--accent) !important; }
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div { background: var(--card) !important; border-color: var(--border) !important; color: var(--text) !important; }
div[data-baseweb="select"] div, div[data-baseweb="select"] span { color: var(--text) !important; }
div[data-baseweb="popover"] ul, div[data-baseweb="popover"] li { background: var(--card) !important; color: var(--text) !important; }
div[data-baseweb="popover"] li:hover { background: var(--bg2) !important; }
button[data-baseweb="tab"] { background: transparent !important; }
button[data-baseweb="tab"] p { color: var(--muted) !important; font-weight: 500; }
button[data-baseweb="tab"][aria-selected="true"] p { color: var(--text) !important; }
[data-testid="stFileUploaderDropzone"] { background: var(--card) !important; border: 1.5px dashed var(--border) !important; border-radius: 10px; }
[data-testid="stFileUploaderDropzone"] div, [data-testid="stFileUploaderDropzone"] span, [data-testid="stFileUploaderDropzone"] small { color: var(--text) !important; }
[data-testid="stAlert"] { background: var(--card) !important; border: 1.5px solid var(--border); border-radius: 10px; }
[data-testid="stAlert"] * { color: var(--text) !important; }
.stButton > button, .stDownloadButton > button { background: var(--accent); border: 0; border-radius: 8px; padding: .55rem 1.3rem; }
.stButton > button p, .stDownloadButton > button p { color: var(--btntext) !important; font-weight: 500; }
.stButton > button:hover, .stDownloadButton > button:hover { filter: brightness(1.12); background: var(--accent); }
.card { background: var(--card); border: 1.5px solid var(--border); border-radius: 12px; padding: 1rem 1.3rem; margin: .6rem 0; }
.verdict { display: flex; align-items: center; gap: 1.6rem; background: var(--card); border: 1.5px solid var(--border); border-radius: 12px; padding: 1.3rem 1.5rem; margin-top: 1.2rem; }
.stamp { font-family: 'Fraunces', serif; font-weight: 700; font-size: 1.8rem; letter-spacing: .06em; padding: .35rem 1rem; border: 4px double currentColor; border-radius: 6px; transform: rotate(-6deg); white-space: nowrap; }
.stamp.spam { color: var(--red); } .stamp.ham { color: var(--green); }
.meta { color: var(--muted); font-size: .95rem; line-height: 1.5; flex: 1; }
.meta b { color: var(--text); }
.bar { height: 12px; border-radius: 6px; background: var(--track); overflow: hidden; margin: .4rem 0 .2rem; }
.bar > div { height: 100%; transition: width .6s ease; }
.mail { background: var(--card); color: var(--text); border: 1.5px solid var(--border); border-radius: 10px; padding: 1rem 1.2rem; line-height: 1.7; font-size: .98rem; max-height: 280px; overflow-y: auto; }
mark.bad { background: var(--badbg); color: var(--badtx); border-radius: 3px; padding: 0 2px; }
mark.good { background: var(--goodbg); color: var(--goodtx); border-radius: 3px; padding: 0 2px; }
.gcard { border: 1.5px solid var(--green); background: var(--greenbg); border-radius: 10px; padding: .8rem 1rem; margin: .5rem 0; }
.gcard.red { background: var(--redbg); border-color: var(--red); }
.gcard.amber { background: var(--amberbg); border-color: var(--amberborder); }
.gcard .top { display: flex; justify-content: space-between; gap: 1rem; font-size: .85rem; color: var(--muted); }
.gcard .subj { font-weight: 500; margin: .2rem 0; color: var(--text); }
.gcard .snip { color: var(--muted); font-size: .9rem; }
.gcard .pct { font-family: 'Fraunces', serif; font-weight: 700; white-space: nowrap; color: var(--green); }
.gcard.red .pct { color: var(--red); } .gcard.amber .pct { color: var(--amber); }
.tblwrap { max-height: 420px; overflow: auto; border: 1.5px solid var(--border); border-radius: 10px; background: var(--card); margin: .4rem 0 .8rem; }
table.tbl { width: 100%; border-collapse: collapse; font-size: .88rem; }
table.tbl th { position: sticky; top: 0; background: var(--bg2); color: var(--text); text-align: left !important; padding: .55rem .75rem; border-bottom: 1.5px solid var(--border); white-space: nowrap; }
table.tbl td { padding: .45rem .75rem; border-bottom: 1px solid var(--border); color: var(--text); vertical-align: top; }
.step { display: flex; gap: .9rem; align-items: flex-start; background: var(--card); border: 1.5px solid var(--border); border-radius: 12px; padding: .9rem 1.1rem; margin: .55rem 0; }
.step .num { width: 30px; height: 30px; border-radius: 50%; background: var(--accent); color: var(--btntext); display: grid; place-items: center; font-weight: 600; flex: none; }
.step .txt { color: var(--text); line-height: 1.55; font-size: .97rem; }
.step .txt small { color: var(--muted); }
pre.code { background: var(--bg2); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: .5rem .8rem; margin: .4rem 0 0; font-size: .85rem; overflow-x: auto; user-select: all; }
.pill { display: inline-block; padding: .3rem .8rem; border-radius: 999px; font-size: .88rem; font-weight: 500; }
.pill.ok { background: var(--greenbg); color: var(--green); border: 1px solid var(--green); }
.pill.bad { background: var(--redbg); color: var(--red); border: 1px solid var(--red); }
"""
st.markdown("<style>" + _VARS + _CSS + "</style>", unsafe_allow_html=True)


def table(df, max_rows=300):
    """Theme-aware table (st.dataframe cannot follow our light/dark switch)."""
    shown = df.head(max_rows).astype(str).apply(lambda c: c.str.replace(r"\s+", " ", regex=True).str.slice(0, 300))
    h = shown.to_html(index=False, escape=True, border=0, classes="tbl", justify="left").replace("$", "&#36;")
    st.markdown('<div class="tblwrap">' + h + "</div>", unsafe_allow_html=True)
    if len(df) > max_rows:
        st.caption(f"Showing the first {max_rows} of {len(df):,} rows. Download the file for all rows.")



@st.cache_resource
def load():
    return joblib.load("spam_model.joblib")


try:
    bundle = load()
    model, model_name = bundle["model"], bundle["name"]
    weights = bundle.get("word_weights", {})
except FileNotFoundError:
    st.error("Model file not found. Run `python train_model.py` first.")
    st.stop()

EXAMPLES = {
    "Prize scam": "CONGRATULATIONS! You have won a $1,000,000 lottery. Click http://claim-now.biz and send your bank details to claim your FREE prize today!!!",
    "Work email": "Hi team, the sprint review is moved to Thursday 3 PM. Please update your tasks on the board before the meeting. Thanks, Priya",
    "Tricky: bank alert": "Dear customer, your account will be suspended. Verify your password immediately at http://secure-bank-login.com to avoid closure.",
}


def spam_prob(text):
    return float(model.predict_proba([clean_text(text)])[0][1])


def highlight(text, limit=3000):
    """Mark words the model sees as spam (red) or genuine (green)."""
    out = []
    for tok in re.findall(r"\S+|\s+", text[:limit]):
        if tok.isspace():
            out.append(tok.replace("\n", "<br>"))
            continue
        w = weights.get(clean_text(tok), 0)
        safe = html.escape(tok)
        out.append(f'<mark class="bad">{safe}</mark>' if w >= 1.5
                   else f'<mark class="good">{safe}</mark>' if w <= -1.5 else safe)
    return "".join(out)


_h1, _h2 = st.columns([5, 1.4])
with _h1:
    st.markdown('<div class="hero"><div class="logo">&#9993;&#65039;</div><div>'
                '<h1 class="title">Spam checker</h1>'
                '<p class="sub">Paste an email, check many at once, scan your inbox or get the Gmail extension.</p>'
                '</div></div>', unsafe_allow_html=True)
with _h2:
    st.toggle("Dark mode", key="dark")

if "text" not in st.session_state:
    st.session_state.text = ""
if "history" not in st.session_state:
    st.session_state.history = []

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Check one email", "Check many (CSV)", "Model performance", "Email inbox", "Get Gmail extension"])

# ---------------------------------------------------------------- TAB 1
with tab1:
    cols = st.columns(len(EXAMPLES))
    for c, (label, body) in zip(cols, EXAMPLES.items()):
        if c.button(label, use_container_width=True):
            st.session_state.text = body

    email = st.text_area("Email text", key="text", height=190, label_visibility="collapsed",
                         placeholder="Paste the email subject and body here...")
    threshold = st.slider("Spam sensitivity", 0.10, 0.90, 0.50, 0.05,
                          help="Higher = fewer genuine emails wrongly marked as spam, but more spam may slip through.")
    st.caption(f"Marked as spam when the spam score is above {threshold:.0%}.")

    if st.button("Check email", type="primary"):
        if len(email.strip()) < 5:
            st.warning("Paste an email first, then press Check email.")
        else:
            with st.spinner("Reading the email..."):
                p = spam_prob(email)
            is_spam = p >= threshold
            cls, label = ("spam", "SPAM") if is_spam else ("ham", "NOT SPAM")
            color = "#C8372D" if is_spam else "#2E7D5B"
            st.markdown(f"""
            <div class="verdict">
              <div class="stamp {cls}">{label}</div>
              <div class="meta">Spam score <b>{p*100:.1f}%</b>
                <div class="bar"><div style="width:{p*100:.1f}%;background:{color}"></div></div>
                Model: {model_name}</div>
            </div>""", unsafe_allow_html=True)
            st.markdown("**Why?** Red words point to spam, green words point to a genuine email.")
            st.markdown(f'<div class="mail">{highlight(email)}</div>', unsafe_allow_html=True)
            st.session_state.history.insert(0, {"Email": email.strip()[:70] + ("..." if len(email) > 70 else ""),
                                                "Result": label, "Spam score": f"{p*100:.1f}%"})

    if st.session_state.history:
        st.markdown("#### Checked in this session")
        table(pd.DataFrame(st.session_state.history))
        c1, c2 = st.columns(2)
        c1.download_button("Download results", pd.DataFrame(st.session_state.history).to_csv(index=False),
                           "my_test_results.csv", "text/csv")
        if c2.button("Clear list"):
            st.session_state.history = []
            st.rerun()

# ---------------------------------------------------------------- TAB 2
with tab2:
    st.write("Upload a CSV that has a column with email text. Every row gets a Spam or Not spam result.")
    up = st.file_uploader("CSV file", type="csv")
    if up is not None:
        data = pd.read_csv(up, encoding="latin-1")
        col = st.selectbox("Which column has the email text?", data.columns)
        bthr = st.slider("Spam sensitivity", 0.10, 0.90, 0.50, 0.05, key="bthr",
                         help="Higher = fewer genuine emails marked as spam.")
        if st.button("Check all emails"):
            texts = data[col].fillna("").astype(str)
            bar = st.progress(0, text="Checking...")
            probs = []
            for i, t in enumerate(texts):
                probs.append(spam_prob(t))
                if i % 20 == 0:
                    bar.progress(min((i + 1) / len(texts), 1.0), text=f"Checked {i+1} of {len(texts)}")
            bar.empty()
            data["Result"] = ["SPAM" if p >= bthr else "NOT SPAM" for p in probs]
            data["Spam score %"] = [round(p * 100, 1) for p in probs]
            m1, m2 = st.columns(2)
            m1.metric("Spam found", int((data["Result"] == "SPAM").sum()))
            m2.metric("Not spam", int((data["Result"] == "NOT SPAM").sum()))
            table(data)
            st.download_button("Download results", data.to_csv(index=False), "batch_results.csv", "text/csv")

# ---------------------------------------------------------------- TAB 3
with tab3:
    if os.path.exists("model_report.json"):
        r = json.load(open("model_report.json"))
        st.write(f"Best model: **{r['best_model']}**, trained on {r['rows']:,} emails "
                 f"({r['spam']:,} spam, {r['ham']:,} genuine).")
        a, b, c, d = st.columns(4)
        a.metric("Accuracy", f"{r['test_accuracy']*100:.2f}%")
        b.metric("Precision", f"{r['test_precision']*100:.2f}%")
        c.metric("Recall", f"{r['test_recall']*100:.2f}%")
        d.metric("F1-score", f"{r['test_f1']*100:.2f}%")
        st.caption(f"5-fold cross-validation accuracy: {r['cv_accuracy']*100:.2f}% (±{r['cv_std']*100:.2f}). "
                   f"On the test set, {r['false_positives']} genuine emails were wrongly marked spam "
                   f"and {r['false_negatives']} spam emails were missed.")
        st.markdown("#### Model comparison")
        table(pd.DataFrame(r["comparison"]))
        if os.path.exists("confusion_matrix.png"):
            st.image("confusion_matrix.png", width=380)
    else:
        st.info("Run `python train_model.py` to create the performance report.")

# ---------------------------------------------------------------- TAB 4
with tab4:
    st.write("Connect any email account (Gmail, Yahoo, iCloud, Zoho or your college / company mail) "
             "and see which emails look like spam, with the chance for each. Your mailbox is opened "
             "read-only and your password is never saved.")
    mode = st.radio("Account type", ["Password login (Gmail, Yahoo, iCloud, Zoho, college mail)",
                                     "Microsoft sign-in (Outlook, Hotmail, Live)"], horizontal=True)
    if mode.startswith("Password"):
        provider = st.selectbox("Email provider", list(PROVIDERS))
        host_default, port = PROVIDERS[provider]
        is_other = provider.startswith("Other")
        host = st.text_input("IMAP server", host_default, key=f"host_{provider}", disabled=not is_other,
                             placeholder="e.g. imap.yourcollege.edu")
        user = st.text_input("Email address")
        pw = st.text_input("App password", type="password", help=APP_PASSWORD_HELP[provider])
        st.caption(APP_PASSWORD_HELP[provider])

        if st.button("Connect"):
            try:
                with st.spinner("Connecting..."):
                    conn = connect(host, port, user.strip(), pw)
                    st.session_state.folders = list_folders(conn)
                    conn.logout()
                st.session_state.cfg = (host, port, user.strip(), pw)
                st.success("Connected. Pick a folder below and press Scan.")
            except Exception as e:
                st.session_state.pop("cfg", None)
                st.error("Could not log in. Use an app password (not your normal password), make sure IMAP "
                         f"is enabled and the server name is right. Details: {e}")

        if "cfg" in st.session_state:
            folders = st.session_state.folders
            default = next((i for i, f in enumerate(folders) if f.upper() == "INBOX"), 0)
            g1, g2 = st.columns(2)
            folder = g1.selectbox("Folder", folders, index=default)
            n = g2.slider("How many emails", 5, 50, 20)
            if st.button("Scan emails"):
                try:
                    with st.spinner("Reading and scoring your emails..."):
                        conn = connect(*st.session_state.cfg)
                        mails = fetch_emails(conn, folder, n)
                        conn.logout()
                        for m in mails:
                            m["p"] = spam_prob(f"Subject: {m['subject']}\n{m['body']}")
                    st.session_state.inbox = mails
                except Exception as e:
                    st.error(f"Could not read this folder: {e}")

    else:
        st.write("Outlook, Hotmail and Live use Microsoft sign-in (no password is typed here). "
                 "You need a free Application (client) ID, see the setup steps.")
        if not MS_OK:
            st.warning("Run: pip install msal requests")
        else:
            client_id = st.text_input("Application (client) ID", key="ms_client")
            if st.button("Sign in with Microsoft"):
                try:
                    with st.spinner("A Microsoft sign-in page is opening in your browser..."):
                        st.session_state.ms_token = ms.sign_in(client_id.strip())
                    st.success("Signed in.")
                except Exception as e:
                    st.session_state.pop("ms_token", None)
                    st.error(f"Sign-in failed: {e}")
            if "ms_token" in st.session_state:
                m1, m2 = st.columns(2)
                mfolder = m1.selectbox("Folder", list(ms.FOLDERS), key="ms_folder")
                mn = m2.slider("How many emails", 5, 50, 20, key="ms_n")
                if st.button("Scan emails", key="ms_scan"):
                    try:
                        with st.spinner("Reading and scoring your emails..."):
                            mails = ms.fetch_emails(st.session_state.ms_token, ms.FOLDERS[mfolder], mn)
                            for m in mails:
                                m["p"] = spam_prob(f"Subject: {m['subject']}\n{m['body']}")
                        st.session_state.inbox = mails
                    except Exception as e:
                        st.error(f"Could not read this folder (sign in again if the session expired): {e}")

    mails = st.session_state.get("inbox")
    if mails:
        gthr = st.slider("Mark as spam above", 0.10, 0.95, 0.50, 0.05, key="gthr")
        mails = sorted(mails, key=lambda m: m["p"], reverse=True)
        nspam = sum(m["p"] >= gthr and not is_trusted(m["from"]) for m in mails)
        x, y = st.columns(2)
        x.metric("Likely spam", nspam)
        y.metric("Looks genuine", len(mails) - nspam)
        for m in mails:
            cls = "red" if m["p"] >= gthr else "amber" if m["p"] >= 0.3 else ""
            tag = "Likely spam" if cls == "red" else "Check this one" if cls == "amber" else "Looks genuine"
            trusted = is_trusted(m["from"])
            if trusted:
                cls, tag = "", "Trusted sender"
            link_html = ""
            if m.get("link"):
                link_html = '<a href="' + html.escape(m["link"]) + '" target="_blank">Open email</a>'
            st.markdown(f"""
            <div class="gcard {cls}">
              <div class="top"><span>{html.escape(m['from'][:60])}</span><span class="pct">{('Trusted' if trusted else str(round(m['p']*100)) + '% spam')}</span></div>
              <div class="subj">{html.escape(m['subject'][:110])}</div>
              <div class="snip">{html.escape(m['snippet'][:140])}</div>
              <div class="top"><span>{tag}</span>{link_html}</div>
            </div>""", unsafe_allow_html=True)

# ---------------------------------------------------------------- TAB 5
import io
import zipfile
BASE = os.path.dirname(os.path.abspath(__file__))
EXT_DIR = os.path.join(BASE, "chrome_extension")


@st.cache_data(show_spinner=False)
def build_zip(kind, stamp):
    """kind='ext' -> extension only. kind='kit' -> extension + local server + trained model."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(EXT_DIR):
            for f in files:
                full = os.path.join(root, f)
                z.write(full, os.path.join("chrome_extension" if kind == "kit" else "", os.path.relpath(full, EXT_DIR)))
        if kind == "kit":
            for f in ["api_server.py", "preprocess.py", "spam_model.joblib", "start_server.bat"]:
                p = os.path.join(BASE, f)
                if os.path.exists(p):
                    z.write(p, f)
            try:
                import sklearn
                skl = f"scikit-learn=={sklearn.__version__}"
            except Exception:
                skl = "scikit-learn"
            z.writestr("requirements.txt", f"{skl}\nnltk\njoblib\n")
            z.writestr("install_requirements.bat", "@echo off\r\ncd /d \"%~dp0\"\r\npip install -r requirements.txt\r\npause\r\n")
            z.writestr("README.txt",
                       "Spam Checker for Gmail - setup\r\n"
                       "1. Install Python 3.9+ (tick 'Add to PATH'), then double-click install_requirements.bat (once).\r\n"
                       "2. Double-click start_server.bat and keep that window open. (Mac/Linux: python api_server.py)\r\n"
                       "3. Chrome > chrome://extensions > Developer mode ON > Load unpacked > choose the chrome_extension folder.\r\n"
                       "4. Open Gmail and press F5. Use the ON/OFF button at the bottom-right.\r\n"
                       "Everything runs on your own computer. No Gmail password is needed.\r\n")
    return buf.getvalue()


with tab5:
    st.markdown("### Get the Gmail extension")
    st.write("Download the kit, set it up in 5 minutes and every email in your Gmail gets a red, yellow or green "
             "colour with a spam percentage. No Gmail password is needed, because the extension works on the Gmail "
             "page where you are already signed in.")
    if not os.path.isdir(EXT_DIR):
        st.error("The chrome_extension folder was not found next to app.py.")
    else:
        stamp = max([os.path.getmtime(os.path.join(r, f)) for r, _, fs in os.walk(EXT_DIR) for f in fs]
                    + [os.path.getmtime(os.path.join(BASE, "spam_model.joblib")) if os.path.exists(os.path.join(BASE, "spam_model.joblib")) else 0])
        d1, d2 = st.columns(2)
        d1.download_button("Download full kit (extension + server + model)", build_zip("kit", stamp),
                           "spam_checker_kit.zip", "application/zip", use_container_width=True)
        d2.download_button("Download extension only", build_zip("ext", stamp),
                           "spam_checker_extension.zip", "application/zip", use_container_width=True)

        def step(n, body):
            st.markdown(f'<div class="step"><div class="num">{n}</div><div class="txt">{body}</div></div>',
                        unsafe_allow_html=True)

        step(1, "<b>Extract the zip</b> to a folder.<br><small>The full kit has everything. Use the extension-only "
                "zip if the local server already runs on this computer.</small>")
        step(2, "<b>Install Python 3.9+</b> (tick &quot;Add to PATH&quot;), then double-click "
                "<code>install_requirements.bat</code>. Only needed once.")
        step(3, "<b>Start the local server</b>: double-click <code>start_server.bat</code> and keep the window open."
                "<pre class=\"code\">python api_server.py</pre>")
        step(4, "<b>Add the extension to Chrome</b>: open the address below, turn on <b>Developer mode</b>, click "
                "<b>Load unpacked</b> and select the <code>chrome_extension</code> folder."
                "<pre class=\"code\">chrome://extensions</pre>")
        step(5, "<b>Open Gmail and press F5.</b> Use the <b>ON / OFF</b> button at the bottom-right of Gmail, or the "
                "extension icon in the toolbar for sensitivity and trusted domains.")

        st.markdown("#### Is my local server running?")
        if st.button("Check server status"):
            try:
                import requests
                resp = requests.get("http://127.0.0.1:8000/health", timeout=2).json()
                st.markdown(f'<span class="pill ok">Server running &middot; {html.escape(str(resp.get("model", "")))}</span>',
                            unsafe_allow_html=True)
            except Exception:
                st.markdown('<span class="pill bad">Server not running. Start it with start_server.bat</span>',
                            unsafe_allow_html=True)
        st.caption("Why not one click? Chrome only allows one-click installs from the Chrome Web Store, so a "
                   "downloaded extension must be added with Developer mode > Load unpacked. All scoring happens on "
                   "your own computer and your emails are never sent to the internet.")
