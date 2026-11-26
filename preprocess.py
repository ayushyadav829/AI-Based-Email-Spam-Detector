"""Text cleaning used by BOTH training and the app (must stay identical)."""
import re
import string
from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

_stemmer = PorterStemmer()
_URL = re.compile(r"(https?://\S+|www\.\S+)")
_HTML = re.compile(r"<[^>]+>")
_EMAIL = re.compile(r"\S+@\S+")
_NUM = re.compile(r"\d+")
_PUNCT = str.maketrans("", "", string.punctuation)


def clean_text(text: str) -> str:
    text = str(text).lower()
    text = _HTML.sub(" ", text)
    text = _URL.sub(" urltoken ", text)      # keep a marker: links are a spam signal
    text = _EMAIL.sub(" emailtoken ", text)
    text = _NUM.sub(" numtoken ", text)
    text = text.translate(_PUNCT)
    words = [w for w in text.split() if w not in ENGLISH_STOP_WORDS and len(w) > 1]
    return " ".join(_stemmer.stem(w) for w in words)
