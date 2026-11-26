# AI-Based Email Spam Detector

Classifies emails as Spam / Not spam using TF-IDF + Naive Bayes / Logistic Regression / Linear SVM.
Best model (by F1, fewest false positives) is saved and used by a Streamlit web app and a Gmail Chrome extension.

## 1. One-time setup
1. Install Python 3.9+ (tick "Add to PATH").
2. Put your dataset in this folder as `email.csv` with columns `text` and `label` (`spam` / `ham`).
   If your column names differ, edit `TEXT_COL` / `LABEL_COL` at the top of `train_model.py`.
3. Double-click `setup_and_train.bat`  (or run `pip install -r requirements.txt` then `python train_model.py`).
   This creates `spam_model.joblib`, `model_report.json`, `model_comparison.csv`, `confusion_matrix.png`.

`modern_emails.csv` (modern genuine + phishing examples) is used automatically, for TRAINING only.

## 2. Web app
Double-click `start_app.bat` (or `streamlit run app.py`). Tabs: Check one email, Check many (CSV), Model performance, Email inbox.

## 3. Gmail extension
1. Double-click `start_server.bat` and keep that window open.
2. Chrome > `chrome://extensions` > turn on Developer mode > Load unpacked > select the `chrome_extension` folder.
3. Open Gmail and press F5.

Rows turn red / yellow / green with a % badge; opened emails show a banner.

### ON / OFF
- Button at the bottom-right of Gmail: "Spam Checker: ON/OFF".
- "Turn OFF" button inside the banner of an opened email.
- Extension icon in the Chrome toolbar > "Check my Gmail" checkbox (also sensitivity and extra trusted domains).

After editing extension files, click the reload icon on `chrome://extensions` and refresh Gmail.

## Files
- preprocess.py - text cleaning (shared by training and prediction)
- train_model.py - training, tuning, evaluation, saving
- app.py - Streamlit interface
- api_server.py - local API (127.0.0.1:8000) for the extension
- imap_helper.py, outlook_helper.py - read-only mailbox access
- trusted.py - trusted sender domains
- make_modern_data.py - regenerates modern_emails.csv
- chrome_extension/ - Gmail extension

## Limitations
- Older dataset: some modern notifications can still score high; trusted-sender list reduces this.
- Text only; sender spoofing is not detected.
- Gmail inbox rows are scored on subject + snippet only.
- Extension depends on Gmail's page structure.
- Future scope: BERT, SPF/DKIM checks, Gmail API, hosted service.

## New web interface
Run `start_server.bat`; the browser opens at http://127.0.0.1:8000 with light/dark mode, CSV check, performance and extension download.
The Streamlit app (`start_app.bat`) is still available; it also supports Outlook sign-in.

## Extra sections
- GOOGLE_SETUP.md: set up Sign in with Google (Gmail API).
- admin/ADMIN_README.md: re-train the model, bug check, hosting for many users safely.
