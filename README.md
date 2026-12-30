# zia-editorial-cards

**开源免费（MIT 协议）** 的暖米编辑风 **3:4 知识卡片生成 Skill**（`1200×1600`），专为 AI Agent、小红书图文、技术笔记与文章配图设计。基于确定性 Python 渲染（`Pillow` + `resvg-py`），不依赖付费生图 API，换电脑一条命令即可安装使用。

- **开源协议**：MIT License（完全开源，欢迎 Star、Fork 与二次定制）
- **在线展示页**：[zia-editorial-cards](https://web-nine-beryl-1ehgx1rutc.vercel.app)
- **GitHub 仓库**：[github.com/imgwho/zia-editorial-cards](https://github.com/imgwho/zia-editorial-cards)
- **Language**：中文（默认） | [English](#english)

## 实例效果展示

| `embed_image` · 漫画嵌入标准框 | `custom_svg` · 虚拟小镇地图 | `custom_svg` · 满意度恢复折线 |
| :---: | :---: | :---: |
| ![Parrot Comic Card](web/samples/01-parrot-comic.png) | ![AI Town Map](web/samples/02-ai-town-map.png) | ![Recovery Curve](web/samples/03-recovery-curve.png) |

| `custom_svg` · 15 组对照矩阵 | `custom_svg` · 产业联盟拓扑 | `custom_svg` · 大字号核心数据 |
| :---: | :---: | :---: |
| ![15-Condition Matrix](web/samples/04-matrix-15.png) | ![Nemotron Alliance](web/samples/05-nemotron-alliance.png) | ![Black Friday KPI](web/samples/06-black-friday-kpi.png) |

## 一键安装（支持多台电脑同步）

支持 Claude Code、Codex、Antigravity、Cindy 等主流 Agent：

```bash
npx skills add imgwho/zia-editorial-cards
```

安装后检查依赖、字体、签名与内置 SVG 资源是否就绪：

```bash
uv run --with pillow --with resvg-py python render_cards.py --check
```

## 核心特性

- **开源可定制**：MIT 开源协议，保留默认签名 `zia-signature-smooth.svg`，同时支持在 `cards.json` 中通过 `"signature_svg"` / `"signature"` 自由替换成你自己的签名。
- **跨平台中文字体自动回退**：内置 **Windows / macOS / Linux** 中文字体探测，也支持环境变量 `ZIA_FONT_TITLE` / `ZIA_FONT_BODY` 自定义。
- **原创 `custom_svg` 矢量场景**：按内容绘制数据看板、折线图、时间线、矩阵、地图等专属图示，文字由 Pillow 精准叠印并支持多行自动居中。
- **无缝 `embed_image` 嵌框**：将漫画或截图直接裁切并圆角嵌入标准卡片框（支持 `crop: [x1, y1, x2, y2]`）。
- **21 种语义页脚图标**：`route`、`scale`、`bars`、`split`、`check`、`people`、`network`、`vs`、`clock`、`board`、`shield`、`traffic`、`gavel`、`doc`、`stairs`、`calendar`、`grid`、`coin`、`target`、`chip`、`spark`。
- **60 枚内置手绘角标 SVG**：位于 `assets/corner-svgs/art-001.svg` .. `art-060.svg`。

## 快速上手

```bash
uv run --with pillow --with resvg-py python render_cards.py --cards cards.json --output ./output
```

---

<a id="english"></a>

# English

**Open-source (MIT License)** warm, magazine-grade **3:4 editorial explainer cards** (`1200×1600`) Skill for AI Agents, Xiaohongshu, and technical notes — powered by deterministic Python rendering (`Pillow` + `resvg-py`). Zero paid image-generation API required.

- **License**: MIT (free & open-source — stars, forks, and customizations welcome)
- **Live Showcase**: [zia-editorial-cards](https://web-nine-beryl-1ehgx1rutc.vercel.app)
- **GitHub Repo**: [github.com/imgwho/zia-editorial-cards](https://github.com/imgwho/zia-editorial-cards)

## Install on Any Computer

```bash
npx skills add imgwho/zia-editorial-cards
```

Verify dependencies, fonts, signature, and bundled SVG assets:

```bash
uv run --with pillow --with resvg-py python render_cards.py --check
```

## Features

- **Open-source & customizable**: MIT-licensed. Ships with `zia-signature-smooth.svg` by default; override via `"signature_svg"` or `"signature"` in `cards.json`.
- **Cross-platform CJK typography**: Automatically detects serif/sans fonts on **Windows, macOS, and Linux** (`ZIA_FONT_TITLE` / `ZIA_FONT_BODY` overrides supported).
- **Original `custom_svg` scenes**: Draw domain-specific vector diagrams (KPI boards, line charts, timelines, maps, matrices) with crisp Pillow text overlay and centered multiline wrapping.
- **Seamless `embed_image` framing**: Embed comics or screenshots inside rounded editorial ink frames with optional normalized cropping (`crop: [x1, y1, x2, y2]`).
- **21 semantic footer icons**: `route`, `scale`, `bars`, `split`, `check`, `people`, `network`, `vs`, `clock`, `board`, `shield`, `traffic`, `gavel`, `doc`, `stairs`, `calendar`, `grid`, `coin`, `target`, `chip`, `spark`.
- **60 bundled hand-drawn corner SVGs** (`assets/corner-svgs/art-001.svg` .. `art-060.svg`).

## Quick Start

```bash
uv run --with pillow --with resvg-py python render_cards.py --cards cards.json --output ./output
```

## License

MIT
