from fastapi import FastAPI
from pydantic import BaseModel
import joblib
import re
from urllib.parse import urlparse

app = FastAPI()

model = joblib.load('model.pkl')
vectorizer = joblib.load('vectorizer.pkl')
url_model = joblib.load('url_model.pkl')

class ScanRequest(BaseModel):
    text: str

@app.post('/predict')
def predict(req: ScanRequest):
    vec = vectorizer.transform([req.text])
    pred = model.predict(vec)[0]
    prob = model.predict_proba(vec)[0]
    confidence = round(max(prob) * 100, 2)
    return {"verdict": "Scam" if pred == 1 else "Safe", "confidence": confidence}

def extract_url_features(url):
    parsed = urlparse(url)
    hostname = parsed.hostname or ''
    return [[
        len(url),
        url.count('.'),
        url.count('-'),
        1 if '@' in url else 0,
        1 if re.match(r'^(http|https)://\d+\.\d+\.\d+\.\d+', url) else 0,
        1 if url.startswith('https') else 0,
        sum(c.isdigit() for c in url),
        hostname.count('.'),
        1 if hostname.split('.')[-1] in ['tk', 'ga', 'ml', 'cf', 'xyz', 'icu', 'top', 'ru'] else 0,
    ]]


class URLRequest(BaseModel):
    url: str

@app.post('/predict-url')
def predict_url(req: URLRequest):
    features = extract_url_features(req.url)
    pred = url_model.predict(features)[0]
    prob = url_model.predict_proba(features)[0]
    confidence = round(max(prob) * 100, 2)
    return {"verdict": "Phishing" if pred == 1 else "Legitimate", "confidence": confidence}

# ---------------- NEW: combined analysis ----------------
URL_REGEX = re.compile(
    r'(?:https?://|www\.)[^\s]+|\b[a-z0-9-]+\.(?:com|in|org|net|xyz|tk|ga|ml|cf|icu|top|ru|info|link|click|ly)\b[^\s]*',
    re.I,
)

SCAM_TYPES = {
    "KYC / Bank Account Scam": ["kyc", "aadhaar", "pan", "bank", "account blocked", "account suspended", "atm", "sim"],
    "UPI / Payment Scam": ["upi", "refund", "cashback", "paytm", "phonepe", "gpay", "payment", "wallet"],
    "Lottery / Prize Scam": ["lottery", "winner", "prize", "lucky draw", "inaam", "jeeti", "jeeta", "kbc", "congratulations"],
    "Fake Job Offer": ["job", "hiring", "work from home", "per day", "salary", "registration fee", "part time", "kamaiye", "kamayein"],
    "OTP / Credential Theft": ["otp", "password", "cvv", "pin", "verification code"],
    "Parcel / Delivery Scam": ["parcel", "courier", "customs", "delivery", "package"],
}

ADVICE = {
    "KYC / Bank Account Scam": "Banks never ask you to update KYC through an SMS link. Use your bank's official app or visit the branch.",
    "UPI / Payment Scam": "You never need to enter your UPI PIN to receive money. A PIN is only for sending.",
    "Lottery / Prize Scam": "You cannot win a lottery you never entered. Never pay a fee to claim a prize.",
    "Fake Job Offer": "Genuine employers never ask for a registration or training fee.",
    "OTP / Credential Theft": "Never share your OTP, PIN or password with anyone, even if they say they are from your bank.",
    "Parcel / Delivery Scam": "Check delivery status only on the official courier app or website.",
}
GENERAL_ADVICE = "Do not click the link or share personal details. If you have lost money, call 1930 or report at cybercrime.gov.in."

feature_names = vectorizer.get_feature_names_out()
coefs = model.coef_[0]

def top_scam_words(text, n=5):
    row = vectorizer.transform([text]).tocoo()
    contrib = [(feature_names[j], v * coefs[j]) for j, v in zip(row.col, row.data)]
    contrib = [c for c in contrib if c[1] > 0]
    contrib.sort(key=lambda x: x[1], reverse=True)
    words = []
    for phrase, _ in contrib[:n]:
        for w in phrase.split():
            if w.isdigit() or len(w) < 3 or w in {'http', 'https', 'www', 'com'}:
                continue
            if w not in words:
                words.append(w)
    return words[:8]

def detect_scam_type(text):
    t = text.lower()
    best, best_hits = None, 0
    for name, keys in SCAM_TYPES.items():
        hits = sum(1 for k in keys if re.search(r'\b' + re.escape(k) + r'\b', t))
        if hits > best_hits:
            best, best_hits = name, hits
    return best or "General Phishing / Scam"

@app.post('/analyze')
def analyze(req: ScanRequest):
    text = req.text
    p_scam = float(model.predict_proba(vectorizer.transform([text]))[0][1])

    urls, url_scores = [], []
    for raw in URL_REGEX.findall(text):
        url = raw.rstrip('.,);!?')
        full = url if url.startswith('http') else 'http://' + url
        p_url = float(url_model.predict_proba(extract_url_features(full))[0][1])
        url_scores.append(p_url)
        urls.append({
            "url": url,
            "verdict": "Phishing" if p_url >= 0.5 else "Legitimate",
            "confidence": round(max(p_url, 1 - p_url) * 100, 2),
        })

    scam_score = max([p_scam] + url_scores)
    is_scam = scam_score >= 0.5
    confidence = round((scam_score if is_scam else 1 - scam_score) * 100, 2)

    words = top_scam_words(text) if is_scam else []
    reasons = []
    if words and p_scam >= 0.5:
        reasons.append("Suspicious words: " + ", ".join(words[:5]))
    for u in urls:
        if u["verdict"] == "Phishing":
            reasons.append("Risky link: " + u["url"])
    if not reasons:
        reasons.append("Flagged by ML model based on message patterns" if is_scam else "No strong scam indicators found")

    scam_type = detect_scam_type(text) if is_scam else ""
    advice = (ADVICE.get(scam_type, GENERAL_ADVICE) + " Report cyber fraud: call 1930 or visit cybercrime.gov.in.") if is_scam else ""

    return {
        "verdict": "Scam" if is_scam else "Safe",
        "confidence": confidence,
        "reason": ". ".join(reasons),
        "top_words": words,
        "urls": urls,
        "scam_type": scam_type,
        "advice": advice,
    }