import imagehash
import json
import os
from PIL import Image

# ── ORIGINAL FUNCTIONS (unchanged) ───────────────────────────────────

def load_all_fingerprints():
    records = []
    if not os.path.exists("db"):
        return records
    for f in os.listdir("db"):
        if f.endswith(".json"):
            with open(f"db/{f}") as fp:
                records.append(json.load(fp))
    return records

def hamming_distance(h1, h2):
    return bin(int(h1, 16) ^ int(h2, 16)).count('1')

def find_match(query_hash, threshold=10):
    records = load_all_fingerprints()
    matches = []
    for record in records:
        for stored_hash in record["hashes"]:
            dist = hamming_distance(query_hash, stored_hash)
            if dist <= threshold:
                matches.append({
                    "asset_id": record["asset_id"],
                    "owner": record["owner"],
                    "distance": dist,
                    "confidence": round((1 - dist / 64) * 100, 1)
                })
                break
    return matches

# ── FEATURE 2: Tamper Detection ───────────────────────────────────────

def find_match_with_tamper_check(query_hash, image_path=None, threshold=10):
    """
    Check original + horizontally flipped + resized versions of an image.
    Catches the most common piracy evasion tricks.
    Returns matches with an extra 'tamper_type' field if tampering detected.
    """
    # Step 1 — check original hash first
    matches = find_match(query_hash, threshold)
    if matches:
        for m in matches:
            m["tamper_type"] = "none"
        return matches

    # Need image path for further tamper checks
    if image_path is None or not os.path.exists(image_path):
        return []

    try:
        img = Image.open(image_path)
    except Exception as e:
        print(f"  [tamper check] Could not open image: {e}")
        return []

    # Step 2 — check horizontally flipped
    try:
        flipped = img.transpose(Image.FLIP_LEFT_RIGHT)
        flipped_hash = str(imagehash.phash(flipped))
        matches = find_match(flipped_hash, threshold)
        if matches:
            for m in matches:
                m["tamper_type"] = "horizontal_flip"
            print(f"  [tamper check] Match found via horizontal flip")
            return matches
    except Exception as e:
        print(f"  [tamper check] Flip check error: {e}")

    # Step 3 — check at different resolutions
    for size in [(320, 240), (640, 480), (128, 128)]:
        try:
            resized = img.resize(size, Image.LANCZOS)
            resized_hash = str(imagehash.phash(resized))
            matches = find_match(resized_hash, threshold)
            if matches:
                for m in matches:
                    m["tamper_type"] = f"resize_{size[0]}x{size[1]}"
                print(f"  [tamper check] Match found via resize {size}")
                return matches
        except Exception as e:
            print(f"  [tamper check] Resize {size} error: {e}")

    # Step 4 — check vertically flipped
    try:
        vflipped = img.transpose(Image.FLIP_TOP_BOTTOM)
        vflipped_hash = str(imagehash.phash(vflipped))
        matches = find_match(vflipped_hash, threshold)
        if matches:
            for m in matches:
                m["tamper_type"] = "vertical_flip"
            print(f"  [tamper check] Match found via vertical flip")
            return matches
    except Exception as e:
        print(f"  [tamper check] Vertical flip error: {e}")

    return []

if __name__ == "__main__":
    print("Matcher module ready.")
    print("Functions available:")
    print("  find_match(query_hash)                            [original]")
    print("  find_match_with_tamper_check(hash, image_path)   [Feature 2]")
