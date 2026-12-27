# 本地壁纸排版工具

## Windows 快速启动
双击 `launch.bat`。首次启动要求 Python 3.10+ 和可用的 Pillow 安装源；离线环境请预先准备 Pillow wheel。程序不会访问在线 AI 服务。

## 图形界面
- 打开背景图片（PNG/JPG）。
- 添加文字层，填写准确文案。
- 选择字体文件（Windows 字体通常位于 `C:\\Windows\\Fonts`）。
- 设置字号、颜色、归一化 X/Y 位置和对齐方式。
- 预览并保存 JSON；导出 PNG。

坐标使用 0 到 1 的画布归一化值。X/Y 是文字框左上角位置。文字换行由 max_width_ratio 控制。若文字超出画布，渲染器会报错，不会静默裁切。

## 完整海报方案选择器（V3.0.7）

图片分析、文案创作和每条候选的排版决策由 Skill 对话中的模型完成。模型必须为每条候选给出完整排版参数（`layout`），包括文字位置、宽度、字号、对齐方式、颜色及必要的描边。将 JSON 按 `copy_candidates.example.json` 结构保存后运行：

```powershell
python copy_selector.py --candidates copy_candidates.json
```

选择器会把每条文案**实际合成到背景图片上**，以完整海报缩略图网格展示；用户选择的是一张完整海报，而不是单独的文案。每张卡片还显示创意方向、设计理由和对应员工行为。支持单张选择、编辑所选文案后刷新全部海报、添加自定义文案、选择中文字体和导出所选方案的排版 JSON。

预览和最终导出使用同一个确定性渲染器。预览不是 AI 生图，不调用网络或模型；文字由 Pillow 使用真实字体绘制，避免图像模型生成错字。选择器默认尝试查找系统中文字体；若找不到，用户可手动指定 TTF/TTC/OTF 字体。最终高清 PNG 可通过主编辑器或命令行渲染器导出。

### 候选 JSON 的 layout 字段

每条候选可携带自己的 `layout` 对象，例如：

```json
{
  "x": 0.08,
  "y": 0.14,
  "max_width_ratio": 0.48,
  "font_size": 72,
  "align": "left",
  "fill": "#FFFFFF",
  "stroke_fill": "#17212B",
  "stroke_width": 1,
  "line_spacing": 1.16
}
```

坐标基于 1920×1080 画布的 0–1 归一化比例。模型应根据背景主体、留白和锁屏 UI 遮挡为每张候选独立确定位置；程序中的不同位置仅是缺省兜底，不代替图片理解和设计判断。

## 命令行
```powershell
python -m pip install -r requirements.txt
python renderer.py --config config.example.json --output output/wallpaper.png
python renderer.py --config config.example.json --output output/wallpaper.png --sizes 1920x1080 2560x1440 3840x2160
python -m unittest discover -s tests -v
```

## 配置说明
见 `config.example.json`。背景路径、字体路径支持相对配置文件的路径。文字层顺序即绘制顺序。颜色使用 #RRGGBB 或 #RRGGBBAA。
