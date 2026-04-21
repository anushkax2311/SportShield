import streamlit as st
import json
import os
from PIL import Image
import imagehash

st.set_page_config(page_title="SportShield", page_icon="🛡️", layout="wide")

st.title("🛡️ SportShield")
st.caption("Digital Asset Protection for Sports Media — Powered by Gemma")

# ── SECTION 1: Register Asset ────────────────────────────────────────
st.header("1. Register Protected Asset")
st.write("Upload official media to generate and store its digital fingerprint.")

uploaded = st.file_uploader("Upload official media", type=["jpg", "png", "jpeg", "mp4", "mov"])

if uploaded:
    ext = uploaded.name.split(".")[-1].lower()
    save_path = f"temp_upload.{ext}"

    with open(save_path, "wb") as f:
        f.write(uploaded.read())

    asset_id = uploaded.name.replace(".", "_").replace(" ", "_")

    try:
        if ext in ["jpg", "jpeg", "png"]:
            from fingerprint import fingerprint_image, save_fingerprint
            h = fingerprint_image(save_path)
            save_fingerprint(asset_id, "image", h)
            st.success(f"✅ Asset registered: `{asset_id}` | Hash: `{h}`")
        else:
            from fingerprint import fingerprint_video, save_fingerprint
            with st.spinner("Extracting video frames and generating fingerprints..."):
                hashes = fingerprint_video(save_path)
            save_fingerprint(asset_id, "video", hashes)
            st.success(f"✅ Asset registered: `{asset_id}` | {len(hashes)} frame hashes generated")
    except Exception as e:
        st.error(f"Error processing file: {e}")

# Show registered assets
if os.path.exists("db") and os.listdir("db"):
    with st.expander("View registered assets"):
        for fname in os.listdir("db"):
            with open(f"db/{fname}") as f:
                rec = json.load(f)
            st.write(f"**{rec['asset_id']}** — {rec['type']} — {len(rec['hashes'])} hash(es)")

st.divider()

# ── SECTION 2: Run Scan ──────────────────────────────────────────────
st.header("2. Scan YouTube for Violations")
st.write("Enter search queries to scan YouTube for unauthorized use of your assets.")

query_input = st.text_area(
    "Search queries (one per line)",
    value="IPL highlights unofficial\ncricket match leaked\nfull match stream free",
    height=100
)

col_a, col_b = st.columns([1, 3])
run_scan_btn = col_a.button("🔍 Run Scan ↗", use_container_width=True)

if run_scan_btn:
    queries = [q.strip() for q in query_input.split("\n") if q.strip()]
    from scan import run_scan
    from classifier import classify_all_violations

    with st.spinner(f"Scanning YouTube for {len(queries)} queries..."):
        violations = run_scan(queries)

    if violations:
        with st.spinner("Running Gemma classifier on violations..."):
            classify_all_violations()
        st.success(f"🚨 Scan complete — {len(violations)} potential violation(s) found and classified.")
    else:
        st.success("✅ Scan complete — No violations detected.")

st.divider()

# ── SECTION 3: Violations Dashboard ─────────────────────────────────
st.header("3. Violations Dashboard")

if os.path.exists("classified_violations.json"):
    with open("classified_violations.json") as f:
        data = json.load(f)

    if not data:
        st.info("No violations found in the last scan.")
    else:
        # Metrics
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Violations", len(data))
        col2.metric("🔴 High", sum(1 for v in data if v.get("severity") == "HIGH"))
        col3.metric("🟡 Medium", sum(1 for v in data if v.get("severity") == "MEDIUM"))
        col4.metric("🟢 Low", sum(1 for v in data if v.get("severity") == "LOW"))

        st.write("")
        severity_filter = st.selectbox("Filter by severity", ["ALL", "HIGH", "MEDIUM", "LOW"])

        filtered = data if severity_filter == "ALL" else [
            v for v in data if v.get("severity") == severity_filter
        ]

        color_map = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}

        for v in filtered:
            sev = v.get("severity", "MEDIUM")
            with st.expander(f"{color_map.get(sev, '⚪')} {v['title']} — {sev}"):
                c1, c2 = st.columns(2)
                c1.write(f"**Channel:** {v['channel']}")
                c1.write(f"**Published:** {v['published']}")
                c1.write(f"**Match Confidence:** {v['confidence']}%")
                c2.write(f"**Matched Asset:** `{v['matched_asset']}`")
                c2.write(f"**Gemma Assessment:** {v.get('reason', 'N/A')}")
                st.write(f"**URL:** [{v['url']}]({v['url']})")

                if st.button("📄 Generate DMCA Notice", key=f"dmca_{v['video_id']}"):
                    dmca_text = f"""
DMCA TAKEDOWN NOTICE
====================
Date: {__import__('datetime').datetime.now().strftime('%Y-%m-%d')}

To: YouTube / Google LLC
Re: Copyright Infringement Notice

Infringing Content URL:
{v['url']}

Description of Copyrighted Work:
Asset ID: {v['matched_asset']}
Rights Holder: SportsCo
Fingerprint Match Confidence: {v['confidence']}%
Severity Classification: {sev}
AI Assessment: {v.get('reason', 'N/A')}

I have a good faith belief that the use of the copyrighted material
described above is not authorized by the copyright owner, its agent,
or the law.

I declare under penalty of perjury that the information in this
notification is accurate and that I am the copyright owner or am
authorized to act on behalf of the owner.

Signed: SportsCo Rights Management Team
"""
                    st.code(dmca_text)

elif os.path.exists("violations.json"):
    st.info("Violations found but not yet classified. Run a scan to classify them.")
else:
    st.info("No scan results yet. Run a scan above to get started.")
