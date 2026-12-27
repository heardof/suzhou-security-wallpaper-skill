# 苏州企业信息安全宣传壁纸 Skill V3.4.0

## 内容
- `SKILL.md`：完整 Skill 定义，可用于支持 Agent Skill 的环境。
- `wallpaper_editor/`：Windows 优先的本地壁纸文字排版与文案候选选择工具（Python + Pillow + Tkinter）。
- `CHANGELOG.md`：版本更新记录。

## 主要能力
- 信息安全宣传专家团 + 独立的 8 人 AI 文案创作专家团 + 8 人 AI 视觉艺术创作专家团 + 7 人角色排版设计专家团；另有按需启用的 Windows / AD 部署适配角色。
- 三轮专家评审、文案专项评分、视觉艺术专项评审、海报版式专项评审、最终 100 分制评分与安全内容一票否决机制。
- V3.0.9 新增 AI 视觉艺术创作流程：先做视觉概念简报，再确定艺术媒介、视觉隐喻、季节证据、镜头、光影和材质，之后才生成背景。
- V3.1.0 新增动态艺术风格匹配：根据安全主题、季节、苏州场景、企业传播语境和文字适配性选择风格，不再固定东方幻想或任何单一风格。
- V3.1.0 支持多背景完整海报比较：每条候选可使用独立 `background`，选择器在同一界面展示不同艺术背景、文案与排版的完整组合，并显示艺术风格、季节和视觉概念。
- V3.4.0 新增主动文案创作专家团：即使没有参考图，也会独立策划多个创意方向，创作不同结构文案，并经安全准确、员工行为、语言质量和企业传播专项评审；参考图仅用于方法学习，不再是创作前提。
- V3.3.0 支持参考海报文案逐图转录、原文保留与方法迁移双轨管理，并在最终导出前逐字核对。
- V3.2.0 新增本地系列创作记忆：记录主题、季节、地标、艺术风格、视觉概念、版式、色彩、用户选择和反馈；创作前检查最近 12 期的重复维度。
- V3.2.0 提供系列历史检查与追加工具，支持建立系列延续点和至少两个创新维度，避免连续作品套用相同模板。
- 系列历史仅保存在用户指定的本地 JSON 文件，不自动上传；仓库只提供空模板。字段级重复检查不等于图像相似度检测，仍需视觉专家审查。
- 默认不再以普通素材照片/旅游图库风景作为新作品背景；优先使用具有明确艺术语言的 AI 创作背景，并由视觉质量专家否决缺乏创意的普通照片感方案。
- 增加东方幻想、电影概念艺术、新国风插画、3D 艺术渲染、超现实概念视觉、水墨/工笔融合等可选方向；不固定单一风格。
- 新增文化叙事型文案方向库：古典意境、水巷生活、节气时令、园林空间和员工日常提醒；每批候选要求有真实创意差异。
- 新增多种版式组织参考：竖向题签/牌匾、左上题签、半透明文化信息牌、横向长卷、极简留白等；不把任何一种设为固定模板。
- 排版专家分别审查构图网格、字体系统、色彩对比、视觉动线、信息层级和屏幕输出适配；需要方案选择时提供至少 3 种实质不同的版式方向。
- 企业知识库优先、来源分级、禁止虚构企业制度和安全事件。
- 苏州季节与地标策划：季节必须体现在植被、天气、地表、光线和空气质感中；无文字背景生成、确定性中文排版。
- 背景资产与文字采用分层制作，但用户选择阶段展示的是**已将准确文案排入背景的完整海报**；纯背景不会作为唯一预览交给用户。
- 本地 GUI：背景选择、文字层编辑、字体选择、实时预览、JSON 配置保存、PNG 导出。
- 完整海报候选：Skill 模型动态匹配艺术风格并生成多张独立背景，再形成 6–8 套文案与版式组合；本地选择器逐条合成完整海报缩略图，用户直接比较不同背景并选择成品，支持编辑、刷新预览和导出排版配置。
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

## 完整海报方案选择
1. 在 Skill 对话中确定安全主题、季节和用途；若没有指定单张快速制作，Skill 会先比较至少 3 种适配的艺术方向，并分别生成无文字背景。
2. Skill 为 6–8 套候选分别确定背景路径、艺术风格、季节、视觉概念、经过审校的文案，以及独立字体、位置、字号、颜色和版式。
3. 将候选保存为 `wallpaper_editor/copy_candidates.json`。
4. 运行 `python wallpaper_editor/copy_selector.py --candidates wallpaper_editor/copy_candidates.json`。
5. 选择器将每条文案实际排入背景，以完整海报缩略图展示；用户直接选择一张成品，可编辑文案并刷新预览。
6. 确认后导出该方案的排版 JSON，再生成高清 PNG。

注意：本地选择器不具备图像理解、艺术风格决策、背景生成或文案生成能力；这些工作由 Skill 对话中的模型完成。候选 JSON 支持每条候选设置独立 `background`；未设置时兼容使用文件级背景。

## 系列创作记忆（V3.2.0）

首次使用时，将空模板复制为自己的历史文件（建议放在项目输出目录，不要提交包含内部项目资料的历史文件）：

```powershell
Copy-Item wallpaper_editor/series_history.example.json wallpaper_editor/series_history.json
```

每期创作前，将拟定方向保存为 JSON，例如包含 `theme`、`season`、`landmark`、`art_style`、`visual_concept`、`layout_family`、`palette`，再检查最近 12 期：

```powershell
python wallpaper_editor/series_memory.py report --history wallpaper_editor/series_history.json --proposal proposal.json --lookback 12
```

作品完成并经用户确认后，将最终采用的设计元数据保存为 JSON，再追加记录：

```powershell
python wallpaper_editor/series_memory.py record --history wallpaper_editor/series_history.json --record completed_campaign.json
```

历史文件由用户控制，不会自动联网或上传。工具只提示字段重复，不分析图像像素；视觉相似度仍由 AI 视觉艺术专家团评审。用户可以不建立历史文件，按单次任务制作。
