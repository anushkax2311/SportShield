# 🛡️ SportShield — Digital Asset Protection MVP

Detect unauthorized use of sports media on YouTube using perceptual hashing + Gemma AI.

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Install Ollama + Gemma
- Download Ollama from https://ollama.com
- Run: `ollama pull gemma3`
- Start: `ollama serve`

### 3. Set your YouTube API Key
- Go to https://console.cloud.google.com
- Create a project → Enable YouTube Data API v3
- Generate an API key
- Paste it into `crawler.py` where it says `YOUR_YOUTUBE_API_KEY_HERE`

## Running the App

```bash
streamlit run dashboard.py
```

## Project Structure

```
sportshield/
├── fingerprint.py        # Generate perceptual hashes from images/videos
├── matcher.py            # Compare hashes against protected asset database
├── crawler.py            # Search YouTube and pull thumbnails
├── scan.py               # Orchestrate crawl + match pipeline
├── classifier.py         # Gemma-powered violation severity classifier
├── dashboard.py          # Streamlit UI
├── db/                   # Stored fingerprints (auto-created)
├── violations.json       # Raw scan results
└── classified_violations.json  # Gemma-classified results
```

## Demo Flow (for judges)
1. Upload a sports image → fingerprint registered
2. Run a YouTube scan with relevant queries
3. View violations with Gemma severity scores
4. Click "Generate DMCA Notice" on any violation

## Notes
- Thumbnail-based matching works best for images; video matching samples frames
- Gemma runs locally via Ollama — no external API calls needed
- Hamming distance threshold of 10 is a good starting point (adjustable in matcher.py)
