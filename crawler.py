from googleapiclient.discovery import build
import requests
from PIL import Image
from io import BytesIO
import imagehash
import os
from matcher import find_match, find_match_with_tamper_check

API_KEY = "YOUR_YOUTUBE_API_KEY_HERE"

def search_youtube(query, max_results=20):
    youtube = build("youtube", "v3", developerKey=API_KEY)
    response = youtube.search().list(
        q=query,
        part="snippet",
        type="video",
        maxResults=max_results
    ).execute()

    results = []
    for item in response["items"]:
        results.append({
            "video_id": item["id"]["videoId"],
            "title": item["snippet"]["title"],
            "channel": item["snippet"]["channelTitle"],
            "thumbnail": item["snippet"]["thumbnails"]["high"]["url"],
            "published": item["snippet"]["publishedAt"]
        })
    return results

def check_video_against_db(video, use_tamper_check=True):
    """
    Check a video thumbnail against the protected asset database.
    use_tamper_check=True also checks flipped/resized variants (Feature 2).
    """
    thumb_path = None
    try:
        img_data = requests.get(video["thumbnail"], timeout=10).content
        img = Image.open(BytesIO(img_data))
        query_hash = str(imagehash.phash(img))

        if use_tamper_check:
            # Save thumbnail temporarily for tamper check
            os.makedirs("temp", exist_ok=True)
            thumb_path = f"temp/thumb_{video['video_id']}.jpg"
            img.save(thumb_path)
            matches = find_match_with_tamper_check(query_hash, thumb_path)
        else:
            matches = find_match(query_hash)

        return matches

    except Exception as e:
        print(f"  Error checking video {video['video_id']}: {e}")
        return []
    finally:
        # Always clean up temp thumbnail
        if thumb_path and os.path.exists(thumb_path):
            os.remove(thumb_path)

if __name__ == "__main__":
    print("Crawler module ready. Set your API_KEY before using.")

