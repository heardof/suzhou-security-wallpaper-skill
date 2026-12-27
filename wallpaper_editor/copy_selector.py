"""Full-poster preview selector for AI-authored wallpaper designs.

The model analyzes the image and writes copy/layout metadata. This local utility
composites each candidate onto the background, lets the user choose a complete
poster, and exports the selected deterministic layout. It never calls a model
or accesses the network.
"""
import argparse
import json
import tempfile
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
from renderer import render


def load_candidates(path):
    source = Path(path).resolve()
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    if not isinstance(data.get("candidates"), list) or not data["candidates"]:
        raise ValueError("候选文件必须包含非空 candidates 数组")
    seen = set()
    for item in data["candidates"]:
        if not isinstance(item, dict):
            raise ValueError("每条候选必须是对象")
        for key in ("id", "direction", "text"):
            if not str(item.get(key, "")).strip():
                raise ValueError(f"候选缺少必填字段：{key}")
        if item["id"] in seen:
            raise ValueError("候选 id 必须唯一")
        seen.add(item["id"])
        if "layout" in item and not isinstance(item["layout"], dict):
            raise ValueError("候选 layout 必须是对象")
    background = data.get("background", "")
    if background:
        bg = Path(background)
        if not bg.is_absolute():
            data["background"] = str((source.parent / bg).resolve())
    # Each poster may use its own AI-generated art-direction background.
    # A candidate-level path overrides the legacy global background.
    for item in data["candidates"]:
        candidate_background = item.get("background") or data.get("background", "")
        if candidate_background:
            bg = Path(candidate_background)
            if not bg.is_absolute():
                candidate_background = str((source.parent / bg).resolve())
            else:
                candidate_background = str(bg.resolve())
            item["background"] = candidate_background
        else:
            raise ValueError(f"候选 {item['id']} 没有指定 background，且文件级 background 也未设置")
    font_value = data.get("font", "")
    if font_value:
        font_path = Path(font_value)
        if not font_path.is_absolute():
            data["font"] = str((source.parent / font_path).resolve())
    # Role-specific fonts are optional; missing roles fall back to the selected UI font.
    catalog = data.get("font_catalog", {})
    if not isinstance(catalog, dict):
        raise ValueError("font_catalog must be an object mapping title/subtitle/body/signature to font paths")
    for role, value in list(catalog.items()):
        if role not in ("title", "subtitle", "body", "signature"):
            raise ValueError(f"未知字体角色：{role}")
        font_path = Path(value)
        if not font_path.is_absolute():
            catalog[role] = str((source.parent / font_path).resolve())
    data["font_catalog"] = catalog
    data["_source_dir"] = str(source.parent)
    return data


def find_default_font():
    candidates = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/msyh.ttf"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("/System/Library/Fonts/PingFang.ttc"),
        Path("/System/Library/Fonts/STHeiti Light.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
    ]
    for path in candidates:
        if path.is_file():
            return str(path)
    return ""


def candidate_layout(data, item, index, font):
    """Build one complete poster layout; model-authored layout wins."""
    layout = dict(item.get("layout", {}))
    desktop_wallpaper = data.get("display_mode") == "desktop_wallpaper"

    if desktop_wallpaper:
        # Keep the slogan group at one side; right-side placement is selected
        # when the background has more negative space on that side.
        layout_side = layout.pop("text_side", None)
        item_side = item.get("text_side")
        data_side = data.get("text_side")
        requested_side = layout_side or item_side or data_side
        existing_x = layout.get("x")
        explicit_side = any(side is not None for side in (layout_side, item_side, data_side))
        if requested_side is None:
            requested_side = "right" if existing_x is not None and float(existing_x) > 0.65 else "left"
        if requested_side not in ("left", "right"):
            raise ValueError("desktop wallpaper text_side must be left or right")
        side_x = 0.66 if requested_side == "right" else 0.06
        if existing_x is None or 0.35 <= float(existing_x) <= 0.65 or explicit_side:
            layout["x"] = side_x
        layout["align"] = "left"
        layout.setdefault("y", 0.08)
        layout["max_width_ratio"] = min(float(layout.get("max_width_ratio", 0.30)), 0.30)

    # Fallback anchors are intentionally varied for poster mode only.
    fallbacks = [
        {"x": 0.07, "y": 0.12, "max_width_ratio": 0.48, "align": "left"},
        {"x": 0.08, "y": 0.68, "max_width_ratio": 0.58, "align": "left"},
        {"x": 0.52, "y": 0.16, "max_width_ratio": 0.40, "align": "left"},
        {"x": 0.08, "y": 0.42, "max_width_ratio": 0.52, "align": "left"},
        {"x": 0.50, "y": 0.72, "max_width_ratio": 0.42, "align": "center"},
        {"x": 0.56, "y": 0.42, "max_width_ratio": 0.36, "align": "left"},
    ]
    fallback = fallbacks[index % len(fallbacks)]
    if desktop_wallpaper:
        fallback = {}
    for key, value in fallback.items():
        layout.setdefault(key, value)
    role = layout.get("typography_role", "body")
    if role not in ("title", "subtitle", "body", "signature"):
        raise ValueError(f"候选 {item['id']} 的 typography_role 无效：{role}")
    if desktop_wallpaper:
        role_sizes = {"title": 32, "subtitle": 20, "body": 18, "signature": 14}
    else:
        role_sizes = {"title": 76, "subtitle": 46, "body": 54, "signature": 30}
    body_size = 18 if desktop_wallpaper else (68 if len(item["text"]) <= 14 else 56)
    layout.setdefault("font_size", role_sizes[role] if role != "body" else body_size)
    layout.setdefault("fill", "#FFFFFF")
    layout.setdefault("stroke_fill", "#17212B")
    layout.setdefault("stroke_width", 1)
    layout.setdefault("line_spacing", 1.16)

    if desktop_wallpaper:
        # The title gets one subtle outline by default; secondary copy stays clean.
        if role == "title":
            layout.setdefault("frame", {
                "style": "desktop_fine", "padding_x": 16, "padding_y": 10,
                "width": 1, "radius": 8, "ornament": "none"
            })
        else:
            layout.setdefault("frame", "none")
        frame_style = "desktop_fine"
    else:
        style_hint = str(item.get("art_style", "")).lower()
        if any(token in style_hint for token in ("科技", "赛博", "tech", "digital", "未来")):
            frame_style = "tech"
        elif any(token in style_hint for token in ("电影", "cinematic", "概念艺术", "史诗")):
            frame_style = "cinematic"
        elif any(token in style_hint for token in ("水墨", "工笔", "新国风", "宣纸", "国风插画")):
            frame_style = "rice_paper"
        elif any(token in style_hint for token in ("幻想", "奇幻", "东方幻想", "oriental fantasy")):
            frame_style = "oriental_plaque"
        elif any(token in style_hint for token in ("3d", "三维", "写实", "现代")):
            frame_style = "glass"
        else:
            frame_style = "garden_plaque"
        layout.setdefault("frame", {"style": frame_style, "padding_x": 28, "padding_y": 20, "width": 2})

    if isinstance(layout.get("frame"), dict):
        ornaments = {
            "garden_plaque": "key_fret", "oriental_plaque": "cloud_corners",
            "rice_paper": "lotus_corners", "glass": "none", "tech": "none",
            "cinematic": "none", "double_line": "key_fret", "desktop_fine": "none"
        }
        layout["frame"].setdefault("ornament", ornaments.get(frame_style, "none"))
    layout["text"] = item["text"]
    # Candidate-specific font wins, then role catalog, then the user-selected fallback.
    role_font = data.get("font_catalog", {}).get(role)
    layout.setdefault("font", role_font or font)
    layout.setdefault("typography_role", role)
    return layout


def candidate_layers(data, item, index, fallback_font):
    """Build one or more independently styled text layers for a poster."""
    source_layers = item.get("text_layers")
    is_legacy_single = source_layers is None
    if is_legacy_single:
        legacy_layout = dict(item.get("layout", {}))
        legacy_layout.setdefault("typography_role", "title")
        source_layers = [legacy_layout | {"text": item["text"]}]
    if not isinstance(source_layers, list) or not source_layers:
        raise ValueError(f"候选 {item['id']} 的 text_layers 必须是非空数组")
    result = []
    for layer_index, source in enumerate(source_layers):
        if not isinstance(source, dict) or not str(source.get("text", "")).strip():
            raise ValueError(f"候选 {item['id']} 的第 {layer_index + 1} 个文字层缺少 text")
        layer_item = dict(item)
        layer_item["text"] = source["text"]
        layer_item["layout"] = dict(source)
        if not is_legacy_single:
            layer_item["layout"].setdefault("typography_role", "body")
        # A single-layer legacy candidate keeps its old layout fallback index.
        layout = candidate_layout(data, layer_item, index + layer_index, fallback_font)
        # Multi-level posters normally frame the title only; other layers stay clean
        # unless the art director explicitly assigns a frame to them.
        if not is_legacy_single and layout.get("typography_role") != "title" and "frame" not in source:
            layout.pop("frame", None)
        result.append(layout)
    return result


def build_layout_config(data, selected_id, font=None):
    selected = [item for item in data["candidates"] if item["id"] == selected_id]
    if len(selected) != 1:
        raise ValueError("必须且只能选择一张完整海报")
    background = selected[0].get("background") or data.get("background")
    if not background:
        raise ValueError("所选候选没有指定背景图片")
    selected_index = data["candidates"].index(selected[0])
    font = font or data.get("font") or find_default_font()
    if not font:
        raise ValueError("未找到可用中文字体，请在选择器中指定字体文件")
    return {
        "background": background,
        "display_mode": data.get("display_mode"),
        "text_side": selected[0].get("text_side", data.get("text_side", "left")),
        "canvas": {"width": 1920, "height": 1080},
        "export_sizes": [
            {"width": 1920, "height": 1080},
            {"width": 2560, "height": 1440},
            {"width": 3840, "height": 2160}
        ],
        "theme": data.get("theme", ""),
        "font_catalog": data.get("font_catalog", {}),
        "selected_poster_id": selected_id,
        "selected_copy_ids": [selected_id],
        "text_layers": candidate_layers(data, selected[0], selected_index, font),
        "components": selected[0].get("components", [])
    }


class PosterSelector:
    def __init__(self, root, candidate_path):
        self.root = root
        self.candidate_path = Path(candidate_path).resolve()
        self.data = load_candidates(candidate_path)
        self.items = self.data["candidates"]
        self.font = self.data.get("font") or find_default_font()
        self.selected_id = tk.StringVar(value=str(self.items[0]["id"]))
        self.preview_dir = tempfile.TemporaryDirectory(prefix="wallpaper-poster-previews-")
        self.photos = []
        self.preview_paths = {}
        self.root.title("完整海报方案选择")
        self.root.geometry("1360x920")
        self.root.minsize(1000, 700)
        self._build()
        self._render_all()
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _build(self):
        header = ttk.Frame(self.root, padding=10)
        header.pack(fill="x")
        ttk.Label(header, text="安全主题：", font=("", 10, "bold")).pack(side="left")
        ttk.Label(header, text=self.data.get("theme", "未指定")).pack(side="left")
        ttk.Label(header, text="选择一张已经排好文案的完整海报：").pack(side="left", padx=(24, 4))
        ttk.Button(header, text="选择中文字体", command=self._choose_font).pack(side="right")

        self.font_label = ttk.Label(self.root, text=f"预览字体：{self.font or '未设置（请指定中文字体）'}")
        self.font_label.pack(anchor="w", padx=12)

        outer = ttk.Frame(self.root)
        outer.pack(fill="both", expand=True, padx=10, pady=8)
        self.canvas = tk.Canvas(outer, highlightthickness=0)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.grid_frame = ttk.Frame(self.canvas)
        self.grid_frame.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas_window = self.canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.canvas_window, width=e.width))
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        edit = ttk.LabelFrame(self.root, text="编辑所选海报文案", padding=8)
        edit.pack(fill="x", padx=10, pady=(0, 8))
        self.copy_var = tk.StringVar()
        ttk.Entry(edit, textvariable=self.copy_var).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(edit, text="应用并更新全部预览", command=self._apply_edit).pack(side="right")

        bottom = ttk.Frame(self.root, padding=10)
        bottom.pack(fill="x")
        ttk.Button(bottom, text="重新读取候选文件", command=self._reload).pack(side="left")
        ttk.Button(bottom, text="添加自定义文案并预览", command=self._add_custom).pack(side="left", padx=8)
        ttk.Button(bottom, text="确认所选海报并导出排版配置", command=self._export).pack(side="right")
        self.status = ttk.Label(bottom, text="")
        self.status.pack(side="right", padx=12)

    def _render_one(self, index, item):
        if not self.font:
            raise ValueError("未找到中文字体，请先点击“选择中文字体”")
        config = {
            "background": item.get("background") or self.data.get("background"),
            "display_mode": self.data.get("display_mode"),
            "text_side": item.get("text_side", self.data.get("text_side", "left")),
            "canvas": {"width": 1920, "height": 1080},
            "font_catalog": self.data.get("font_catalog", {}),
            "text_layers": candidate_layers(self.data, item, index, self.font),
            "components": item.get("components", [])
        }
        output = Path(self.preview_dir.name) / f"preview-{index}.png"
        render(config, output, (960, 540))
        return output

    def _render_all(self):
        for child in self.grid_frame.winfo_children():
            child.destroy()
        self.photos = []
        self.preview_paths = {}
        if not self.items:
            self.status.configure(text="没有可预览的候选方案")
            return
        if not self.font:
            self.status.configure(text="请先选择可显示中文的字体文件")
            return
        for index, item in enumerate(self.items):
            try:
                background = item.get("background") or self.data.get("background")
                if not background or not Path(background).is_file():
                    raise ValueError(f"背景图片路径无效：{background or '未设置'}")
                path = self._render_one(index, item)
                self.preview_paths[item["id"]] = path
                with Image.open(path) as source:
                    thumb = source.convert("RGB")
                    thumb.thumbnail((520, 292), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(thumb)
                self.photos.append(photo)
                card = ttk.LabelFrame(self.grid_frame, text=f"{'★ 推荐｜' if item.get('recommended') else ''}{item['direction']}", padding=8)
                row, col = divmod(index, 2)
                card.grid(row=row, column=col, sticky="nsew", padx=8, pady=8)
                radio = ttk.Radiobutton(card, text="选择这张完整海报", variable=self.selected_id,
                                        value=str(item["id"]), command=self._selection_changed)
                radio.pack(anchor="w")
                image_label = ttk.Label(card, image=photo, cursor="hand2")
                image_label.pack(fill="both", expand=True, pady=5)
                image_label.bind("<Button-1>", lambda _e, value=item["id"]: self._select(value))
                ttk.Label(card, text=item["text"], wraplength=500).pack(anchor="w")
                ttk.Label(card, text=f"艺术方向：{item.get('art_style', '未注明')}｜季节：{item.get('season', '未注明')}", wraplength=500).pack(anchor="w")
                ttk.Label(card, text=f"视觉概念：{item.get('visual_concept', '—')}", wraplength=500).pack(anchor="w")
                ttk.Label(card, text=f"设计说明：{item.get('reason', '—')}", wraplength=500).pack(anchor="w", pady=(3, 0))
                ttk.Label(card, text=f"对应行为：{item.get('behavior', '—')}", wraplength=500).pack(anchor="w")
                card.bind("<Button-1>", lambda _e, value=item["id"]: self._select(value))
            except Exception as exc:
                self.status.configure(text=f"预览失败（{item['id']}）：{exc}")
        self._selection_changed()

    def _select(self, item_id):
        self.selected_id.set(str(item_id))
        self._selection_changed()

    def _selection_changed(self):
        item = next((x for x in self.items if str(x["id"]) == self.selected_id.get()), None)
        self.copy_var.set(item["text"] if item else "")
        self.status.configure(text=f"已选择：{item['direction']}" if item else "请选择海报")

    def _choose_font(self):
        path = filedialog.askopenfilename(
            title="选择支持中文的字体文件",
            filetypes=[("字体文件", "*.ttf *.ttc *.otf"), ("所有文件", "*.*")]
        )
        if path:
            self.font = path
            self.font_label.configure(text=f"预览字体：{self.font}")
            self._render_all()

    def _apply_edit(self):
        item = next((x for x in self.items if str(x["id"]) == self.selected_id.get()), None)
        value = self.copy_var.get().strip()
        if not item or not value:
            messagebox.showwarning("文案无效", "请选择海报并输入非空文案")
            return
        item["text"] = value
        self._render_all()

    def _add_custom(self):
        from tkinter.simpledialog import askstring
        value = askstring("自定义文案", "请输入要加入的宣传文案：", parent=self.root)
        if not value or not value.strip():
            return
        item_id = f"custom-{len(self.items) + 1}"
        current = next((x for x in self.items if str(x["id"]) == self.selected_id.get()), {})
        self.items.append({
            "id": item_id, "direction": "用户自定义",
            "text": value.strip(), "reason": "由用户直接提供。",
            "behavior": "确认前检查与当前安全主题一致。",
            "background": current.get("background") or self.data.get("background", ""),
            "art_style": current.get("art_style", "沿用当前背景"),
            "season": current.get("season", "沿用当前背景"),
            "visual_concept": "沿用当前所选背景，仅调整文案。"
        })
        self.selected_id.set(item_id)
        self._render_all()

    def _reload(self):
        path = filedialog.askopenfilename(title="选择候选 JSON", filetypes=[("JSON 文件", "*.json")])
        if not path:
            return
        try:
            self.data = load_candidates(path)
            self.candidate_path = Path(path).resolve()
            self.items = self.data["candidates"]
            self.selected_id.set(str(self.items[0]["id"]))
            self.font = self.data.get("font") or self.font or find_default_font()
            self.font_label.configure(text=f"预览字体：{self.font or '未设置'}")
            self._render_all()
        except Exception as exc:
            messagebox.showerror("读取失败", str(exc))

    def _export(self):
        selected_id = self.selected_id.get()
        if not selected_id:
            messagebox.showwarning("未选择", "请先选择一张完整海报")
            return
        path = filedialog.asksaveasfilename(
            title="保存所选海报排版配置",
            defaultextension=".json",
            filetypes=[("JSON 配置", "*.json")],
            initialfile="selected_poster_layout.json"
        )
        if not path:
            return
        try:
            config = build_layout_config(self.data, selected_id, self.font)
            Path(path).write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
            messagebox.showinfo("导出完成", "已导出所选完整海报的排版配置。可在主编辑器中微调并导出高清 PNG。")
        except Exception as exc:
            messagebox.showerror("导出失败", str(exc))

    def _close(self):
        self.preview_dir.cleanup()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description="Preview and select complete wallpaper poster designs.")
    parser.add_argument("--candidates", required=True, help="Path to UTF-8 poster candidate JSON")
    args = parser.parse_args()
    root = tk.Tk()
    PosterSelector(root, args.candidates)
    root.mainloop()


if __name__ == "__main__":
    main()
