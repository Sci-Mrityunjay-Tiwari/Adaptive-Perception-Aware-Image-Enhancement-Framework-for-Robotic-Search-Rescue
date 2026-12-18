import cv2
import numpy as np
from pathlib import Path

# ============================================================
# Dataset
# ============================================================

DATASET = Path("/home/mt/sar_ws/data_final_v2")

CONDITIONS = {
    "CLEAR": DATASET / "clear" / "raw",
    "FOG": DATASET / "fog" / "raw",
    "LOW_LIGHT": DATASET / "lowlight" / "raw",
    "FOG_LOW_LIGHT": DATASET / "fog_lowlight" / "raw",
}

# ============================================================
# Nominal calibration values from the implemented node
# ============================================================

MU_REFERENCE = 147.1892
ENTROPY_REFERENCE = 1.8200

LOW_LIGHT_THRESHOLD = 0.5
FOG_THRESHOLD = 0.8

# ============================================================
# Image statistics
# ============================================================

def calculate_statistics(image):
    """
    Calculate the same luminance and grayscale entropy quantities
    used for runtime state selection.
    """

    ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb)
    luminance = ycrcb[:, :, 0]

    mean_luminance = float(np.mean(luminance))

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    histogram = cv2.calcHist(
        [gray],
        [0],
        None,
        [256],
        [0, 256]
    ).flatten()

    histogram = histogram / histogram.sum()

    nonzero = histogram > 0
    entropy = float(
        -np.sum(
            histogram[nonzero] *
            np.log2(histogram[nonzero])
        )
    )

    return mean_luminance, entropy


# ============================================================
# State-selection logic
# ============================================================

def classify(mean_luminance, entropy,
             mu_reference, entropy_reference):

    normalized_luminance = mean_luminance / mu_reference
    normalized_entropy = entropy / entropy_reference

    low_light = normalized_luminance < LOW_LIGHT_THRESHOLD
    fog = normalized_entropy < FOG_THRESHOLD

    if low_light and fog:
        state = "FOG_LOW_LIGHT"
    elif low_light:
        state = "LOW_LIGHT"
    elif fog:
        state = "FOG"
    else:
        state = "CLEAR"

    return state, normalized_luminance, normalized_entropy


# ============================================================
# Load actual raw frames and calculate their statistics
# ============================================================

condition_statistics = {}

print("\n============================================================")
print("CALIBRATION REFERENCE SENSITIVITY TEST")
print("============================================================\n")

for condition, folder in CONDITIONS.items():

    files = sorted(
        list(folder.glob("*.png")) +
        list(folder.glob("*.jpg")) +
        list(folder.glob("*.jpeg"))
    )

    if not files:
        print(f"WARNING: No images found for {condition}: {folder}")
        continue

    luminances = []
    entropies = []

    for file in files:

        image = cv2.imread(str(file))

        if image is None:
            continue

        mean_luminance, entropy = calculate_statistics(image)

        luminances.append(mean_luminance)
        entropies.append(entropy)

    condition_statistics[condition] = {
        "mean_luminance": float(np.mean(luminances)),
        "mean_entropy": float(np.mean(entropies)),
        "num_frames": len(luminances)
    }

    print(
        f"{condition:15s} | "
        f"Frames: {len(luminances):3d} | "
        f"Mean luminance: {np.mean(luminances):8.4f} | "
        f"Mean entropy: {np.mean(entropies):8.4f}"
    )


# ============================================================
# Sensitivity levels
# ============================================================

perturbations = [
    ("-10%", 0.90),
    ("Nominal", 1.00),
    ("+10%", 1.10),
]


# ============================================================
# Test every condition
# ============================================================

print("\n============================================================")
print("STATE CLASSIFICATION UNDER REFERENCE PERTURBATION")
print("============================================================\n")

for label, factor in perturbations:

    mu_ref = MU_REFERENCE * factor
    entropy_ref = ENTROPY_REFERENCE * factor

    print(
        f"\n--- {label} ---"
    )

    print(
        f"Luminance reference = {mu_ref:.4f}, "
        f"Entropy reference = {entropy_ref:.4f}"
    )

    for condition, stats in condition_statistics.items():

        state, norm_lum, norm_entropy = classify(
            stats["mean_luminance"],
            stats["mean_entropy"],
            mu_ref,
            entropy_ref
        )

        expected = condition

        result = "PASS" if state == expected else "FAIL"

        print(
            f"{condition:15s} -> "
            f"{state:15s} | "
            f"Norm. luminance: {norm_lum:7.4f} | "
            f"Norm. entropy: {norm_entropy:7.4f} | "
            f"{result}"
        )


print("\n============================================================")
print("TEST COMPLETE")
print("============================================================\n")
