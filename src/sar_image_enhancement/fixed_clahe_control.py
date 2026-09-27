#!/usr/bin/env python3

"""
FIXED CLAHE CONTROL EXPERIMENT

Purpose:
    Apply the same fixed CLAHE transformation to every raw frame,
    including CLEAR frames, and compare the resulting image-level
    metrics with the corresponding raw images.

This provides a control condition against the proposed APAEF
condition-aware processing.

CLAHE parameters are identical to those used in APAEF:
    clipLimit = 2.0
    tileGridSize = (8, 8)

No APAEF condition-specific operations are applied in this control.
"""


import cv2
import numpy as np
from pathlib import Path


# ============================================================
# Dataset
# ============================================================

DATASET = Path(
    "/home/mt/sar_ws/data_final_v2"
)

CONDITIONS = {
    "CLEAR": DATASET / "clear" / "raw",
    "FOG": DATASET / "fog" / "raw",
    "LOW_LIGHT": DATASET / "lowlight" / "raw",
    "FOG_LOW_LIGHT": DATASET / "fog_lowlight" / "raw",
}


# ============================================================
# Fixed CLAHE parameters
# Same values used in APAEF
# ============================================================

CLAHE_CLIP_LIMIT = 2.0
CLAHE_TILE_GRID = (8, 8)


# ============================================================
# Fixed CLAHE enhancement
# ============================================================

def apply_fixed_clahe(image):

    # Convert BGR image to LAB colour space.
    lab = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2LAB
    )

    # Separate luminance and chromatic channels.
    l_channel, a_channel, b_channel = cv2.split(
        lab
    )

    # Create fixed CLAHE operation.
    clahe = cv2.createCLAHE(
        clipLimit=CLAHE_CLIP_LIMIT,
        tileGridSize=CLAHE_TILE_GRID
    )

    # Apply CLAHE only to the luminance channel.
    l_enhanced = clahe.apply(
        l_channel
    )

    # Reconstruct LAB image.
    enhanced_lab = cv2.merge(
        [
            l_enhanced,
            a_channel,
            b_channel
        ]
    )

    # Convert back to BGR.
    enhanced = cv2.cvtColor(
        enhanced_lab,
        cv2.COLOR_LAB2BGR
    )

    # Final safety clipping.
    enhanced = np.clip(
        enhanced,
        0,
        255
    ).astype(np.uint8)

    return enhanced


# ============================================================
# Image-level metrics
# Consistent with the verified no-CLAHE experiment
# ============================================================

def calculate_metrics(image):

    # Ensure the metric input is an 8-bit image.
    gray = cv2.cvtColor(
        np.clip(
            image,
            0,
            255
        ).astype(np.uint8),
        cv2.COLOR_BGR2GRAY
    )

    # --------------------------------------------------------
    # 1. Canny edge count
    # --------------------------------------------------------

    edges = cv2.Canny(
        gray,
        50,
        150
    )

    edge_count = int(
        np.count_nonzero(edges)
    )

    # --------------------------------------------------------
    # 2. Mean gradient magnitude
    # --------------------------------------------------------

    gray_float = gray.astype(
        np.float32
    )

    gx = cv2.Sobel(
        gray_float,
        cv2.CV_32F,
        1,
        0,
        ksize=3
    )

    gy = cv2.Sobel(
        gray_float,
        cv2.CV_32F,
        0,
        1,
        ksize=3
    )

    gradient = cv2.magnitude(
        gx,
        gy
    )

    mean_gradient = float(
        np.mean(gradient)
    )

    # --------------------------------------------------------
    # 3. Grayscale contrast
    # --------------------------------------------------------

    contrast = float(
        np.std(gray)
    )

    return (
        edge_count,
        mean_gradient,
        contrast
    )


# ============================================================
# Relative change
# ============================================================

def relative_change(
    raw_value,
    enhanced_value
):

    if raw_value == 0:
        return None

    return (
        (
            enhanced_value
            - raw_value
        )
        / raw_value
    ) * 100.0


# ============================================================
# Process dataset
# ============================================================

print("\n")
print("=" * 70)
print("FIXED CLAHE CONTROL EXPERIMENT")
print("=" * 70)

print("\nCLAHE parameters:")
print(
    f"Clip limit : {CLAHE_CLIP_LIMIT}"
)
print(
    f"Tile grid  : {CLAHE_TILE_GRID}"
)

print(
    "\nThe same fixed CLAHE operation is applied to every"
)

print(
    "raw frame, including CLEAR frames."
)

print("=" * 70)
print()


# ============================================================
# Store results
# ============================================================

results = {}


# ============================================================
# Process every condition
# ============================================================

for condition, folder in CONDITIONS.items():

    files = sorted(
        [
            file
            for file in folder.iterdir()
            if file.is_file()
            and file.suffix.lower()
            in [
                ".png",
                ".jpg",
                ".jpeg",
                ".bmp",
                ".tif",
                ".tiff"
            ]
        ]
    )

    print(
        f"Processing {condition}..."
    )

    print(
        f"Raw folder : {folder}"
    )

    print(
        f"Frames     : {len(files)}"
    )

    raw_metrics = []
    clahe_metrics = []

    for file in files:

        image = cv2.imread(
            str(file),
            cv2.IMREAD_COLOR
        )

        if image is None:

            print(
                f"WARNING: Could not read {file}"
            )

            continue

        # ----------------------------------------------------
        # Raw image metrics
        # ----------------------------------------------------

        raw = calculate_metrics(
            image
        )

        raw_metrics.append(
            raw
        )

        # ----------------------------------------------------
        # Fixed CLAHE
        # ----------------------------------------------------

        enhanced = apply_fixed_clahe(
            image
        )

        # ----------------------------------------------------
        # CLAHE image metrics
        # ----------------------------------------------------

        clahe = calculate_metrics(
            enhanced
        )

        clahe_metrics.append(
            clahe
        )

    # --------------------------------------------------------
    # Convert to arrays
    # --------------------------------------------------------

    raw_metrics = np.asarray(
        raw_metrics,
        dtype=np.float64
    )

    clahe_metrics = np.asarray(
        clahe_metrics,
        dtype=np.float64
    )

    # --------------------------------------------------------
    # Safety check
    # --------------------------------------------------------

    if len(raw_metrics) == 0:

        print(
            f"WARNING: No valid frames found for {condition}."
        )

        continue

    # --------------------------------------------------------
    # Mean metrics across frames
    # --------------------------------------------------------

    raw_mean = np.mean(
        raw_metrics,
        axis=0
    )

    clahe_mean = np.mean(
        clahe_metrics,
        axis=0
    )

    results[condition] = {

        "frames": len(raw_metrics),

        "raw_edge": raw_mean[0],
        "raw_gradient": raw_mean[1],
        "raw_contrast": raw_mean[2],

        "clahe_edge": clahe_mean[0],
        "clahe_gradient": clahe_mean[1],
        "clahe_contrast": clahe_mean[2],
    }

    print(
        f"Completed {condition}: "
        f"{len(raw_metrics)} frames\n"
    )


# ============================================================
# Report
# ============================================================

print("\n")
print("=" * 70)
print("FIXED CLAHE CONTROL RESULTS")
print("=" * 70)


for condition, result in results.items():

    raw_edge = result[
        "raw_edge"
    ]

    raw_gradient = result[
        "raw_gradient"
    ]

    raw_contrast = result[
        "raw_contrast"
    ]

    clahe_edge = result[
        "clahe_edge"
    ]

    clahe_gradient = result[
        "clahe_gradient"
    ]

    clahe_contrast = result[
        "clahe_contrast"
    ]

    edge_change = relative_change(
        raw_edge,
        clahe_edge
    )

    gradient_change = relative_change(
        raw_gradient,
        clahe_gradient
    )

    contrast_change = relative_change(
        raw_contrast,
        clahe_contrast
    )

    print("\n")
    print("-" * 70)
    print(
        f"Condition: {condition}"
    )
    print(
        f"Frames   : {result['frames']}"
    )

    print("\nRaw:")

    print(
        f"  Edge count     : "
        f"{raw_edge:.4f}"
    )

    print(
        f"  Mean gradient  : "
        f"{raw_gradient:.4f}"
    )

    print(
        f"  Contrast       : "
        f"{raw_contrast:.4f}"
    )

    print("\nFixed CLAHE:")

    print(
        f"  Edge count     : "
        f"{clahe_edge:.4f}"
    )

    print(
        f"  Mean gradient  : "
        f"{clahe_gradient:.4f}"
    )

    print(
        f"  Contrast       : "
        f"{clahe_contrast:.4f}"
    )

    print("\nRelative change:")

    # --------------------------------------------------------
    # Edge count
    # --------------------------------------------------------

    if edge_change is None:

        print(
            "  Edge count     : "
            "undefined (raw value = 0)"
        )

    else:

        print(
            f"  Edge count     : "
            f"{edge_change:+.2f}%"
        )

    # --------------------------------------------------------
    # Mean gradient
    # --------------------------------------------------------

    if gradient_change is None:

        print(
            "  Mean gradient  : "
            "undefined (raw value = 0)"
        )

    else:

        print(
            f"  Mean gradient  : "
            f"{gradient_change:+.2f}%"
        )

    # --------------------------------------------------------
    # Contrast
    # --------------------------------------------------------

    if contrast_change is None:

        print(
            "  Contrast       : "
            "undefined (raw value = 0)"
        )

    else:

        print(
            f"  Contrast       : "
            f"{contrast_change:+.2f}%"
        )


# ============================================================
# Completion
# ============================================================

print("\n")
print("=" * 70)
print("FIXED CLAHE CONTROL COMPLETE")
print("=" * 70)

print(
    "\nA fixed CLAHE transformation was applied to every"
)

print(
    "raw frame, including CLEAR frames."
)

print(
    "\nThe CLAHE parameters match those used in APAEF."
)

print("=" * 70)
print()
