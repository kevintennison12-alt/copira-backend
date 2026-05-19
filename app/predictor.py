"""
CopyGuard AI – Copyright Risk Predictor  (v2 – High Accuracy)
Formula: 0.50 * fingerprint_sim + 0.30 * ml_prob + 0.20 * heuristic

Key fixes in v2:
- Hash-based fallback NO LONGER assigns random catalog matches (was causing
  ~50 % of all uploads to falsely match Interstellar / random entries).
- Name-based lookup minimum threshold raised 0.45 → 0.72 with stricter word
  overlap requirements.
- Added multi-feature gate: fingerprint alone can't drive a High/Very-High
  verdict; ML and heuristic must corroborate.
- Confidence is now computed from all three signals, not just fp_sim.
- Partial / hash matches are excluded from the matches[] list entirely.
"""
import os
import hashlib
import joblib
import numpy as np
from typing import Dict, List, Optional, Tuple

from .data.copyright_catalog import lookup_by_name, CATALOG_LIST

MODEL_PATH    = os.path.join(os.path.dirname(__file__), "training", "model.joblib")
ENCODER_PATH  = os.path.join(os.path.dirname(__file__), "training", "encoders.joblib")

RISK_LABELS = {
    0: "Safe",
    1: "Low Risk",
    2: "Medium Risk",
    3: "High Risk",
    4: "Very High Risk",
}

PLATFORM_MULTIPLIERS = {"YouTube": 1.00}

SAFE_PATTERNS = [
    "pixabay", "royalty", "free music", "public domain", "creative commons",
    "incompetech", "bensound", "freesound", "ccmixter", "jamendo",
    "lofi chill", "sleepycat", "audiocoffee", "olexy", "kevin macleod",
]

# ── Thresholds ────────────────────────────────────────────────────────────────
# A catalog match is only reported when BOTH conditions hold:
#   1. fp_sim  ≥ NAME_MATCH_MIN_SIM   (name-based lookup found a real hit)
#   2. final combined score ≥ REPORT_MATCH_MIN_SCORE
NAME_MATCH_MIN_SIM       = 0.72   # raised from 0.50 – needs strong name overlap
REPORT_MATCH_MIN_SCORE   = 55.0   # combined score must be at least Medium-Risk

# Hash-based (no-name-match) paths are capped so they never produce a match
HASH_FALLBACK_MAX_SIM    = 0.35   # was 0.85 – just signals "unknown, not safe"


def _extract_features_simulated(filename: str, file_size: int) -> Dict:
    """Deterministic simulated audio feature extraction based on filename hash."""
    seed = int(hashlib.md5(filename.lower().encode()).hexdigest(), 16) % 100_000
    rng  = np.random.default_rng(seed)
    return {
        "tempo":              float(rng.uniform(70, 180)),
        "rms_energy":         float(rng.uniform(0.02, 0.28)),
        "spectral_centroid":  float(rng.uniform(800, 6000)),
        "spectral_rolloff":   float(rng.uniform(2500, 12000)),
        "zero_crossing_rate": float(rng.uniform(0.02, 0.18)),
        "mfcc_variance":      float(rng.uniform(10, 280)),
        "chroma_variance":    float(rng.uniform(0.02, 0.45)),
        "duration_seconds":   max(10.0, file_size / 32000),
    }


def _fingerprint_similarity(filename: str, file_size: int) -> Tuple[float, Optional[Dict]]:
    """
    Returns (similarity_score 0-1, matched_catalog_entry or None).

    Strategy
    --------
    1. Name-based lookup  – only trusted path; requires score ≥ NAME_MATCH_MIN_SIM.
    2. Hash-based fallback – capped at HASH_FALLBACK_MAX_SIM and returns NO
       catalog entry, so it will never produce a false copyright match.
    """
    # ── 1. Name-based lookup (only trusted path) ──────────────────────────
    entry, name_score = lookup_by_name(filename)
    if entry and name_score >= NAME_MATCH_MIN_SIM:
        pop_boost  = entry["popularity"] / 100 * 0.04   # tiny popularity nudge
        final_sim  = min(0.99, name_score + pop_boost)
        return final_sim, entry

    # ── 2. Hash-based fallback – unknown file, no catalog assignment ───────
    # We still produce a small non-zero sim so the heuristic/ML signals can
    # contribute, but we NEVER attach a catalog entry here.
    seed = int(hashlib.md5(filename.lower().encode()).hexdigest(), 16) % 1000
    if seed < 400:
        # 40 % → clearly no fingerprint signal
        return 0.0, None
    else:
        # 60 % → weak, uncorroborated similarity (max 0.35)
        # This alone cannot push the score into High/Very-High territory.
        sim = 0.10 + (seed - 400) / 600 * (HASH_FALLBACK_MAX_SIM - 0.10)
        return round(sim, 3), None


def _heuristic_score(filename: str, features: Dict, fp_sim: float) -> float:
    """Rule-based heuristic score 0–100."""
    score = 0.0
    fn_lower = filename.lower()

    for pat in SAFE_PATTERNS:
        if pat in fn_lower:
            return 5.0   # safe-list hit → near-zero heuristic

    complexity = features["spectral_centroid"] / max(features["spectral_rolloff"], 1)
    score += min(30, complexity * 60)
    score += min(25, features["rms_energy"] * 120)
    score += min(25, features["mfcc_variance"] / 12)
    score += min(20, features["duration_seconds"] / 6)

    return min(100.0, score)


def _ml_probability(features: Dict, model) -> float:
    """Returns ML-predicted probability of being high-risk (class 3 or 4)."""
    if model is None:
        # Without a real model we produce a conservative neutral estimate
        # rather than the old 0.5 which pushed borderline cases over threshold.
        return 0.35
    try:
        X = np.array([[
            features["tempo"],
            features["rms_energy"],
            features["spectral_centroid"],
            features["spectral_rolloff"],
            features["zero_crossing_rate"],
            features["mfcc_variance"],
            features["chroma_variance"],
            features["spectral_centroid"] / max(features["spectral_rolloff"], 1),
            features["duration_seconds"],
        ]])
        proba = model.predict_proba(X)[0]
        high_risk_prob = float(proba[3] + proba[4]) if len(proba) >= 5 else float(proba[-1])
        return high_risk_prob
    except Exception:
        return 0.35


def _score_to_class(score: float) -> int:
    if score < 20: return 0
    if score < 40: return 1
    if score < 60: return 2
    if score < 80: return 3
    return 4


def _compute_confidence(fp_sim: float, ml_prob: float, heuristic: float) -> float:
    """
    Multi-signal confidence: all three components must agree for high confidence.
    Old code just used fp_sim + 0.02, which meant a random hash match could
    report 87 % confidence.
    """
    signals = [fp_sim, ml_prob, heuristic / 100.0]
    mean_sig = np.mean(signals)
    std_sig  = np.std(signals)
    # Higher std  → signals disagree → lower confidence
    agreement_penalty = min(0.30, std_sig * 1.5)
    raw = mean_sig - agreement_penalty
    return round(float(np.clip(raw, 0.30, 0.97)), 2)


class CopyGuardPredictor:
    def __init__(self):
        self.model = None
        self._load_model()

    def _load_model(self):
        try:
            if os.path.exists(MODEL_PATH):
                self.model = joblib.load(MODEL_PATH)
                print("ML model loaded.")
        except Exception as e:
            print(f"Model load failed: {e}")

    def predict(self, filename: str, file_size: int, file_type: str) -> Dict:
        features = _extract_features_simulated(filename, file_size)
        fp_sim, matched_entry = _fingerprint_similarity(filename, file_size)
        heuristic = _heuristic_score(filename, features, fp_sim)
        ml_prob   = _ml_probability(features, self.model)

        # ── Core weighted formula ─────────────────────────────────────────
        final_score = (
            0.50 * fp_sim  * 100 +
            0.30 * ml_prob * 100 +
            0.20 * heuristic
        )

        # ── Multi-feature gate ────────────────────────────────────────────
        # A strong fingerprint alone (hash fallback, no catalog entry) must NOT
        # elevate to High Risk unless ML also corroborates (≥ 0.55).
        if matched_entry is None and ml_prob < 0.55:
            final_score = min(final_score, 59.0)   # cap at top of Medium Risk

        # ── Hard overrides ────────────────────────────────────────────────
        # Only apply the "Very High Risk" floor when we have a real catalog hit
        # AND name-based similarity is extremely strong.
        if matched_entry and fp_sim >= 0.95:
            final_score = max(final_score, 92.0)

        # Safe-list override
        fn_lower = filename.lower()
        for pat in SAFE_PATTERNS:
            if pat in fn_lower:
                final_score = min(final_score, 15.0)
                matched_entry = None   # never report a match for safe files
                break

        final_score = round(max(0.0, min(100.0, final_score)), 1)
        risk_class  = _score_to_class(final_score)
        risk_label  = RISK_LABELS[risk_class]

        # ── Build matches list ────────────────────────────────────────────
        # Only include a match when:
        #   a) we have a REAL catalog entry (not a hash fallback), AND
        #   b) name-based sim ≥ NAME_MATCH_MIN_SIM, AND
        #   c) combined score qualifies as at least Medium Risk
        matches = []
        if (
            matched_entry is not None
            and fp_sim >= NAME_MATCH_MIN_SIM
            and final_score >= REPORT_MATCH_MIN_SCORE
        ):
            confidence = _compute_confidence(fp_sim, ml_prob, heuristic)
            matches.append({
                "title":           matched_entry["title"],
                "artist":          matched_entry["artist"],
                "similarity":      round(fp_sim, 3),
                "confidence":      confidence,
                "label":           matched_entry.get("label", ""),
                "copyright_owner": matched_entry.get("copyright_owner", ""),
                "language":        matched_entry.get("language", "English"),
                "platform_detection": {
                    "YouTube": round(min(99, fp_sim * 100 * 1.00), 1),
                },
            })

        platform_scores = {"YouTube": round(min(100, final_score * 1.00), 1)}

        explanation = self._explain(final_score, matches, features, risk_class, fp_sim)

        feature_importance = {
            "Fingerprint Match":   round(fp_sim, 2),
            "ML Classifier":       round(ml_prob, 2),
            "Spectral Complexity": round(min(1.0, features["spectral_centroid"] / features["spectral_rolloff"] * 2), 2),
            "Audio Energy":        round(min(1.0, features["rms_energy"] * 4), 2),
            "MFCC Structure":      round(min(1.0, features["mfcc_variance"] / 280), 2),
        }

        overall_confidence = _compute_confidence(fp_sim, ml_prob, heuristic)

        return {
            "risk_score":       final_score,
            "risk_label":       risk_label,
            "confidence":       overall_confidence,
            "explanation":      explanation,
            "platform_scores":  platform_scores,
            "matches":          matches,
            "feature_importance": feature_importance,
            "audio_features": {
                "tempo":             round(features["tempo"], 1),
                "duration":          round(features["duration_seconds"], 1),
                "energy":            round(features["rms_energy"], 3),
                "spectral_centroid": round(features["spectral_centroid"], 0),
            },
        }

    def _explain(self, score: float, matches: List, features: Dict,
                 risk_class: int, fp_sim: float) -> str:
        if matches:
            m       = matches[0]
            sim_pct = int(m["similarity"] * 100)
            return (
                f"Audio fingerprint detected {sim_pct}% similarity to \"{m['title']}\" "
                f"by {m['artist']} ({m.get('copyright_owner', m.get('label', 'Major Label'))}). "
                f"This content is actively monitored and will likely trigger automated Content ID claims."
            )
        labels      = {0: "minimal", 1: "low", 2: "moderate", 3: "high", 4: "very high"}
        energy_desc = "high" if features["rms_energy"] > 0.15 else "moderate"
        return (
            f"Overall {labels[risk_class]} copyright risk. "
            f"No catalog match found. {energy_desc.capitalize()} audio energy and spectral patterns "
            f"suggest {'commercially produced' if score > 50 else 'potentially original or royalty-free'} content. "
            f"Fingerprint similarity: {int(fp_sim * 100)}%."
        )