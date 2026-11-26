"""Read-only access to ANY mailbox that supports IMAP (Gmail, Yahoo, iCloud, Zoho, college/company mail).
Mailbox is opened read-only: nothing is deleted, moved, sent or even marked as read."""
import email
import html as _html
import imaplib
import re
from email.header import decode_header, make_header

PROVIDERS = {
    "Gmail": ("imap.gmail.com", 993),
    "Yahoo": ("imap.mail.yahoo.com", 993),
    "iCloud": ("imap.mail.me.com", 993),
    "Zoho": ("imap.zoho.com", 993),
    "Other (college / company / custom)": ("", 993),
}

APP_PASSWORD_HELP = {
    "Gmail": "Turn on 2-Step Verification, then create an app password at myaccount.google.com/apppasswords.",
    "Yahoo": "Yahoo account > Security > Generate app password.",
    "iCloud": "appleid.apple.com > Sign-In and Security > App-Specific Passwords.",
    "Zoho": "Zoho Accounts > Security > App Passwords.",
    "Other (college / company / custom)": "Use your mail password, or an app password if your provider offers one.",
}


def connect(host, port, user, password):
    conn = imaplib.IMAP4_SSL(host, int(port))
    conn.login(user, password)
    return conn


def list_folders(conn):
    typ, data = conn.list()
    names = []
    for line in data or []:
        if not line:
            continue
        text = line.decode(errors="ignore") if isinstance(line, bytes) else str(line)
        m = re.match(r'\((?P<flags>.*?)\)\s+"?(?P<delim>[^"\s]+|NIL)"?\s+(?P<name>.+)$', text)
        if m and "\\Noselect" not in m.group("flags"):
            names.append(m.group("name").strip().strip('"'))
    return names or ["INBOX"]


def _text_of(part):
    payload = part.get_payload(decode=True)
    if payload is None:
        return ""
    return payload.decode(part.get_content_charset() or "utf-8", errors="ignore")


def _strip_html(raw):
    raw = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", _html.unescape(raw)).strip()


def _body(msg):
    plain, htmls = [], []
    for part in msg.walk():
        if part.is_multipart() or "attachment" in str(part.get("Content-Disposition", "")).lower():
            continue
        ctype = part.get_content_type()
        if ctype == "text/plain":
            plain.append(_text_of(part))
        elif ctype == "text/html":
            htmls.append(_text_of(part))
    return "\n".join(plain) if plain else _strip_html("\n".join(htmls))


def _header(msg, name):
    try:
        return str(make_header(decode_header(msg.get(name, ""))))
    except Exception:
        return str(msg.get(name, ""))


def fetch_emails(conn, folder="INBOX", max_results=20):
    conn.select(f'"{folder}"', readonly=True)          # readonly = nothing gets changed
    typ, nums = conn.search(None, "ALL")
    ids = (nums[0].split() if nums and nums[0] else [])[-max_results:][::-1]   # newest first
    out = []
    for i in ids:
        typ, data = conn.fetch(i, "(BODY.PEEK[])")     # PEEK = do not mark as read
        if not data or not data[0]:
            continue
        msg = email.message_from_bytes(data[0][1])
        body = _body(msg)
        out.append({
            "from": _header(msg, "From"),
            "subject": _header(msg, "Subject") or "(no subject)",
            "date": msg.get("Date", ""),
            "snippet": re.sub(r"\s+", " ", body).strip()[:200],
            "body": body,
            "link": None,
        })
    return out
