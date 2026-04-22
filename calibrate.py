# ── FEATURE 5: Confidence Score Calibration ───────────────────────────
# Standalone module — does not touch any existing files.
# Collects human feedback (confirm/false positive) and adjusts matching threshold.

import json
import os
from datetime import datetime

LABELS_FILE = "labels.json"

# ── Label Collection ──────────────────────────────────────────────────

def load_labels():
    """Load all human-labelled violation decisions."""
    if os.path.exists(LABELS_FILE):
        with open(LABELS_FILE) as f:
            return json.load(f)
    return []

def save_label(video_id, title, confidence, is_violation, severity=None, notes=""):
    """
    Record a human decision on a match result.
    is_violation: True = confirmed piracy, False = false positive
    """
    labels = load_labels()

    # Avoid duplicate labels for same video
    labels = [l for l in labels if l["video_id"] != video_id]

    labels.append({
        "video_id": video_id,
        "title": title,
        "confidence": confidence,
        "is_violation": is_violation,
        "severity": severity,
        "notes": notes,
        "labelled_at": datetime.now().isoformat()
    })

    with open(LABELS_FILE, "w") as f:
        json.dump(labels, f, indent=2)

    label_text = "CONFIRMED VIOLATION" if is_violation else "FALSE POSITIVE"
    print(f"  [calibrate] Labelled {video_id} as {label_text}")


def get_label_stats():
    """Return summary stats on labelled data."""
    labels = load_labels()
    total = len(labels)
    violations = sum(1 for l in labels if l["is_violation"])
    false_positives = total - violations

    return {
        "total_labelled": total,
        "confirmed_violations": violations,
        "false_positives": false_positives,
        "precision": round(violations / total * 100, 1) if total > 0 else 0
    }

# ── Threshold Calibration ─────────────────────────────────────────────

def get_calibrated_threshold(min_labels=10):
    """
    Analyse labelled data to find the Hamming distance threshold
    that maximises precision (minimises false positives).

    Returns the default threshold of 10 until enough labels are collected.
    """
    labels = load_labels()

    if len(labels) < min_labels:
        remaining = min_labels - len(labels)
        print(f"  [calibrate] Need {remaining} more labels before calibration kicks in.")
        print(f"  [calibrate] Using default threshold: 10")
        return 10

    violations = [l["confidence"] for l in labels if l["is_violation"]]
    false_positives = [l["confidence"] for l in labels if not l["is_violation"]]

    if not violations or not false_positives:
        return 10

    # Convert confidence % back to Hamming distance equivalent
    # confidence = (1 - dist/64) * 100  →  dist = (1 - confidence/100) * 64
    best_threshold = 10
    best_f1 = 0

    for t in range(3, 25):
        threshold_conf = (1 - t / 64) * 100

        tp = sum(1 for c in violations if c >= threshold_conf)
        fp = sum(1 for c in false_positives if c >= threshold_conf)
        fn = sum(1 for c in violations if c < threshold_conf)

        precision = tp / (tp + fp + 1e-9)
        recall = tp / (tp + fn + 1e-9)
        f1 = 2 * precision * recall / (precision + recall + 1e-9)

        if f1 > best_f1:
            best_f1 = f1
            best_threshold = t

    print(f"  [calibrate] Calibrated threshold: {best_threshold} (F1={best_f1:.2f}) from {len(labels)} labels")
    return best_threshold


def get_calibrated_confidence_threshold():
    """
    Returns the minimum confidence % to treat a match as a violation.
    Use this in your dashboard filter.
    """
    dist_threshold = get_calibrated_threshold()
    return round((1 - dist_threshold / 64) * 100, 1)


# ── Report ────────────────────────────────────────────────────────────

def print_calibration_report():
    stats = get_label_stats()
    threshold = get_calibrated_threshold()
    conf_threshold = get_calibrated_confidence_threshold()

    print("\n── Calibration Report ─────────────────────")
    print(f"  Total labelled:        {stats['total_labelled']}")
    print(f"  Confirmed violations:  {stats['confirmed_violations']}")
    print(f"  False positives:       {stats['false_positives']}")
    print(f"  Precision:             {stats['precision']}%")
    print(f"  Recommended threshold: Hamming {threshold} / Confidence ≥ {conf_threshold}%")
    print("────────────────────────────────────────────\n")


if __name__ == "__main__":
    print_calibration_report()
