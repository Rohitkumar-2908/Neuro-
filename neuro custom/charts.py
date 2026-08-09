"""
charts.py — renders small SVG line charts server-side, in Python, so the
Growth & Health page needs zero charting JavaScript. Output is a plain
<svg> string dropped straight into a Jinja template with `| safe`.
"""

from __future__ import annotations

from typing import Sequence, Tuple


def sparkline_svg(values: Sequence[float], width: int = 280, height: int = 70, color: str = "#10B981") -> str:
    if not values:
        return f'<svg width="{width}" height="{height}"></svg>'

    if len(values) == 1:
        values = [values[0], values[0]]

    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    pad = 6
    n = len(values)

    def point(i: int, v: float) -> Tuple[float, float]:
        x = pad + (i / (n - 1)) * (width - pad * 2)
        y = height - pad - ((v - lo) / span) * (height - pad * 2)
        return x, y

    pts = [point(i, v) for i, v in enumerate(values)]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    last_x, last_y = pts[-1]

    area_path = (
        f"M{pts[0][0]:.1f},{height - pad} "
        + " ".join(f"L{x:.1f},{y:.1f}" for x, y in pts)
        + f" L{last_x:.1f},{height - pad} Z"
    )

    return f"""
<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">
  <path d="{area_path}" fill="{color}" opacity="0.12"></path>
  <polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"></polyline>
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" fill="{color}"></circle>
</svg>
""".strip()
