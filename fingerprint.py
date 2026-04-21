import imagehash
from PIL import Image
import cv2
import os
import json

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
    
#deep video fingerprinting
# Add this to fingerprint.py
def fingerprint_video_deep(path, sample_every=2):
    """Download and fingerprint actual video frames, not just thumbnail"""
    import subprocess, tempfile

    # Download first 60 seconds using yt-dlp
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = f"{tmpdir}/video.mp4"
        subprocess.run([
            "yt-dlp",
            "--download-sections", "*0-60",
            "-o", out_path,
            path
        ], capture_output=True)

        if not os.path.exists(out_path):
            return []

        return fingerprint_video(out_path, sample_every=sample_every * 30)

if __name__ == "__main__":
    # Quick test
    print("Fingerprint module ready.")
