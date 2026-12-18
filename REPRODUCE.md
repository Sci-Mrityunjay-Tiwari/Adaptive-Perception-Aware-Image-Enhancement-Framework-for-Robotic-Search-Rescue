# Reproducing the APAEF Experiment

Copyright © 2026 Mrityunjay Tiwari. All Rights Reserved. See [LICENSE](LICENSE).

This guide gives the exact command sequence to run the adaptive enhancement experiment in simulation, record image pairs and recompute the reported image-level results. It was verified on Ubuntu 22.04 LTS (VMware virtual machine) with ROS 2 Humble and Gazebo 11.

## 1. One-time setup

```bash
sudo apt install ros-humble-gazebo-ros-pkgs ros-humble-cv-bridge \
    ros-humble-rqt-image-view python3-opencv python3-numpy
```

The workspace is expected at `~/sar_ws` (this repository cloned there).

> **OpenCV note.** ROS 2 Humble's `cv_bridge` works with the system OpenCV 4. If OpenCV 5 has been installed with `pip` (for example in `~/.local`), the node stops with `KeyError: 16` in `cv2_to_imgmsg`. Set `export PYTHONNOUSERSITE=1` in every terminal that runs this project's Python code. The launch file below does this automatically for the enhancement node.

## 2. Build

```bash
source /opt/ros/humble/setup.bash
cd ~/sar_ws
colcon build --packages-select sar_image_enhancement
source install/setup.bash
```

## 3. Run one condition with a single command

There is one launch file per condition:

| Condition | Command |
|---|---|
| CLEAR | `ros2 launch launch/apaef_clear.launch.py` |
| FOG | `ros2 launch launch/apaef_fog.launch.py` |
| LOW_LIGHT | `ros2 launch launch/apaef_lowlight.launch.py` |
| FOG + LOW_LIGHT | `ros2 launch launch/apaef_fog_lowlight.launch.py` |

Run them from the workspace root after sourcing:

```bash
source /opt/ros/humble/setup.bash
source ~/sar_ws/install/setup.bash
cd ~/sar_ws
ros2 launch launch/apaef_fog.launch.py
```

Add `viewers:=false` to skip the two image viewer windows. All four files use the shared `launch/apaef_experiment.launch.py`, which can also be called directly with `condition:=clear|fog|lowlight|fog_lowlight`.

Each launch starts, in order: Gazebo with `worlds/sar_<condition>.world`, the SAR drone spawned at the origin, the `adaptive_enhancement` node, and two `rqt_image_view` windows for the raw and enhanced streams. Stop everything with `Ctrl+C`, and run only one condition at a time.

Expected node output for FOG:

```
Assessment | mu_norm=1.1323 | entropy_norm=0.6022 | low_light=False | fog=True | State=FOG
```

## 4. The same run, step by step (four terminals)

Terminal 1, Gazebo:

```bash
source /opt/ros/humble/setup.bash
source /usr/share/gazebo/setup.sh
source ~/sar_ws/install/setup.bash
export GAZEBO_MODEL_PATH=$HOME/sar_ws/src/sar_quadrotor/models:$GAZEBO_MODEL_PATH
cd ~/sar_ws
gazebo --verbose worlds/sar_fog.world -s libgazebo_ros_init.so -s libgazebo_ros_factory.so
```

Terminal 2, spawn the drone and check its camera:

```bash
source /opt/ros/humble/setup.bash
ros2 run gazebo_ros spawn_entity.py -entity sar_drone \
    -file ~/sar_ws/src/sar_quadrotor/models/sar_quad/model.sdf -x 0 -y 0 -z 0.2
ros2 topic hz /sar_drone/front_camera/image_raw
```

Terminal 3, enhancement node:

```bash
source /opt/ros/humble/setup.bash
source ~/sar_ws/install/setup.bash
export PYTHONNOUSERSITE=1
ros2 run sar_image_enhancement adaptive_enhancement
```

Terminal 4, viewers:

```bash
source /opt/ros/humble/setup.bash
ros2 run rqt_image_view rqt_image_view /sar_drone/front_camera/image_raw &
ros2 run rqt_image_view rqt_image_view /sar_drone/enhanced_image &
```

Inside a virtual machine, Gazebo's software rendering gives about 3 camera frames per second. Every frame is still processed.

## 5. Record paired raw and enhanced frames (optional)

With a condition running, in a new terminal:

```bash
source /opt/ros/humble/setup.bash
source ~/sar_ws/install/setup.bash
export PYTHONNOUSERSITE=1
cd ~/sar_ws
python3 tools/dataset_recorder.py --condition fog --output ~/sar_ws/data_rerun --pairs 30
```

Use a new `--output` folder so that the final dataset in `data_final_v2/` is not overwritten. Repeat for each condition by relaunching with the matching launch file.

## 6. Recompute the reported results

These scripts read the frames in `~/sar_ws/data_final_v2/` and print or save their results. They do not need Gazebo.

```bash
source /opt/ros/humble/setup.bash
source ~/sar_ws/install/setup.bash
export PYTHONNOUSERSITE=1
cd ~/sar_ws
python3 batch_evaluate.py                                               # writes results_metrics.csv
python3 src/sar_image_enhancement/fixed_clahe_control.py                # fixed-CLAHE control
python3 src/sar_image_enhancement/no_clahe_ablation.py                  # no-CLAHE ablation
python3 src/sar_image_enhancement/sensitivity_reference_framewise.py    # calibration sensitivity
python3 src/sar_image_enhancement/diagnose_states.py                    # per-frame state diagnosis
python3 src/sar_image_enhancement/benchmark_enhancement.py              # processing-time benchmark
```

`final_improvement_metrics.csv` holds the relative changes computed from `results_metrics.csv` as (enhanced − raw) / raw × 100. The low-light edge-count change is left blank because the raw value is 0.
