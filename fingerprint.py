import imagehash
from PIL import Image
import cv2
import os
import json
import subprocess
import tempfile

# ── ORIGINAL FUNCTIONS (unchanged) ───────────────────────────────────

def fingerprint_image(path):
    img = Image.open(path)
    return str(imagehash.phash(img))

def fingerprint_video(path, sample_every=30):
    cap = cv2.VideoCapture(path)
    hashes = []
    frame_count = 0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        if frame_count % sample_every == 0:
            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            hashes.append(str(imagehash.phash(img)))
        frame_count += 1
    cap.release()
    return hashes

def save_fingerprint(asset_id, asset_type, hashes, owner="SportsCo"):
    record = {
        "asset_id": asset_id,
        "owner": owner,
        "type": asset_type,
        "hashes": hashes if isinstance(hashes, list) else [hashes]
    }
    os.makedirs("db", exist_ok=True)
    with open(f"db/{asset_id}.json", "w") as f:
        json.dump(record, f)
    print(f"Saved fingerprint for {asset_id}")

# ── FEATURE 1: Deep Video Fingerprinting via yt-dlp ──────────────────

def fingerprint_video_deep(youtube_url, sample_every=2):
    """
    Download first 60 seconds of a YouTube video and fingerprint actual frames.
    Much more accurate than thumbnail-only matching.
    Returns list of hashes or empty list on failure.
    """
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = os.path.join(tmpdir, "video.mp4")

            result = subprocess.run([
                "yt-dlp",
                "--download-sections", "*0-60",
                "--format", "worst[ext=mp4]/worst",
                "-o", out_path,
                "--no-playlist",
                "--quiet",
                youtube_url
            ], capture_output=True, timeout=120)

            if not os.path.exists(out_path):
                print(f"  [deep fingerprint] Could not download: {youtube_url}")
                return []

            hashes = fingerprint_video(out_path, sample_every=sample_every * 30)
            print(f"  [deep fingerprint] Extracted {len(hashes)} frame hashes")
            return hashes

    except subprocess.TimeoutExpired:
        print(f"  [deep fingerprint] Timeout downloading {youtube_url}")
        return []
    except Exception as e:
        print(f"  [deep fingerprint] Error: {e}")
        return []

# ── FEATURE 4: Scene-Aware Fingerprinting ────────────────────────────

def fingerprint_video_scene_aware(path, change_threshold=25):
    """
    Fingerprint video at scene change boundaries instead of fixed intervals.
    Captures the most visually distinct moments — goals, replays, graphics.
    Returns list of hashes.
    """
    cap = cv2.VideoCapture(path)
    hashes = []
    prev_gray = None
    frame_count = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        if prev_gray is not None:
            diff = cv2.absdiff(gray, prev_gray)
            change_score = diff.mean()

            if change_score > change_threshold:
                img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                hashes.append(str(imagehash.phash(img)))

        prev_gray = gray
        frame_count += 1

    cap.release()
    print(f"  [scene-aware] Detected {len(hashes)} scene changes in {frame_count} frames")
    return hashes

if __name__ == "__main__":
    print("Fingerprint module ready.")
    print("Functions available:")
    print("  fingerprint_image(path)")
    print("  fingerprint_video(path)")
    print("  fingerprint_video_deep(youtube_url)  [Feature 1]")
    print("  fingerprint_video_scene_aware(path)  [Feature 4]")
    print("  save_fingerprint(asset_id, type, hashes)")
