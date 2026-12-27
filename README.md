# 苏州企业信息安全宣传壁纸 Skill V3.0.6

## 内容
- `SKILL.md`：完整 Skill 定义，可用于支持 Agent Skill 的环境。
- `wallpaper_editor/`：Windows 优先的本地壁纸文字排版与文案候选选择工具（Python + Pillow + Tkinter）。
- `CHANGELOG.md`：版本更新记录。

## 主要能力
- 信息安全宣传专家团 + 独立的 7 人设定排版设计专家团；另有按需启用的 Windows / AD 部署适配角色。
- 三轮专家评审、海报版式专项评审、100 分制评分与安全内容一票否决机制。
- 排版专家分别审查构图网格、字体系统、色彩对比、视觉动线、信息层级和屏幕输出适配；需要方案选择时提供至少 3 种实质不同的版式方向。
- 企业知识库优先、来源分级、禁止虚构企业制度和安全事件。
- 苏州季节与地标策划、无文字背景生成、确定性中文排版。
- **背景与文字彻底分离**：背景可入库复用；文字、字体、字号、颜色、位置和尺寸修改只调用本地程序，不再调用 AI 生图。
- 本地 GUI：背景选择、文字层编辑、字体选择、实时预览、JSON 配置保存、PNG 导出。
- 图片文案候选：Skill 模型分析背景并生成 5–8 条候选；本地选择器展示候选、理由与背景，支持编辑、选择和导出排版配置。
- 命令行渲染器：支持单尺寸/多尺寸导出和边界校验。
- 默认面向 Windows 登录锁屏与 AD/GPO 统一分发；实际部署仍需目标设备验证。

## 使用 Skill
将 `SKILL.md` 放入目标 Agent 支持的 Skill 目录或导入其 Skill 管理界面。不同平台的安装目录和触发机制不同，请按平台规范安装。

## 使用本地排版工具（Windows）
1. 安装 Python 3.10+，安装时勾选 **Add Python to PATH**。
2. 双击 `wallpaper_editor/launch.bat`，首次运行会创建虚拟环境并安装 Pillow。
3. 在编辑器中选择无文字背景，添加文案并选择字体，调整排版。
4. 保存 JSON 配置；后续修改文字或版式时重新打开配置即可复用背景。
5. 导出 PNG，并按目标 Windows 锁屏环境验证 UI 避让和裁切。

GUI 使用 Python 标准库 Tkinter；图像处理依赖 Pillow。程序本身不调用网络、AI API 或图像生成服务。离线环境需预先准备 Pillow 安装包。工具只制作图片，不修改 AD/GPO。

## 命令行
```powershell
cd wallpaper_editor
python -m pip install -r requirements.txt
python renderer.py --config config.example.json --output output/wallpaper.png
python -m unittest discover -s tests -v
```

详见 [wallpaper_editor/README.md](wallpaper_editor/README.md)。

## 图片文案候选
1. 在 Skill 对话中提供背景图片并确定安全主题。
2. Skill 分析画面并生成 5–8 条不同方向的候选，经过安全与员工体验审校。
3. 将候选保存为 `wallpaper_editor/copy_candidates.json`（字段格式见示例）。
4. 运行 `python wallpaper_editor/copy_selector.py --candidates wallpaper_editor/copy_candidates.json`，选择/编辑文案并导出排版配置。
5. 在主编辑器打开导出的 JSON，继续字体、位置和颜色调整。

注意：本地选择器不具备图像理解或文案生成能力；它们由 Skill 对话中的模型完成。
