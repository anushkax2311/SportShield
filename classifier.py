import requests
import json

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gemma3"

def classify_violation(video):
    prompt = f"""
You are a sports media rights violation classifier.

Analyze this YouTube video and classify the severity of potential copyright violation.

Video title: {video['title']}
Channel name: {video['channel']}
Published: {video['published']}
URL: {video['url']}
Fingerprint match confidence: {video['confidence']}%
Matched protected asset: {video['matched_asset']}

Classify the severity as one of: LOW, MEDIUM, HIGH

Rules:
- HIGH: full match streams, live or recent content, monetized channels, confidence above 85%
- MEDIUM: highlight clips, unlicensed reposts, moderate confidence 60-85%
- LOW: fan edits, short clips, low confidence below 60%, old content

Respond ONLY in this exact JSON format with no extra text:
{{"severity": "HIGH", "reason": "One line explanation here"}}
"""

    try:
        response = requests.post(OLLAMA_URL, json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False
        }, timeout=60)

        raw = response.json()["response"]
        start = raw.index("{")
        end = raw.rindex("}") + 1
        result = json.loads(raw[start:end])
        return result
    except Exception as e:
        print(f"  Classifier error: {e}")
        return {"severity": "MEDIUM", "reason": "Could not parse model response — review manually"}

def classify_all_violations(violations_path="violations.json"):
    if not __import__("os").path.exists(violations_path):
        print("No violations.json found. Run scan first.")
        return []

    with open(violations_path) as f:
        violations = json.load(f)

    if not violations:
        print("No violations to classify.")
        return []

    classified = []
    for v in violations:
        print(f"Classifying: {v['title'][:60]}")
        classification = classify_violation(v)
        v["severity"] = classification["severity"]
        v["reason"] = classification["reason"]
        classified.append(v)
        print(f"  → {classification['severity']}: {classification['reason']}")

    with open("classified_violations.json", "w") as f:
        json.dump(classified, f, indent=2)

    print(f"\nClassification complete. Results saved to classified_violations.json")
    return classified

if __name__ == "__main__":
    classify_all_violations()
