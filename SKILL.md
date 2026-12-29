---
name: zia-editorial-cards
description: Create 3:4 warm editorial explainer cards (1200×1600) with custom SVG diagrams, embedded comic/photo frames, cross-platform CJK typography, and 21 semantic footer icons. Ideal for Xiaohongshu, knowledge cards, and article visual summaries.
---
# Zia Editorial Cards

Create clean, magazine-grade 3:4 explainer cards (`1200×1600`) with one clear claim and one visible visual relationship per card.

## Visual System
- Outer `#e8e1da`, card `#f8f5ee`, ink `#141414`, secondary `#464541`, muted `#5c5955`, peach `#f9d7c5`, sage `#ccdccd`, divider `#dcd9d2`.
- Default signature: `zia-signature-smooth.svg` (override via `"signature_svg"` or `"signature"` in `cards.json`).
- Rounded black contours, generous negative space, zero gradients or drop shadows.
- Semantic color hierarchy: neutral `#f8f5ee` base (≥70%), peach `#f9d7c5` focal highlight (1–2 spots), sage `#ccdccd` supporting/positive accent, solid ink `#141414` for terminal gates/KPI callouts.

## Scene Types
- **`custom_svg` (preferred for original visuals)**: Author pure vector SVG shapes (`#f8f5ee` / `#f9d7c5` / `#ccdccd` / `#141414`, 4–5 px rounded stroke) and place all CJK/Latin labels in `texts` so Pillow renders crisp typography with centered multiline support. Avoid repeating the same built-in template sequence across different notes.
- **`embed_image`**: Embed a local PNG/JPG comic or photo seamlessly inside a rounded editorial ink frame (supports optional normalized `crop: [x1, y1, x2, y2]`).
- Built-in scenes: `search_shift`, `legal_tension`, `tech_cost_gap`, `edge_split_solution`, `caveat_checklist`, `route`, `checklist`, `architecture`, `before_after`, `clock`, `loop`.

## Semantic Footer Icons (21 built-in)
Each card in a deck should pick a distinct semantic icon matching its claim:
`route`, `scale`, `bars`, `split`, `check`, `people`, `network`, `vs`, `clock`, `board`, `shield`, `traffic`, `gavel`, `doc`, `stairs`, `calendar`, `grid`, `coin`, `target`, `chip`, `spark`.

## Assets
- `assets/corner-svgs/art-001.svg` .. `art-060.svg`: 60 bundled hand-drawn editorial corner motifs (auto-narrowing headline width to prevent overlap).

## Cross-Platform Fonts & Usage
The renderer automatically detects CJK serif/sans fonts on **Windows, macOS, and Linux**. Override with environment variables `ZIA_FONT_TITLE` and `ZIA_FONT_BODY` if needed.

Verify your environment after installing on a new computer:
```bash
uv run --with pillow --with resvg-py python render_cards.py --check
```

Render cards from JSON:
```bash
uv run --with pillow --with resvg-py python render_cards.py --cards cards.json --output ./output
```
