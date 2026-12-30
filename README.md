# zia-editorial-cards

Warm, magazine-grade **3:4 editorial explainer cards** (`1200×1600`) for AI Agents, 小红书 (Xiaohongshu), and technical notes — powered by deterministic Python rendering (`Pillow` + `resvg-py`).

- **Live Showcase**: [zia-editorial-cards.vercel.app](https://web-nine-beryl-1ehgx1rutc.vercel.app)
- **GitHub Repo**: [github.com/imgwho/zia-editorial-cards](https://github.com/imgwho/zia-editorial-cards)

## Showcase Examples

| `embed_image` · 漫画嵌入标准框 | `custom_svg` · 虚拟小镇地图 | `custom_svg` · 满意度恢复折线 |
| :---: | :---: | :---: |
| ![Parrot Comic Card](web/samples/01-parrot-comic.png) | ![AI Town Map](web/samples/02-ai-town-map.png) | ![Recovery Curve](web/samples/03-recovery-curve.png) |

| `custom_svg` · 15 组对照矩阵 | `custom_svg` · 产业联盟拓扑 | `custom_svg` · 大字号核心数据 |
| :---: | :---: | :---: |
| ![15-Condition Matrix](web/samples/04-matrix-15.png) | ![Nemotron Alliance](web/samples/05-nemotron-alliance.png) | ![Black Friday KPI](web/samples/06-black-friday-kpi.png) |

## Install on Any Computer

```bash
npx skills add imgwho/zia-editorial-cards
```

Verify dependencies, fonts, signature, and bundled SVG assets:

```bash
uv run --with pillow --with resvg-py python render_cards.py --check
```

## Features

- **Cross-platform CJK typography**: Automatically detects serif/sans fonts on **Windows, macOS, and Linux** (`ZIA_FONT_TITLE` / `ZIA_FONT_BODY` overrides supported).
- **Original `custom_svg` scenes**: Draw domain-specific vector diagrams (data charts, timelines, town maps, matrices) with crisp Pillow text overlay and automatic centered multiline wrapping.
- **Seamless `embed_image` framing**: Embed comics or screenshots inside rounded editorial ink frames with optional normalized cropping (`crop: [x1, y1, x2, y2]`).
- **21 semantic footer icons**: `route`, `scale`, `bars`, `split`, `check`, `people`, `network`, `vs`, `clock`, `board`, `shield`, `traffic`, `gavel`, `doc`, `stairs`, `calendar`, `grid`, `coin`, `target`, `chip`, `spark`.
- **60 bundled hand-drawn corner SVGs** (`assets/corner-svgs/art-001.svg` .. `art-060.svg`).
- **Custom signature support**: Defaults to `zia-signature-smooth.svg`; override via `"signature_svg"` or `"signature"` in `cards.json`.

## Quick Start

```bash
uv run --with pillow --with resvg-py python render_cards.py --cards cards.json --output ./output
```

## License

MIT
