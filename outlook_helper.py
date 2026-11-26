"""Read-only Outlook / Hotmail / Live (and Microsoft 365) access using Microsoft sign-in (OAuth) + Graph API."""
import msal
import requests

SCOPES = ["Mail.Read"]                     # read-only permission
FOLDERS = {"Inbox": "inbox", "Junk Email": "junkemail", "Archive": "archive"}


def sign_in(client_id):
    """Opens the Microsoft login page in the browser and returns an access token."""
    app = msal.PublicClientApplication(client_id, authority="https://login.microsoftonline.com/common")
    result = app.acquire_token_interactive(scopes=SCOPES)
    if "access_token" not in result:
        raise RuntimeError(result.get("error_description") or result.get("error") or "Sign-in failed")
    return result["access_token"]


def fetch_emails(token, folder="inbox", max_results=20):
    r = requests.get(
        f"https://graph.microsoft.com/v1.0/me/mailFolders/{folder}/messages",
        params={"$top": max_results, "$orderby": "receivedDateTime desc",
                "$select": "subject,from,receivedDateTime,bodyPreview,body,webLink"},
        headers={"Authorization": f"Bearer {token}", "Prefer": 'outlook.body-content-type="text"'},
        timeout=30)
    r.raise_for_status()
    out = []
    for m in r.json().get("value", []):
        sender = (m.get("from") or {}).get("emailAddress", {})
        out.append({
            "from": f"{sender.get('name', '')} <{sender.get('address', '')}>".strip(),
            "subject": m.get("subject") or "(no subject)",
            "date": m.get("receivedDateTime", ""),
            "snippet": (m.get("bodyPreview") or "")[:200],
            "body": (m.get("body") or {}).get("content", "") or m.get("bodyPreview", ""),
            "link": m.get("webLink"),
        })
    return out
