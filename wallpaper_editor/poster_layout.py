"""Composable deterministic poster components and art-direction layout presets.

Coordinates are normalized to the canvas. This module is intentionally local-only.
"""
from __future__ import annotations

LAYOUT_PRESETS = {
    "desktop_wallpaper": {"title": {"x": .06, "y": .06, "max_width_ratio": .30, "align": "left"},
                        "body": {"x": .06, "y": .115, "max_width_ratio": .26, "align": "left"},
                        "frame": {"style": "desktop_fine", "padding_x": 16, "padding_y": 10, "width": 1, "radius": 8}},
    "desktop_wallpaper_right": {"title": {"x": .66, "y": .06, "max_width_ratio": .30, "align": "left"},
                              "body": {"x": .66, "y": .115, "max_width_ratio": .26, "align": "left"},
                              "frame": {"style": "desktop_fine", "padding_x": 16, "padding_y": 10, "width": 1, "radius": 8}},
    "garden": {"title": {"x": .08, "y": .10, "max_width_ratio": .42, "align": "left"},
               "body": {"x": .08, "y": .62, "max_width_ratio": .48, "align": "left"},
               "frame": "garden_plaque"},
    "new_chinese": {"title": {"x": .08, "y": .12, "max_width_ratio": .34, "align": "left"},
                    "body": {"x": .56, "y": .18, "max_width_ratio": .32, "align": "left"},
                    "frame": "rice_paper"},
    "modern_tech": {"title": {"x": .07, "y": .14, "max_width_ratio": .42, "align": "left"},
                    "body": {"x": .07, "y": .58, "max_width_ratio": .56, "align": "left"},
                    "frame": "tech"},
    "cinematic": {"title": {"x": .08, "y": .70, "max_width_ratio": .62, "align": "left"},
                  "body": {"x": .08, "y": .82, "max_width_ratio": .68, "align": "left"},
                  "frame": "cinematic"},
    "oriental_fantasy": {"title": {"x": .62, "y": .12, "max_width_ratio": .30, "align": "center"},
                         "body": {"x": .08, "y": .68, "max_width_ratio": .44, "align": "left"},
                         "frame": "oriental_plaque"},
}

DESKTOP_WALLPAPER_FONT_SIZES = {
    "title": 32,
    "subtitle": 20,
    "body": 18,
    "signature": 14,
}


def default_font_size(display_mode, typography_role, canvas_height=1080):
    """Return desktop-wallpaper default size, or None for legacy display modes.

    Sizes are defined for a 1920x1080 design canvas and scale with canvas height.
    Explicit per-layer font_size values are resolved by the renderer and take precedence.
    """
    if display_mode != "desktop_wallpaper":
        return None
    height = int(canvas_height)
    if height <= 0:
        raise ValueError("Canvas height must be positive")
    role = typography_role if typography_role in DESKTOP_WALLPAPER_FONT_SIZES else "body"
    return max(1, round(DESKTOP_WALLPAPER_FONT_SIZES[role] * height / 1080))


COMPONENT_KINDS = ("plaque", "info_card", "divider", "corner_flower")


def preset_for_style(style):
    """Return a copy of a composition preset; unknown styles use no preset."""
    import copy
    return copy.deepcopy(LAYOUT_PRESETS.get(style, {}))


def component_bbox(component, width, height):
    """Convert a normalized component rectangle to pixel bounds and validate it."""
    required = ("x", "y", "width", "height")
    if any(key not in component for key in required):
        raise ValueError("Component requires x, y, width and height")
    x, y, w, h = (float(component[key]) for key in required)
    if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > 1 or y + h > 1:
        raise ValueError("Component rectangle must be positive and stay within the canvas")
    return (round(x * width), round(y * height),
            round((x + w) * width), round((y + h) * height))


def draw_components(draw, components, width, height, scale=1.0):
    """Draw independent decorative components. Containers intentionally sit behind text."""
    for index, component in enumerate(components or []):
        if not isinstance(component, dict):
            raise ValueError("Each poster component must be an object")
        kind = component.get("kind")
        if kind not in COMPONENT_KINDS:
            raise ValueError("Unknown poster component kind: " + str(kind))
        box = component_bbox(component, width, height)
        color = component.get("color", "#D8C18A")
        fill = component.get("fill")
        line_width = max(1, round(float(component.get("line_width", 2)) * scale))
        x0, y0, x1, y1 = box
        if kind in ("plaque", "info_card"):
            if fill:
                draw.rounded_rectangle(box, radius=max(2, round(10 * scale)), fill=fill)
            draw.rounded_rectangle(box, radius=max(2, round(10 * scale)),
                                   outline=color, width=line_width)
            if kind == "plaque":
                inset = max(3, round(7 * scale))
                inner = (x0 + inset, y0 + inset, x1 - inset, y1 - inset)
                if inner[2] > inner[0] and inner[3] > inner[1]:
                    draw.rounded_rectangle(inner, radius=max(2, round(5 * scale)),
                                           outline=color, width=max(1, line_width // 2))
        elif kind == "divider":
            orientation = component.get("orientation", "horizontal")
            if orientation == "horizontal":
                y = (y0 + y1) // 2
                draw.line((x0, y, x1, y), fill=color, width=line_width)
            elif orientation == "vertical":
                x = (x0 + x1) // 2
                draw.line((x, y0, x, y1), fill=color, width=line_width)
            else:
                raise ValueError("Divider orientation must be horizontal or vertical")
        elif kind == "corner_flower":
            radius = max(2, min(x1 - x0, y1 - y0) // 4)
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            for dx, dy in ((0, -radius), (radius, 0), (0, radius), (-radius, 0)):
                draw.ellipse((cx + dx - radius, cy + dy - radius,
                              cx + dx + radius, cy + dy + radius),
                             outline=color, width=line_width)
