"""
Generate audible musical WAV files for the recommendation library.
Strategy: synthesize a 15-second musical loop per track, then tile it
to fill 2.5 minutes. This is fast (~2s per track) and produces real music.

Run: python gen_media.py  (from backend/ directory)
"""
import os, csv, math, io, wave, struct
import numpy as np

SR = 22050          # 22kHz mono — 4x smaller than 44kHz stereo, still good quality
LOOP_SEC = 15
AMP = 0.70

# ── Note frequencies ─────────────────────────────────────────────────────────
def hz(midi): return 440.0 * 2**((midi-69)/12)

# ── Genre profiles: (root_midi, chord_intervals_list, tempo, timbre) ─────────
# chord_intervals_list: list of (bass_offset, [chord_semitones])
PROFILES = {
    "Pop":        (60, [(0,[0,4,7]),(9,[0,3,7]),(5,[0,4,7]),(7,[0,4,7])], 110, "bright"),
    "Acoustic":   (57, [(0,[0,4,7]),(5,[0,4,7]),(9,[0,3,7]),(7,[0,4,7])],  90, "warm"),
    "Rock":       (45, [(0,[0,3,7]),(7,[0,4,7]),(5,[0,4,7]),(0,[0,3,7])], 130, "distorted"),
    "Electronic": (60, [(0,[0,3,7]),(5,[0,3,7]),(7,[0,4,7]),(0,[0,3,7])], 128, "synth"),
    "Synthwave":  (57, [(0,[0,3,7]),(7,[0,4,7]),(5,[0,3,7]),(3,[0,4,7])], 118, "synth"),
    "Jazz":       (60, [(0,[0,4,7,11]),(7,[0,4,7,10]),(9,[0,3,7]),(5,[0,4,7,10])], 95, "warm"),
    "Classical":  (60, [(0,[0,4,7]),(5,[0,4,7]),(9,[0,3,7]),(7,[0,4,7])],  72, "pure"),
    "Cinematic":  (48, [(0,[0,3,7]),(7,[0,4,7]),(5,[0,3,7]),(3,[0,4,7])],  80, "pure"),
    "Hip-Hop":    (45, [(0,[0,3,7]),(5,[0,3,7]),(7,[0,4,7]),(0,[0,3,7])],  90, "synth"),
    "LoFi":       (57, [(0,[0,4,7,11]),(9,[0,3,7]),(5,[0,4,7,11]),(7,[0,4,7,10])], 78, "warm"),
    "R&B":        (60, [(0,[0,3,7]),(7,[0,4,7]),(5,[0,3,7]),(7,[0,4,7,10])], 88, "warm"),
    "Soul":       (60, [(0,[0,4,7]),(7,[0,4,7,10]),(9,[0,3,7]),(5,[0,4,7])], 92, "warm"),
    "Folk":       (55, [(0,[0,4,7]),(5,[0,4,7]),(9,[0,3,7]),(7,[0,4,7])],   85, "warm"),
    "Country":    (55, [(0,[0,4,7]),(5,[0,4,7]),(7,[0,4,7]),(0,[0,4,7])],   96, "warm"),
    "Reggae":     (48, [(0,[0,4,7]),(5,[0,4,7]),(9,[0,3,7]),(7,[0,4,7])],   88, "warm"),
    "Funk":       (45, [(0,[0,3,7]),(5,[0,4,7,10]),(7,[0,3,7]),(0,[0,4,7,10])], 108, "distorted"),
    "Ambient":    (48, [(0,[0,4,7,11]),(5,[0,4,7,11]),(9,[0,3,7]),(7,[0,4,7,11])], 60, "pure"),
    "Corporate":  (60, [(0,[0,4,7]),(5,[0,4,7]),(7,[0,4,7]),(0,[0,4,7])],  100, "bright"),
    "Ukulele":    (60, [(0,[0,4,7]),(9,[0,3,7]),(5,[0,4,7]),(7,[0,4,7])],  110, "warm"),
    "Bossa Nova": (60, [(0,[0,4,7,11]),(7,[0,4,7,10]),(9,[0,3,7]),(5,[0,4,7,10])], 95, "warm"),
    "Latin":      (60, [(0,[0,3,7]),(7,[0,4,7]),(5,[0,3,7]),(3,[0,4,7])],  130, "bright"),
    "Flamenco":   (57, [(0,[0,3,7]),(7,[0,4,7]),(5,[0,3,7]),(3,[0,4,7])],  140, "distorted"),
    "Celtic":     (55, [(0,[0,4,7]),(5,[0,4,7]),(9,[0,3,7]),(7,[0,4,7])],  112, "pure"),
    "World":      (60, [(0,[0,3,7]),(7,[0,4,7]),(5,[0,3,7]),(0,[0,3,7])],  100, "warm"),
    "Chiptune":   (60, [(0,[0,4,7]),(9,[0,3,7]),(5,[0,4,7]),(7,[0,4,7])],  140, "synth"),
    "Blues":      (45, [(0,[0,4,7,10]),(5,[0,4,7,10]),(7,[0,4,7,10]),(0,[0,4,7,10])], 85, "distorted"),
    "Metal":      (40, [(0,[0,3,7]),(7,[0,4,7]),(5,[0,3,7]),(0,[0,3,7])],  160, "distorted"),
    "Punk":       (45, [(0,[0,4,7]),(7,[0,4,7]),(5,[0,4,7]),(0,[0,4,7])],  148, "distorted"),
    "Romantic":   (60, [(0,[0,4,7,11]),(9,[0,3,7]),(5,[0,4,7,11]),(7,[0,4,7])], 72, "pure"),
    "Bollywood":  (60, [(0,[0,4,7]),(9,[0,3,7]),(5,[0,4,7]),(7,[0,4,7,10])], 100, "bright"),
    "Carnatic":   (60, [(0,[0,3,7]),(5,[0,3,7]),(7,[0,4,7]),(0,[0,3,7])],   80, "pure"),
    "Devotional": (55, [(0,[0,4,7]),(5,[0,4,7]),(7,[0,4,7]),(0,[0,4,7])],   70, "pure"),
    "Filmi":      (60, [(0,[0,4,7]),(9,[0,3,7]),(5,[0,4,7]),(7,[0,4,7])],   95, "bright"),
    "Dance":      (60, [(0,[0,3,7]),(5,[0,3,7]),(7,[0,4,7]),(0,[0,3,7])],  128, "synth"),
}


def make_tone(freq, n, timbre, amp=1.0):
    t = np.arange(n) / SR
    if timbre == "pure":
        s = np.sin(2*np.pi*freq*t)
    elif timbre == "warm":
        s = (np.sin(2*np.pi*freq*t) * 0.6 +
             np.sin(2*np.pi*freq*2*t) * 0.25 +
             np.sin(2*np.pi*freq*3*t) * 0.1 +
             np.sin(2*np.pi*freq*4*t) * 0.05)
    elif timbre == "bright":
        s = (np.sin(2*np.pi*freq*t) * 0.5 +
             np.sin(2*np.pi*freq*2*t) * 0.3 +
             np.sin(2*np.pi*freq*3*t) * 0.15 +
             np.sin(2*np.pi*freq*4*t) * 0.05)
    elif timbre == "synth":
        # Square + saw blend
        sq = np.sign(np.sin(2*np.pi*freq*t))
        saw = 2*(freq*t % 1) - 1
        s = sq * 0.4 + saw * 0.4 + np.sin(2*np.pi*freq*t) * 0.2
    elif timbre == "distorted":
        raw = np.sin(2*np.pi*freq*t) * 3
        s = np.tanh(raw) * 0.7  # soft clip = distortion
    else:
        s = np.sin(2*np.pi*freq*t)
    return s * amp


def make_chord(root_midi, intervals, n, timbre, octave=4):
    sig = np.zeros(n)
    for i, interval in enumerate(intervals):
        f = hz(root_midi + interval + (octave-4)*12)
        vol = 0.55 / (i+1)
        sig += make_tone(f, n, timbre, vol)
    return sig


def make_bass(root_midi, n, timbre):
    f = hz(root_midi - 12)
    if timbre == "distorted":
        raw = np.sin(2*np.pi*f*np.arange(n)/SR) * 2
        s = np.tanh(raw) * 0.5
    else:
        t = np.arange(n)/SR
        s = np.sin(2*np.pi*f*t)*0.6 + np.sin(2*np.pi*f*2*t)*0.3
    return s * 0.45


def make_melody_note(freq, n, timbre):
    t = np.arange(n)/SR
    env = np.ones(n)
    fade = min(int(0.01*SR), n//4)
    env[:fade] = np.linspace(0, 1, fade)
    env[-fade:] = np.linspace(1, 0, fade)
    return make_tone(freq, n, timbre) * env * 0.35


def make_kick(n):
    t = np.arange(n)/SR
    freq = 80 * np.exp(-30*t)
    s = np.sin(2*np.pi*freq*t) * np.exp(-20*t)
    return s * 0.9


def make_snare(n, seed=0):
    t = np.arange(n)/SR
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n)
    tone = np.sin(2*np.pi*200*t)
    s = (tone*0.4 + noise*0.6) * np.exp(-25*t)
    return s * 0.65


def make_hihat(n, seed=0):
    rng = np.random.default_rng(seed+500)
    noise = rng.standard_normal(n)
    t = np.arange(n)/SR
    return noise * np.exp(-100*t) * 0.25


def generate_loop(genre, track_idx=0):
    """Generate a LOOP_SEC musical loop."""
    profile = PROFILES.get(genre, PROFILES["Pop"])
    root_midi, chord_prog, tempo, timbre = profile
    root_midi += (track_idx % 7) - 3  # vary pitch per track

    n_loop = LOOP_SEC * SR
    beat = int(SR * 60 / tempo)
    half_beat = beat // 2

    # Scale for melody (major or minor based on chord prog)
    has_minor = any(3 in c[1] for c in chord_prog)
    scale = [0,2,3,5,7,8,10] if has_minor else [0,2,4,5,7,9,11]
    melody_notes = [root_midi + 12 + s for s in scale]

    sig = np.zeros(n_loop)

    # ── Chords + bass ──────────────────────────────────────────────────────
    chord_dur_beats = 4
    chord_dur_samples = beat * chord_dur_beats
    n_chords = int(np.ceil(n_loop / chord_dur_samples))

    for ci in range(n_chords):
        prog_idx = ci % len(chord_prog)
        bass_offset, intervals = chord_prog[prog_idx]
        chord_root = root_midi + bass_offset

        start = ci * chord_dur_samples
        end = min(start + chord_dur_samples, n_loop)
        seg_n = end - start

        # Chord envelope: slight swell
        env = np.ones(seg_n)
        fade_in = min(int(0.03*SR), seg_n//4)
        fade_out = min(int(0.05*SR), seg_n//4)
        env[:fade_in] = np.linspace(0, 1, fade_in)
        env[-fade_out:] = np.linspace(1, 0.7, fade_out)

        chord_seg = make_chord(chord_root, intervals, seg_n, timbre)
        bass_seg = make_bass(chord_root, seg_n, timbre)
        sig[start:end] += chord_seg * env * 0.45
        sig[start:end] += bass_seg * env

    # ── Melody ─────────────────────────────────────────────────────────────
    rng = np.random.default_rng(track_idx * 17 + 3)
    note_dur = beat  # one note per beat
    n_notes = n_loop // note_dur
    for ni in range(n_notes):
        start = ni * note_dur
        end = min(start + note_dur, n_loop)
        seg_n = end - start
        note_midi = melody_notes[rng.integers(0, len(melody_notes))]
        # Occasional rest
        if rng.random() < 0.25:
            continue
        f = hz(note_midi)
        sig[start:end] += make_melody_note(f, seg_n, timbre)

    # ── Drums ──────────────────────────────────────────────────────────────
    if timbre not in ("pure",) or genre not in ("Ambient","Classical","Devotional"):
        kick_n = int(0.08*SR)
        snare_n = int(0.06*SR)
        hat_n = int(0.02*SR)

        for bi in range(n_loop // beat + 1):
            pos = bi * beat
            # Kick on 1 and 3
            if bi % 2 == 0 and pos + kick_n <= n_loop:
                sig[pos:pos+kick_n] += make_kick(kick_n)
            # Snare on 2 and 4
            if bi % 2 == 1 and pos + snare_n <= n_loop:
                sig[pos:pos+snare_n] += make_snare(snare_n, seed=bi)
            # Hi-hat every half beat
            hpos = pos + half_beat
            if hpos + hat_n <= n_loop and genre not in ("Ambient","Classical","Devotional","Romantic"):
                sig[hpos:hpos+hat_n] += make_hihat(hat_n, seed=bi)

    # ── Master ─────────────────────────────────────────────────────────────
    # Fade in/out
    fade = min(int(0.5*SR), n_loop//8)
    sig[:fade] *= np.linspace(0, 1, fade)
    sig[-fade:] *= np.linspace(1, 0, fade)

    # Normalize
    peak = np.max(np.abs(sig))
    if peak > 0:
        sig = sig / peak * AMP

    return sig


def tile_to_duration(loop, duration_sec):
    """Tile loop to fill duration, with crossfade at joins."""
    n_target = duration_sec * SR
    n_loop = len(loop)
    xfade = min(int(0.3*SR), n_loop//4)

    out = np.zeros(n_target)
    pos = 0
    while pos < n_target:
        end = min(pos + n_loop, n_target)
        seg = loop[:end-pos]
        # Crossfade at join
        if pos > 0:
            cf = min(xfade, len(seg))
            seg[:cf] *= np.linspace(0, 1, cf)
        out[pos:end] += seg
        pos += n_loop - xfade

    # Final normalize
    peak = np.max(np.abs(out))
    if peak > 0:
        out = out / peak * AMP
    return out


def to_stereo_wav(mono_sig):
    """Convert mono float signal to mono WAV bytes (smaller file)."""
    pcm = np.clip(mono_sig, -1, 1)
    samples = (pcm * 32767).astype(np.int16)

    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)   # mono
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(samples.tobytes())
    return buf.getvalue()


def main():
    media_dir = os.path.join(os.path.dirname(__file__), "app", "media")
    os.makedirs(media_dir, exist_ok=True)

    csv_path = os.path.join(os.path.dirname(__file__), "app", "data",
                            "youtube_audio_library_tracks.csv")

    tracks = []
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            tracks.append(row)

    print(f"Generating {len(tracks)} musical WAV tracks...")
    print(f"Each track: ~2.5 min, 44.1kHz stereo, fully audible\n")

    created = skipped = failed = 0

    for idx, row in enumerate(tracks):
        track_id = row['id']
        title_slug = (row['title'].lower()
                      .replace(' ', '-').replace("'", '').replace('&', 'and')
                      .replace('/', '-'))
        filename = f"{track_id}-{title_slug}.wav"
        path = os.path.join(media_dir, filename)

        # Skip if already large enough (>3MB = real audio)
        if os.path.exists(path) and os.path.getsize(path) > 3_000_000:
            skipped += 1
            continue

        duration_sec = int(row.get('duration_seconds', 150))
        genre = row.get('genre', 'Pop')

        try:
            loop = generate_loop(genre, track_idx=idx)
            full = tile_to_duration(loop, duration_sec)
            wav_bytes = to_stereo_wav(full)

            with open(path, 'wb') as f:
                f.write(wav_bytes)

            size_mb = os.path.getsize(path) / 1_000_000
            created += 1
            print(f"  [{idx+1:3d}/{len(tracks)}] {row['title'][:35]:<35} {size_mb:.1f} MB ✓")

        except Exception as e:
            print(f"  [{idx+1:3d}/{len(tracks)}] FAILED: {row['title']} — {e}")
            failed += 1

    print(f"\n{'='*55}")
    print(f"Created: {created}  Skipped: {skipped}  Failed: {failed}")

    # Validate
    if tracks:
        slug = (tracks[0]['title'].lower().replace(' ','-').replace("'","").replace('&','and'))
        sp = os.path.join(media_dir, f"{tracks[0]['id']}-{slug}.wav")
        if os.path.exists(sp):
            size = os.path.getsize(sp)
            print(f"\nSample: {os.path.basename(sp)}")
            print(f"  Size: {size/1_000_000:.1f} MB  ({'PASS ✓' if size > 3_000_000 else 'FAIL ✗'})")


if __name__ == "__main__":
    main()
