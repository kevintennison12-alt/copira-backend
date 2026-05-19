"""
Train CopyGuard AI copyright risk model.
Run: python app/training/train_model.py  (from backend/ directory)
"""
import os
import sys
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, VotingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
TRAINING_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(DATA_DIR, "training_dataset.csv")
MODEL_PATH = os.path.join(TRAINING_DIR, "model.joblib")
ENCODER_PATH = os.path.join(TRAINING_DIR, "encoders.joblib")


def generate_dataset(n: int = 10000) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    rows = []

    for _ in range(n):
        # Simulate audio features
        tempo = float(rng.uniform(60, 200))
        rms_energy = float(rng.exponential(0.08))
        rms_energy = min(0.5, rms_energy)
        spectral_centroid = float(rng.uniform(500, 8000))
        spectral_rolloff = float(rng.uniform(2000, 15000))
        zcr = float(rng.uniform(0.01, 0.2))
        mfcc_variance = float(rng.uniform(5, 300))
        chroma_variance = float(rng.uniform(0.01, 0.5))
        spectral_complexity = spectral_centroid / max(spectral_rolloff, 1)
        duration = float(rng.exponential(45))
        duration = max(5, min(600, duration))

        # Fingerprint match (simulated)
        has_match = bool(rng.random() < 0.45)
        match_similarity = float(rng.uniform(0.7, 0.99)) if has_match else 0.0

        # Compute risk score
        score = 0.0
        score += match_similarity * 40
        score += min(1.0, spectral_complexity * 2) * 20
        score += min(1.0, rms_energy * 5) * 15
        score += min(1.0, duration / 120) * 10
        score += min(1.0, mfcc_variance / 200) * 15

        noise = rng.normal(0, 3)
        score = max(0, min(100, score + noise))

        if score < 20: risk_class = 0
        elif score < 40: risk_class = 1
        elif score < 60: risk_class = 2
        elif score < 80: risk_class = 3
        else: risk_class = 4

        rows.append({
            "tempo": round(tempo, 2),
            "rms_energy": round(rms_energy, 4),
            "spectral_centroid": round(spectral_centroid, 2),
            "spectral_rolloff": round(spectral_rolloff, 2),
            "zero_crossing_rate": round(zcr, 4),
            "mfcc_variance": round(mfcc_variance, 2),
            "chroma_variance": round(chroma_variance, 4),
            "spectral_complexity": round(spectral_complexity, 4),
            "duration_seconds": round(duration, 1),
            "copyright_risk_class": risk_class,
        })

    return pd.DataFrame(rows)


def train():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(TRAINING_DIR, exist_ok=True)

    if os.path.exists(DATASET_PATH):
        df = pd.read_csv(DATASET_PATH)
        print(f"Loaded existing dataset: {len(df)} rows")
    else:
        print("Generating 10,000-row training dataset...")
        df = generate_dataset(10000)
        df.to_csv(DATASET_PATH, index=False)
        print(f"Saved to {DATASET_PATH}")

    features = [
        "tempo", "rms_energy", "spectral_centroid", "spectral_rolloff",
        "zero_crossing_rate", "mfcc_variance", "chroma_variance",
        "spectral_complexity", "duration_seconds",
    ]
    X = df[features].values
    y = df["copyright_risk_class"].values

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    print("Training ensemble model (Random Forest + Gradient Boosting)...")

    rf = RandomForestClassifier(n_estimators=200, max_depth=12, min_samples_split=5, random_state=42, n_jobs=-1)
    gb = GradientBoostingClassifier(n_estimators=100, max_depth=5, learning_rate=0.1, random_state=42)

    # Try XGBoost if available
    try:
        from xgboost import XGBClassifier
        xgb = XGBClassifier(n_estimators=100, max_depth=6, learning_rate=0.1, random_state=42,
                            eval_metric="mlogloss", verbosity=0)
        model = VotingClassifier(
            estimators=[("rf", rf), ("gb", gb), ("xgb", xgb)],
            voting="soft",
        )
        print("Using RF + GB + XGBoost ensemble")
    except ImportError:
        model = VotingClassifier(
            estimators=[("rf", rf), ("gb", gb)],
            voting="soft",
        )
        print("Using RF + GB ensemble (XGBoost not available)")

    pipeline = Pipeline([("scaler", StandardScaler()), ("model", model)])
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"\nAccuracy: {acc:.4f}")
    print(classification_report(y_test, y_pred,
          target_names=["Safe", "Low Risk", "Medium Risk", "High Risk", "Very High Risk"]))

    joblib.dump(pipeline, MODEL_PATH)
    joblib.dump({"features": features}, ENCODER_PATH)
    print(f"\nModel saved → {MODEL_PATH}")


if __name__ == "__main__":
    train()
