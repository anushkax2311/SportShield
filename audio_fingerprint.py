# ── FEATURE 3: Audio Fingerprinting ──────────────────────────────────
# Standalone module — does not touch any existing files.
# Catches re-encoded videos that pass visual checks by matching audio patterns.

import subprocess
import os
import json
import wave
import struct
import numpy as np

def extract_audio(video_path, output_path="temp_audio.wav", duration=60):
    """
    Extract mono audio from a video file using ffmpeg.
    Returns path to wav file or None if extraction fails.
    Requires ffmpeg installed on your system.
    """
    try:
        result = subprocess.run([
            "ffmpeg",
            "-i", video_path,
            "-ac", "1",           # mono
            "-ar", "22050",       # 22kHz sample rate
            "-t", str(duration),  # first N seconds only
            output_path,
            "-y",                 # overwrite
            "-loglevel", "quiet"
        ], capture_output=True, timeout=60)

        if os.path.exists(output_path):
            print(f"  [audio] Extracted audio to {output_path}")
            return output_path
        else:
            print(f"  [audio] ffmpeg failed to extract audio")
            return None

    except subprocess.TimeoutExpired:
        print(f"  [audio] Timeout extracting audio from {video_path}")
        return None
    except FileNotFoundError:
        print("  [audio] ffmpeg not found. Install it: brew install ffmpeg / apt install ffmpeg")
        return None
    except Exception as e:
        print(f"  [audio] Extraction error: {e}")
        return None


def generate_audio_fingerprint(wav_path, chunk_size=4096):
    """
    Generate a frequency-based fingerprint from a WAV file.
    Splits audio into chunks, extracts top frequency bins per chunk.
    Returns a list of frequency signature lists.
    """
    try:
        with wave.open(wav_path, 'r') as wf:
            frames = wf.readframes(wf.getnframes())
            samples = np.frombuffer(frames, dtype=np.int16).astype(float)

        fingerprint = []
        max_chunks = 100  # cap at 100 chunks (~18 seconds at 22kHz)

        for i in range(0, min(len(samples), chunk_size * max_chunks), chunk_size):
            chunk = samples[i:i + chunk_size]
            if len(chunk) < chunk_size:
                break

            # FFT to frequency domain
            fft = np.abs(np.fft.rfft(chunk))

            # Get top 5 dominant frequency bin indices
            top_bins = sorted(np.argsort(fft)[-5:].tolist())
            fingerprint.append(top_bins)

        print(f"  [audio] Generated fingerprint with {len(fingerprint)} chunks")
        return fingerprint

    except Exception as e:
        print(f"  [audio] Fingerprint generation error: {e}")
        return []


def save_audio_fingerprint(asset_id, fingerprint):
    """Save audio fingerprint to db/audio/ directory."""
    os.makedirs("db/audio", exist_ok=True)
    record = {
        "asset_id": asset_id,
        "fingerprint": fingerprint,
        "chunk_count": len(fingerprint)
    }
    with open(f"db/audio/{asset_id}.json", "w") as f:
        json.dump(record, f)
    print(f"  [audio] Saved audio fingerprint for {asset_id}")


def match_audio_fingerprint(query_fingerprint, threshold=0.5):
    """
    Compare a query audio fingerprint against all stored audio fingerprints.
    threshold: minimum fraction of matching chunks to count as a match (0-1).
    Returns list of matches with asset_id and score.
    """
    if not os.path.exists("db/audio"):
        return []

    if not query_fingerprint:
        return []

    matches = []

    for fname in os.listdir("db/audio"):
        if not fname.endswith(".json"):
            continue

        with open(f"db/audio/{fname}") as f:
            stored = json.load(f)

        stored_fp = stored["fingerprint"]
        min_len = min(len(query_fingerprint), len(stored_fp))

        if min_len == 0:
            continue

        # Count chunks where at least one frequency bin matches
        match_count = sum(
            1 for i in range(min_len)
            if set(query_fingerprint[i]) & set(stored_fp[i])
        )

        score = match_count / min_len

        if score >= threshold:
            matches.append({
                "asset_id": stored["asset_id"],
                "audio_match_score": round(score * 100, 1),
                "match_type": "audio"
            })
            print(f"  [audio] Match: {stored['asset_id']} — score {score:.2f}")

    return matches


def fingerprint_and_save_audio(asset_id, video_path):
    """
    Full pipeline: extract audio from video → generate fingerprint → save.
    Call this when registering a new protected asset.
    """
    wav_path = f"temp_audio_{asset_id}.wav"
    try:
        extracted = extract_audio(video_path, wav_path)
        if not extracted:
            return False

        fingerprint = generate_audio_fingerprint(wav_path)
        if not fingerprint:
            return False

        save_audio_fingerprint(asset_id, fingerprint)
        return True

    finally:
        if os.path.exists(wav_path):
            os.remove(wav_path)


def check_video_audio(youtube_url, asset_id_hint=None):
    """
    Download audio from a YouTube URL and check against stored fingerprints.
    Returns list of audio matches.
    """
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        # Download audio only using yt-dlp
        audio_dl_path = os.path.join(tmpdir, "audio.%(ext)s")
        wav_path = os.path.join(tmpdir, "audio.wav")

        try:
            subprocess.run([
                "yt-dlp",
                "--extract-audio",
                "--audio-format", "wav",
                "--audio-quality", "worst",
                "--download-sections", "*0-60",
                "-o", audio_dl_path,
                "--no-playlist",
                "--quiet",
                youtube_url
            ], capture_output=True, timeout=120)

            # yt-dlp may output different filename
            for f in os.listdir(tmpdir):
                if f.endswith(".wav"):
                    wav_path = os.path.join(tmpdir, f)
                    break

            if not os.path.exists(wav_path):
                print(f"  [audio] Could not download audio from {youtube_url}")
                return []

            fingerprint = generate_audio_fingerprint(wav_path)
            return match_audio_fingerprint(fingerprint)

        except Exception as e:
            print(f"  [audio] check_video_audio error: {e}")
            return []


if __name__ == "__main__":
    print("Audio fingerprint module ready.")
    print("Requires: ffmpeg installed on your system")
    print("Functions:")
    print("  fingerprint_and_save_audio(asset_id, video_path)")
    print("  check_video_audio(youtube_url)")
    print("  match_audio_fingerprint(fingerprint)")
