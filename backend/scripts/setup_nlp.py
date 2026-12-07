"""One-time setup (needs internet): download NLTK data. spaCy model is installed via pip (see README)."""
import nltk

for pkg in ("punkt_tab", "stopwords", "wordnet"):
    ok = nltk.download(pkg, quiet=True)
    print(f"NLTK {pkg}: {'OK' if ok else 'FAILED'}")

try:
    import spacy
    spacy.load("en_core_web_sm")
    print("spaCy en_core_web_sm: OK")
except Exception as e:  # noqa
    print("spaCy en_core_web_sm: MISSING ->", e)
    print("Install with:  python -m spacy download en_core_web_sm")
