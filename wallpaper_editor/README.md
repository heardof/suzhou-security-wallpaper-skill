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

## 图片文案候选选择器

图片分析和文案创作由 Skill 对话中的模型完成。将模型生成的 JSON 按 `copy_candidates.example.json` 结构保存，然后运行：

```powershell
python copy_selector.py --candidates copy_candidates.json
```

选择器会显示背景预览、图片理解摘要和文案候选，支持单条/多条选择（最多 3 条）、编辑选中候选和添加自定义文案。导出的排版 JSON 可在主编辑器中打开，继续设置字体、字号、位置和颜色。候选选择器本身不生成文案、不调用 AI、不访问网络。

## 命令行
```powershell
python -m pip install -r requirements.txt
python renderer.py --config config.example.json --output output/wallpaper.png
python renderer.py --config config.example.json --output output/wallpaper.png --sizes 1920x1080 2560x1440 3840x2160
python -m unittest discover -s tests -v
```

## 配置说明
见 `config.example.json`。背景路径、字体路径支持相对配置文件的路径。文字层顺序即绘制顺序。颜色使用 #RRGGBB 或 #RRGGBBAA。
