from crawler import search_youtube, check_video_against_db
import json

def run_scan(search_queries):
    violations = []

    for query in search_queries:
        print(f"\nScanning: {query}")
        try:
            videos = search_youtube(query, max_results=20)
        except Exception as e:
            print(f"  Error during search: {e}")
            continue

        for video in videos:
            matches = check_video_against_db(video)
            if matches:
                violation = {
                    "video_id": video["video_id"],
                    "title": video["title"],
                    "channel": video["channel"],
                    "url": f"https://youtube.com/watch?v={video['video_id']}",
                    "published": video["published"],
                    "matched_asset": matches[0]["asset_id"],
                    "confidence": matches[0]["confidence"]
                }
                violations.append(violation)
                print(f"  VIOLATION FOUND: {video['title']}")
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
