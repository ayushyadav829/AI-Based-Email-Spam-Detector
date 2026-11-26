# Deploy on Render (free)
1. Set the scikit-learn version in `requirements-server.txt` to the one you trained with (`pip show scikit-learn`).
2. Push the project to a PUBLIC GitHub repo. It must contain `spam_model.joblib`, `model_report.json`, `web/`, `chrome_extension/` and the .py files. Do not upload passwords or feedback.csv.
3. render.com > New > Blueprint (or Web Service) > connect the repo. `render.yaml` sets everything.
4. After the build you get a link like https://ai-email-spam-detector.onrender.com. Open it, it shows "Server online".
Notes: free plan sleeps after ~15 min idle (first open takes about 50 s, so open it once before the demo).
Public mode turns off password login and feedback saving, and limits 60 requests/min per IP.
The Chrome extension still talks to a local server (start_server.bat); the hosted site is the web app.
