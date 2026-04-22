from crawler import search_youtube, check_video_against_db
import json

def run_scan(search_queries, use_tamper_check=True, use_deep_scan=False, use_audio_scan=False):
    violations = []

    for query in search_queries:
        print(f"\nScanning: {query}")
        try:
            videos = search_youtube(query, max_results=20)
        except Exception as e:
            print(f"  Error during search: {e}")
            continue

        for video in videos:
            # Feature 2: tamper-aware thumbnail check
            matches = check_video_against_db(video, use_tamper_check=use_tamper_check)

            # Feature 1: deep video frame scan if thumbnail didn't match
            if not matches and use_deep_scan:
                print(f"  [deep scan] Running on: {video['title'][:50]}")
                from fingerprint import fingerprint_video_deep
                from matcher import find_match
                url = f"https://youtube.com/watch?v={video['video_id']}"
                deep_hashes = fingerprint_video_deep(url)
                for h in deep_hashes:
                    matches = find_match(h)
                    if matches:
                        for m in matches:
                            m["match_type"] = "deep_video"
                        break

            # Feature 3: audio fingerprint check if still no match
            if not matches and use_audio_scan:
                print(f"  [audio scan] Running on: {video['title'][:50]}")
                from audio_fingerprint import check_video_audio
                url = f"https://youtube.com/watch?v={video['video_id']}"
                audio_matches = check_video_audio(url)
                if audio_matches:
                    matches = audio_matches

            if matches:
                violation = {
                    "video_id": video["video_id"],
                    "title": video["title"],
                    "channel": video["channel"],
                    "url": f"https://youtube.com/watch?v={video['video_id']}",
                    "published": video["published"],
                    "matched_asset": matches[0]["asset_id"],
                    "confidence": matches[0].get("confidence", matches[0].get("audio_match_score", 0)),
                    "match_type": matches[0].get("match_type", "visual"),
                    "tamper_type": matches[0].get("tamper_type", "none")
                }
                violations.append(violation)
                print(f"  VIOLATION FOUND: {video['title'][:60]}")
            else:
                print(f"  Clean: {video['title'][:60]}")

    with open("violations.json", "w") as f:
        json.dump(violations, f, indent=2)

    print(f"\nScan complete. {len(violations)} violation(s) saved to violations.json")
    return violations

if __name__ == "__main__":
    queries = [
        "IPL highlights unofficial",
        "cricket match leaked",
        "full match stream free"
    ]
    run_scan(queries)
