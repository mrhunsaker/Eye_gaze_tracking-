import csv
import json
import math
import os
import subprocess

os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

pygame.init()

# --- Display & Timing Configuration ---
WIDTH, HEIGHT = 1920, 1080
FPS = 60
DURATION_S = 60
TOTAL_FRAMES = FPS * DURATION_S
SAMPLE_INTERVAL_S = 0.25

OUT_MP4 = "visual_field_5circles_60s.mp4"
OUT_JSON = "visual_field_5circles_60s_0p25s.json"
OUT_CSV = "visual_field_5circles_60s_frames.csv"

# Circle radius in px; also written to the JSON so the fusion page can derive
# exact object bounding boxes without asking the user.
RADIUS_PX = 22

# 5 circles in requested order: red, orange, yellow, green, blue
CIRCLES = [
    ("red",    (255, 65, 65),    RADIUS_PX, 0.0 * math.pi, "perimeter_cw"),
    ("orange", (255, 145, 35),   RADIUS_PX, 0.4 * math.pi, "corners_and_edges"),
    ("yellow", (250, 220, 50),   RADIUS_PX, 0.8 * math.pi, "extremes_sweep"),
    ("green",  (55, 225, 105),   RADIUS_PX, 1.2 * math.pi, "perimeter_ccw"),
    ("blue",   (70, 150, 255),   RADIUS_PX, 1.6 * math.pi, "lissajous_borders"),
]

# Keep margins small so circles reach far-left, far-right, top, bottom, and corners
MARGIN_X = 28
MARGIN_Y = 28
MIN_X, MAX_X = MARGIN_X, WIDTH - MARGIN_X
MIN_Y, MAX_Y = MARGIN_Y, HEIGHT - MARGIN_Y
SPAN_X = MAX_X - MIN_X
SPAN_Y = MAX_Y - MIN_Y
CX, CY = WIDTH / 2.0, HEIGHT / 2.0

# Grid used to verify >= 2 distinct circles visit every region of the screen
GRID_COLS, GRID_ROWS = 12, 8
cell_visitors = [[set() for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]


def clamp_pos(x: float, y: float) -> tuple[float, float]:
    return max(MIN_X, min(MAX_X, x)), max(MIN_Y, min(MAX_Y, y))


def perimeter_point(u: float) -> tuple[float, float]:
    """Traverse top -> right -> bottom -> left around the outer border & corners."""
    u = u % 1.0
    if u < 0.25:
        s = u / 0.25
        return MIN_X + s * SPAN_X, MIN_Y
    elif u < 0.50:
        s = (u - 0.25) / 0.25
        return MAX_X, MIN_Y + s * SPAN_Y
    elif u < 0.75:
        s = (u - 0.50) / 0.25
        return MAX_X - s * SPAN_X, MAX_Y
    else:
        s = (u - 0.75) / 0.25
        return MIN_X, MAX_Y - s * SPAN_Y


def circle_position(idx: int, mode: str, phase: float, t: float) -> tuple[float, float]:
    """Deterministic trajectory prioritizing far-left/right, top/bottom edges, and corners."""
    # Alternate between border/corner focus and broad diagonal/center sweeps
    sweep_mix = 0.5 + 0.5 * math.sin(2.0 * math.pi * (t / 12.0) + phase)

    if mode == "perimeter_cw":
        u = (t / 10.0 + phase / (2.0 * math.pi)) % 1.0
        px, py = perimeter_point(u)
        dx = CX + (SPAN_X * 0.5) * math.cos(2.0 * math.pi * (t / 6.0) + phase)
        dy = CY + (SPAN_Y * 0.5) * math.sin(2.0 * math.pi * (t / 4.5) + phase)
        w = 0.78 - 0.35 * sweep_mix
        x, y = w * px + (1.0 - w) * dx, w * py + (1.0 - w) * dy

    elif mode == "corners_and_edges":
        corners = [
            (MIN_X, MIN_Y),
            (MAX_X, MIN_Y),
            (MAX_X, MAX_Y),
            (MIN_X, MAX_Y),
        ]
        seg_dur = 1.5
        c_idx = int((t / seg_dur + idx) % 4)
        frac = ((t / seg_dur + idx) % 1.0)
        # Dwell briefly at corners/edges while gliding smoothly between them
        eased = 0.5 - 0.5 * math.cos(math.pi * min(1.0, frac * 1.35))
        c0 = corners[c_idx]
        c1 = corners[(c_idx + 1) % 4]
        x = c0[0] + (c1[0] - c0[0]) * eased
        y = c0[1] + (c1[1] - c0[1]) * eased

    elif mode == "extremes_sweep":
        # Explicitly hits far-left/far-right and top/bottom extremes across 60s
        side_x = 1.0 if math.sin(2.0 * math.pi * (t / 4.0) + phase) >= 0 else -1.0
        side_y = 1.0 if math.cos(2.0 * math.pi * (t / 3.5) + phase) >= 0 else -1.0
        ex_x = CX + (SPAN_X * 0.5) * side_x
        ex_y = CY + (SPAN_Y * 0.5) * side_y
        mid_x = CX + (SPAN_X * 0.5) * math.cos(2.0 * math.pi * (t / 7.5) + phase)
        mid_y = CY + (SPAN_Y * 0.5) * math.sin(2.0 * math.pi * (t / 5.5) + phase)
        x = 0.65 * ex_x + 0.35 * mid_x
        y = 0.65 * ex_y + 0.35 * mid_y

    elif mode == "perimeter_ccw":
        u = (1.0 - (t / 9.5 + phase / (2.0 * math.pi))) % 1.0
        px, py = perimeter_point(u)
        dx = CX + (SPAN_X * 0.5) * math.sin(2.0 * math.pi * (t / 5.5) + phase)
        dy = CY + (SPAN_Y * 0.5) * math.cos(4.0 * math.pi * (t / 6.0) + phase)
        w = 0.75 - 0.30 * sweep_mix
        x, y = w * px + (1.0 - w) * dx, w * py + (1.0 - w) * dy

    else:  # "lissajous_borders"
        x = CX + (SPAN_X * 0.5) * math.sin(2.0 * math.pi * (t / 7.2) + phase)
        y = CY + (SPAN_Y * 0.5) * math.sin(4.0 * math.pi * (t / 7.2) + phase * 0.5)

    return clamp_pos(x, y)


def record_grid_visit(circle_idx: int, x: float, y: float) -> None:
    col = min(GRID_COLS - 1, max(0, int((x / WIDTH) * GRID_COLS)))
    row = min(GRID_ROWS - 1, max(0, int((y / HEIGHT) * GRID_ROWS)))
    cell_visitors[row][col].add(circle_idx)


surface = pygame.Surface((WIDTH, HEIGHT))

ffmpeg_cmd = [
    "ffmpeg",
    "-y",
    "-f", "rawvideo",
    "-vcodec", "rawvideo",
    "-s", f"{WIDTH}x{HEIGHT}",
    "-pix_fmt", "rgb24",
    "-r", str(FPS),
    "-i", "-",
    "-c:v", "libx264",
    "-preset", "medium",
    "-crf", "18",
    "-pix_fmt", "yuv420p",
    OUT_MP4,
]

proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

# Build exact sample timestamps: 0.0, 0.25, 0.5, ..., 60.0
num_sample_steps = int(round(DURATION_S / SAMPLE_INTERVAL_S))
samples = []
for step in range(num_sample_steps + 1):
    t_sample = round(step * SAMPLE_INTERVAL_S, 3)
    frame_sample = min(TOTAL_FRAMES - 1, int(round(t_sample * FPS)))
    circles_map = {}
    for idx, (name, _, _, phase, mode) in enumerate(CIRCLES):
        sx, sy = circle_position(idx, mode, phase, t_sample)
        circles_map[name] = {"x": round(sx, 2), "y": round(sy, 2)}
    samples.append({
        "time_s": t_sample,
        "frame": frame_sample,
        "circles": circles_map,
    })

csv_header = ["frame", "time_s"]
for name, _, _, _, _ in CIRCLES:
    csv_header.extend([f"{name}_x", f"{name}_y"])

with open(OUT_CSV, "w", newline="") as f_csv:
    csv_writer = csv.writer(f_csv)
    csv_writer.writerow(csv_header)

    for frame in range(TOTAL_FRAMES):
        t = frame / FPS
        surface.fill((22, 22, 26))

        # Subtle center fixation cross
        icx, icy = int(CX), int(CY)
        pygame.draw.line(surface, (105, 105, 115), (icx - 10, icy), (icx + 10, icy), 2)
        pygame.draw.line(surface, (105, 105, 115), (icx, icy - 10), (icx, icy + 10), 2)

        csv_row = [frame, round(t, 6)]

        for idx, (name, color, radius, phase, mode) in enumerate(CIRCLES):
            x, y = circle_position(idx, mode, phase, t)
            record_grid_visit(idx, x, y)
            pygame.draw.circle(surface, color, (int(round(x)), int(round(y))), radius)
            csv_row.extend([round(x, 2), round(y, 2)])

        proc.stdin.write(pygame.image.tostring(surface, "RGB"))
        csv_writer.writerow(csv_row)

proc.stdin.close()
rc = proc.wait()
pygame.quit()

if rc != 0:
    raise RuntimeError(f"ffmpeg exited with code {rc}")

json_payload = {
    "video_file": OUT_MP4,
    "width": WIDTH,
    "height": HEIGHT,
    "fps": FPS,
    "duration_s": DURATION_S,
    "sample_interval_s": SAMPLE_INTERVAL_S,
    "circle_colors": [c[0] for c in CIRCLES],
    "circle_radius_px": RADIUS_PX,
    "samples": samples,
}

with open(OUT_JSON, "w", encoding="utf-8") as f_json:
    json.dump(json_payload, f_json, indent=2)

min_visits = min(len(cell_visitors[r][c]) for r in range(GRID_ROWS) for c in range(GRID_COLS))
under_visited = [
    {"row": r, "col": c, "distinct_circles": len(cell_visitors[r][c])}
    for r in range(GRID_ROWS)
    for c in range(GRID_COLS)
    if len(cell_visitors[r][c]) < 2
]

print(f"Wrote video: {OUT_MP4}")
print(f"Wrote JSON: {OUT_JSON} ({len(samples)} time points at {SAMPLE_INTERVAL_S}s from 0.0s to {DURATION_S}.0s)")
print(f"Wrote frame CSV: {OUT_CSV}")
print(f"Minimum distinct circles visiting any {GRID_COLS}x{GRID_ROWS} cell: {min_visits}")
if under_visited:
    print("Cells with fewer than 2 distinct circles:", under_visited)