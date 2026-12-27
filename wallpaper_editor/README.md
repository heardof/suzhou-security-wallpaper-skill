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

## 系列创作记忆（V3.2.0）

`series_memory.py` 用于在本地管理连续宣传作品的设计元数据，不会联网。

```powershell
python series_memory.py report --history series_history.json --proposal proposal.json --lookback 12
python series_memory.py record --history series_history.json --record completed_campaign.json
```

历史文件格式参考 `series_history.example.json`。每条记录可包含 `theme`、`season`、`landmark`、`art_style`、`visual_concept`、`layout_family`、`palette`，以及用户选择和反馈。重复报告仅比较字段值，不代表图像相似度；仍需视觉评审。建议将真实历史文件保存在本地输出目录，并避免提交到公共仓库。


## AI 文案创作专家团与参考海报学习（V3.4.0）

文案专家团必须主动完成创意策划和原创写作，不依赖用户提供参考图。每次先确定主题 brief，再由创意文案、语言文学、企业传播等角色独立提出至少 3 个不同方向，形成 5–8 套候选；随后由信息安全、员工行为教育、员工体验和文案评审角色逐条审核。文案专项评分须达到 85/100，安全准确性至少 27/30，否则不得进入视觉制作。

参考图是可选的学习材料，不是创作前提。用户提供参考图时，逐图转录文案并分析结构、节奏和信息组织；用户明确要求保留的原句才作为原文候选，其余只迁移表达方法。没有参考图时，直接独立创作，不要求用户补图。不得只替换参考文案中的地名或关键词冒充原创。

## 参考海报文案提取与双轨创作（V3.3.0）

当用户提供参考海报时，先逐图转录可辨识的标题、副标题、正文提醒和注释，并保留原有标点、顺序与层级；无法辨认处明确标记，不得猜测。随后分成两条候选轨道：

- **参考原文**：用户希望保留/沿用的原句逐字进入候选，不得擅自润色。
- **方法迁移**：学习参考图的表达结构、节奏、文化意象与员工行为连接方式，围绕本期主题重新创作，并明确标注为新文案。

两类候选都要经过安全审校，并真实合成到完整海报预览中。最终导出前逐字核对参考转录、审定文案、候选数据、预览和 PNG，确保没有漏标题、漏条目或文字层未渲染。详见主 Skill 第 6.2.3 节。


## Pillow 字体与装饰框设计系统（V3.7.0）

每个候选的 `layout` 可包含 `frame`：

```json
{
  "frame": {
    "style": "garden_plaque",
    "padding_x": 28,
    "padding_y": 20,
    "width": 2,
    "radius": 14,
    "fill": "#17251FCC",
    "outline": "#D8C18A"
  }
}
```

样式：`garden_plaque`（园林题签）、`oriental_plaque`（东方牌匾）、`rice_paper`（宣纸面板）、`glass`（磨砂玻璃）、`tech`（科技角线）、`cinematic`（电影标题框）、`double_line`（双线框）、`none`（无框）。未提供 frame 时，完整海报选择器按候选 `art_style` 设置缺省框；显式配置优先。预览与最终导出使用相同 Pillow renderer。

详见 [V3.7.0 设计规范](../docs/V3.7.0-PILLOW-TYPOGRAPHY-FRAME-SYSTEM.md)。


## 专业字体系统与传统纹样（V3.8.0）

选择器支持四种独立文字角色：`title`、`subtitle`、`body`、`signature`。在候选 JSON 顶层配置 `font_catalog`，路径相对于候选文件：

```json
{
  "font": "fonts/NotoSansCJK-Regular.otf",
  "font_catalog": {
    "title": "fonts/NotoSerifCJK-Bold.otf",
    "subtitle": "fonts/NotoSerifCJK-Regular.otf",
    "body": "fonts/NotoSansCJK-Regular.otf",
    "signature": "fonts/NotoSerifCJK-Regular.otf"
  }
}
```

每条候选可以使用 `text_layers` 数组分别设置标题、副标题、正文和落款；每层通过 `typography_role` 选择字体角色，也可以用该层 `font` 指定专用字体。显式层字体优先于角色字体，角色字体优先于全局回退字体。缺少某个角色字体时会回退到用户选择的字体。字体文件由使用者按授权自行提供，仓库不打包未经许可的商业字体。

`frame.ornament` 可选 `cloud_corners`、`key_fret`、`lotus_corners`、`seal_mark` 或 `none`。纹样为 Pillow 本地绘制；`seal_mark` 仅是抽象装饰，禁止冒充真实公章或官方认证标志。

单层旧版候选继续兼容。多层示例和完整规则见 [V3.8.0 字体与纹样规范](../docs/V3.8.0-PRO-FONTS-AND-ORNAMENT-LIBRARY.md)。
