#!/usr/bin/env python3

from pathlib import Path

import cv2
import numpy as np
import rclpy

from sar_image_enhancement.enhancement_node import AdaptiveEnhancementNode


DATASET_ROOT = Path(
    "/home/mt/sar_ws/data_final_v2"
)

CONDITIONS = {
    "CLEAR": DATASET_ROOT / "clear" / "raw",
    "FOG": DATASET_ROOT / "fog" / "raw",
    "LOW_LIGHT": DATASET_ROOT / "lowlight" / "raw",
    "FOG_LOW_LIGHT": DATASET_ROOT / "fog_lowlight" / "raw",
}


def calculate_metrics(image):

    ycrcb = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2YCrCb
    )

    Y = ycrcb[:, :, 0]

    mu = np.mean(Y)
    sigma = np.std(Y)

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )

    histogram = cv2.calcHist(
        [gray],
        [0],
        None,
        [256],
        [0, 256]
    ).ravel()

    histogram = histogram / np.sum(histogram)

    entropy = -np.sum(
        histogram[histogram > 0] *
        np.log2(histogram[histogram > 0])
    )

    return mu, sigma, entropy


def main():

    rclpy.init()

    node = AdaptiveEnhancementNode()

    try:

        print()
        print("=" * 90)
        print("DEGRADATION-ASSESSMENT DIAGNOSTIC")
        print("=" * 90)

        print(
            f"\nmu_reference      = "
            f"{node.mu_reference}"
        )

        print(
            f"entropy_reference = "
            f"{node.entropy_reference}"
        )

        print(
            f"low_light_threshold = "
            f"{node.low_light_threshold}"
        )

        print(
            f"fog_threshold       = "
            f"{node.fog_threshold}"
        )

        for condition, directory in CONDITIONS.items():

            files = sorted(
                directory.glob("*.png")
            )

            print()
            print("-" * 90)
            print(f"CONDITION: {condition}")
            print("-" * 90)

            mu_values = []
            sigma_values = []
            entropy_values = []
            mu_norm_values = []
            entropy_norm_values = []

            for file in files:

                image = cv2.imread(
                    str(file),
                    cv2.IMREAD_COLOR
                )

                if image is None:
                    continue

                mu, sigma, entropy = calculate_metrics(
                    image
                )

                mu_norm = (
                    mu /
                    node.mu_reference
                )

                entropy_norm = (
                    entropy /
                    node.entropy_reference
                )

                mu_values.append(mu)
                sigma_values.append(sigma)
                entropy_values.append(entropy)
                mu_norm_values.append(mu_norm)
                entropy_norm_values.append(entropy_norm)

            print(
                f"Frames: {len(mu_values)}"
            )

            print(
                f"Mean luminance       : "
                f"{np.mean(mu_values):.4f}"
            )

            print(
                f"Mean luminance norm  : "
                f"{np.mean(mu_norm_values):.4f}"
            )

            print(
                f"Luminance std        : "
                f"{np.mean(sigma_values):.4f}"
            )

            print(
                f"Mean entropy         : "
                f"{np.mean(entropy_values):.4f}"
            )

            print(
                f"Mean entropy norm    : "
                f"{np.mean(entropy_norm_values):.4f}"
            )

            low_light_fraction = np.mean(
                np.array(mu_norm_values)
                <
                node.low_light_threshold
            )

            fog_fraction = np.mean(
                np.array(entropy_norm_values)
                <
                node.fog_threshold
            )

            print(
                f"Low-light detected   : "
                f"{low_light_fraction * 100:.2f}%"
            )

            print(
                f"Fog detected         : "
                f"{fog_fraction * 100:.2f}%"
            )

    finally:

        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
