# 10 套通用程序化动效风格

供 Antigravity 和 Codex 按镜头调用。在 `director_brief.md` 写入 `motionStyleId`，从 [主题目录](catalog.json) 找到风格，再到 [结构化规格](motion-styles-10.json) 读取同 ID 的对象。整期 `theme` 管理通用视觉皮肤，`motionStyleId` 管理当前镜头的动画语法。

## 通用制作规格

| 项目 | 规格 |
| --- | --- |
| 母版 | 1920×1080，16:9，60fps，默认 10 秒（600 帧），镜头可另定时长 |
| 交付 | MP4，H.264，yuv420p |
| 安全区 | 标题和文字位于四边各内缩 5% 的范围内，左右各 96px、上下各 54px。中文至少 24px |
| 实现 | Canvas 2D、WebGL 或 Remotion SVG，用几何、程序化纹理和着色器构成画面 |
| 确定性 | `draw(t)` 由时间（秒）决定画面，随机用固定种子，默认 42 |
| 节奏 | 120 BPM，每拍 0.5 秒，半拍 0.25 秒。关键动作、转场和重音踩拍或半拍 |
| 结构 | 0–1s 建立画面，1–7s 展开主体，7–9s 高潮定版，9–10s 收尾留白 |
| 声音 | 每个音效对齐其动作，成片综合响度 -14 LUFS，真峰值 ≤ -1 dBTP |
| 画面限制 | 同屏只保留一个视觉焦点，画面无 Logo 和水印 |

所有风格共用这套规格，可用内置形状、路径、程序化纸纹与噪点完成。各风格的限制叠加生效。色板补齐了原定义中只有名称的颜色，调整时优先保留风格的色数与强调色限制。

## 在 Remotion / Canvas 中使用

1. 从 JSON 的 `styles` 按 `id` 读取对象，继承顶层 `common`，再应用 `palette`、`look`、`easing`、`timing`、`camera`、`constraints`。为镜头传入标题、时长、种子和内容数据。
2. 在 Remotion 中以 `useCurrentFrame()` 取帧，以 `useVideoConfig()` 取帧率。在 `<Sequence>` 内使用镜头局部帧，令 `t = frame / fps`。由帧或秒直接计算 CSS/SVG 属性，使用可重现的路径插值和缓动。按镜头内绝对时间换算拍点，避免累积舍入误差。
3. 在 Canvas 中先设置 1920×1080 像素画布。每次 `draw(t)` 清屏并重建画面，形状和固定纹理可预计算。预览用 `requestAnimationFrame` 驱动时间，逐帧导出时按帧号调用 `draw(frame / 60)`，让任意帧都能直接复现。将帧序列和定稿混音编码为 H.264/yuv420p。
4. 处理 12fps 手绘和拼贴时，母版仍为 60fps，按 `Math.floor(frame / holdFrames)` 取源姿态索引，每张停 5 帧。种子由镜头种子、姿态索引或对象 ID 派生。整拍为 30 帧，1/4 拍和 1/8 拍等错峰点先用绝对秒计算，最后一次取整到母版帧。
5. 先查看建立、动作峰值和定版画面，再试听对齐后的音效，检查一处焦点、文字安全区及每款的数量、字号和色板限制。

```js
const style = library.styles.find(({id}) => id === motionStyleId);
if (!style) throw new Error(`未知动效风格 ${motionStyleId}`);

const fps = library.common.output.fps;
const t = frame / fps;
const poseFrame = Math.floor(frame / style.holdFrames);
const secondsPerBeat = library.common.rhythm.secondsPerBeat;
const beatToFrame = (beat) => Math.round(beat * secondsPerBeat * fps);

// Remotion 用同样的输入计算 JSX/SVG 属性，Canvas 则绘制这一帧。
draw(t, {style, poseFrame, seed, beatToFrame});
```

## 风格块

### 1. 等轴 2.5D（ISOMETRIC）

`isometric-25d` · 60fps 母版 / 60fps 姿态

用逐格升起的等轴体块呈现架构、空间与流程。

- **画面**　正交投影的 2:1 菱形网格。左上 45° 入光，顶、左、右面相对亮度为 100%、80%、60%，脚底加接触阴影。标题用几何粗体无衬线，数据标用等宽字体。
- **色板**　mint `#5FE0B5` · cream `#FFF3DF` · coral `#FF7A5C` · warmYellow `#FFD56B`
- **运动**　块体逐格升起，起跳按 1/8 拍错峰，组级动作对齐拍点。将 outBounce 回弹幅度限制到 10–15%。
- **缓动参数**　`{"name": "outBounce", "reboundPercent": [10, 15]}`
- **镜头**　`{"mode": "正交缓推", "maxScale": 1.15, "rotationDegrees": 0, "perspective": false}`
- **限制**　`{"maxBasePaletteColors": 6, "maxConcurrentBuildings": 40}`

### 2. 扁平矢量（FLAT VECTOR）

`flat-vector` · 60fps 母版 / 60fps 姿态

用纯色几何和连续形变解释单一概念。

- **画面**　圆、矩形、三角形以纯色块组成，圆角统一。用基础形状形变串起场景。
- **色板**　cream `#FFF3DF` · deepBlue `#2F3F6B` · red `#FF5A4E`
- **运动**　入场踩拍。退场用 0.25–0.35s 的 inCubic。转场沿连续轮廓变形。
- **缓动参数**　`{"enter": {"name": "outBack", "overshoot": 1.7}, "exit": {"name": "inCubic", "durationSeconds": [0.25, 0.35]}}`
- **镜头**　`{"mode": "固定机位，以图形自身运动和形变建立连续性"}`
- **限制**　`{"maxPaletteColors": 6, "maxMovingSubjects": 1, "shadowsAllowed": false, "gradientsAllowed": false, "texturesAllowed": false, "hardCutsAllowed": false}`

### 3. 逐帧手绘（FRAME BY FRAME）

`frame-by-frame` · 60fps 母版 / 12fps 姿态

用手绘沸腾线条和漫画动作表达趣味与冲击。

- **画面**　米白程序化纸纹叠 3–5% 噪点。4–6px 不均匀粗墨线与五色平涂，可加漫画速度线、爆炸云或拟声字。
- **色板**　red `#C4402E` · yellow `#FFD75A` · orange `#EE874B` · paper `#FBF7EE` · ink `#1A1715`
- **运动**　以一拍二的节奏制作 12fps 手绘姿态，在 60fps 母版每张停 5 帧。三组固定种子的线条沸腾按姿态帧循环，顶点抖动 1.5–2.5px。
- **缓动参数**　`{"name": "阶梯采样", "deformation": "sx·sy≈1", "phases": ["预备", "动作", "缓冲"]}`
- **镜头**　`{"mode": "固定画框，靠主体姿态和漫画线表现速度"}`
- **限制**　`{"flatFillColors": 5, "outlinePx": [4, 6], "paperNoisePercent": [3, 5], "vertexJitterPx": [1.5, 2.5], "boilSeedCount": 3}`

### 4. 线条动画（LINE ART）

`line-art` · 60fps 母版 / 60fps 姿态

用一根金线连续勾勒故事，收尾以点金定版。

- **画面**　深海军蓝底，2–3px 单根金线，线头配 12–20px 光晕。细衬线字，字距 0.4em。
- **色板**　navy `#0A0F1E` · gold `#E8C27A`
- **运动**　全片保持一笔连续生长，用重音决定关键路径段到达的时间，结尾仅一处点金填色。
- **缓动参数**　`{"name": "路径弧长推进", "technique": "stroke-dash"}`
- **镜头**　`{"mode": "跟随线头", "followLagSeconds": 0.15}`
- **限制**　`{"minNegativeSpacePercent": 60, "maxGoldFillAreaPercent": 10, "maxFillSpots": 1, "strokePx": [2, 3], "tipGlowPx": [12, 20], "letterSpacingEm": 0.4}`

### 5. 形变动画（SHAPE MORPH）

`shape-morph` · 60fps 母版 / 60fps 姿态

让一个剪影在强拍上变成新轮廓。

- **画面**　纯色底加居中实色剪影。背景从中心圆形扩散换色，拉丁文用小写几何无衬线并以句点收尾。
- **色板**　warmWhite `#FBF7EF` · red `#EA422D` · yellow `#F6B62B` · blue `#2A45D8` · black `#141215`
- **运动**　统一闭合轮廓方向与起点，等弧长重采样为 240 点。强拍开始 0.5s 的点对点形变，加 8% 挤压回弹。
- **缓动参数**　`{"name": "轮廓逐点插值", "resamplePoints": 240, "durationSeconds": 0.5, "squashReboundPercent": 8}`
- **镜头**　`{"mode": "固定居中", "subjectHeightPercent": [40, 50]}`
- **限制**　`{"maxSilhouettes": 1, "outlinesAllowed": false, "texturesAllowed": false, "shadowsAllowed": false}`

### 6. 贴纸风科普（STICKER EXPLAINER）

`sticker-explainer` · 60fps 母版 / 60fps 姿态

在一张大画布上用贴纸、地图和数据做导览。

- **画面**　图标、地图、图表和逐帧滚动数字共用浅灰底。所有图形和文字加 6–8px 白描边与偏移投影，y=6px、blur=12px、不透明度 25%。正文使用粗体无衬线。
- **色板**　lightGray `#F2F3F5` · ink `#23262E` · accent `#FF4B2B` · outline `#FFFFFF`
- **运动**　每镜 1.5–2.5s，停稳时让读数可辨。用镜头连续移动引到下一张贴纸。
- **缓动参数**　`{"name": "连续推拉与平移", "implementationDefault": "ioCubic"}`
- **镜头**　`{"mode": "超大画布内推拉平移", "shotDurationSeconds": [1.5, 2.5]}`
- **限制**　`{"maxAccentColors": 1, "maxCharactersPerLine": 12, "minFontPx": 28, "outlinePx": [6, 8], "shadow": {"offsetYPx": 6, "blurPx": 12, "opacity": 0.25}, "hardCutsAllowed": false}`

### 7. 赛博朋克 HUD（CYBERPUNK HUD · FUI）

`cyberpunk-hud` · 60fps 母版 / 60fps 姿态

围绕线框地球构建扫描、搜索与锁定界面。

- **画面**　深青黑底，1–1.5px 青色细线勾勒中心全息线框地球。数据、波形、频谱、坐标和时间码沿四边排布，辅以发光和扫描线。
- **色板**　darkTealBlack `#03080D` · cyan `#3FE0FF` · alertOrangeRed `#FF572D`
- **运动**　按开机、扫描、搜索、锁定的顺序以 1/4 拍点亮各层。闪烁持续 2–3 帧。警报插入 0.2s 橙红满屏。
- **缓动参数**　`{"name": "分层点亮", "phaseSpacingBeat": 0.25, "flickerFrames": [2, 3], "alertSeconds": 0.2}`
- **镜头**　`{"mode": "固定居中，以扫描和对焦标记引导注意力"}`
- **限制**　`{"normalMeanLuminancePercentExclusive": 20, "strokePx": [1, 1.5]}`

### 8. 拼贴剪贴（COLLAGE · CUT-OUT）

`collage-cutout` · 60fps 母版 / 12fps 姿态

用旧报、撕纸和错位字块制造手摆节奏。

- **画面**　程序化牛皮纸或旧报纸底，主体用手撕纸白边、投影和半调网点。标题用勒索信混排，点缀胶带、印章和手写批注。
- **色板**　printRed `#E0322A` · hotPink `#FF2E7E` · yellow `#FFD23A` · ultramarine `#2848B8` · black `#181616` · paperWhite `#FBF8F0` · kraftBackdrop `#C6A477`
- **运动**　以一拍二的节奏制作 12fps 剪贴姿态，在 60fps 母版每张停 5 帧。每换帧依据固定种子采样旋转 ±1–2° 和位移 1–2px，落点踩拍。
- **缓动参数**　`{"name": "阶梯采样", "landing": "手摆落下，阶梯式微回弹"}`
- **镜头**　`{"mode": "俯视固定画框，纸片在画幅内换位"}`
- **限制**　`{"rotationJitterMagnitudeDegrees": [1, 2], "positionJitterPx": [1, 2], "smoothTweenAllowed": false, "gradientsAllowed": false}`

### 9. 弥散玻璃（AURORA · GLASSMORPHISM）

`aurora-glass` · 60fps 母版 / 60fps 姿态

以缓流极光和少量磨砂卡片承载轻量信息。

- **画面**　极光由紫蓝过渡到冰青并点缀粉色。玻璃卡用 30–40px 背景模糊、1px 30% 白描边、顶部高光、1–2px 色散与 24–32px 圆角。细字重无衬线配大留白。
- **色板**　violet `#5A2BFF` · blue `#2F6BFF` · iceCyan `#7FE8FF` · pinkAccent `#FF4FD8` · edgeWhite `#FFFFFF`
- **运动**　卡片用 0.6–1.2s 缓入缓出，极光背景采用至少 8s 的无缝循环。
- **缓动参数**　`{"names": ["ioSine", "ioCubic"], "transitionSeconds": [0.6, 1.2], "minAuroraLoopSeconds": 8}`
- **镜头**　`{"mode": "轻悬浮视差", "parallaxAmplitudePx": 6}`
- **限制**　`{"maxVisibleCards": 3, "blurPx": [30, 40], "borderPx": 1, "borderOpacity": 0.3, "dispersionPx": [1, 2], "cornerRadiusPx": [24, 32]}`

### 10. 复古 Synthwave（80s SYNTHWAVE · VHS）

`synthwave-vhs` · 60fps 母版 / 60fps 姿态

向霓虹地平线持续推进，叠加模拟磁带质感。

- **画面**　紫黑星空、粉青透视网格、条纹落日、远山与光柱。铬金属立体字叠手写霓虹扫光，光泽从色板的亮度变化派生。加 VHS 扫描线、固定种子噪点和 CRT 暗角。
- **色板**　neonPink `#FF3DA8` · neonCyan `#4FF3FF` · purpleBlack `#231034` · sunYellow `#FFD84A`
- **运动**　网格持续向镜头滚动，用拍点触发霓虹扫光和 VHS 开关机。
- **缓动参数**　`{"name": "线性持续前冲", "grid": "以模运算循环滚动", "rgbSeparationPx": [2, 4]}`
- **镜头**　`{"mode": "固定消失点、沿纵深持续前冲"}`
- **限制**　`{"basePaletteColors": 4, "rgbSeparationPx": [2, 4]}`
