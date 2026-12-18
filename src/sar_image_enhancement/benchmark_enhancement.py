#!/usr/bin/env python3

import time
import statistics
from pathlib import Path

import cv2
import numpy as np
import rclpy

from sar_image_enhancement.enhancement_node import AdaptiveEnhancementNode


DATASET_ROOT = Path(
    "/home/mt/sar_ws/data_final_v2"
)

WARMUP_ROUNDS = 3
MEASURED_ROUNDS = 10

CONDITIONS = {
    "CLEAR": DATASET_ROOT / "clear" / "raw",
    "FOG": DATASET_ROOT / "fog" / "raw",
    "LOW_LIGHT": DATASET_ROOT / "lowlight" / "raw",
    "FOG_LOW_LIGHT": DATASET_ROOT / "fog_lowlight" / "raw",
}


def load_frames(directory):

    files = sorted(
        directory.glob("*.png")
    )

    if not files:
        raise RuntimeError(
            f"No PNG frames found in {directory}"
        )

    frames = []

    for file in files:

        image = cv2.imread(
            str(file),
            cv2.IMREAD_COLOR
        )

        if image is None:
            raise RuntimeError(
                f"Could not read image: {file}"
            )

        frames.append(image)

    return frames


def benchmark_condition(
    node,
    condition_name,
    frames
):

    print()
    print("=" * 70)
    print(f"CONDITION: {condition_name}")
    print("=" * 70)

    print(
        f"Frames available: {len(frames)}"
    )

    # -----------------------------------------------------
    # Verify automatic state assignment
    # -----------------------------------------------------

    states_before = []

    for image in frames:

        state = node.assess_degradation(
            image
        )

        states_before.append(state)

    state_counts = {}

    for state in states_before:

        state_counts[state] = (
            state_counts.get(state, 0) + 1
        )

    print()
    print("Automatic state assignment:")

    for state, count in sorted(
        state_counts.items()
    ):

        percentage = (
            count /
            len(states_before)
        ) * 100.0

        print(
            f"  {state:<15} "
            f"{count:>3} frames "
            f"({percentage:.2f}%)"
        )

    # -----------------------------------------------------
    # Warm-up
    # -----------------------------------------------------

    for _ in range(WARMUP_ROUNDS):

        for image in frames:

            state = node.assess_degradation(
                image
            )

            node.enhance(
                image,
                state
            )

    # -----------------------------------------------------
    # Measurement
    # -----------------------------------------------------

    timings = []

    for _ in range(MEASURED_ROUNDS):

        for image in frames:

            start = time.perf_counter()

            state = node.assess_degradation(
                image
            )

            node.enhance(
                image,
                state
            )

            end = time.perf_counter()

            elapsed_ms = (
                end - start
            ) * 1000.0

            timings.append(
                elapsed_ms
            )

    # -----------------------------------------------------
    # Statistics
    # -----------------------------------------------------

    mean_ms = statistics.mean(
        timings
    )

    median_ms = statistics.median(
        timings
    )

    std_ms = statistics.stdev(
        timings
    )

    min_ms = min(
        timings
    )

    max_ms = max(
        timings
    )

    fps = 1000.0 / mean_ms

    print()
    print(
        f"Mean time/frame        : "
        f"{mean_ms:.4f} ms"
    )

    print(
        f"Median time/frame      : "
        f"{median_ms:.4f} ms"
    )

    print(
        f"Std. deviation         : "
        f"{std_ms:.4f} ms"
    )

    print(
        f"Minimum time/frame     : "
        f"{min_ms:.4f} ms"
    )

    print(
        f"Maximum time/frame     : "
        f"{max_ms:.4f} ms"
    )

    print(
        f"Approx. processing FPS: "
        f"{fps:.2f}"
    )


def main():

    rclpy.init()

    node = AdaptiveEnhancementNode()

    try:

        for condition, directory in CONDITIONS.items():

            frames = load_frames(
                directory
            )

            benchmark_condition(
                node,
                condition,
                frames
            )

    finally:

        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":

    main()#!/usr/bin/env python3

import time
import statistics
from pathlib import Path

import cv2
import numpy as np
import rclpy

from sar_image_enhancement.enhancement_node import AdaptiveEnhancementNode


DATASET_ROOT = Path(
    "/home/mt/sar_ws/data_final_v2"
)

WARMUP_ROUNDS = 3
MEASURED_ROUNDS = 10

CONDITIONS = {
    "CLEAR": DATASET_ROOT / "clear" / "raw",
    "FOG": DATASET_ROOT / "fog" / "raw",
    "LOW_LIGHT": DATASET_ROOT / "lowlight" / "raw",
    "FOG_LOW_LIGHT": DATASET_ROOT / "fog_lowlight" / "raw",
}


def load_frames(directory):

    files = sorted(
        directory.glob("*.png")
    )

    if not files:
        raise RuntimeError(
            f"No PNG frames found in {directory}"
        )

    frames = []

    for file in files:

        image = cv2.imread(
            str(file),
            cv2.IMREAD_COLOR
        )

        if image is None:
            raise RuntimeError(
                f"Could not read image: {file}"
            )

        frames.append(image)

    return frames


def benchmark_condition(
    node,
    condition_name,
    frames
):

    print()
    print("=" * 70)
    print(f"CONDITION: {condition_name}")
    print("=" * 70)

    print(
        f"Frames available: {len(frames)}"
    )

    # -----------------------------------------------------
    # Verify automatic state assignment
    # -----------------------------------------------------

    states_before = []

    for image in frames:

        state = node.assess_degradation(
            image
        )

        states_before.append(state)

    state_counts = {}

    for state in states_before:

        state_counts[state] = (
            state_counts.get(state, 0) + 1
        )

    print()
    print("Automatic state assignment:")

    for state, count in sorted(
        state_counts.items()
    ):

        percentage = (
            count /
            len(states_before)
        ) * 100.0

        print(
            f"  {state:<15} "
            f"{count:>3} frames "
            f"({percentage:.2f}%)"
        )

    # -----------------------------------------------------
    # Warm-up
    # -----------------------------------------------------

    for _ in range(WARMUP_ROUNDS):

        for image in frames:

            state = node.assess_degradation(
                image
            )

            node.enhance(
                image,
                state
            )

    # -----------------------------------------------------
    # Measurement
    # -----------------------------------------------------

    timings = []

    for _ in range(MEASURED_ROUNDS):

        for image in frames:

            start = time.perf_counter()

            state = node.assess_degradation(
                image
            )

            node.enhance(
                image,
                state
            )

            end = time.perf_counter()

            elapsed_ms = (
                end - start
            ) * 1000.0

            timings.append(
                elapsed_ms
            )

    # -----------------------------------------------------
    # Statistics
    # -----------------------------------------------------

    mean_ms = statistics.mean(
        timings
    )

    median_ms = statistics.median(
        timings
    )

    std_ms = statistics.stdev(
        timings
    )

    min_ms = min(
        timings
    )

    max_ms = max(
        timings
    )

    fps = 1000.0 / mean_ms

    print()
    print(
        f"Mean time/frame        : "
        f"{mean_ms:.4f} ms"
    )

    print(
        f"Median time/frame      : "
        f"{median_ms:.4f} ms"
    )

    print(
        f"Std. deviation         : "
        f"{std_ms:.4f} ms"
    )

    print(
        f"Minimum time/frame     : "
        f"{min_ms:.4f} ms"
    )

    print(
        f"Maximum time/frame     : "
        f"{max_ms:.4f} ms"
    )

    print(
        f"Approx. processing FPS: "
        f"{fps:.2f}"
    )


def main():

    rclpy.init()

    node = AdaptiveEnhancementNode()

    try:

        for condition, directory in CONDITIONS.items():

            frames = load_frames(
                directory
            )

            benchmark_condition(
                node,
                condition,
                frames
            )

    finally:

        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":

    main()
