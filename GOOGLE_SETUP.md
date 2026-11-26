# Sign in with Google: one-time setup (about 10 minutes, free)
1. Open https://console.cloud.google.com and create a new project.
2. APIs & Services > Library > search **Gmail API** > Enable.
3. APIs & Services > OAuth consent screen: User type **External**, fill app name and your email, and on the Scopes step add `https://www.googleapis.com/auth/gmail.readonly`.
4. On the same screen, under **Test users**, add every Gmail address that will log in (up to 100). While the app is in Testing mode only these can sign in.
5. APIs & Services > Credentials > Create credentials > **OAuth client ID** > type **Web application**.
   Authorized JavaScript origins: `http://127.0.0.1:8000` and `http://localhost:8000` (add your https domain too if you host it). No redirect URI is needed.
6. Copy the **Client ID** and paste it in the app: Email inbox tab > Sign in with Google. It is remembered in your browser. The Client ID is not a secret; there is no client secret in this app.

Notes
- Google shows "This app isn't verified" in Testing mode. Click Advanced > Go to app. This is normal for a college project.
- Opening it to everyone needs Google verification, because gmail.readonly is a restricted scope (security review, can take weeks).
- The token lives only in the browser tab, mail goes to your own server only for scoring, and access is revoked right after each scan.
