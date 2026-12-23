# AI Video Kit（AI 科技博主全自动剪辑开源套件）

一套面向 AI 驱动视频制作（Gemini / Claude / Antigravity 导演 + Codex / Remotion 执行）的可复用开源资产库，包含：**导演与剪辑 Skills**、**一键换肤视觉主题库（Themes）**、**动效组件索引（Motion Library）** 与 **无版权声音资产索引（Audio Library）**。

> 本仓库仅存放可公开分享的通用模板、代码、皮肤与配方；个人隐私原片、账单原图与个人声音参考音频请放在仓库外的私有目录中。
>
> **在线预览站（4 套皮肤 + 10 套实时动效风格）**：https://liluyan.github.io/ai-video-kit/ （本地可直接打开 [`docs/index.html`](docs/index.html)）

## 目录结构

```text
ai-video-kit/
├── skills/
│   ├── trim-silence/          # 自动剪口播气口 Skill（>0.65s 压缩 + 短淡化）
│   └── tech-video-director/   # 2.0 自然口播、分镜、关键帧确认与工作台交付
├── themes/                    # 视觉皮肤库（一键切换整期视频视觉风格）
│   ├── catalog.json
│   ├── dark-geek.json         # 深色极客（午夜蓝网格 + 青绿发光）
│   ├── clean-lab.json         # 浅色苹果实验室（极简白灰 + 科技蓝/翠绿）
│   ├── warm-editorial.json    # 暖灰杂志编辑风（纸感暖底 + 砖红/墨黑）
│   ├── cyber-amber.json       # 黑金硬核硬件风（炭黑 + 琥珀金）
│   ├── motion-styles-10.md    # 10 套程序化动效的使用指南
│   └── motion-styles-10.json  # 可按 ID 查询的镜头风格参数
├── motion-library/            # Remotion 可复用动效组件库与参数清单
│   └── catalog.json
└── audio-library/             # 声音库（无版权合成 SFX + BGM 预设 + 原创音色配方）
    ├── catalog.json
    └── voice-recipes/
```

## 快速用法
在导演指令 `director_brief.md` 中声明以下字段。

- `theme`: 选择 `themes/catalog.json` 中的任意主题 ID（如 `clean-lab`、`dark-geek`）
- `motionStyleId`: 按镜头选择 [程序化动效风格](themes/motion-styles-10.md)，例如 `line-art`
- `motions`: 从 [动效索引](motion-library/catalog.json) 挑选镜头组件，按内容安排口播、录屏和信息卡构图
- `audio`: 引用 `audio-library/catalog.json` 中的 SFX 与 BGM 规范

按 [导演 Skill 2.0](skills/tech-video-director/SKILL.md) 执行。HyperFrames 负责视觉策划和最终分镜，Video Talkcraft 提供源码动效配方，Remotion 负责字幕对齐、60fps 渲染和可编辑工作台。本机的 Skill 入口与安装来源记录在 [动效索引](motion-library/catalog.json)。

## 扩展推荐

以下两项按需启用，暂未安装。

- 用于 AI 短剧制作和可视化点选修改。[OpenFilm](https://github.com/openfilm/openfilm)
- 提供 35 种艺术风格，可用于程序化艺术片头。[花叔艺术动效](https://github.com/alchaincyf/huashu-art-motion)
