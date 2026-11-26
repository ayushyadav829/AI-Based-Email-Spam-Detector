"""Quick bug check. Run:  python admin/health_check.py   (server does not need to be running)"""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT); sys.path.insert(0, ROOT)
import joblib
from preprocess import clean_text

m = joblib.load("spam_model.joblib")["model"]
SPAM = ["URGENT! You won $1,000,000. Click http://win-now.example and send your bank details today",
        "Your account is suspended. Verify your password immediately at http://secure-login.example"]
HAM = ["Hi team, the review is moved to Thursday 3 pm in room 204. Please bring your report.",
       "Thanks for your order. It will be delivered on Friday."]
fails = 0
def check(name, ok):
    global fails
    print(("PASS  " if ok else "FAIL  ") + name); fails += (not ok)

p = lambda t: m.predict_proba([clean_text(t)])[0][1]
for t in SPAM: check("spam caught: " + t[:45], p(t) >= 0.5)
for t in HAM:  check("genuine passed: " + t[:45], p(t) < 0.5)
for name, t in [("empty text", ""), ("only symbols", "!!!???"), ("very long text", "free money " * 5000), ("unicode / Hindi", "नमस्ते आपका ऑर्डर आ गया है 🎉")]:
    try: m.predict_proba([clean_text(t)]); check("no crash on " + name, True)
    except Exception as e: check(f"no crash on {name} ({e})", False)
t0 = time.time(); m.predict_proba([clean_text(SPAM[0])] * 200); ms = (time.time() - t0) * 1000
check(f"speed: 200 emails in {ms:.0f} ms", ms < 3000)
print("\nALL GOOD" if not fails else f"\n{fails} CHECK(S) FAILED: retrain or check the data")
