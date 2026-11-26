# Admin section

## 1. Make the model better
Users can press **Wrong? Mark as spam / Not spam** under a result in the web app. Each click adds one row to `feedback.csv`.
Then run `admin\run_retrain.bat` (or schedule it: `admin\schedule_weekly.bat`).
- `retrain.py` trains a candidate with your data + modern emails + feedback.
- It replaces the live model only if F1 is not worse (tolerance 0.003). Old models are saved in `models/` (copy one back to `spam_model.joblib` to roll back).
- `retrain_log.csv` shows every run. The server loads the new model by itself.
- Feedback is not verified. If you open it to the public, review `feedback.csv` first, otherwise someone can poison the model.

## 2. Bug check
`python admin\health_check.py` tests known spam/genuine emails, empty/long/Hindi text and speed.

## 3. Many users, no data leak
The server never logs, saves or shares email text, and never stores passwords or Google tokens.
For public hosting run: `set PUBLIC_MODE=1`, `set HOST=0.0.0.0`, `set ALLOWED_ORIGIN=https://yourdomain.com`, then `python api_server.py`.
Public mode: password (IMAP) login off, feedback off (set `FEEDBACK_ENABLED=1` to allow), 60 requests/minute per IP (`RATE_LIMIT`), 2 MB request limit, CORS limited to your domain.
Must do: put it behind HTTPS (Caddy or nginx, which also passes X-Forwarded-For), keep model files and feedback.csv out of any public folder, and use Sign in with Google (token stays in the user's browser).
This built-in server suits a college demo and dozens of users. For hundreds at once, run several copies behind nginx or move the scoring to a production server (gunicorn/uvicorn). It has not been load-tested.
