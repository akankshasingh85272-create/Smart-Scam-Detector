import os
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix

# 1. Main dataset (emails)
df1 = pd.read_csv('datasets/Phishing_Email.csv')[['Email Text', 'Email Type']]
df1.columns = ['text', 'label']
df1['label'] = df1['label'].map({'Safe Email': 0, 'Phishing Email': 1})
df1['weight'] = 1

# 2. Our own Indian + Hinglish + approved user-report samples (small, so give them more weight)
extra_files = ['datasets/indian_scam_samples.csv', 'datasets/hinglish_scam_samples.csv', 'datasets/user_reports.csv']
frames = [df1]
for f in extra_files:
    if os.path.exists(f):
        d = pd.read_csv(f)
        d['label'] = d['label'].map({'ham': 0, 'spam': 1})
        d['weight'] = 10
        frames.append(d)

df = pd.concat(frames, ignore_index=True)
df = df.dropna(subset=['text', 'label'])
df = df[df['text'].str.strip().str.lower() != 'empty']
df = df[df['text'].str.strip() != '']
df = df.drop_duplicates(subset=['text'])
print('Total messages:', len(df))
print(df['label'].value_counts())

X_train, X_test, y_train, y_test, w_train, w_test = train_test_split(
    df['text'], df['label'], df['weight'], test_size=0.2, random_state=42, stratify=df['label']
)

vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2), max_features=10000)
X_train_vec = vectorizer.fit_transform(X_train)
X_test_vec = vectorizer.transform(X_test)

model = LogisticRegression(max_iter=1000, class_weight='balanced')
model.fit(X_train_vec, y_train, sample_weight=w_train)

pred = model.predict(X_test_vec)
print(classification_report(y_test, pred, target_names=['Safe', 'Scam']))
print(confusion_matrix(y_test, pred))

joblib.dump(model, 'model.pkl')
joblib.dump(vectorizer, 'vectorizer.pkl')
print('Model saved')
