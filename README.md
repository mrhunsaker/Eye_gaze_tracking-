# Eye Gaze Study

A browser-based tool for vision-screening studies: it plays a video to a student while the
laptop webcam records them, then — afterward, not in real time — estimates where the student
was looking from head pose and pupil position, plots gaze over time, aggregates a cumulative
heat map to reveal visual-field gaps, and fuses gaze with the video's on-screen content
(via a vision LLM) to score stimulus tracking and re-selection of objects after a break.

Everything runs in the browser on ordinary laptops. No server, no install, no build step.

## How it works

1. **Record** (`index.html`) — a 9-point calibration (the student follows a dot) fits an
   affine model from eye/pupil + head-pose features to screen coordinates, then the webcam
   recording and the stimulus video start together on one clock. You download two files per
   session: the webcam `.webm` and a `.session.json` with calibration + timing metadata.
2. **Analyze** (`analyze.html`) — MediaPipe Face Landmarker (478 landmarks incl. irises)
   is run over every frame of the webcam recording. Iris offset relative to eye corners,
   combined with head yaw/pitch, is mapped through the calibration to a screen position.
   Outputs: gaze-over-time plot with fixations, per-session stats, CSV exports, a cumulative
   heat map across sessions, and a visual-field-gap report (screen areas receiving <2% of gaze).
3. **Fusion** (`fusion.html`) — a vision LLM (default: Kimi via OpenRouter; also supports
   OpenAI/ChatGPT, Anthropic/Claude, or Google/Gemini keys) describes on-screen objects and
   their bounding boxes at evenly spaced timestamps. Those stimulus regions are intersected
   with the gaze timeline to produce:
   - % of gaze on each object while it was on screen,
   - a **tracked** flag for moving objects,
   - **re-appearance events**: when an object pops up again after a break, whether the
     student re-selected the same one out of the set, the look latency, and which object
     was fixated first.

## Quick start

Any static file server works; a browser treats `localhost` as secure, which the webcam requires.

```bash
python3 -m http.server 8000
# open http://localhost:8000
```

Use Chrome or Edge on a laptop with a webcam. Serve over HTTPS if you host it remotely.

### Typical session

1. Open `index.html`, enter a label, choose the stimulus video, click **Enable webcam**.
2. Click **Start session** — calibration runs (~20 s), then recording + video start together.
3. When the video ends, download both files.
4. Open `analyze.html`, add the files, click **Analyze all sessions** (stride 1 = maximum
   sensitivity; raise it on slower laptops). Export gaze/fixation CSVs and the heat map.
5. Open `fusion.html`, load the stimulus video and a gaze CSV, pick a provider, paste an API
   key, and run. Save the stimulus-timeline cache to re-score later without API calls.

## Privacy

- Webcam video and all gaze processing stay on the laptop; nothing is uploaded.
- Only downscaled stimulus frames are sent to the vision LLM provider, and only when you
  run step 3 with an API key. API keys are stored locally (optionally in localStorage).

## Notes & limitations

- Webcam-based gaze is an approximation (typically within a few degrees after calibration),
  sufficient for region-of-interest and gap analysis, not for clinical-grade per-degree data.
- Calibration quality is shown per session; sessions without calibration fall back to an
  approximate mapping and are flagged.
- LLM object labels are only as consistent as the model; reuse stable on-screen names for
  reliable re-selection scoring. The stimulus-timeline cache lets you review/edit labels.

## License

Apache-2.0
