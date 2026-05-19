"""
CopyGuard AI – Smart Royalty-Free Recommender  (v4)

Fixes vs v3:
- Every track dict now includes `mood` and `source` fields that the
  Alternative Pydantic schema requires (even though they're now Optional,
  sending them keeps the API response rich and consistent).
- `filename` field also included so the frontend audio player can key on it.
"""

import os
import random
from typing import List, Dict, Optional

BASE_DIR  = os.path.dirname(os.path.dirname(__file__))
MEDIA_DIR = os.path.join(BASE_DIR, "media")

VALID_EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac")

# ── Master track registry ─────────────────────────────────────────────────────
TRACK_REGISTRY = [
    {
        "filename": "retro_pop_vibes.mp3",
        "title":    "Retro Pop Vibes",
        "artist":   "CopyGuard Originals",
        "genre":    "Synthwave / Pop",
        "mood":     "Upbeat & Catchy",
        "source":   "CopyGuard Originals",
        "moods":    ["upbeat", "catchy", "energetic", "pop", "retro", "synth"],
        "languages":["english"],
        "targets":  ["ed sheeran", "taylor swift", "pop", "shape of you",
                     "shake it off", "anti-hero"],
    },
    {
        "filename": "lofi_sunset_drive.mp3",
        "title":    "Lofi Sunset Drive",
        "artist":   "CopyGuard Originals",
        "genre":    "Lofi Hip-Hop",
        "mood":     "Chill & Relaxed",
        "source":   "CopyGuard Originals",
        "moods":    ["chill", "relaxed", "study", "evening", "smooth", "lofi"],
        "languages":["english"],
        "targets":  ["the weeknd", "post malone", "r&b", "hip-hop",
                     "blinding lights", "starboy"],
    },
    {
        "filename": "cinematic_epic_horizon.mp3",
        "title":    "Cinematic Epic Horizon",
        "artist":   "CopyGuard Originals",
        "genre":    "Orchestral / Epic",
        "mood":     "Epic & Dramatic",
        "source":   "CopyGuard Originals",
        "moods":    ["epic", "cinematic", "dramatic", "orchestral", "score", "grand"],
        "languages":["english"],
        "targets":  ["hans zimmer", "cinematic", "interstellar", "time",
                     "he's a pirate", "inception", "dune"],
    },
    {
        "filename": "acoustic_warm_sunshine.mp3",
        "title":    "Acoustic Warm Sunshine",
        "artist":   "CopyGuard Originals",
        "genre":    "Acoustic Indie",
        "mood":     "Warm & Mellow",
        "source":   "CopyGuard Originals",
        "moods":    ["warm", "soft", "acoustic", "indie", "mellow", "feel-good"],
        "languages":["english"],
        "targets":  ["coldplay", "ed sheeran", "fix you", "yellow",
                     "photograph", "alternative rock"],
    },
    {
        "filename": "cyberpunk_neon_pulse.mp3",
        "title":    "Cyberpunk Neon Pulse",
        "artist":   "CopyGuard Originals",
        "genre":    "Electronic / Dark",
        "mood":     "Dark & Intense",
        "source":   "CopyGuard Originals",
        "moods":    ["dark", "electronic", "intense", "edgy", "futuristic", "electropop"],
        "languages":["english"],
        "targets":  ["billie eilish", "imagine dragons", "electropop",
                     "bad guy", "believer", "radioactive"],
    },
    {
        "filename": "bollywood_flute_romance.mp3",
        "title":    "Bollywood Flute Romance",
        "artist":   "CopyGuard Originals",
        "genre":    "Indian Classical Fusion",
        "mood":     "Romantic & Soulful",
        "source":   "CopyGuard Originals",
        "moods":    ["romantic", "soulful", "flute", "classical", "fusion", "emotional"],
        "languages":["hindi", "bollywood", "indian"],
        "targets":  ["arijit singh", "kesariya", "tum hi ho", "bollywood",
                     "channa mereya", "hawayein", "shayad"],
    },
    {
        "filename": "punjabi_bhangra_beat.mp3",
        "title":    "Punjabi Bhangra Beat",
        "artist":   "CopyGuard Originals",
        "genre":    "Desi Hip-Hop / Pop",
        "mood":     "Energetic & Festive",
        "source":   "CopyGuard Originals",
        "moods":    ["energetic", "festive", "dance", "bhangra", "upbeat", "desi"],
        "languages":["punjabi", "hindi", "indian"],
        "targets":  ["ap dhillon", "diljit dosanjh", "brown munde",
                     "punjabi", "lehanga", "excuses"],
    },
    {
        "filename": "telugu_folk_groove.mp3",
        "title":    "Telugu Folk Groove",
        "artist":   "CopyGuard Originals",
        "genre":    "Regional Folk Fusion",
        "mood":     "Folk & Festive",
        "source":   "CopyGuard Originals",
        "moods":    ["folk", "festive", "upbeat", "dance", "regional", "groove"],
        "languages":["telugu", "indian"],
        "targets":  ["naatu naatu", "srivalli", "anirudh", "telugu",
                     "rowdy baby", "saami saami"],
    },
    {
        "filename": "tamil_kuthu_energy.mp3",
        "title":    "Tamil Kuthu Energy",
        "artist":   "CopyGuard Originals",
        "genre":    "High-Energy Percussion",
        "mood":     "High-Energy & Dance",
        "source":   "CopyGuard Originals",
        "moods":    ["high-energy", "dance", "percussion", "kuthu", "festive", "intense"],
        "languages":["tamil", "indian"],
        "targets":  ["rowdy baby", "kaavaalaa", "arabic kuthu",
                     "anirudh", "tamil", "vaathi coming"],
    },
    {
        "filename": "malayalam_breeze_melody.mp3",
        "title":    "Malayalam Breeze Melody",
        "artist":   "CopyGuard Originals",
        "genre":    "Soft Acoustic / Ambient",
        "mood":     "Soft & Peaceful",
        "source":   "CopyGuard Originals",
        "moods":    ["soft", "ambient", "melodic", "peaceful", "emotional", "gentle"],
        "languages":["malayalam", "indian"],
        "targets":  ["malare", "vineeth sreenivasan", "shaan rahman",
                     "malayalam", "jimikki kammal"],
    },
    {
        "filename": "corporate_uplifting_inspiring.mp3",
        "title":    "Corporate Uplifting Inspiring",
        "artist":   "CopyGuard Originals",
        "genre":    "Commercial Pop",
        "mood":     "Uplifting & Motivational",
        "source":   "CopyGuard Originals",
        "moods":    ["uplifting", "inspiring", "motivational", "corporate", "bright", "pop"],
        "languages":["english"],
        "targets":  ["maroon 5", "katy perry", "sugar", "firework",
                     "roar", "uptown funk"],
    },
    {
        "filename": "urban_trap_shadows.mp3",
        "title":    "Urban Trap Shadows",
        "artist":   "CopyGuard Originals",
        "genre":    "Hip-Hop / Trap",
        "mood":     "Dark & Moody",
        "source":   "CopyGuard Originals",
        "moods":    ["dark", "trap", "urban", "hip-hop", "moody", "bass"],
        "languages":["english"],
        "targets":  ["drake", "kendrick lamar", "hip-hop", "trap",
                     "god's plan", "humble", "not like us"],
    },
    {
        "filename": "kannada_sandalwood_strings.mp3",
        "title":    "Kannada Sandalwood Strings",
        "artist":   "CopyGuard Originals",
        "genre":    "Melodic Instrumental",
        "mood":     "Melodic & Emotional",
        "source":   "CopyGuard Originals",
        "moods":    ["melodic", "strings", "instrumental", "classical", "soft", "emotional"],
        "languages":["kannada", "indian"],
        "targets":  ["belageddu", "vijay prakash", "kannada",
                     "mungaru male", "jothe jotheyali"],
    },
    {
        "filename": "chillhop_study_session.mp3",
        "title":    "Chillhop Study Session",
        "artist":   "CopyGuard Originals",
        "genre":    "Chill R&B / Chillhop",
        "mood":     "Chill & Focused",
        "source":   "CopyGuard Originals",
        "moods":    ["chill", "study", "smooth", "r&b", "laid-back", "focus"],
        "languages":["english"],
        "targets":  ["rihanna", "ariana grande", "r&b", "pop",
                     "diamonds", "7 rings", "thank u next"],
    },
    {
        "filename": "classical_piano_solitude.mp3",
        "title":    "Classical Piano Solitude",
        "artist":   "CopyGuard Originals",
        "genre":    "Minimalist Piano",
        "mood":     "Sad & Emotional",
        "source":   "CopyGuard Originals",
        "moods":    ["sad", "emotional", "cinematic", "piano", "solitude", "minimalist"],
        "languages":["english"],
        "targets":  ["classical", "emotional", "cinematic", "piano",
                     "someone like you", "adele", "easy on me"],
    },
]


def _available_tracks() -> List[Dict]:
    if not os.path.exists(MEDIA_DIR):
        return TRACK_REGISTRY
    on_disk = {f.lower() for f in os.listdir(MEDIA_DIR)
               if f.lower().endswith(VALID_EXTENSIONS)}
    return [t for t in TRACK_REGISTRY if t["filename"].lower() in on_disk]


def _score_track(track: Dict, language: str,
                 mood_keywords: List[str],
                 target_keywords: List[str]) -> float:
    score = 0.0
    for lang in track["languages"]:
        if lang in language or language in lang:
            score += 0.45
            break
    for tgt in track["targets"]:
        for kw in target_keywords:
            if kw and (kw in tgt or tgt in kw):
                score += 0.30
                break
    for mood in track["moods"]:
        if mood in mood_keywords:
            score += 0.05
    return min(1.0, score)


def _build_context(prediction: Optional[Dict]) -> Dict:
    if not prediction:
        return {"language": "english", "moods": [], "targets": []}

    language = "english"
    moods: List[str]   = []
    targets: List[str] = []

    matches = prediction.get("matches", [])
    if matches:
        m        = matches[0]
        language = m.get("language", "english").lower()
        targets  = [
            m.get("artist", "").lower(),
            m.get("title",  "").lower(),
        ]

    features = prediction.get("audio_features", {})
    tempo    = features.get("tempo", 120)
    energy   = features.get("energy", 0.1)

    if tempo > 140 or energy > 0.20:
        moods += ["energetic", "upbeat", "dance", "intense", "festive"]
    elif tempo < 90 or energy < 0.06:
        moods += ["chill", "soft", "ambient", "sad", "melodic", "study"]
    else:
        moods += ["smooth", "warm", "pop", "feel-good", "uplifting"]

    return {"language": language, "moods": moods, "targets": targets}


def _build_response(t: Dict) -> Dict:
    """Build the full response dict that matches the Alternative schema."""
    return {
        "title":        t["title"],
        "artist":       t["artist"],
        "genre":        t["genre"],
        "mood":         t["mood"],          # ← was missing before
        "source":       t["source"],        # ← was missing before
        "risk_score":   0.0,
        "audio_url":    f"/media/{t['filename']}",
        "download_url": f"/media/{t['filename']}",
        "filename":     t["filename"],
    }


def get_alternatives(filename: str = "",
                     prediction: Optional[Dict] = None,
                     limit: int = 4) -> List[Dict]:
    available   = _available_tracks()
    upload_base = os.path.basename(filename).lower()
    available   = [t for t in available if t["filename"].lower() != upload_base]

    if not available:
        return []

    ctx = _build_context(prediction)

    scored = [
        (_score_track(t,
                      language        = ctx["language"],
                      mood_keywords   = ctx["moods"],
                      target_keywords = ctx["targets"])
         + random.uniform(0, 0.04),
         t)
        for t in available
    ]
    scored.sort(key=lambda x: x[0], reverse=True)

    top = [t for _, t in scored[:limit]]

    if len(top) < limit:
        rest = [t for _, t in scored[limit:]]
        random.shuffle(rest)
        top += rest[: limit - len(top)]

    return [_build_response(t) for t in top]


def get_local_library() -> List[Dict]:
    return [_build_response(t) for t in _available_tracks()]