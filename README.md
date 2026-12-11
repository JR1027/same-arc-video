# same-arc-video

制作爆火同款 **「24 秒居中拱弧（∩）无缝匹配剪辑」** 电影级主题宣传片、城市形象片、美食大片、区县巡礼与品牌短片的通用 AI Agent Skill。

一套标准 `SKILL.md` + 锁构图遮罩 + 精准卡点音轨 + 自动合成/封面脚本，**跨 Agent 通用**（支持 **Antigravity / Codex / Claude Code / WorkBuddy / Cursor** 等所有支持标准 Skill 与终端执行的 AI Agent）。

---

## 核心能力

- **像素级锁弧构图**：内置 `resources/clean_dome_mask.png`，配合即梦 `Seedream 5.5` 图生图实现近 100% 居中拱弧（∩）对齐。
- **三段式精准卡点**：内置 `115.2 BPM` 节拍模板（`resources/beat_templates.json`）与 24 秒参考音轨（`resources/ref_beat_audio.m4a`），支持 `20 镜`、`16 镜`、`10 镜（八区巡礼）` 等多种编排。
- **一键自动化合成**：内置 `scripts/assemble_arc_video.py`，自动完成 `1920×1080 @ 24fps` 剪辑、字幕叠加与音频对齐。
- **0 积分电影节封面**：内置 `scripts/make_covers.py`，直接从高清分镜生成 16:9 横屏与 3:4 竖版精排封面。

---

## 一键安装

### 方式一：使用 `skills` CLI（推荐）

```bash
npx skills add JR1027/same-arc-video
```

### 方式二：直接克隆到全局 Skills 目录

```bash
git clone https://github.com/JR1027/same-arc-video.git ~/.agents/skills/same-arc-video
```

---

## 运行前提

1. **即梦 CLI**：已安装并登录 `dreamina-canvas`（用于生图与图生视频）。
2. **本地媒体依赖**：
   - **macOS**：
     ```bash
     brew install ffmpeg
     pip3 install pillow
     ```
   - **Windows**：安装 `Python 3`、`pip install pillow` 及 `ffmpeg` 并加入系统 `PATH`（脚本默认字体为 macOS `Songti.ttc`，Windows 首次运行时让 Agent 自动切换为系统自带宋体/微软雅黑即可）。

---

## 使用示例

安装完成后，在 Antigravity / Codex / WorkBuddy / Claude Code 中直接对话即可，无需再上传参考视频：

- `用 same-arc-video 帮我做一条「成都」24 秒居中拱弧城市宣传片`
- `用 same-arc-video 帮我做一条「重庆美食」16 镜全动态美食大片，顺便出 16:9 和 3:4 封面`
- `用 same-arc-video 帮我做一条「杭州西湖四季」主题短片`

---

## 目录结构

```text
same-arc-video/
├── SKILL.md                        # 核心流程、提示词公式、质检红线与排版规范
├── README.md                       # 安装与使用说明
├── resources/
│   ├── clean_dome_mask.png         # 居中拱弧（∩）构图遮罩
│   ├── ref_beat_audio.m4a          # 24 秒 115.2 BPM 卡点音轨
│   └── beat_templates.json         # 精准切镜时间轴模板
└── scripts/
    ├── assemble_arc_video.py       # FFmpeg 自动卡点合成脚本
    └── make_covers.py              # 0 积分电影感封面生成脚本
```
