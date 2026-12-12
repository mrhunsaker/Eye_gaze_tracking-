# 5-Circle Visual Field Stimulus Generator

Generates a controlled **60-second** (`1920x1080`, `60 fps`) H.264 MP4 stimulus video (`visual_field_5circles_60s.mp4`) featuring five colored circles (**red**, **orange**, **yellow**, **green**, and **blue**) with trajectories focused on the far-left, far-right, top, bottom edges, and all four corners while covering the full screen. It also writes a **0.25-second JSON coordinate log** (`visual_field_5circles_60s_0p25s.json`) and a **per-frame CSV log** (`visual_field_5circles_60s_frames.csv`).

The JSON log is the ground truth used by the fusion page (`app/fusion.html`): gaze samples are bound directly to object positions from this file, so the screen never needs to be recorded. Each circle is `22 px` in radius; the radius is written into the JSON as `circle_radius_px` so bounding boxes can be derived automatically.

## Prerequisites

1. **`uv` package manager**: Install `uv` ([docs.astral.sh/uv](https://docs.astral.sh/uv/)).
2. **`ffmpeg` CLI tool**: Required to encode raw RGB frames into `visual_field_5circles_60s.mp4`.
   - **macOS (Homebrew):** `brew install ffmpeg`
   - **Ubuntu/Debian:** `sudo apt update && sudo apt install -y ffmpeg`
   - **Windows (winget):** `winget install Gyan.FFmpeg`

## Generating the Video and Logs

Run the script with `uv` from the repository root (or this folder) — `--with pygame` gives
the script its own isolated pygame environment without touching any other project:

```bash
uv run --with pygame python stim-generate/generate_stimulus.py
```

### Generated Files

- **`visual_field_5circles_60s.mp4`**: 60-second (`3600` frames at `60 fps`) `1920x1080` MP4 video ready to download and play back for webcam eye-behavior and visual-field testing.
- **`visual_field_5circles_60s_0p25s.json`**: Ground-truth coordinates sampled every `0.25` seconds (`241` time points from `0.0s` to `60.0s`) for `red`, `orange`, `yellow`, `green`, and `blue`, including each sample's `time_s`, `frame`, and `{"x", "y"}` pixel positions, plus the `circle_radius_px` shared by all circles.
- **`visual_field_5circles_60s_frames.csv`**: Full per-frame coordinate log (`frame`, `time_s`, and `x`/`y` columns for each of the five circles).

## Coverage & Customization

- **Minimum 2-circle coverage check**: The script tracks a `12x8` spatial grid across the full 60-second run and prints the minimum number of distinct circles visiting any cell, reporting any cell with fewer than `2` visits.
- **Adjusting duration, resolution, or margins**: Edit `DURATION_S`, `FPS`, `WIDTH`, `HEIGHT`, `MARGIN_X`, `MARGIN_Y`, or `SAMPLE_INTERVAL_S` at the top of `generate_stimulus.py` and re-run the command above.