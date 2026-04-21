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

if __name__ == "__main__":
    # Quick test
    print("Fingerprint module ready.")
