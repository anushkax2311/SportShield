import streamlit as st
import json
import os
from PIL import Image
import imagehash
from datetime import datetime

st.set_page_config(page_title="SportShield", page_icon="🛡️", layout="wide")

st.title("🛡️ SportShield")
st.caption("Digital Asset Protection for Sports Media — Powered by Gemma")

# ── SECTION 1: Register Protected Asset ──────────────────────────────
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
            from fingerprint import fingerprint_video, fingerprint_video_scene_aware, save_fingerprint

            fp_mode = st.radio(
                "Fingerprint mode",
                ["Standard (fixed interval)", "Scene-aware (Feature 4 — smarter)"],
                horizontal=True
            )

            with st.spinner("Extracting video frames and generating fingerprints..."):
                if "Scene-aware" in fp_mode:
                    hashes = fingerprint_video_scene_aware(save_path)
                    mode_label = "scene-aware"
                else:
                    hashes = fingerprint_video(save_path)
                    mode_label = "standard"

            save_fingerprint(asset_id, "video", hashes)
            st.success(f"✅ Asset registered: `{asset_id}` | {len(hashes)} hashes ({mode_label})")

            # Feature 3: Also save audio fingerprint if ffmpeg available
            audio_cb = st.checkbox("Also extract audio fingerprint (requires ffmpeg)", value=True)
            if audio_cb:
                from audio_fingerprint import fingerprint_and_save_audio
                with st.spinner("Extracting audio fingerprint..."):
                    audio_ok = fingerprint_and_save_audio(asset_id, save_path)
                if audio_ok:
                    st.success("🎵 Audio fingerprint saved")
                else:
                    st.warning("Audio fingerprint failed — is ffmpeg installed?")

    except Exception as e:
        st.error(f"Error processing file: {e}")

# Show registered assets
if os.path.exists("db"):
    db_files = [f for f in os.listdir("db") if f.endswith(".json")]
    if db_files:
        with st.expander(f"View registered assets ({len(db_files)})"):
            for fname in db_files:
                with open(f"db/{fname}") as f:
                    rec = json.load(f)
                audio_icon = "🎵" if os.path.exists(f"db/audio/{rec['asset_id']}.json") else ""
                st.write(f"**{rec['asset_id']}** — {rec['type']} — {len(rec['hashes'])} hash(es) {audio_icon}")

st.divider()

# ── SECTION 2: Scan YouTube ───────────────────────────────────────────
st.header("2. Scan YouTube for Violations")
st.write("Enter search queries to scan YouTube for unauthorized use of your assets.")

query_input = st.text_area(
    "Search queries (one per line)",
    value="IPL highlights unofficial\ncricket match leaked\nfull match stream free",
    height=100
)

# Feature 2 toggle
tamper_check = st.checkbox("Enable tamper detection — checks flipped/resized variants (Feature 2)", value=True)

# Feature 1 toggle
deep_scan = st.checkbox("Enable deep video scan — downloads & fingerprints actual frames (Feature 1, slower)", value=False)

# Feature 3 toggle
audio_scan = st.checkbox("Enable audio matching — catches re-encoded videos (Feature 3, requires ffmpeg)", value=False)

col_a, col_b = st.columns([1, 3])
run_scan_btn = col_a.button("🔍 Run Scan ↗", use_container_width=True)

if run_scan_btn:
    queries = [q.strip() for q in query_input.split("\n") if q.strip()]
    from scan import run_scan
    from classifier import classify_all_violations

    # Pass feature flags into scan
    with st.spinner(f"Scanning YouTube for {len(queries)} quer{'y' if len(queries)==1 else 'ies'}..."):
        violations = run_scan(
            queries,
            use_tamper_check=tamper_check,
            use_deep_scan=deep_scan,
            use_audio_scan=audio_scan
        )

    if violations:
        with st.spinner("Running Gemma classifier on violations..."):
            classify_all_violations()
        st.success(f"🚨 Scan complete — {len(violations)} potential violation(s) found and classified.")
    else:
        st.success("✅ Scan complete — No violations detected.")

st.divider()

# ── SECTION 3: Violations Dashboard ──────────────────────────────────
st.header("3. Violations Dashboard")

# Feature 5: Show calibration stats in sidebar
with st.sidebar:
    st.header("⚙️ Calibration (Feature 5)")
    from calibrate import get_label_stats, get_calibrated_confidence_threshold, print_calibration_report
    stats = get_label_stats()
    cal_threshold = get_calibrated_confidence_threshold()

    st.metric("Labels collected", stats["total_labelled"])
    st.metric("Confirmed violations", stats["confirmed_violations"])
    st.metric("False positives", stats["false_positives"])
    st.metric("Calibrated threshold", f"{cal_threshold}% confidence")

    if stats["total_labelled"] < 10:
        st.info(f"Label {10 - stats['total_labelled']} more matches to enable auto-calibration.")
    else:
        st.success("Auto-calibration active ✅")

if os.path.exists("classified_violations.json"):
    with open("classified_violations.json") as f:
        data = json.load(f)

    if not data:
        st.info("No violations found in the last scan.")
    else:
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total", len(data))
        col2.metric("🔴 High", sum(1 for v in data if v.get("severity") == "HIGH"))
        col3.metric("🟡 Medium", sum(1 for v in data if v.get("severity") == "MEDIUM"))
        col4.metric("🟢 Low", sum(1 for v in data if v.get("severity") == "LOW"))

        st.write("")

        # Filter controls
        fc1, fc2 = st.columns([1, 2])
        severity_filter = fc1.selectbox("Filter by severity", ["ALL", "HIGH", "MEDIUM", "LOW"])
        show_tampered_only = fc2.checkbox("Show tampered content only (flipped/resized)")

        filtered = data if severity_filter == "ALL" else [
            v for v in data if v.get("severity") == severity_filter
        ]
        if show_tampered_only:
            filtered = [v for v in filtered if v.get("tamper_type", "none") != "none"]

        color_map = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}
        tamper_labels = {
            "none": "",
            "horizontal_flip": " 🔄 flipped",
            "vertical_flip": " 🔃 v-flipped",
        }

        for v in filtered:
            sev = v.get("severity", "MEDIUM")
            tamper = v.get("tamper_type", "none")
            tamper_tag = tamper_labels.get(tamper, f" ↔ {tamper}")

            with st.expander(f"{color_map.get(sev, '⚪')} {v['title']} — {sev}{tamper_tag}"):
                c1, c2 = st.columns(2)
                c1.write(f"**Channel:** {v['channel']}")
                c1.write(f"**Published:** {v['published']}")
                c1.write(f"**Match Confidence:** {v['confidence']}%")
                c1.write(f"**Detection method:** {v.get('match_type', 'visual')}")
                if tamper != "none":
                    c1.write(f"**Tamper detected:** {tamper}")
                c2.write(f"**Matched Asset:** `{v['matched_asset']}`")
                c2.write(f"**Gemma Assessment:** {v.get('reason', 'N/A')}")
                st.write(f"**URL:** [{v['url']}]({v['url']})")

                # Feature 5: Human feedback buttons
                st.write("**Your verdict:**")
                fb1, fb2, fb3 = st.columns([1, 1, 2])

                if fb1.button("✅ Confirm", key=f"yes_{v['video_id']}"):
                    from calibrate import save_label
                    save_label(v["video_id"], v["title"], v["confidence"], True, sev)
                    st.success("Labelled as confirmed violation")
                    st.rerun()

                if fb2.button("❌ False +ve", key=f"no_{v['video_id']}"):
                    from calibrate import save_label
                    save_label(v["video_id"], v["title"], v["confidence"], False)
                    st.info("Labelled as false positive — threshold will adjust")
                    st.rerun()

                # DMCA Notice
                if fb3.button("📄 Generate DMCA Notice", key=f"dmca_{v['video_id']}"):
                    dmca_text = f"""DMCA TAKEDOWN NOTICE
====================
Date: {datetime.now().strftime('%Y-%m-%d')}

To: YouTube / Google LLC
Re: Copyright Infringement Notice

Infringing Content URL:
{v['url']}

Description of Copyrighted Work:
Asset ID: {v['matched_asset']}
Rights Holder: SportsCo
Fingerprint Match Confidence: {v['confidence']}%
Detection Method: {v.get('match_type', 'visual')}
Tamper Type: {v.get('tamper_type', 'none')}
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
