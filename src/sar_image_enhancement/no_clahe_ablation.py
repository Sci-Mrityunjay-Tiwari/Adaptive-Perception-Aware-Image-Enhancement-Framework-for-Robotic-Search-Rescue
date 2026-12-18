#!/usr/bin/env python3

"""
NO-CLAHE ABLATION EXPERIMENT

Purpose:
    Evaluate the APAEF enhancement pipeline with the final CLAHE stage removed.

The condition-specific enhancement operations are retained exactly as in
the production enhancement_node.py implementation:

    CLEAR:
        Bypass enhancement.

    FOG:
        Intensity scaling + Laplacian detail enhancement.

    LOW_LIGHT:
        Gamma correction.

    FOG_LOW_LIGHT:
        Fog enhancement followed by gamma correction.

The final CLAHE stage used in APAEF is intentionally removed.

This experiment is intended to determine the contribution of the
condition-specific enhancement operations independently of the final
CLAHE stage.
"""

import os
import cv2
import numpy as np


# ============================================================
# Configuration
# ============================================================

DATA_ROOT = "/home/mt/sar_ws/data_final_v2"

CONDITIONS = {
    "CLEAR": {
        "raw": os.path.join(DATA_ROOT, "clear", "raw")
    },
    "FOG": {
        "raw": os.path.join(DATA_ROOT, "fog", "raw")
    },
    "LOW_LIGHT": {
        "raw": os.path.join(DATA_ROOT, "lowlight", "raw")
    },
    "FOG_LOW_LIGHT": {
        "raw": os.path.join(DATA_ROOT, "fog_lowlight", "raw")
    }
}


# ============================================================
# APAEF enhancement parameters
# Same values as production enhancement_node.py
# ============================================================

FOG_INTENSITY_SCALE = 1.15
FOG_INTENSITY_OFFSET = 5.0

LAPLACIAN_COEFFICIENT = 0.10

GAMMA = 0.65


# ============================================================
# No-CLAHE ablation enhancement
# ============================================================

def apply_no_clahe_ablation(image, condition):

    # Work in float space exactly as in the production pipeline.
    output = image.astype(np.float32)

    # ---------------------------------------------------------
    # CLEAR bypass
    # ---------------------------------------------------------
    if condition == "CLEAR":
        return output

    # ---------------------------------------------------------
    # 1. Fog enhancement
    # ---------------------------------------------------------
    if condition in ["FOG", "FOG_LOW_LIGHT"]:

        # Same intensity correction as production pipeline.
        output = (
            output * FOG_INTENSITY_SCALE
            + FOG_INTENSITY_OFFSET
        )

        # Controlled detail enhancement.
        gray = cv2.cvtColor(
            np.clip(output, 0, 255).astype(np.uint8),
            cv2.COLOR_BGR2GRAY
        )

        laplacian = cv2.Laplacian(
            gray,
            cv2.CV_32F
        )

        laplacian_3ch = cv2.cvtColor(
            laplacian,
            cv2.COLOR_GRAY2BGR
        )

        output = (
            output
            + LAPLACIAN_COEFFICIENT * laplacian_3ch
        )

    # ---------------------------------------------------------
    # 2. Low-light enhancement
    # ---------------------------------------------------------
    if condition in ["LOW_LIGHT", "FOG_LOW_LIGHT"]:

        # Same gamma implementation as production pipeline.
        normalized = np.clip(
            output / 255.0,
            0.0,
            1.0
        )

        output = (
            np.power(
                normalized,
                GAMMA
            ) * 255.0
        )

    # ---------------------------------------------------------
    # 3. CLAHE intentionally removed
    # ---------------------------------------------------------
    #
    # The production APAEF pipeline applies:
    #
    #     LAB conversion
    #     CLAHE
    #     LAB -> BGR conversion
    #
    # This entire stage is intentionally omitted here.
    #
    # ---------------------------------------------------------

    # ---------------------------------------------------------
    # 4. Final safety clipping
    # Same final clipping as production pipeline.
    # ---------------------------------------------------------

    output = np.clip(
        output,
        0,
        255
    )

    return output


# ============================================================
# Image metrics
# Same basic image-level metrics used in batch_evaluate.py
# ============================================================

def calculate_edge_count(image):

    gray = cv2.cvtColor(
        np.clip(image, 0, 255).astype(np.uint8),
        cv2.COLOR_BGR2GRAY
    )

    edges = cv2.Canny(
        gray,
        50,
        150
    )

    return int(np.count_nonzero(edges))


def calculate_mean_gradient(image):

    gray = cv2.cvtColor(
        np.clip(image, 0, 255).astype(np.uint8),
        cv2.COLOR_BGR2GRAY
    )

    gray = gray.astype(np.float32)

    gx = cv2.Sobel(
        gray,
        cv2.CV_32F,
        1,
        0,
        ksize=3
    )

    gy = cv2.Sobel(
        gray,
        cv2.CV_32F,
        0,
        1,
        ksize=3
    )

    magnitude = cv2.magnitude(
        gx,
        gy
    )

    return float(np.mean(magnitude))


def calculate_contrast(image):

    gray = cv2.cvtColor(
        np.clip(image, 0, 255).astype(np.uint8),
        cv2.COLOR_BGR2GRAY
    )

    return float(np.std(gray))


# ============================================================
# Relative change
# ============================================================

def relative_change(raw_value, enhanced_value):

    if raw_value == 0:
        return None

    return (
        (enhanced_value - raw_value)
        / raw_value
    ) * 100.0


# ============================================================
# Collect image files
# ============================================================

def get_image_files(folder):

    valid_extensions = (
        ".png",
        ".jpg",
        ".jpeg",
        ".bmp",
        ".tif",
        ".tiff"
    )

    files = []

    if not os.path.isdir(folder):
        return files

    for filename in sorted(os.listdir(folder)):

        if filename.lower().endswith(valid_extensions):

            files.append(
                os.path.join(
                    folder,
                    filename
                )
            )

    return files


# ============================================================
# Main experiment
# ============================================================

print("\n")
print("=" * 70)
print("NO-CLAHE ABLATION EXPERIMENT")
print("=" * 70)

print(
    "\nThe condition-specific APAEF enhancement operations are retained,"
)

print(
    "while the final CLAHE stage is removed."
)

print("\nParameters:")
print(f"Fog intensity scale      : {FOG_INTENSITY_SCALE}")
print(f"Fog intensity offset     : {FOG_INTENSITY_OFFSET}")
print(f"Laplacian coefficient    : {LAPLACIAN_COEFFICIENT}")
print(f"Gamma                    : {GAMMA}")

print("\nDataset:")
print(DATA_ROOT)

print("=" * 70)
print()


# ============================================================
# Store results
# ============================================================

all_results = {}


# ============================================================
# Process each condition
# ============================================================

for condition, paths in CONDITIONS.items():

    raw_folder = paths["raw"]

    raw_files = get_image_files(
        raw_folder
    )

    print(f"Processing {condition}...")
    print(f"Raw folder : {raw_folder}")
    print(f"Frames     : {len(raw_files)}")

    raw_metrics = []
    no_clahe_metrics = []

    for image_path in raw_files:

        image = cv2.imread(
            image_path,
            cv2.IMREAD_COLOR
        )

        if image is None:
            print(
                f"WARNING: Could not read {image_path}"
            )
            continue

        # -----------------------------------------------------
        # Raw metrics
        # -----------------------------------------------------

        raw_edge = calculate_edge_count(
            image
        )

        raw_gradient = calculate_mean_gradient(
            image
        )

        raw_contrast = calculate_contrast(
            image
        )

        raw_metrics.append(
            (
                raw_edge,
                raw_gradient,
                raw_contrast
            )
        )

        # -----------------------------------------------------
        # No-CLAHE enhancement
        # -----------------------------------------------------

        enhanced = apply_no_clahe_ablation(
            image,
            condition
        )

        # -----------------------------------------------------
        # Enhanced metrics
        # -----------------------------------------------------

        enhanced_edge = calculate_edge_count(
            enhanced
        )

        enhanced_gradient = calculate_mean_gradient(
            enhanced
        )

        enhanced_contrast = calculate_contrast(
            enhanced
        )

        no_clahe_metrics.append(
            (
                enhanced_edge,
                enhanced_gradient,
                enhanced_contrast
            )
        )

    # ---------------------------------------------------------
    # Aggregate metrics
    # ---------------------------------------------------------

    if len(raw_metrics) == 0:
        print(
            f"WARNING: No valid frames found for {condition}."
        )
        continue

    raw_array = np.asarray(
        raw_metrics,
        dtype=np.float64
    )

    no_clahe_array = np.asarray(
        no_clahe_metrics,
        dtype=np.float64
    )

    raw_mean = np.mean(
        raw_array,
        axis=0
    )

    no_clahe_mean = np.mean(
        no_clahe_array,
        axis=0
    )

    all_results[condition] = {
        "frames": len(raw_metrics),

        "raw_edge": raw_mean[0],
        "raw_gradient": raw_mean[1],
        "raw_contrast": raw_mean[2],

        "no_clahe_edge": no_clahe_mean[0],
        "no_clahe_gradient": no_clahe_mean[1],
        "no_clahe_contrast": no_clahe_mean[2]
    }

    print(
        f"Completed {condition}: "
        f"{len(raw_metrics)} frames\n"
    )


# ============================================================
# Results
# ============================================================

print("\n")
print("=" * 70)
print("NO-CLAHE ABLATION RESULTS")
print("=" * 70)

for condition, result in all_results.items():

    raw_edge = result["raw_edge"]
    raw_gradient = result["raw_gradient"]
    raw_contrast = result["raw_contrast"]

    no_clahe_edge = result["no_clahe_edge"]
    no_clahe_gradient = result["no_clahe_gradient"]
    no_clahe_contrast = result["no_clahe_contrast"]

    edge_change = relative_change(
        raw_edge,
        no_clahe_edge
    )

    gradient_change = relative_change(
        raw_gradient,
        no_clahe_gradient
    )

    contrast_change = relative_change(
        raw_contrast,
        no_clahe_contrast
    )

    print("\n" + "-" * 70)
    print(f"Condition: {condition}")
    print(f"Frames   : {result['frames']}")

    print("\nRaw:")
    print(
        f"  Edge count     : {raw_edge:.4f}"
    )
    print(
        f"  Mean gradient  : {raw_gradient:.4f}"
    )
    print(
        f"  Contrast       : {raw_contrast:.4f}"
    )

    print("\nNo-CLAHE:")
    print(
        f"  Edge count     : {no_clahe_edge:.4f}"
    )
    print(
        f"  Mean gradient  : {no_clahe_gradient:.4f}"
    )
    print(
        f"  Contrast       : {no_clahe_contrast:.4f}"
    )

    print("\nRelative change:")

    if edge_change is None:
        print(
            "  Edge count     : undefined "
            "(raw value = 0)"
        )
    else:
        print(
            f"  Edge count     : {edge_change:+.2f}%"
        )

    if gradient_change is None:
        print(
            "  Mean gradient  : undefined "
            "(raw value = 0)"
        )
    else:
        print(
            f"  Mean gradient  : {gradient_change:+.2f}%"
        )

    if contrast_change is None:
        print(
            "  Contrast       : undefined "
            "(raw value = 0)"
        )
    else:
        print(
            f"  Contrast       : {contrast_change:+.2f}%"
        )


# ============================================================
# Final message
# ============================================================

print("\n")
print("=" * 70)
print("NO-CLAHE ABLATION COMPLETE")
print("=" * 70)

print(
    "\nOnly the final CLAHE stage has been removed."
)

print(
    "CLEAR bypass, fog enhancement, Laplacian detail enhancement,"
)

print(
    "and low-light gamma correction follow the production pipeline."
)

print(
    "\nUse these results only after verifying the numerical output."
)

print("=" * 70)
print()
