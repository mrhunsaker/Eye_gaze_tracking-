# Eye Gaze Study

A browser-based tool for vision-screening studies: it plays a video to a student while the
laptop webcam records them, then — afterward, not in real time — estimates where the student
was looking from head pose and pupil position, plots gaze over time, aggregates a cumulative
heat map to reveal visual-field gaps, and fuses gaze with the video's on-screen content
(via a vision LLM) to score stimulus tracking and re-selection of objects after a break.

Everything runs in the browser on ordinary laptops. No server, no install, no build step.

## How it works

Designed for students who cannot keep their head still: there are no live trials to finish.
Everything that can fail with head movement happens **afterward**, on the recording.

1. **Record** (`index.html`) — one click starts the webcam and the stimulus video together
   on a shared clock. Calibration is optional (checkbox); head movement during recording is
   expected and fine. Optionally, the stimulus screen/tab itself is captured too, so fusion
   later uses exactly what the student saw. You download the webcam `.webm`, a
   `.session.json` (calibration + timing metadata), and optionally a `.stimulus.webm`.
2. **Analyze** (`analyze.html`) — two engines, both offline:
   - **Landmarks (MediaPipe Face Landmarker, 478 landmarks incl. irises)**: iris offsets
     relative to eye corners plus head yaw/pitch per frame are mapped through the session
     calibration to screen positions — head pose is part of the model, not a nuisance
     variable. Detection dropouts up to 500 ms are interpolated, so brief losses while the
     student moves don't break the trial.
   - **Vision LLM (head-robust)**: sampled webcam frames are classified by a vision model
     (Kimi via OpenRouter, ChatGPT, Claude, or Gemini) into attention states (on-screen /
     away / eyes closed) and a 9-region screen zone. Coarser, but tolerant of large head
     movement and needs no calibration.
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
   Leave "Run 9-point calibration first" unchecked unless you want screen-accurate
   coordinates and your students can follow the dots; optionally arm stimulus-screen capture.
2. Click **Calibrate (optional)** if calibrating, then **Record & play video** — recording
   and playback start together. The student just watches, head free to move.
3. When the video ends, download the files.
4. Open `analyze.html`, add the files, pick an engine, click **Analyze all sessions**
   (landmarks: stride 1 = maximum sensitivity; VLM: 500 ms sampling by default). Export
   gaze/fixation CSVs and the heat map.
5. Open `fusion.html`, load the stimulus video (or the captured `.stimulus.webm`) and a gaze
   CSV, pick a provider, paste an API key, and run. Save the stimulus-timeline cache to
   re-score later without API calls.

## Privacy

- Webcam video and all gaze processing stay on the laptop; nothing is uploaded.
- Only downscaled stimulus frames are sent to the vision LLM provider, and only when you
  run step 3 with an API key. API keys are stored locally (optionally in localStorage).

## Notes & limitations

- Webcam-based gaze is an approximation, sufficient for region-of-interest, attention, and
  gap analysis — not for clinical-grade per-degree data.
- Sessions without calibration produce coarse/relative gaze; attention states (on-screen,
  away, eyes closed) and left/center/right behavior remain usable.
- The vision-LLM engine is intentionally coarse (9 zones); use it when head movement defeats
  landmark detection, and prefer landmark analysis when heads are stable enough.
- LLM object labels are only as consistent as the model; reuse stable on-screen names for
  reliable re-selection scoring. The stimulus-timeline cache lets you review/edit labels.

## License

Apache-2.0
