# VisionBoost: Adaptive Real-Time Super-Resolution & Video Restoration Engine
### High-Throughput Parallel Upscaling (C++17 / OpenMP 5.2) with Online-Enhancer Grade Visual Restoration

[![C++17](https://img.shields.io/badge/C++-17-blue.svg?logo=c%2B%2B)](https://isocpp.org/)
[![OpenMP 5.2](https://img.shields.io/badge/OpenMP-5.2-red.svg)](https://www.openmp.org/)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-yellow.svg?logo=python)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.5.5-green.svg?logo=opencv)](https://opencv.org/)
[![Resolution](https://img.shields.io/badge/Target-1080p%20Full%20HD%20%7C%204K-purple.svg)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey.svg)](LICENSE)

An enterprise-grade, low-latency video super-resolution and visual restoration platform designed for real-time video streaming, surveillance CCTV feeds, recorded media, and identity verification photos. Powered by a multi-threaded C++17 OpenMP parallel interpolation core and an intelligent, multi-stage visual restoration pipeline, VisionBoost scales ultra-low-resolution inputs (144p, 240p, 288p, 360p) directly into crystal-clear **Full HD (1080p)** and **Ultra HD (4K)** in real time.

---

## 🌟 Key Highlights & Core Capabilities

### 1. Four Dedicated Operating Modes
VisionBoost provides specialized processing pipelines tailored for specific operational environments:

| Mode | Input Source | Latency / Throughput | Core Features |
| :--- | :--- | :--- | :--- |
| **Live Webcam Mode** | Local USB / Laptop Webcam | `< 25 ms` (40+ FPS) | Sub-pixel super-resolution, single-slot buffer, synthetic fallback, 1-click live MP4 recording |
| **Live CCTV & IP Camera Mode** | RTSP / HTTP / Phone IP Feeds | `< 28 ms` (35+ FPS) | Dedicated credentials manager, smart URL normalization, live OSD timestamp, no pre-recorded fallbacks |
| **Uploaded Video Mode** | File Upload (MP4, AVI, MOV) | `25 - 45 FPS` offline | Full HD 1080p offline synthesis, interactive before/after split wipe player, MP4 export |
| **Photo / Snapshot Mode** | JPG, PNG, WEBP, Webcam Grab | `~15 ms` single frame | Interview proctoring enhancement, ID badge recovery, sub-pixel micro-zoom canvas |

---

### 2. Online-Enhancer Grade "Crystal Clear" Multi-Stage Pipeline
Standard upscalers (like naive bilinear or basic bicubic) merely stretch pixel grids, amplifying blocky JPEG/H.264 compression artifacts and blur. VisionBoost implements a 4-stage visual reconstruction pipeline inspired by state-of-the-art online enhancers:

1. **Intelligent Target Resolution Resolver (`resolve_target_dimensions`)**:
   Automatically maps any low-resolution input (144p, 288p, 360p, 480p) to true **Full HD 1080p (1920x1080 or 1320x1080)** or **Ultra HD 4K (3840x2160)** while strictly maintaining the native aspect ratio and codec-compliant even dimensions.
2. **Stage 1: Compression Artifact & Macroblock Pre-Suppression**:
   Low-bitrate phone and CCTV streams suffer from Discrete Cosine Transform (DCT) blockiness. An edge-preserving bilateral filter cleans compression noise on the input buffer before scaling, ensuring artifacts are never magnified into ringing edges.
3. **Stage 2: High-Fidelity Sub-Pixel Edge Synthesis**:
   A multi-core C++ OpenMP engine calculates continuous sub-pixel curvature using Catmull-Rom Keys spline or Lanczos-4 sinc filtering, synthesizing sharp transitions across lines and contours.
4. **Stage 3: Luminance-Channel CLAHE (Micro-Contrast Recovery)**:
   Color spaces are separated into $YCrCb$. Contrast-Limited Adaptive Histogram Equalization (CLAHE) is applied strictly to the **Luminance ($Y$) channel**. This dramatically pulls out facial contours, eye pupils, cloth weaves, and distant license plate text without shifting colors or introducing hue halos.
5. **Stage 4: Contrast-Adaptive Sharpening (CAS)**:
   Fine edge enhancement with dynamic overshoot limiting produces crisp, needle-sharp edges while preventing haloing around high-contrast borders.

---

### 3. Feedback-Driven Adaptive Quality Engine
VisionBoost continuously benchmarks per-frame execution latency against a target frame budget:
$$T_{\text{budget}} = \frac{1000}{\text{Target FPS}}\text{ ms}$$

- **Target Budgets Supported**: 120 FPS (8.33 ms), 60 FPS (16.67 ms), 30 FPS (33.33 ms), 15 FPS (66.67 ms).
- **Graceful Quality Downgrading**: If computational load spikes (e.g. background CPU pressure), the adaptive engine automatically downshifts algorithms:
  $$\text{Bicubic (Sub-pixel)} \longrightarrow \text{Bilinear (Linear)} \longrightarrow \text{Nearest Neighbour (Zero-cost)}$$
- **Hysteresis Damping & Cooldown**: Prevents flickering or rapid thrashing between algorithm tiers.
- **Stress Multiplier Testing**: Dedicated workload stress buttons (**Normal 1x**, **Increased 2x**, **Heavy 4x**) enable live demonstration of dynamic adaptation.

---

### 4. Optics, Sensor & Night Vision Adjustments
Integrated controls calibrated for low-light surveillance and camera sensors:
- **Brightness**: Dynamic offset range (-50 to +50).
- **Contrast / Gamma**: Optical contrast expansion (0.5x to 2.0x).
- **Night CCTV Boost (CLAHE)**: Enhanced visibility in dark corridors and unlit security zones.
- **Spatial Denoise Filter**: Gaussian spatial smoothing to mitigate sensor grain.

---

### 5. Live Stream Recording & Export
- Both **Webcam Mode** and **Live CCTV Mode** record the enhanced output directly to a background MP4 writer at the target Full HD 1080p resolution.
- Upon stopping the stream, a **Download Enhanced Video (.mp4)** button appears instantly, allowing one-click export of the high-definition recording.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph InputSources ["1. Input Ingestion"]
        USB["Local USB Webcam"]
        IP["Phone IP / CCTV (RTSP / HTTP)"]
        VID["Uploaded Video File"]
        IMG["Photo / Snapshot"]
    end

    subgraph Preprocessing ["2. Ingestion & Pre-Denoising"]
        NORM["URL Normalization (/video)"]
        RESOLV["resolve_target_dimensions() -> 1080p / 720p / 4K"]
        DENOISE["Bilateral Filter (DCT Compression Denoising)"]
    end

    subgraph NativeCore ["3. C++17 OpenMP Multi-Core Core"]
        OMP["adaptive_core_v3.dll (OpenMP 5.2 / AVX2)"]
        ADAPT["Adaptive Quality Engine (Budget Monitor)"]
        SPLINE["Bicubic Keys Spline / Lanczos-4 Sinc Interpolation"]
    end

    subgraph PostProcessing ["4. Visual Restoration Pipeline"]
        YUV["Color Space Separation (BGR -> YCrCb)"]
        CLAHE["Luminance Micro-Contrast CLAHE"]
        CAS["Contrast-Adaptive Sharpening (CAS)"]
        OPTICS["Optics Calibration (Brightness, Gamma, Denoise)"]
    end

    subgraph OutputDelivery ["5. Output Delivery"]
        MJPEG["Real-Time Dual MJPEG Feeds"]
        WRITER["Full HD MP4 Video Writer (Downloadable)"]
        UI["Modern Light Dashboard (Telemetry & Split Slider)"]
    end

    USB --> RESOLV
    IP --> NORM --> RESOLV
    VID --> RESOLV
    IMG --> RESOLV

    RESOLV --> DENOISE
    DENOISE --> OMP
    ADAPT -.->|Dynamic Policy| OMP
    OMP --> SPLINE
    SPLINE --> YUV
    YUV --> CLAHE --> CAS --> OPTICS
    OPTICS --> MJPEG
    OPTICS --> WRITER
    MJPEG --> UI
```

---

## 💻 Technology Stack

- **Parallel Processing Engine**: C++17 (`adaptive_core_v3.dll`), OpenMP 5.2, MinGW-w64 GCC 14.2 / 16.2.
- **Computer Vision Framework**: OpenCV 4.8+ (Bilateral Denoising, YCrCb CLAHE, VideoWriter, VideoCapture).
- **Backend Orchestrator**: Python 3.10+, Flask 3.1.3, multi-threaded worker pools, `ctypes` native DLL bindings.
- **Frontend Dashboard**: HTML5, Bootstrap 5 (Clean Light Theme), Chart.js (Real-Time Performance Graphs), Interactive Split-Wipe Canvas.

---

## ⚡ Quickstart & Setup Guide

### 1. Prerequisites
Ensure Python 3.10 or higher is installed:
```bash
python --version
```

### 2. Clone & Install Dependencies
```bash
git clone https://github.com/Mandarbhat27/video-upscaling.git
cd video-upscaling
pip install -r requirements.txt
```

### 3. Launch the Application
Run the web application:
```bash
python frontend/app.py
```
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 📱 Live Phone IP Camera Setup (3-Step Guide)

To use your Android or iOS smartphone as a live high-definition CCTV security camera:

1. **Install IP Webcam App**:
   - Download **IP Webcam** (by Pavel Khlebovich) from Google Play Store or App Store.
2. **Start Server**:
   - Open the app, scroll to the bottom, and tap **Start server**.
   - Note the IP address displayed at the bottom of the screen (e.g. `http://192.168.1.38:8080`).
3. **Connect in VisionBoost**:
   - Switch to **Live IP / CCTV Stream Mode**.
   - Click the **Phone "IP Webcam"** preset button (or enter IP: `192.168.1.38`, Port: `8080`, Path: `/video`).
   - Click **Connect & Enhance CCTV Live**.
   - Your phone camera stream will instantly upscale and enhance to **Full HD 1080p** in real time!

---

## 🧪 Verification & Benchmark Suite

### Run the End-to-End Automated Verification Test
Verifies `resolve_target_dimensions`, C++ native DLL bindings, real-time streaming workers, and full video processing:
```bash
python scratch/verify_all.py
```

### Run Benchmark Suite & Export Metrics
To run automated multi-threaded scalability benchmarks (1 to 12 threads across Static, Dynamic, and Guided policies):
```bash
python -c "import sys; sys.path.append('frontend'); from benchmark_runner import BenchmarkRunner; r = BenchmarkRunner(); recs = r.run_full_benchmark(); r.export_results(recs)"
```
Detailed metrics are exported to `results/benchmark_results.csv` and `results/benchmark_results.json`.

---

## 📊 Empirical Performance Summary

Benchmarked on 12th Gen Intel Core i5-12450H (8 Cores, 12 Threads):

| Scaling Mode | Input Resolution | Output Resolution | Interpolation Latency | End-to-End FPS |
| :--- | :--- | :--- | :--- | :--- |
| **Crystal Clear Full HD** | $176 \times 144$ (144p) | **$1320 \times 1080$ (1080p)** | `26.9 ms` | **37.2 FPS** |
| **Crystal Clear Full HD** | $352 \times 288$ (288p) | **$1320 \times 1080$ (1080p)** | `25.7 ms` | **38.9 FPS** |
| **High-Speed HD 720p** | $640 \times 360$ (360p) | **$1280 \times 720$ (720p)** | `11.2 ms` | **89.2 FPS** |
| **Ultra HD 4K Mode** | $640 \times 360$ (360p) | **$3840 \times 2160$ (4K)** | `64.5 ms` | **15.5 FPS** |
| **Serial Baseline (1 Thread)** | $640 \times 360$ (360p) | $1280 \times 720$ (720p) | `45.8 ms` | 21.8 FPS |

> **Parallel Speedup**: Multi-core OpenMP parallelization achieves up to **4.06x speedup** over single-threaded serial execution.

---

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
