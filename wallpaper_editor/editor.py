"""Simple local GUI for deterministic wallpaper typography."""
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from pathlib import Path
from PIL import Image, ImageTk, ImageDraw, ImageFont
from renderer import load_config, render, _wrap_text


class Editor:
    def __init__(self, root):
        self.root = root
        self.root.title("苏州企业安全壁纸排版工具")
        self.root.geometry("1120x760")
        self.config = {"canvas":{"width":1920,"height":1080},"text_layers":[]}
        self.config_path = None
        self.background = None
        self.preview_photo = None
        self._build()
        self._refresh_layers()

    def _build(self):
        bar = ttk.Frame(self.root, padding=8); bar.pack(fill="x")
        for label, command in [("打开背景",self.open_background),("打开配置",self.open_config),
                               ("添加文字",self.add_layer),("保存配置",self.save_config),
                               ("导出 PNG",self.export)]:
            ttk.Button(bar,text=label,command=command).pack(side="left",padx=3)
        body = ttk.Panedwindow(self.root,orient="horizontal"); body.pack(fill="both",expand=True,padx=8,pady=8)
        left=ttk.Frame(body,width=370,padding=8); right=ttk.Frame(body,padding=8)
        body.add(left,weight=1); body.add(right,weight=3)
        ttk.Label(left,text="文字图层").pack(anchor="w")
        self.listbox=tk.Listbox(left,height=8,exportselection=False); self.listbox.pack(fill="x",pady=5)
        self.listbox.bind("<<ListboxSelect>>",self.select_layer)
        form=ttk.Frame(left); form.pack(fill="both",expand=True)
        self.vars={}
        fields=[("text","文案"),("font","字体文件"),("font_size","字号"),
                ("x","X（0-1）"),("y","Y（0-1）"),("max_width_ratio","最大宽度（0-1）"),
                ("fill","文字颜色"),("align","对齐（left/center/right）"),("line_spacing","行距倍率")]
        for key,label in fields:
            row=ttk.Frame(form); row.pack(fill="x",pady=3)
            ttk.Label(row,text=label,width=16).pack(side="left")
            var=tk.StringVar(); self.vars[key]=var
            ttk.Entry(row,textvariable=var).pack(side="left",fill="x",expand=True)
            if key=="font": ttk.Button(row,text="选择",command=self.choose_font).pack(side="right")
            if key=="fill": ttk.Button(row,text="颜色",command=self.choose_color).pack(side="right")
        ttk.Button(left,text="应用当前图层",command=self.apply_layer).pack(fill="x",pady=5)
        ttk.Button(left,text="删除当前图层",command=self.delete_layer).pack(fill="x")
        self.canvas=ttk.Label(right,text="请打开一张无文字背景图",anchor="center")
        self.canvas.pack(fill="both",expand=True)
        ttk.Label(right,text="提示：修改文字/字体/版式只会重新合成，不会调用 AI 生图。").pack(anchor="w")

    def _refresh_layers(self):
        self.listbox.delete(0,"end")
        for i,layer in enumerate(self.config.get("text_layers",[])):
            self.listbox.insert("end",f"{i+1}. {layer.get('text','')[:28]}")
        if self.config.get("text_layers"):
            self.listbox.selection_set(0); self.select_layer()

    def _current(self):
        sel=self.listbox.curselection()
        return sel[0] if sel else None

    def select_layer(self,event=None):
        i=self._current()
        if i is None:return
        layer=self.config["text_layers"][i]
        for key,var in self.vars.items(): var.set(str(layer.get(key,"")))

    def add_layer(self):
        self.config.setdefault("text_layers",[]).append({"text":"请输入宣传文案","font":"","font_size":56,
            "fill":"#FFFFFF","x":0.05,"y":0.08,"max_width_ratio":0.7,"align":"left","line_spacing":1.2})
        self._refresh_layers()
        self.listbox.selection_clear(0,"end"); self.listbox.selection_set("end"); self.select_layer()

    def apply_layer(self):
        i=self._current()
        if i is None: messagebox.showinfo("提示","请先选择文字图层"); return
        layer=self.config["text_layers"][i]
        try:
            for key,var in self.vars.items():
                value=var.get()
                if key in ("font_size",): layer[key]=int(value)
                elif key in ("x","y","max_width_ratio","line_spacing"): layer[key]=float(value)
                else: layer[key]=value
            if not 0<=layer["x"]<=1 or not 0<=layer["y"]<=1: raise ValueError("X/Y 必须在 0 到 1 之间")
            if not 0<layer["max_width_ratio"]<=1: raise ValueError("最大宽度必须大于 0 且不超过 1")
            self._refresh_layers(); self.listbox.selection_clear(0,"end"); self.listbox.selection_set(i)
            self.preview()
        except Exception as exc: messagebox.showerror("参数错误",str(exc))

    def choose_font(self):
        path=filedialog.askopenfilename(title="选择中文字体",filetypes=[("字体文件","*.ttf *.ttc *.otf"),("所有文件","*.*")])
        if path:self.vars["font"].set(path)

    def choose_color(self):
        result=colorchooser.askcolor()
        if result and result[1]:self.vars["fill"].set(result[1])

    def open_background(self):
        path=filedialog.askopenfilename(filetypes=[("图片","*.png *.jpg *.jpeg *.webp")])
        if not path:return
        self.config["background"]=path
        try:
            with Image.open(path) as im:self.config["canvas"]={"width":im.width,"height":im.height}
            self.preview()
        except Exception as exc:messagebox.showerror("背景读取失败",str(exc))

    def open_config(self):
        path=filedialog.askopenfilename(filetypes=[("JSON 配置","*.json")])
        if not path:return
        try:
            self.config=load_config(path); self.config_path=Path(path)
            base=Path(path).resolve().parent
            bg=Path(self.config["background"])
            if not bg.is_absolute(): self.config["background"]=str((base/bg).resolve())
            for layer in self.config.get("text_layers",[]):
                font_value=layer.get("font","")
                if font_value:
                    font=Path(font_value)
                    if not font.is_absolute(): layer["font"]=str((base/font).resolve())
            self.preview(); self._refresh_layers()
        except Exception as exc:messagebox.showerror("配置读取失败",str(exc))

    def save_config(self):
        if not self.config.get("background"):messagebox.showwarning("缺少背景","请先打开背景图片");return
        if not self.config_path:
            path=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")])
            if not path:return
            self.config_path=Path(path)
        data={k:v for k,v in self.config.items() if not k.startswith("_")}
        self.config_path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
        messagebox.showinfo("已保存",str(self.config_path))

    def preview(self):
        if not self.config.get("background"):return
        try:
            with Image.open(self.config["background"]) as im: image=im.convert("RGB")
            image.thumbnail((760,620),Image.Resampling.LANCZOS)
            draw=ImageDraw.Draw(image)
            cw=self.config.get("canvas",{}).get("width",image.width); scale=image.width/cw
            for layer in self.config.get("text_layers",[]):
                font_path=layer.get("font")
                if not font_path or not Path(font_path).is_file():continue
                font=ImageFont.truetype(font_path,max(1,int(layer.get("font_size",48)*scale)))
                x=int(layer.get("x",0.05)*image.width);y=int(layer.get("y",0.1)*image.height)
                max_width=max(1,int(float(layer.get("max_width_ratio",0.8))*image.width))
                wrapped=_wrap_text(draw,layer.get("text",""),font,max_width)
                draw.multiline_text((x,y),wrapped,font=font,fill=layer.get("fill","#fff"),
                                    spacing=max(0,int(font.size*(float(layer.get("line_spacing",1.2))-1))),
                                    align=layer.get("align","left"),stroke_width=1,stroke_fill="#222")
            self.preview_photo=ImageTk.PhotoImage(image)
            self.canvas.configure(image=self.preview_photo,text="")
        except Exception as exc:messagebox.showerror("预览失败",str(exc))

    def export(self):
        if not self.config.get("background"):messagebox.showwarning("缺少背景","请先打开背景图片");return
        path=filedialog.asksaveasfilename(defaultextension=".png",filetypes=[("PNG 图片","*.png")])
        if not path:return
        try:
            self.apply_layer_if_selected()
            config=dict(self.config); config["_base_dir"]=self.config.get("_base_dir",str(Path.cwd()))
            render(config,path)
            messagebox.showinfo("导出完成",f"已导出：{path}")
        except Exception as exc:messagebox.showerror("导出失败",str(exc))

    def apply_layer_if_selected(self):
        if self._current() is not None:self.apply_layer()


if __name__=="__main__":
    root=tk.Tk()
    Editor(root)
    root.mainloop()
