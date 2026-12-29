# zia-editorial-cards

Warm, magazine-grade **3:4 editorial explainer cards** (`1200×1600`) for AI Agents,小红书 (Xiaohongshu), and technical notes — powered by deterministic Python rendering (`Pillow` + `resvg-py`).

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
- **Seamless `embed_image` framing**: Embed comics or screenshots inside rounded editorial ink frames with optional normalized cropping.
- **21 semantic footer icons**: `route`, `scale`, `bars`, `split`, `check`, `people`, `network`, `vs`, `clock`, `board`, `shield`, `traffic`, `gavel`, `doc`, `stairs`, `calendar`, `grid`, `coin`, `target`, `chip`, `spark`.
- **60 bundled hand-drawn corner SVGs** (`assets/corner-svgs/art-001.svg` .. `art-060.svg`).
- **Custom signature support**: Defaults to `zia-signature-smooth.svg`; override via `"signature_svg"` or `"signature"` in `cards.json`.

## Quick Start

```bash
uv run --with pillow --with resvg-py python render_cards.py --cards cards.json --output ./output
```

## Showcase

Sample cards rendered with this skill live in [`web/samples/`](web/samples/).

## License

MIT
