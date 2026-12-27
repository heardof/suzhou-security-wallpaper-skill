"""Local visual selector for AI-authored wallpaper copy candidates.

This utility displays a background and a candidate JSON file. It does not analyze
images, generate copy, call a model, or access the network.
"""
import argparse
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk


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
    background = data.get("background", "")
    if background:
        bg = Path(background)
        if not bg.is_absolute():
            data["background"] = str((source.parent / bg).resolve())
    data["_source_dir"] = str(source.parent)
    return data


def build_layout_config(data, selected_ids, font="", font_size=56):
    selected = [item for item in data["candidates"] if item["id"] in selected_ids]
    if not selected:
        raise ValueError("请至少选择一条文案")
    if len(selected) > 3:
        raise ValueError("一次最多选择 3 条文案，避免壁纸信息过载")
    if not data.get("background"):
        raise ValueError("候选文件没有指定背景图片")
    layers = []
    for index, item in enumerate(selected):
        layers.append({
            "text": item["text"],
            "font": font,
            "font_size": max(12, int(font_size * (1 if index == 0 else 0.62))),
            "fill": "#FFFFFF",
            "x": 0.06,
            "y": 0.10 + index * 0.12,
            "max_width_ratio": 0.58,
            "align": "left",
            "line_spacing": 1.2
        })
    return {
        "background": data["background"],
        "canvas": {"width": 1920, "height": 1080},
        "export_sizes": [
            {"width": 1920, "height": 1080},
            {"width": 2560, "height": 1440},
            {"width": 3840, "height": 2160}
        ],
        "theme": data.get("theme", ""),
        "selected_copy_ids": selected_ids,
        "text_layers": layers
    }


class CopySelector:
    def __init__(self, root, candidate_path):
        self.root = root
        self.data = load_candidates(candidate_path)
        self.items = self.data["candidates"]
        self.root.title("壁纸文案候选选择")
        self.root.geometry("1180x800")
        self.photo = None
        self._build()
        self._show_background()
        self._fill_list()

    def _build(self):
        header = ttk.Frame(self.root, padding=8)
        header.pack(fill="x")
        ttk.Label(header, text="安全主题：", font=("", 10, "bold")).pack(side="left")
        ttk.Label(header, text=self.data.get("theme", "未指定")).pack(side="left")
        body = ttk.Panedwindow(self.root, orient="horizontal")
        body.pack(fill="both", expand=True, padx=8, pady=8)
        left = ttk.Frame(body, padding=6)
        right = ttk.Frame(body, padding=8)
        body.add(left, weight=2)
        body.add(right, weight=3)
        ttk.Label(left, text="文案候选（可多选，最多 3 条）").pack(anchor="w")
        self.listbox = tk.Listbox(left, selectmode="extended", height=18, exportselection=False)
        self.listbox.pack(fill="both", expand=True, pady=5)
        self.listbox.bind("<<ListboxSelect>>", self._show_detail)
        edit_frame = ttk.LabelFrame(left, text="编辑当前候选", padding=6)
        edit_frame.pack(fill="x")
        self.text_var = tk.StringVar()
        ttk.Entry(edit_frame, textvariable=self.text_var).pack(fill="x")
        ttk.Button(edit_frame, text="应用修改", command=self._apply_edit).pack(anchor="e", pady=4)
        ttk.Button(left, text="重新读取候选 JSON", command=self._reload).pack(fill="x", pady=4)
        ttk.Label(right, text="背景预览").pack(anchor="w")
        self.preview = ttk.Label(right, text="未找到背景图片", anchor="center")
        self.preview.pack(fill="both", expand=True)
        self.analysis = tk.Text(right, height=5, wrap="word")
        self.analysis.pack(fill="x", pady=6)
        self.detail = tk.Text(right, height=9, wrap="word")
        self.detail.pack(fill="x")
        bottom = ttk.Frame(self.root, padding=8)
        bottom.pack(fill="x")
        ttk.Button(bottom, text="自定义文案", command=self._add_custom).pack(side="left")
        ttk.Button(bottom, text="导出排版配置 JSON", command=self._export).pack(side="right")

    def _show_background(self):
        path = self.data.get("background")
        if not path or not Path(path).is_file():
            self.analysis.insert("end", "背景图片路径无效；请检查候选 JSON 的 background 字段。\n")
            return
        try:
            with Image.open(path) as im:
                image = im.convert("RGB")
            image.thumbnail((650, 410), Image.Resampling.LANCZOS)
            self.photo = ImageTk.PhotoImage(image)
            self.preview.configure(image=self.photo, text="")
        except Exception as exc:
            self.analysis.insert("end", f"背景预览失败：{exc}\n")
        summary = self.data.get("image_analysis", {})
        self.analysis.insert("end", "图片理解摘要\n")
        for key in ("scene", "mood", "composition", "text_safe_area"):
            if summary.get(key):
                self.analysis.insert("end", f"{key}: {summary[key]}\n")

    def _fill_list(self):
        self.listbox.delete(0, "end")
        selected = set(self.data.get("selected_ids", []))
        for index, item in enumerate(self.items):
            marker = "★ 推荐" if item.get("recommended") else "候选"
            self.listbox.insert("end", f"{marker}｜{item['direction']}｜{item['text']}")
            if item["id"] in selected:
                self.listbox.selection_set(index)
        if self.items and not self.listbox.curselection():
            self.listbox.selection_set(0)
        self._show_detail()

    def _selected_indices(self):
        return list(self.listbox.curselection())

    def _show_detail(self, event=None):
        indices = self._selected_indices()
        if not indices:
            self.text_var.set("")
            self.detail.delete("1.0", "end")
            return
        item = self.items[indices[0]]
        self.text_var.set(item["text"])
        self.detail.delete("1.0", "end")
        self.detail.insert("end", f"方向：{item['direction']}\n")
        self.detail.insert("end", f"推荐理由：{item.get('reason', '未提供')}\n")
        self.detail.insert("end", f"对应行为：{item.get('behavior', '未提供')}\n")
        self.detail.insert("end", f"候选数量：{len(indices)} 条已选\n")

    def _apply_edit(self):
        indices = self._selected_indices()
        if len(indices) != 1:
            messagebox.showinfo("提示", "请只选中一条候选后编辑")
            return
        text = self.text_var.get().strip()
        if not text:
            messagebox.showwarning("文案为空", "文案不能为空")
            return
        self.items[indices[0]]["text"] = text
        self._fill_list()
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(indices[0])
        self._show_detail()

    def _add_custom(self):
        from tkinter.simpledialog import askstring
        value = askstring("自定义文案", "请输入要加入的宣传文案：", parent=self.root)
        if not value or not value.strip():
            return
        self.items.append({
            "id": f"custom-{len(self.items)+1}",
            "direction": "用户自定义",
            "text": value.strip(),
            "reason": "由用户直接提供。",
            "behavior": "请在确认前检查与当前安全主题是否一致。",
            "recommended": False
        })
        self._fill_list()
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(len(self.items)-1)
        self._show_detail()

    def _reload(self):
        path = filedialog.askopenfilename(
            title="选择候选 JSON",
            filetypes=[("JSON 文件", "*.json")]
        )
        if not path:
            return
        try:
            self.data = load_candidates(path)
            self.items = self.data["candidates"]
            self._show_background()
            self._fill_list()
        except Exception as exc:
            messagebox.showerror("读取失败", str(exc))

    def _export(self):
        indices = self._selected_indices()
        if not indices:
            messagebox.showwarning("未选择", "请至少选择一条文案")
            return
        if len(indices) > 3:
            messagebox.showwarning("选择过多", "一次最多选择 3 条文案")
            return
        path = filedialog.asksaveasfilename(
            title="保存排版配置",
            defaultextension=".json",
            filetypes=[("JSON 配置", "*.json")],
            initialfile="layout_from_copy.json"
        )
        if not path:
            return
        try:
            ids = [self.items[i]["id"] for i in indices]
            config = build_layout_config(self.data, ids)
            Path(path).write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
            messagebox.showinfo("导出完成", "已生成排版配置。请在主编辑器中打开该 JSON，选择字体并调整版式。")
        except Exception as exc:
            messagebox.showerror("导出失败", str(exc))


def main():
    parser = argparse.ArgumentParser(description="Select AI-authored copy candidates for a wallpaper.")
    parser.add_argument("--candidates", required=True, help="Path to UTF-8 candidate JSON")
    args = parser.parse_args()
    root = tk.Tk()
    CopySelector(root, args.candidates)
    root.mainloop()


if __name__ == "__main__":
    main()
