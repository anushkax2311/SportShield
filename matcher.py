import imagehash
import json
import os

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

if __name__ == "__main__":
    print("Matcher module ready.")
