from __future__ import annotations

import csv
import json
from pathlib import Path

from backend_python.app.models import AnalyticsFrame


def export_csv(frames: list[AnalyticsFrame], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["frame", "timestamp", "state", "x", "y", "z", "speed_kmh", "delivery_type", "events"])
        for frame in frames:
            ball = frame.ball
            writer.writerow(
                [
                    frame.frame_index,
                    f"{frame.timestamp:.4f}",
                    frame.state.value,
                    "" if ball is None else f"{ball.position.x:.4f}",
                    "" if ball is None else f"{ball.position.y:.4f}",
                    "" if ball is None else f"{ball.position.z:.4f}",
                    f"{frame.metrics.current_speed_kmh:.2f}",
                    frame.metrics.delivery_type,
                    "|".join(frame.events),
                ]
            )
    return path


def export_json(frames: list[AnalyticsFrame], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [frame.model_dump(mode="json") for frame in frames]
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def export_html_report(frames: list[AnalyticsFrame], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    latest = frames[-1] if frames else None
    metrics = latest.metrics if latest else None
    rows = ""
    if metrics:
        rows = f"""
        <tr><th>Release speed</th><td>{metrics.release_speed_kmh:.2f} km/h</td></tr>
        <tr><th>Max speed</th><td>{metrics.max_speed_kmh:.2f} km/h</td></tr>
        <tr><th>Average speed</th><td>{metrics.average_speed_kmh:.2f} km/h</td></tr>
        <tr><th>Delivery</th><td>{metrics.delivery_type}</td></tr>
        <tr><th>Deviation</th><td>{metrics.deviation_m:.3f} m</td></tr>
        """
    html = f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>AetherTrack Pro X Report</title>
  <style>
    body {{ background:#101418; color:#f3f7fa; font-family:Arial,sans-serif; margin:40px; }}
    table {{ border-collapse:collapse; min-width:360px; }}
    th, td {{ border-bottom:1px solid #2d3942; padding:10px 14px; text-align:left; }}
    h1 {{ color:#65d6ff; }}
  </style>
</head>
<body>
  <h1>AetherTrack Pro X Delivery Report</h1>
  <table>{rows}</table>
  <p>Frames analyzed: {len(frames)}</p>
</body>
</html>"""
    path.write_text(html, encoding="utf-8")
    return path

