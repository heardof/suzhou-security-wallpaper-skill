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

## 命令行
```powershell
python -m pip install -r requirements.txt
python renderer.py --config config.example.json --output output/wallpaper.png
python renderer.py --config config.example.json --output output/wallpaper.png --sizes 1920x1080 2560x1440 3840x2160
python -m unittest discover -s tests -v
```

## 配置说明
见 `config.example.json`。背景路径、字体路径支持相对配置文件的路径。文字层顺序即绘制顺序。颜色使用 #RRGGBB 或 #RRGGBBAA。
