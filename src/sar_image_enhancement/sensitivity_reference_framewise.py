import cv2
import numpy as np
from pathlib import Path

DATASET = Path("/home/mt/sar_ws/data_final_v2")

CONDITIONS = {
    "CLEAR": DATASET / "clear" / "raw",
    "FOG": DATASET / "fog" / "raw",
    "LOW_LIGHT": DATASET / "lowlight" / "raw",
    "FOG_LOW_LIGHT": DATASET / "fog_lowlight" / "raw",
}

MU_REFERENCE = 147.1892
ENTROPY_REFERENCE = 1.8200

LOW_LIGHT_THRESHOLD = 0.5
FOG_THRESHOLD = 0.8


def calculate_statistics(image):
    ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb)
    luminance = ycrcb[:, :, 0]
    mean_luminance = float(np.mean(luminance))

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    histogram = cv2.calcHist(
        [gray], [0], None, [256], [0, 256]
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


def classify(mean_luminance, entropy,
             mu_reference, entropy_reference):

    normalized_luminance = mean_luminance / mu_reference
    normalized_entropy = entropy / entropy_reference

    low_light = normalized_luminance < LOW_LIGHT_THRESHOLD
    fog = normalized_entropy < FOG_THRESHOLD

    if low_light and fog:
        return "FOG_LOW_LIGHT"
    elif low_light:
        return "LOW_LIGHT"
    elif fog:
        return "FOG"
    else:
        return "CLEAR"


perturbations = [
    ("-10%", 0.90),
    ("Nominal", 1.00),
    ("+10%", 1.10),
]


print("\n============================================================")
print("FRAME-WISE CALIBRATION REFERENCE SENSITIVITY TEST")
print("============================================================")

for label, factor in perturbations:

    mu_ref = MU_REFERENCE * factor
    entropy_ref = ENTROPY_REFERENCE * factor

    print(f"\n--- {label} ---")
    print(
        f"Luminance reference: {mu_ref:.4f} | "
        f"Entropy reference: {entropy_ref:.4f}"
    )

    overall_pass = True

    for condition, folder in CONDITIONS.items():

        files = sorted(
            list(folder.glob("*.png")) +
            list(folder.glob("*.jpg")) +
            list(folder.glob("*.jpeg"))
        )

        counts = {
            "CLEAR": 0,
            "FOG": 0,
            "LOW_LIGHT": 0,
            "FOG_LOW_LIGHT": 0
        }

        processed = 0

        for file in files:

            image = cv2.imread(str(file))

            if image is None:
                continue

            mean_luminance, entropy = calculate_statistics(image)

            state = classify(
                mean_luminance,
                entropy,
                mu_ref,
                entropy_ref
            )

            counts[state] += 1
            processed += 1

        correct = counts[condition]
        passed = (correct == processed)

        if not passed:
            overall_pass = False

        print(
            f"{condition:15s} | "
            f"Frames: {processed:2d} | "
            f"Expected: {condition:15s} | "
            f"Correct: {correct:2d}/{processed:2d} | "
            f"{'PASS' if passed else 'FAIL'}"
        )

        if processed > 0:
            print(
                f"                 "
                f"CLEAR={counts['CLEAR']}, "
                f"FOG={counts['FOG']}, "
                f"LOW_LIGHT={counts['LOW_LIGHT']}, "
                f"FOG_LOW_LIGHT={counts['FOG_LOW_LIGHT']}"
            )

    print(
        f"Overall result for {label}: "
        f"{'PASS' if overall_pass else 'FAIL'}"
    )

print("\n============================================================")
print("TEST COMPLETE")
print("============================================================\n")
