"""Deterministic wallpaper compositor. No network or AI calls."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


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
    for index, layer in enumerate(config.get("text_layers", [])):
        text = layer.get("text", "")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Text layer {index + 1}: text is empty")
        font_value = layer.get("font", "")
        font_path = _resolve(base, font_value) if font_value else None
        if not font_path or not font_path.is_file():
            raise FileNotFoundError(f"Text layer {index + 1}: font not found: {font_value}")
        base_width = canvas.get("width", width)
        scale = width / base_width
        font_size = max(1, round(int(layer.get("font_size", 48)) * scale))
        font = ImageFont.truetype(str(font_path), font_size)
        x_ratio, y_ratio = float(layer.get("x", 0.05)), float(layer.get("y", 0.1))
        if not (0 <= x_ratio <= 1 and 0 <= y_ratio <= 1):
            raise ValueError(f"Text layer {index + 1}: x/y must be between 0 and 1")
        x, y = round(x_ratio * width), round(y_ratio * height)
        max_width = max(1, round(float(layer.get("max_width_ratio", 0.8)) * width))
        wrapped = _wrap_text(draw, text, font, max_width)
        spacing = max(0, round(font_size * (float(layer.get("line_spacing", 1.2)) - 1)))
        stroke_width = max(0, round(int(layer.get("stroke_width", 0)) * scale))
        bbox = draw.multiline_textbbox((x, y), wrapped, font=font, spacing=spacing,
                                      align=layer.get("align", "left"), stroke_width=stroke_width)
        if bbox[0] < 0 or bbox[1] < 0 or bbox[2] > width or bbox[3] > height:
            raise ValueError(f"Text layer {index + 1} exceeds canvas bounds: {bbox}")
        fill = _hex_color(layer.get("fill", "#FFFFFF"))
        stroke = _hex_color(layer.get("stroke_fill", "#000000"))
        draw.multiline_text((x, y), wrapped, font=font, fill=fill, spacing=spacing,
                            align=layer.get("align", "left"), stroke_width=stroke_width,
                            stroke_fill=stroke)
    image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out, format="PNG", optimize=True)
    return out


def main():
    parser = argparse.ArgumentParser(description="Render wallpaper text layers onto an existing background.")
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
