# Adaptive Task-Based Image Enhancement for Robotic Perception

This repository contains the ROS 2 and Gazebo implementation, simulation environments, dataset-recording utility, evaluation scripts, and final image data associated with the study on adaptive image enhancement for robotic perception under degraded visual conditions.

The framework performs lightweight degradation assessment and selects a condition-specific enhancement path for CLEAR, FOG, LOW_LIGHT, and FOG_LOW_LIGHT scenes.

**Quick start:** see [REPRODUCE.md](REPRODUCE.md) for the full command sequence and one launch file per condition (`launch/apaef_clear.launch.py`, `apaef_fog`, `apaef_lowlight`, `apaef_fog_lowlight`).

## Repository Contents

- `data_final_v2/` — final raw and adaptive image data for the four evaluated conditions.
- `src/sar_image_enhancement/` — ROS 2 image-enhancement package.
- `src/sar_quadrotor/` — simulated SAR platform models.
- `worlds/` — CLEAR, FOG, LOW_LIGHT, and FOG_LOW_LIGHT Gazebo worlds.
- `tools/dataset_recorder.py` — synchronized raw/adaptive image-pair recorder.
- `batch_evaluate.py` — batch image-level evaluation.
- `stability_evaluate.py` — stability evaluation.
- `results_metrics.csv` — image-level evaluation results.
- `final_improvement_metrics.csv` — final relative-improvement results.

## System Requirements

- Ubuntu 22.04 LTS
- ROS 2 Humble
- Gazebo 11
- Python 3
- OpenCV
- NumPy
- `cv_bridge`
- `message_filters`

## Installation

Source ROS 2 Humble and build the workspace:

```bash
source /opt/ros/humble/setup.bash
cd ~/sar_ws
colcon build
source install/setup.bash
```

## Degradation Conditions

Four controlled visual conditions are provided:

- `clear`
- `fog`
- `lowlight`
- `fog_lowlight`

The corresponding Gazebo worlds are located in `worlds/`.

## Running the Enhancement Node

After starting the required Gazebo simulation and camera topics, run:

```bash
source /opt/ros/humble/setup.bash
source ~/sar_ws/install/setup.bash
ros2 run sar_image_enhancement adaptive_enhancement
```

The node receives the raw camera stream from:

`/sar_drone/front_camera/image_raw`

and publishes the processed image through:

`/sar_drone/enhanced_image`

The framework assesses the visual condition using lightweight image statistics and selects the corresponding enhancement path. CLEAR inputs bypass enhancement.

## Dataset Generation

Paired raw and adaptive images can be recorded using:

```bash
source /opt/ros/humble/setup.bash
source ~/sar_ws/install/setup.bash

python3 tools/dataset_recorder.py \
    --condition clear \
    --output ~/sar_ws/data_final_v2 \
    --pairs 30
```

Replace `clear` with `fog`, `lowlight`, or `fog_lowlight` for the other conditions.

The recorder synchronizes the raw and adaptive image topics and stores paired PNG images using matching frame numbers.

## Final Dataset

`data_final_v2/` contains the final evaluation images used for the reported image-level analysis.

Each condition contains:

- 30 raw PNG frames
- 30 adaptive PNG frames

The complete dataset contains 120 raw images, 120 adaptive images, and 240 PNG images in total.

The captured frames within each condition-variant set represent repeated observations of the controlled simulated scene and should not be interpreted as independent samples.

## Evaluation

Run the batch image-level evaluation with:

```bash
python3 batch_evaluate.py
```

The final relative-improvement results are provided in:

`final_improvement_metrics.csv`

Additional metric results are provided in:

`results_metrics.csv`

Stability-related evaluation is implemented in:

`stability_evaluate.py`

## Reproducing the Reported Results

1. Install Ubuntu 22.04, ROS 2 Humble, and Gazebo 11.
2. Clone this repository into a ROS 2 workspace.
3. Build the workspace using `colcon build`.
4. Source the ROS 2 and workspace environments.
5. Launch the appropriate Gazebo degradation world.
6. Start the adaptive enhancement node.
7. Verify the raw and enhanced image topics.
8. Use the paired dataset recorder when new image pairs are required.
9. Run `batch_evaluate.py` on the final image sets.
10. Compare the resulting metrics with `final_improvement_metrics.csv`.

## Scope and Limitations

The repository supports the image-enhancement and controlled simulation experiments reported in the study.

The evaluation is image-level and was conducted in controlled Gazebo scenes. It does not provide experimental validation of downstream victim detection, object localization, SLAM performance, navigation, or end-to-end search-and-rescue task success.

The final evaluation frames are repeated observations of controlled scenes rather than independent scene samples. Dynamic platform motion, vibration, motion blur, sensor noise, changing viewpoints, dynamic illumination, and real-world atmospheric conditions are outside the scope of the present validation.

## Citation

If you use this repository in academic work, please cite the associated publication.

The permanent repository identifier will be added after the public release is created.

## License

Copyright © 2026 Mrityunjay Tiwari. All Rights Reserved. See [LICENSE](LICENSE).
