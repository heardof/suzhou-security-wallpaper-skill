"""Deterministic Pillow wallpaper compositor with designed typography frames.

All drawing is local and deterministic: no network, model, or image-generation calls.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from poster_layout import draw_components, default_font_size


FONT_ROLES = ("title", "subtitle", "body", "signature")
ORNAMENT_STYLES = ("none", "cloud_corners", "key_fret", "lotus_corners", "seal_mark")


FRAME_PRESETS = {
    "none": {"panel": None, "border": None},
    "desktop_fine": {"panel": "#10182000", "border": "#D8C18A99"},
    "garden_plaque": {"panel": "#17251FCC", "border": "#D8C18A"},
    "oriental_plaque": {"panel": "#211A2BCC", "border": "#D9BD83"},
    "rice_paper": {"panel": "#F3E8D0E8", "border": "#9A7047"},
    "glass": {"panel": "#101D2ACC", "border": "#A9D8E8"},
    "tech": {"panel": "#071B2DDD", "border": "#56D6E8"},
    "cinematic": {"panel": "#090D16D9", "border": "#D8B66A"},
    "double_line": {"panel": "#101820C9", "border": "#D8C18A"},
}


def _resolve(base: Path, value: str) -> Path:
    p = Path(os.path.expandvars(value)).expanduser()
    return p if p.is_absolute() else (base / p).resolve()


def load_config(config_path):
    path = Path(config_path).resolve()
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data.get("text_layers", []), list):
        raise ValueError("text_layers must be a list")
    if "background" not in data:
        raise ValueError("Missing background path")
    data["_base_dir"] = str(path.parent)
    return data


def _hex_color(value):
    value = value.lstrip("#")
    if len(value) not in (6, 8):
        raise ValueError("Color must be #RRGGBB or #RRGGBBAA")
    try:
        parts = tuple(int(value[i:i+2], 16) for i in range(0, len(value), 2))
    except ValueError as exc:
        raise ValueError("Invalid hex color") from exc
    return parts if len(parts) == 4 else parts + (255,)


def _wrap_text(draw, text, font, max_width):
    lines, current = [], ""
    for char in text.splitlines() or [text]:
        if char == "":
            lines.append("")
            continue
        for item in char:
            candidate = current + item
            if current and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
                lines.append(current)
                current = item
            else:
                current = candidate
        lines.append(current)
        current = ""
    return "\n".join(lines)


def _draw_frame(draw, bbox, frame, scale):
    """Draw a style-aware panel and ornamental frame around the measured text block."""
    if not frame or frame is False:
        return
    if isinstance(frame, str):
        frame = {"style": frame}
    style = frame.get("style", "none")
    if style not in FRAME_PRESETS:
        raise ValueError("Unknown frame style: " + str(style))
    if style == "none":
        return

    pad_x = max(2, round(float(frame.get("padding_x", 28)) * scale))
    pad_y = max(2, round(float(frame.get("padding_y", 22)) * scale))
    x0, y0, x1, y1 = bbox
    box = (x0 - pad_x, y0 - pad_y, x1 + pad_x, y1 + pad_y)
    panel = _hex_color(frame.get("fill", FRAME_PRESETS[style]["panel"]))
    border = _hex_color(frame.get("outline", FRAME_PRESETS[style]["border"]))
    width = max(1, round(float(frame.get("width", 2)) * scale))
    radius = max(4, round(float(frame.get("radius", 14)) * scale))
    inset = max(3, round(float(frame.get("inset", 7)) * scale))

    if panel[3] > 0:
        if style in ("rice_paper", "glass"):
            draw.rounded_rectangle(box, radius=radius, fill=panel)
        else:
            draw.rectangle(box, fill=panel)

    if style == "desktop_fine":
        # Thin low-opacity outline with short corner accents; no solid plaque fill.
        draw.rounded_rectangle(box, radius=radius, outline=border, width=width)
        arm = max(7, round(12 * scale))
        for x, y, sx, sy in ((box[0], box[1], 1, 1), (box[2], box[1], -1, 1),
                             (box[0], box[3], 1, -1), (box[2], box[3], -1, -1)):
            draw.line((x, y, x + sx * arm, y), fill=border, width=width)
            draw.line((x, y, x, y + sy * arm), fill=border, width=width)
    elif style in ("garden_plaque", "oriental_plaque", "rice_paper", "glass"):
        draw.rounded_rectangle(box, radius=radius, outline=border, width=width)
        if style in ("garden_plaque", "oriental_plaque"):
            inner = (box[0] + inset, box[1] + inset, box[2] - inset, box[3] - inset)
            draw.rounded_rectangle(inner, radius=max(2, radius - inset), outline=border, width=max(1, width // 2))
            # Small corner studs create a crafted plaque rather than a generic box.
            dot = max(2, round(3 * scale))
            for px in (box[0] + inset, box[2] - inset):
                for py in (box[1] + inset, box[3] - inset):
                    draw.ellipse((px-dot, py-dot, px+dot, py+dot), fill=border)
    elif style == "double_line":
        draw.rectangle(box, outline=border, width=width)
        inner = (box[0] + inset, box[1] + inset, box[2] - inset, box[3] - inset)
        draw.rectangle(inner, outline=border, width=max(1, width // 2))
    elif style == "tech":
        draw.rectangle(box, outline=border, width=width)
        arm = max(10, round(24 * scale))
        # Deliberately broken corner lines give a restrained technical HUD frame.
        for x, y, sx, sy in ((box[0],box[1],1,1),(box[2],box[1],-1,1),(box[0],box[3],1,-1),(box[2],box[3],-1,-1)):
            draw.line((x, y, x + sx*arm, y), fill=border, width=width*2)
            draw.line((x, y, x, y + sy*arm), fill=border, width=width*2)
    elif style == "cinematic":
        draw.line((box[0], box[1], box[2], box[1]), fill=border, width=width)
        draw.line((box[0], box[3], box[2], box[3]), fill=border, width=width)
        # Short end caps, not a full heavy box.
        cap = max(8, round(18 * scale))
        draw.line((box[0], box[1], box[0], box[1]+cap), fill=border, width=width)
        draw.line((box[2], box[3]-cap, box[2], box[3]), fill=border, width=width)


def _draw_ornament(draw, bbox, ornament, color, scale):
    """Draw small deterministic cultural motifs around a text frame."""
    if not ornament or ornament == "none":
        return
    if isinstance(ornament, dict):
        style = ornament.get("style", "none")
        color = _hex_color(ornament.get("color", color))
    else:
        style = ornament
    if style not in ORNAMENT_STYLES:
        raise ValueError("Unknown ornament style: " + str(style))
    if style == "none":
        return
    x0, y0, x1, y1 = bbox
    unit = max(2, round(8 * scale))
    line = max(1, round(1.5 * scale))
    if style == "cloud_corners":
        # Three rounded cloud lobes. Ellipse bounds are normalized for all corners.
        for x, y, sx, sy in ((x0,y0,1,1),(x1,y0,-1,1),(x0,y1,1,-1),(x1,y1,-1,-1)):
            centers = ((x + sx*unit, y + sy*unit),
                       (x + sx*unit*2, y + sy*round(unit*0.55)),
                       (x + sx*unit*3, y + sy*unit))
            radius = max(2, round(unit*0.65))
            for cx, cy in centers:
                draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius),
                             outline=color, width=line)
            draw.line((centers[0][0], centers[0][1], centers[1][0], centers[1][1]),
                      fill=color, width=line)
            draw.line((centers[1][0], centers[1][1], centers[2][0], centers[2][1]),
                      fill=color, width=line)
    elif style == "key_fret":
        length = unit * 3
        for x, y, sx, sy in ((x0,y0,1,1),(x1,y0,-1,1),(x0,y1,1,-1),(x1,y1,-1,-1)):
            draw.line((x, y, x+sx*length, y), fill=color, width=line)
            draw.line((x, y, x, y+sy*length), fill=color, width=line)
            draw.line((x+sx*unit, y+sy*unit, x+sx*length, y+sy*unit), fill=color, width=line)
            draw.line((x+sx*unit, y+sy*unit, x+sx*unit, y+sy*length), fill=color, width=line)
    elif style == "lotus_corners":
        radius = max(3, round(5 * scale))
        for x, y in ((x0,y0),(x1,y0),(x0,y1),(x1,y1)):
            for offset in (-radius, 0, radius):
                draw.ellipse((x+offset-radius, y-radius, x+offset+radius, y+radius),
                             outline=color, width=line)
    elif style == "seal_mark":
        side = max(14, round(24 * scale))
        x, y = x1-side, y1-side
        draw.rectangle((x, y, x+side, y+side), outline=color, width=line)
        draw.line((x+side//3, y, x+side//3, y+side), fill=color, width=line)
        draw.line((x, y+side//2, x+side, y+side//2), fill=color, width=line)


def _font_for_layer(base, config, layer, index):
    role = layer.get("typography_role", "body")
    if role not in FONT_ROLES:
        raise ValueError(f"Text layer {index + 1}: unknown typography_role {role!r}")
    explicit = layer.get("font")
    catalog = config.get("font_catalog", {})
    catalog_path = catalog.get(role) if isinstance(catalog, dict) else None
    value = explicit or catalog_path or config.get("font", "")
    if not value:
        raise FileNotFoundError(f"Text layer {index + 1}: no font configured for role {role!r}")
    path = _resolve(base, value)
    if not path.is_file():
        raise FileNotFoundError(f"Text layer {index + 1}: font not found for role {role!r}: {path}")
    return path


def render(config, output_path, size=None):
    base = Path(config.get("_base_dir", "."))
    bg_path = _resolve(base, config["background"])
    if not bg_path.is_file():
        raise FileNotFoundError("Background not found: " + str(bg_path))
    canvas = config.get("canvas", {})
    width, height = (size or (canvas.get("width", 1920), canvas.get("height", 1080)))
    if width <= 0 or height <= 0:
        raise ValueError("Canvas dimensions must be positive")
    with Image.open(bg_path) as source:
        image = source.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw_components(draw, config.get("components", []), width, height, width / canvas.get("width", width))
    for index, layer in enumerate(config.get("text_layers", [])):
        text = layer.get("text", "")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Text layer {index + 1}: text is empty")
        font_path = _font_for_layer(base, config, layer, index)
        base_width = canvas.get("width", width)
        scale = width / base_width
        role = layer.get("typography_role", "body")
        fallback_font_size = default_font_size(
            config.get("display_mode"), role, canvas.get("height", 1080)
        )
        if "font_size" in layer:
            design_font_size = int(layer["font_size"])
        elif fallback_font_size is not None:
            design_font_size = fallback_font_size
        else:
            design_font_size = 48
        font_size = max(1, round(design_font_size * scale))
        font = ImageFont.truetype(str(font_path), font_size)
        display_mode = config.get("display_mode")
        text_side = layer.get("text_side", config.get("text_side", "left"))
        if display_mode == "desktop_wallpaper":
            if text_side not in ("left", "right"):
                raise ValueError("Desktop wallpaper text_side must be left or right")
            side_x = 0.66 if text_side == "right" else 0.06
            x_ratio = float(layer.get("x", side_x))
            if 0.35 <= x_ratio <= 0.65:
                x_ratio = side_x
            y_ratio = float(layer.get("y", 0.08))
            max_width_ratio = min(float(layer.get("max_width_ratio", 0.30)), 0.30)
            align = layer.get("align", "left")
            if align == "center":
                align = "left"
        else:
            x_ratio, y_ratio = float(layer.get("x", 0.05)), float(layer.get("y", 0.1))
            max_width_ratio = float(layer.get("max_width_ratio", 0.8))
            align = layer.get("align", "left")
        if not (0 <= x_ratio <= 1 and 0 <= y_ratio <= 1):
            raise ValueError(f"Text layer {index + 1}: x/y must be between 0 and 1")
        x, y = round(x_ratio * width), round(y_ratio * height)
        max_width = max(1, round(max_width_ratio * width))
        direction = layer.get("direction", "horizontal")
        if direction not in ("horizontal", "vertical"):
            raise ValueError(f"Text layer {index + 1}: direction must be horizontal or vertical")
        wrapped = _wrap_text(draw, text, font, max_width) if direction == "horizontal" else text
        spacing = max(0, round(font_size * (float(layer.get("line_spacing", 1.2)) - 1)))
        stroke_width = max(0, round(int(layer.get("stroke_width", 0)) * scale))
        if direction == "horizontal":
            bbox = draw.multiline_textbbox((x, y), wrapped, font=font, spacing=spacing,
                                          align=align, stroke_width=stroke_width)
        else:
            columns = text.splitlines() or [text]
            max_height = max((sum(max(1, draw.textbbox((0, 0), ch, font=font)[3] -
                                      draw.textbbox((0, 0), ch, font=font)[1]) + spacing
                               for ch in column) for column in columns), default=0)
            bbox = (x - max(0, len(columns) - 1) * (font_size + spacing), y,
                    x + font_size + stroke_width, y + max_height + stroke_width)
        if bbox[0] < 0 or bbox[1] < 0 or bbox[2] > width or bbox[3] > height:
            raise ValueError(f"Text layer {index + 1} exceeds canvas bounds: {bbox}")
        # Reject frames that would be clipped; keep text and ornament fully on-canvas.
        frame = layer.get("frame")
        if frame is None and config.get("display_mode") == "desktop_wallpaper" and role == "title":
            frame = {"style": "desktop_fine", "padding_x": 16, "padding_y": 10,
                     "width": 1, "radius": 8}
        if frame:
            frame_options = {"style": frame} if isinstance(frame, str) else frame
            if frame_options.get("style", "none") != "none":
                pad_x = max(2, round(float(frame_options.get("padding_x", 28)) * scale))
                pad_y = max(2, round(float(frame_options.get("padding_y", 22)) * scale))
                if bbox[0] - pad_x < 0 or bbox[1] - pad_y < 0 or bbox[2] + pad_x > width or bbox[3] + pad_y > height:
                    raise ValueError(f"Text frame {index + 1} exceeds canvas bounds; adjust x/y or frame padding")
        # Frame is rendered first on the same overlay, so text remains crisp above it.
        _draw_frame(draw, bbox, frame, scale)
        if frame and isinstance(frame, dict):
            ornament = frame.get("ornament", "none")
            ornament_color = frame.get("ornament_color", frame.get("outline", "#D8C18A"))
            _draw_ornament(draw, bbox, ornament, ornament_color, scale)
        fill = _hex_color(layer.get("fill", "#FFFFFF"))
        stroke = _hex_color(layer.get("stroke_fill", "#000000"))
        if direction == "horizontal":
            draw.multiline_text((x, y), wrapped, font=font, fill=fill, spacing=spacing,
                                align=align, stroke_width=stroke_width, stroke_fill=stroke)
        else:
            for column_index, column in enumerate(text.splitlines() or [text]):
                cursor_y = y
                cursor_x = x - column_index * (font_size + spacing)
                for character in column:
                    draw.text((cursor_x, cursor_y), character, font=font, fill=fill,
                              stroke_width=stroke_width, stroke_fill=stroke)
                    char_box = draw.textbbox((cursor_x, cursor_y), character, font=font,
                                             stroke_width=stroke_width)
                    cursor_y += max(1, char_box[3] - char_box[1]) + spacing
    image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out, format="PNG", optimize=True)
    return out


def main():
    parser = argparse.ArgumentParser(description="Render wallpaper text layers and designed frames.")
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--sizes", nargs="*", help="Optional sizes such as 1920x1080 3840x2160")
    args = parser.parse_args()
    config = load_config(args.config)
    sizes = []
    if args.sizes:
        for value in args.sizes:
            try:
                w, h = (int(v) for v in value.lower().split("x", 1))
            except Exception as exc:
                raise SystemExit(f"Invalid size: {value}") from exc
            sizes.append((w, h))
    elif config.get("export_sizes"):
        sizes = [(int(s["width"]), int(s["height"])) for s in config["export_sizes"]]
    if not sizes:
        sizes = [(int(config.get("canvas", {}).get("width", 1920)),
                  int(config.get("canvas", {}).get("height", 1080)))]
    output = Path(args.output)
    for w, h in sizes:
        target = output if len(sizes) == 1 else output.with_name(f"{output.stem}_{w}x{h}.png")
        print(f"Rendered: {render(config, target, (w, h))}")


if __name__ == "__main__":
    main()
