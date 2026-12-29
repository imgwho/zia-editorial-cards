from __future__ import annotations

import argparse
import io
import json
import math
import os
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

try:
    import resvg_py
except ImportError:
    resvg_py = None

W, H = 1200, 1600
BG = "#e8e1da"
CARD = "#f8f5ee"
INK = "#141414"
SEC = "#464541"
MUTED = "#5c5955"
FOOTER_INK = "#2b2926"
DIV = "#dcd9d2"
PEACH = "#f9d7c5"
SAGE = "#ccdccd"

SKILL_DIR = Path(__file__).resolve().parent
DEFAULT_SIGNATURE_SVG = SKILL_DIR / "zia-signature-smooth.svg"
CORNER_SVG_DIR = SKILL_DIR / "assets" / "corner-svgs"


def resolve_asset_path(raw_path: str | None, fallback_dir: Path | None = None) -> Path | None:
    if not raw_path:
        return None
    p = Path(raw_path)
    if p.exists():
        return p
    if not p.is_absolute():
        rel_skill = SKILL_DIR / p
        if rel_skill.exists():
            return rel_skill
        if fallback_dir is not None:
            rel_fb = fallback_dir / p
            if rel_fb.exists():
                return rel_fb
    return p

FONT_CANDIDATES = {
    "title": [
        (os.environ.get("ZIA_FONT_TITLE", ""), 650),
        ("C:/Windows/Fonts/NotoSerifSC-VF.ttf", 650),
        ("C:/Windows/Fonts/STSONG.TTF", None),
        ("C:/Windows/Fonts/msyhbd.ttc", None),
        ("/System/Library/Fonts/Supplemental/Songti.ttc", None),
        ("/System/Library/Fonts/STHeiti Medium.ttc", None),
        ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", None),
        ("/usr/share/fonts/truetype/noto/NotoSerifCJK-Bold.ttc", None),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", None),
    ],
    "regular": [
        (os.environ.get("ZIA_FONT_BODY", ""), 400),
        ("C:/Windows/Fonts/NotoSansSC-VF.ttf", 400),
        ("C:/Windows/Fonts/msyh.ttc", None),
        ("/System/Library/Fonts/PingFang.ttc", None),
        ("/System/Library/Fonts/Hiragino Sans GB.ttc", None),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", None),
        ("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc", None),
    ],
    "medium": [
        (os.environ.get("ZIA_FONT_BODY", ""), 500),
        ("C:/Windows/Fonts/NotoSansSC-VF.ttf", 500),
        ("C:/Windows/Fonts/msyh.ttc", None),
        ("/System/Library/Fonts/PingFang.ttc", None),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc", None),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", None),
    ],
    "bold": [
        (os.environ.get("ZIA_FONT_BODY", ""), 650),
        ("C:/Windows/Fonts/NotoSansSC-VF.ttf", 650),
        ("C:/Windows/Fonts/msyhbd.ttc", None),
        ("/System/Library/Fonts/PingFang.ttc", None),
        ("/System/Library/Fonts/STHeiti Medium.ttc", None),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", None),
    ],
    "latin": [
        (os.environ.get("ZIA_FONT_BODY", ""), 400),
        ("C:/Windows/Fonts/NotoSansSC-VF.ttf", 400),
        ("C:/Windows/Fonts/arial.ttf", None),
        ("/System/Library/Fonts/Helvetica.ttc", None),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", None),
    ],
    "latinbold": [
        (os.environ.get("ZIA_FONT_BODY", ""), 600),
        ("C:/Windows/Fonts/NotoSansSC-VF.ttf", 600),
        ("C:/Windows/Fonts/arialbd.ttf", None),
        ("/System/Library/Fonts/Helvetica.ttc", None),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", None),
    ],
    "script": [
        ("C:/Windows/Fonts/segoescb.ttf", None),
        ("C:/Windows/Fonts/georgiai.ttf", None),
        ("/System/Library/Fonts/Supplemental/Georgia Italic.ttf", None),
    ],
}

NO_LINE_START = set("，。、；：！？）】》”’.,;:!?)]}")


def font(role: str, size: int):
    for path, weight in FONT_CANDIDATES.get(role, FONT_CANDIDATES["regular"]):
        if path and Path(path).exists():
            f = ImageFont.truetype(path, size)
            if weight is not None:
                try:
                    f.set_variation_by_axes([weight])
                except Exception:
                    pass
            return f
    return ImageFont.load_default()


def rr(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius, fill=fill, outline=outline, width=width)


def bezier(p0, p1, p2, p3, n=45):
    points = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        points.append(
            (
                round(u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]),
                round(u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]),
            )
        )
    return points


def arrow(draw, points):
    draw.line(points, fill=INK, width=7, joint="curve")
    x2, y2 = points[-1]
    x1, y1 = points[-2]
    angle = math.atan2(y2 - y1, x2 - x1)
    length = 24
    a1 = (round(x2 - length * math.cos(angle - math.pi / 6)), round(y2 - length * math.sin(angle - math.pi / 6)))
    a2 = (round(x2 - length * math.cos(angle + math.pi / 6)), round(y2 - length * math.sin(angle + math.pi / 6)))
    draw.line([a1, (x2, y2), a2], fill=INK, width=7, joint="curve")


def paste_illustration_layer(canvas, layer, body_bottom):
    """Center a transparent RGBA illustration layer in [body_bottom + 36, 1385], scaling down if needed."""
    slot_top = max(630, int(body_bottom) + 36)
    slot_bottom = 1385
    slot_h = max(240, slot_bottom - slot_top)
    slot_w = 980
    w, h = layer.size
    scale = min(1.0, slot_w / w, slot_h / h)
    if scale < 1.0:
        layer = layer.resize((round(w * scale), round(h * scale)), Image.Resampling.LANCZOS)
    x = (W - layer.width) // 2
    y = slot_top + (slot_h - layer.height) // 2
    canvas.paste(layer, (x, y), layer)


def draw_illustration(draw, scene, canvas=None, body_bottom=680, base_dir=None):
    """Draw one semantic illustration from a scene object. Geometry stays deterministic."""
    if isinstance(scene, str):
        kind = scene
        scene = {}
    else:
        scene = scene or {}
        kind = scene.get("kind", "loop")
    if isinstance(kind, int):
        kind = {1: "checklist", 2: "route", 3: "architecture", 4: "loop", 5: "clock"}.get(kind, "loop")

    if kind == "embed_image":
        img_path = resolve_asset_path(scene.get("image_path"), fallback_dir=base_dir)
        if img_path and img_path.exists() and canvas is not None:
            raw_im = Image.open(img_path).convert("RGB")
            crop = scene.get("crop")
            if crop and len(crop) == 4:
                cw, ch = raw_im.size
                raw_im = raw_im.crop((int(cw * crop[0]), int(ch * crop[1]), int(cw * crop[2]), int(ch * crop[3])))
            slot_top = max(630, int(body_bottom) + 36)
            slot_bottom = 1385
            slot_w = int(scene.get("width", 978))
            slot_h = max(240, slot_bottom - slot_top)
            fitted = ImageOps.contain(raw_im, (slot_w - 16, slot_h - 16), Image.Resampling.LANCZOS)
            fx1 = (W - slot_w) // 2
            fy1 = slot_top + (slot_h - (fitted.height + 16)) // 2
            fx2 = fx1 + slot_w
            fy2 = fy1 + fitted.height + 16
            draw.rounded_rectangle((fx1, fy1, fx2, fy2), 28, fill="#fdfbf5", outline=INK, width=4)
            px = fx1 + (slot_w - fitted.width) // 2
            py = fy1 + 8
            mask = Image.new("L", fitted.size, 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, fitted.width, fitted.height), 22, fill=255)
            canvas.paste(fitted, (px, py), mask)
        return

    if kind == "custom_svg":
        svg_str = scene.get("svg")
        if not svg_str and scene.get("svg_path"):
            p = resolve_asset_path(scene.get("svg_path"), fallback_dir=base_dir)
            if p and p.exists():
                svg_str = p.read_text(encoding="utf-8")
        if svg_str and canvas is not None and resvg_py is not None:
            w = int(scene.get("width", 980))
            h = int(scene.get("height", 580))
            raw_png = resvg_py.svg_to_bytes(svg_string=svg_str, width=w, height=h)
            layer = Image.open(io.BytesIO(raw_png)).convert("RGBA")
            ldraw = ImageDraw.Draw(layer)
            color_map = {"ink": INK, "sec": SEC, "muted": MUTED, "card": CARD, "peach": PEACH, "sage": SAGE}
            for item in scene.get("texts", []):
                role = item.get("role", "regular")
                size = int(item.get("size", 26))
                col = color_map.get(item.get("color", "ink"), item.get("color", INK))
                anchor = item.get("anchor", "mm")
                text_val = str(item.get("text", ""))
                x, y = item.get("x", 0), item.get("y", 0)
                if "\n" in text_val:
                    m_align = item.get("align", "left")
                    m_anchor = item.get("anchor", "mm" if m_align == "center" else "la")
                    ldraw.multiline_text((x, y), text_val, font=font(role, size), fill=col, spacing=int(item.get("spacing", 10)), align=m_align, anchor=m_anchor)
                else:
                    ldraw.text((x, y), text_val, font=font(role, size), fill=col, anchor=anchor)
            paste_illustration_layer(canvas, layer, body_bottom)
        return

    if kind == "checklist":
        draw.polygon([(480, 730), (900, 650), (950, 1110), (515, 1180)], fill=CARD, outline=INK)
        draw.polygon([(530, 770), (940, 735), (990, 1160), (565, 1210)], fill=PEACH)
        for y in (820, 910, 1000):
            draw.line((610, y, 650, y + 38), fill=INK, width=8)
            draw.line((650, y + 38, 690, y - 18), fill=INK, width=8)
            draw.line((735, y + 8, 875, y + 8), fill=INK, width=7)
        draw.line(bezier((210, 1235), (300, 1170), (350, 1060), (500, 1015)), fill=INK, width=11, joint="curve")
        draw.line(bezier((500, 1015), (590, 995), (690, 980), (760, 1005)), fill=INK, width=10, joint="curve")
        draw.line(bezier((760, 1005), (700, 1080), (560, 1090), (430, 1135)), fill=INK, width=10, joint="curve")
        draw.line(bezier((430, 1135), (340, 1165), (260, 1210), (210, 1235)), fill=INK, width=11, joint="curve")
    elif kind == "route":
        cx, cy = 300, 930
        ys = scene.get("ys", [690, 850, 1010, 1170])
        focus_idx = scene.get("focus_index", 0)
        support_idxs = set(scene.get("support_indices", []))
        draw.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=CARD, outline=INK, width=6)
        for i, y in enumerate(ys):
            arrow(draw, bezier((cx + 34, cy), (470, cy), (520, y), (760, y)))
            fill_col = PEACH if i == focus_idx else (SAGE if i in support_idxs else CARD)
            rr(draw, (790, y - 34, 965, y + 34), 20, fill_col, INK, 4)
    elif kind == "architecture":
        rr(draw, (420, 600, 610, 700), 18, PEACH, INK, 6)
        draw.line((515, 700, 515, 820), fill=INK, width=6)
        draw.line((515, 820, 350, 820), fill=INK, width=6)
        draw.line((515, 820, 680, 820), fill=INK, width=6)
        for x in (350, 515, 680):
            rr(draw, (x - 70, 820, x + 70, 900), 18, SAGE, INK, 6)
    elif kind == "organic_search":
        # Anthropic-style single gesture: a hand passes page content into an answer form.
        # The shape is redrawn from the library's organic contour grammar instead of using a box diagram.
        draw.polygon([(250, 770), (390, 735), (520, 790), (500, 1015), (275, 1050)], fill=PEACH, outline=INK)
        draw.line((305, 835, 455, 810), fill=INK, width=7)
        draw.line((310, 890, 430, 870), fill=INK, width=7)
        draw.line((315, 945, 400, 930), fill=INK, width=7)
        if not scene.get("asset_path"):
            draw.line(bezier((210, 1160), (330, 1115), (420, 1035), (535, 990)), fill=INK, width=12, joint="curve")
            draw.line(bezier((535, 990), (620, 955), (700, 970), (775, 1010)), fill=INK, width=11, joint="curve")
            draw.line(bezier((775, 1010), (720, 1075), (600, 1090), (500, 1080)), fill=INK, width=11, joint="curve")
            draw.line(bezier((500, 1080), (390, 1085), (280, 1140), (210, 1160)), fill=INK, width=12, joint="curve")
            # Loose fingers, deliberately uneven like the reference hand gesture.
            draw.line(bezier((550, 985), (585, 920), (640, 875), (705, 850)), fill=INK, width=10, joint="curve")
            draw.line(bezier((575, 1010), (635, 955), (695, 930), (755, 925)), fill=INK, width=10, joint="curve")
            draw.line(bezier((600, 1035), (670, 1015), (735, 1015), (790, 1035)), fill=INK, width=10, joint="curve")
        # Answer blob with a small open center, echoing the library's peach/ink motifs.
        draw.polygon([(760, 735), (895, 690), (1010, 750), (1000, 930), (900, 1000), (790, 950)], fill=PEACH, outline=INK)
        draw.ellipse((860, 790, 925, 855), outline=INK, width=7)
        draw.line((805, 885, 960, 865), fill=INK, width=7)
        draw.line((820, 925, 930, 910), fill=INK, width=7)
        asset_path = scene.get("asset_path")
        if canvas is not None and asset_path and Path(asset_path).exists():
            hand = Image.open(asset_path).convert("RGBA").resize((360, 360))
            canvas.paste(hand, (420, 790), hand)
    elif kind == "search_shift":
        # Original editorial two-row comparison rendered via crisp vector SVG:
        # Top row: Past 25 years (Webpage -> Search -> Click back to Webpage)
        # Bottom row: Now (Webpage -> AI Answer -> Broken/blocked return, no click back)
        svg_scene = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 620" width="980" height="620">
  <style>
    .ink {{ stroke: {INK}; stroke-width: 5.5; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
    .thin {{ stroke: {INK}; stroke-width: 4; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
    .muted {{ stroke: #9a958d; stroke-width: 4; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
    .dashed {{ stroke: #9a958d; stroke-width: 4.5; stroke-linecap: round; stroke-dasharray: 12 14; fill: none; }}
  </style>

  <!-- Subtle horizontal divider between Past and Now -->
  <line x1="20" y1="305" x2="960" y2="305" stroke="{DIV}" stroke-width="2.5" stroke-dasharray="6 10"/>

  <!-- ================= ROW 1: PAST 25 YEARS ================= -->
  <!-- Pill badge: 过去 -->
  <rect x="20" y="34" width="96" height="44" rx="22" fill="{SAGE}" stroke="{INK}" stroke-width="3.5"/>
  <!-- Left: Original Website card -->
  <g transform="translate(150, 48)">
    <rect x="0" y="0" width="205" height="165" rx="22" fill="{CARD}" class="ink"/>
    <line x1="0" y1="42" x2="205" y2="42" class="thin"/>
    <circle cx="28" cy="21" r="6" fill="{SAGE}" stroke="{INK}" stroke-width="3"/>
    <circle cx="50" cy="21" r="6" fill="{CARD}" stroke="{INK}" stroke-width="3"/>
    <line x1="30" y1="76" x2="155" y2="76" class="ink"/>
    <line x1="30" y1="106" x2="170" y2="106" class="thin"/>
    <line x1="30" y1="134" x2="120" y2="134" class="thin"/>
  </g>

  <!-- Forward arrow: Crawl & Index -->
  <path d="M 380 108 C 445 86, 515 86, 578 108" class="ink"/>
  <path d="M 556 91 L 582 109 L 552 119" class="ink"/>

  <!-- Right: Search Results card -->
  <g transform="translate(605, 48)">
    <rect x="0" y="0" width="225" height="165" rx="22" fill="{SAGE}" stroke="{INK}" stroke-width="5.5"/>
    <!-- Magnifier icon -->
    <circle cx="42" cy="44" r="14" class="thin"/>
    <line x1="52" y1="54" x2="64" y2="66" class="thin"/>
    <line x1="82" y1="44" x2="188" y2="44" class="thin"/>
    <!-- 3 clickable result links -->
    <line x1="32" y1="92" x2="176" y2="92" class="ink"/>
    <line x1="32" y1="120" x2="148" y2="120" class="thin"/>
    <line x1="32" y1="146" x2="162" y2="146" class="thin"/>
  </g>

  <!-- Return arrow: User clicks back to website (solid, strong) -->
  <path d="M 580 185 C 515 225, 445 225, 382 185" class="ink"/>
  <path d="M 408 182 L 378 183 L 395 207" class="ink"/>

  <!-- ================= ROW 2: NOW (AI SEARCH) ================= -->
  <!-- Pill badge: 现在 -->
  <rect x="20" y="364" width="96" height="44" rx="22" fill="{PEACH}" stroke="{INK}" stroke-width="3.5"/>

  <!-- Left: Original Website card (dimmed / bypassed) -->
  <g transform="translate(150, 378)">
    <rect x="0" y="0" width="205" height="165" rx="22" fill="{CARD}" stroke="#7a7670" stroke-width="4.5" stroke-dasharray="10 8"/>
    <line x1="0" y1="42" x2="205" y2="42" stroke="#7a7670" stroke-width="3.5"/>
    <circle cx="28" cy="21" r="6" fill="{CARD}" stroke="#7a7670" stroke-width="3"/>
    <circle cx="50" cy="21" r="6" fill="{CARD}" stroke="#7a7670" stroke-width="3"/>
    <line x1="30" y1="76" x2="155" y2="76" stroke="#9a958d" stroke-width="4.5" stroke-linecap="round"/>
    <line x1="30" y1="106" x2="170" y2="106" stroke="#9a958d" stroke-width="3.5" stroke-linecap="round"/>
    <line x1="30" y1="134" x2="120" y2="134" stroke="#9a958d" stroke-width="3.5" stroke-linecap="round"/>
  </g>

  <!-- Forward arrow: AI reads content -->
  <path d="M 380 438 C 445 416, 515 416, 578 438" class="ink"/>
  <path d="M 556 421 L 582 439 L 552 449" class="ink"/>

  <!-- Right: AI Direct Answer Bubble (dominant Peach) with Claude-style offset organic circle + burst -->
  <circle cx="845" cy="378" r="54" fill="{SAGE}" opacity="0.75"/>
  <g transform="translate(605, 366)">
    <rect x="0" y="0" width="250" height="178" rx="28" fill="{PEACH}" stroke="{INK}" stroke-width="5.5"/>
    <!-- 4-point AI sparkle -->
    <path d="M 46 32 Q 46 52 66 52 Q 46 52 46 72 Q 46 52 26 52 Q 46 52 46 32 Z" fill="{INK}"/>
    <!-- Direct answer lines -->
    <line x1="82" y1="52" x2="212" y2="52" class="ink"/>
    <line x1="34" y1="98" x2="216" y2="98" class="ink"/>
    <line x1="34" y1="132" x2="178" y2="132" class="thin"/>
  </g>
  <!-- Claude-style 3-line editorial burst -->
  <g stroke="{INK}" stroke-width="4.5" stroke-linecap="round">
    <line x1="875" y1="352" x2="892" y2="334"/>
    <line x1="892" y1="376" x2="914" y2="370"/>
    <line x1="886" y1="402" x2="906" y2="412"/>
  </g>

  <!-- Broken return arrow: No click back (dashed + X) -->
  <path d="M 580 518 C 525 552, 460 552, 405 524" class="dashed"/>
  <!-- Cross mark indicating traffic cutoff -->
  <g transform="translate(480, 540)">
    <circle cx="0" cy="0" r="18" fill="{CARD}" stroke="{INK}" stroke-width="3.5"/>
    <line x1="-7" y1="-7" x2="7" y2="7" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>
    <line x1="7" y1="-7" x2="-7" y2="7" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>
  </g>
</svg>'''
        if canvas is not None and resvg_py is not None:
            raw_png = resvg_py.svg_to_bytes(svg_string=svg_scene, width=980, height=620)
            layer = Image.open(io.BytesIO(raw_png)).convert("RGBA")
            ldraw = ImageDraw.Draw(layer)
            badge_font = font("medium", 26)
            cap_font = font("regular", 26)
            ldraw.text((68, 56), scene.get("past_badge", "过去"), font=badge_font, fill=INK, anchor="mm")
            ldraw.text((68, 386), scene.get("now_badge", "现在"), font=badge_font, fill=INK, anchor="mm")
            ldraw.text((252, 242), scene.get("past_left", "原网站"), font=cap_font, fill=MUTED, anchor="mm")
            ldraw.text((718, 242), scene.get("past_right", "搜索结果页"), font=cap_font, fill=MUTED, anchor="mm")
            ldraw.text((480, 72), scene.get("past_forward", "抓取索引"), font=cap_font, fill=MUTED, anchor="mm")
            ldraw.text((480, 242), scene.get("past_return", "点击回访"), font=cap_font, fill=INK, anchor="mm")
            ldraw.text((252, 572), scene.get("now_left", "原网站"), font=cap_font, fill=MUTED, anchor="mm")
            ldraw.text((730, 572), scene.get("now_right", "AI 直接给答案"), font=cap_font, fill=INK, anchor="mm")
            ldraw.text((480, 402), scene.get("now_forward", "直接读取"), font=cap_font, fill=MUTED, anchor="mm")
            ldraw.text((480, 592), scene.get("now_return", "回访中断"), font=cap_font, fill=MUTED, anchor="mm")
            paste_illustration_layer(canvas, layer, body_bottom)
    elif kind == "legal_tension":
        # Card 2: External reassurance vs Internal/Legal pressure (tilted balance scale)
        svg_scene = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 600" width="980" height="600">
  <style>
    .ink {{ stroke: {INK}; stroke-width: 5; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
    .thin {{ stroke: {INK}; stroke-width: 3.5; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
  </style>
  <!-- Left card: Public stance (higher, lighter) -->
  <g transform="translate(55, 45)">
    <rect x="0" y="0" width="335" height="175" rx="26" fill="{SAGE}" stroke="{INK}" stroke-width="5"/>
    <circle cx="48" cy="48" r="14" fill="{CARD}" stroke="{INK}" stroke-width="3.5"/>
    <path d="M 42 48 L 46 53 L 55 43" class="thin"/>
  </g>
  <!-- Right card: Internal & Legal reality (lower, heavier) + Claude-style tension knot & burst -->
  <path d="M 855 48 C 895 25, 920 65, 882 84 C 845 102, 878 135, 916 112" stroke="{INK}" stroke-width="4.5" stroke-linecap="round" fill="none"/>
  <g stroke="{INK}" stroke-width="4" stroke-linecap="round">
    <line x1="548" y1="96" x2="532" y2="78"/>
    <line x1="572" y1="84" x2="568" y2="62"/>
  </g>
  <g transform="translate(565, 115)">
    <rect x="0" y="0" width="360" height="190" rx="26" fill="{PEACH}" stroke="{INK}" stroke-width="5"/>
    <circle cx="48" cy="48" r="14" fill="{CARD}" stroke="{INK}" stroke-width="3.5"/>
    <line x1="48" y1="40" x2="48" y2="50" class="thin"/>
    <circle cx="48" cy="56" r="1.8" fill="{INK}"/>
  </g>
  <!-- Tilted balance beam connecting both sides -->
  <line x1="222" y1="220" x2="222" y2="335" class="thin" stroke-dasharray="7 8"/>
  <line x1="745" y1="305" x2="745" y2="415" class="thin" stroke-dasharray="7 8"/>
  <line x1="185" y1="335" x2="790" y2="425" stroke="{INK}" stroke-width="6.5" stroke-linecap="round"/>
  <!-- Fulcrum triangle + base -->
  <polygon points="490,380 445,485 535,485" fill="{CARD}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>
  <circle cx="490" cy="380" r="11" fill="{INK}"/>
  <line x1="365" y1="485" x2="615" y2="485" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>
  <!-- Bottom tag pill -->
  <rect x="330" y="518" width="320" height="52" rx="26" fill="{CARD}" stroke="{INK}" stroke-width="3.5"/>
</svg>'''
        if canvas is not None and resvg_py is not None:
            raw_png = resvg_py.svg_to_bytes(svg_string=svg_scene, width=980, height=600)
            layer = Image.open(io.BytesIO(raw_png)).convert("RGBA")
            ldraw = ImageDraw.Draw(layer)
            b_font = font("bold", 28)
            r_font = font("regular", 26)
            ldraw.text((135, 93), scene.get("left_title", "对外表态"), font=b_font, fill=INK, anchor="lm")
            ldraw.text((95, 150), scene.get("left_body", "AI 搜索不威胁开放网络"), font=r_font, fill=SEC, anchor="lm")
            ldraw.text((645, 163), scene.get("right_title", "内部与法务"), font=b_font, fill=INK, anchor="lm")
            ldraw.text((605, 220), scene.get("right_line1", "开放网络在“快速衰落”"), font=r_font, fill=SEC, anchor="lm")
            ldraw.text((605, 260), scene.get("right_line2", "版权担责 → 和解避险"), font=r_font, fill=SEC, anchor="lm")
            ldraw.text((490, 544), scene.get("bottom_tag", "表态轻 · 风险与压力重"), font=r_font, fill=INK, anchor="mm")
            paste_illustration_layer(canvas, layer, body_bottom)
    elif kind == "tech_cost_gap":
        # Card 3: Left = JS empty/broken parse; Right = Bandwidth cost UP vs Clicks DOWN
        svg_scene = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 580" width="980" height="580">
  <style>
    .ink {{ stroke: {INK}; stroke-width: 5; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
    .thin {{ stroke: {INK}; stroke-width: 3.5; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
  </style>
  <!-- Center vertical divider -->
  <line x1="490" y1="30" x2="490" y2="540" stroke="{DIV}" stroke-width="2.5" stroke-dasharray="6 10"/>

  <!-- LEFT HALF: JS page -> Empty/Broken to AI crawler -->
  <g transform="translate(30, 55)">
    <!-- Browser JS page -->
    <rect x="0" y="0" width="175" height="165" rx="22" fill="{CARD}" class="ink"/>
    <line x1="0" y1="42" x2="175" y2="42" class="thin"/>
    <rect x="26" y="68" width="122" height="68" rx="14" fill="{SAGE}" stroke="{INK}" stroke-width="3.5"/>
    <!-- Arrow -->
    <path d="M 192 82 L 236 82" class="ink"/>
    <path d="M 222 68 L 239 82 L 222 96" class="ink"/>
    <!-- AI crawler sees empty dashed box -->
    <rect x="255" y="0" width="175" height="165" rx="22" fill="{CARD}" stroke="#8a857d" stroke-width="4.5" stroke-dasharray="10 10"/>
    <line x1="255" y1="42" x2="430" y2="42" stroke="#8a857d" stroke-width="3.5"/>
    <!-- Question mark / missing table cue -->
    <rect x="285" y="68" width="115" height="68" rx="12" fill="none" stroke="#9a958d" stroke-width="3.5" stroke-dasharray="6 6"/>
    <!-- Bottom warning pill -->
    <rect x="35" y="245" width="360" height="160" rx="24" fill="{PEACH}" stroke="{INK}" stroke-width="4.5"/>
  </g>

  <!-- RIGHT HALF: Cost UP vs Return clicks DOWN -->
  <g transform="translate(540, 55)">
    <!-- Baseline -->
    <line x1="20" y1="395" x2="400" y2="395" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>
    <!-- Tall Peach bar: Bandwidth & Compute Cost + Claude-style 3-line burst -->
    <g stroke="{INK}" stroke-width="4" stroke-linecap="round">
      <line x1="92" y1="36" x2="80" y2="16"/>
      <line x1="122" y1="30" x2="122" y2="8"/>
      <line x1="152" y1="36" x2="164" y2="16"/>
    </g>
    <rect x="65" y="55" width="115" height="340" rx="20" fill="{PEACH}" stroke="{INK}" stroke-width="5"/>
    <!-- Up arrow inside tall bar -->
    <line x1="122" y1="165" x2="122" y2="100" class="ink"/>
    <path d="M 102 120 L 122 98 L 142 120" class="ink"/>
    <!-- Short Sage bar: Return clicks -->
    <rect x="245" y="315" width="115" height="80" rx="18" fill="{SAGE}" stroke="{INK}" stroke-width="5"/>
    <!-- Down arrow above short bar -->
    <line x1="302" y1="220" x2="302" y2="285" stroke="#7a7670" stroke-width="4.5" stroke-linecap="round"/>
    <path d="M 284 267 L 302 287 L 320 267" stroke="#7a7670" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
  </g>
</svg>'''
        if canvas is not None and resvg_py is not None:
            raw_png = resvg_py.svg_to_bytes(svg_string=svg_scene, width=980, height=580)
            layer = Image.open(io.BytesIO(raw_png)).convert("RGBA")
            ldraw = ImageDraw.Draw(layer)
            b_font = font("bold", 28)
            r_font = font("regular", 26)
            ldraw.text((117, 157), scene.get("left_from", "JS 页面"), font=b_font, fill=INK, anchor="mm")
            ldraw.text((372, 157), scene.get("left_to", "空白"), font=b_font, fill=MUTED, anchor="mm")
            ldraw.text((245, 345), scene.get("left_box_title", "解析痛点"), font=b_font, fill=INK, anchor="mm")
            ldraw.text((245, 392), scene.get("left_box_body", "表格丢失 · 价格参数易错读"), font=r_font, fill=SEC, anchor="mm")
            ldraw.text((662, 492), scene.get("bar_high_label", "带宽与算力成本"), font=b_font, fill=INK, anchor="mm")
            ldraw.text((842, 492), scene.get("bar_low_label", "回访点击"), font=r_font, fill=MUTED, anchor="mm")
            paste_illustration_layer(canvas, layer, body_bottom)
    elif kind == "edge_split_solution":
        # Card 4: Edge router splitting Human (150 KB HTML) vs AI Crawler (2 KB Markdown + llms.txt)
        svg_scene = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 580" width="980" height="580">
  <style>
    .ink {{ stroke: {INK}; stroke-width: 5; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
    .thin {{ stroke: {INK}; stroke-width: 3.5; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
  </style>
  <!-- Left: Edge Router node + Claude-style stacked layers motif above -->
  <g transform="translate(80, 92)">
    <path d="M 48 6 L 94 28 L 48 50 L 2 28 Z" fill="{SAGE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>
    <path d="M 2 46 L 48 68 L 94 46" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
  <rect x="20" y="205" width="215" height="150" rx="28" fill="{CARD}" class="ink"/>
  <circle cx="127" cy="248" r="14" fill="{PEACH}" stroke="{INK}" stroke-width="3.5"/>

  <!-- Top branch: Human -> Full HTML (150 KB) -->
  <path d="M 235 255 C 320 255, 330 125, 420 125" class="ink"/>
  <path d="M 402 110 L 424 125 L 402 140" class="ink"/>
  <g transform="translate(445, 40)">
    <rect x="0" y="0" width="505" height="175" rx="26" fill="{SAGE}" stroke="{INK}" stroke-width="5"/>
    <rect x="355" y="54" width="120" height="52" rx="26" fill="{CARD}" stroke="{INK}" stroke-width="3.5"/>
  </g>

  <!-- Bottom branch: AI Crawler -> Lightweight Markdown (2 KB) + llms.txt -->
  <path d="M 235 305 C 320 305, 330 435, 420 435" class="ink"/>
  <path d="M 402 420 L 424 435 L 402 450" class="ink"/>
  <g transform="translate(445, 325)">
    <rect x="0" y="0" width="505" height="215" rx="26" fill="{PEACH}" stroke="{INK}" stroke-width="5"/>
    <rect x="355" y="42" width="120" height="52" rx="26" fill="{CARD}" stroke="{INK}" stroke-width="3.5"/>
    <!-- llms.txt sub-pill -->
    <rect x="32" y="135" width="440" height="52" rx="18" fill="{CARD}" stroke="{INK}" stroke-width="3.5"/>
  </g>
</svg>'''
        if canvas is not None and resvg_py is not None:
            raw_png = resvg_py.svg_to_bytes(svg_string=svg_scene, width=980, height=580)
            layer = Image.open(io.BytesIO(raw_png)).convert("RGBA")
            ldraw = ImageDraw.Draw(layer)
            b_font = font("bold", 28)
            r_font = font("regular", 25)
            ldraw.text((127, 305), scene.get("router_label", "边缘分流识别"), font=b_font, fill=INK, anchor="mm")
            ldraw.text((478, 100), scene.get("top_title", "人类访客"), font=b_font, fill=INK, anchor="lm")
            ldraw.text((478, 148), scene.get("top_desc", "保留完整样式与交互网页"), font=r_font, fill=SEC, anchor="lm")
            ldraw.text((860, 120), scene.get("top_metric", "150 KB"), font=b_font, fill=INK, anchor="mm")
            ldraw.text((478, 382), scene.get("bottom_title", "AI 爬虫"), font=b_font, fill=INK, anchor="lm")
            ldraw.text((478, 428), scene.get("bottom_desc", "缓存的纯文本 Markdown"), font=r_font, fill=SEC, anchor="lm")
            ldraw.text((860, 393), scene.get("bottom_metric", "~2 KB"), font=b_font, fill=INK, anchor="mm")
            ldraw.text((697, 486), scene.get("bottom_pill", "配合 llms.txt 引导抓取核心页"), font=r_font, fill=INK, anchor="mm")
            paste_illustration_layer(canvas, layer, body_bottom)
    elif kind == "caveat_checklist":
        # Card 5: 3 structured editorial status cards summarizing caveats & official stance
        svg_scene = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 560" width="980" height="560">
  <style>
    .ink {{ stroke: {INK}; stroke-width: 4.5; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
    .thin {{ stroke: {INK}; stroke-width: 3.5; stroke-linecap: round; stroke-linejoin: round; fill: none; }}
  </style>
  <!-- Row 1: Deleted / Early stage (Peach) -->
  <g transform="translate(20, 20)">
    <rect x="0" y="0" width="940" height="145" rx="26" fill="{PEACH}" stroke="{INK}" stroke-width="4.5"/>
    <circle cx="72" cy="72" r="24" fill="{CARD}" stroke="{INK}" stroke-width="3.5"/>
    <line x1="72" y1="60" x2="72" y2="75" class="thin"/>
    <circle cx="72" cy="84" r="2.2" fill="{INK}"/>
  </g>
  <!-- Row 2: Low cost, unproven effect (Sage) -->
  <g transform="translate(20, 195)">
    <rect x="0" y="0" width="940" height="145" rx="26" fill="{SAGE}" stroke="{INK}" stroke-width="4.5"/>
    <circle cx="72" cy="72" r="24" fill="{CARD}" stroke="{INK}" stroke-width="3.5"/>
    <path d="M 61 73 L 69 81 L 84 64" class="thin"/>
  </g>
  <!-- Row 3: Official Googlebot stance (Card) + Claude-style pencil & wave draft motif -->
  <g transform="translate(20, 370)">
    <rect x="0" y="0" width="940" height="145" rx="26" fill="{CARD}" stroke="{INK}" stroke-width="4.5"/>
    <circle cx="72" cy="72" r="24" fill="{CARD}" stroke="{INK}" stroke-width="3.5"/>
    <circle cx="72" cy="72" r="7" fill="{INK}"/>
  </g>
  <!-- Editorial pencil + wavy line (echoing reference-style-asset-sheet.png) -->
  <g transform="translate(815, 22)">
    <g transform="rotate(28 45 45)">
      <rect x="34" y="10" width="24" height="72" rx="6" fill="{PEACH}" stroke="{INK}" stroke-width="4"/>
      <polygon points="34,82 58,82 46,104" fill="{CARD}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>
      <line x1="34" y1="24" x2="58" y2="24" stroke="{INK}" stroke-width="3.5"/>
    </g>
    <g stroke="{INK}" stroke-width="3.5" stroke-linecap="round">
      <line x1="12" y1="26" x2="-4" y2="18"/>
      <line x1="20" y1="10" x2="10" y2="-4"/>
    </g>
  </g>
</svg>'''
        if canvas is not None and resvg_py is not None:
            raw_png = resvg_py.svg_to_bytes(svg_string=svg_scene, width=980, height=560)
            layer = Image.open(io.BytesIO(raw_png)).convert("RGBA")
            ldraw = ImageDraw.Draw(layer)
            b_font = font("bold", 28)
            r_font = font("regular", 26)
            rows = scene.get("rows", [
                ("原文已删除 · 仍处早期", "尚无充分公开证据证明能直接改变 AI 收录或引用"),
                ("发布成本很低 · 可作前瞻试水", "轻量文本结构清晰，对边缘缓存友好"),
                ("官方指南仍以 Googlebot 为主", "Google-Extended 只是 robots.txt 指令，并非独立 AI 爬虫"),
            ])
            for idx, y_base in enumerate((68, 243, 418)):
                if idx < len(rows):
                    ldraw.text((138, y_base), rows[idx][0], font=b_font, fill=INK, anchor="lm")
                    ldraw.text((138, y_base + 46), rows[idx][1], font=r_font, fill=SEC, anchor="lm")
            paste_illustration_layer(canvas, layer, body_bottom)
    elif kind == "before_after":
        # Draw the semantic change directly when the asset library has no matching subject.
        draw.line((600, 680, 600, 1180), fill=DIV, width=3)
        draw.text((150, 660), scene.get("before_label", "过去"), font=font("bold", 42), fill=INK)
        draw.text((680, 660), scene.get("after_label", "现在"), font=font("bold", 42), fill=INK)

        # Traditional search: browser page, search field, result rows, and click arrow.
        rr(draw, (150, 760, 430, 960), 24, CARD, INK, 6)
        draw.line((150, 825, 430, 825), fill=INK, width=5)
        draw.ellipse((175, 783, 193, 801), fill=PEACH, outline=INK, width=3)
        rr(draw, (215, 778, 390, 810), 14, PEACH, INK, 3)
        draw.ellipse((235, 785, 255, 805), outline=INK, width=3)
        draw.line((251, 801, 263, 813), fill=INK, width=3)
        for y, width in ((865, 175), (910, 140)):
            draw.line((190, y, 190 + width, y), fill=INK, width=6)
            draw.line((190, y + 20, 190 + width - 35, y + 20), fill=DIV, width=5)
        arrow(draw, [(430, 860), (520, 860)])

        # AI answer: speech bubble, source cue, and summarized lines.
        rr(draw, (680, 750, 1030, 1015), 30, PEACH, INK, 6)
        draw.polygon([(735, 1015), (775, 1015), (748, 1060)], fill=PEACH, outline=INK)
        draw.ellipse((735, 810, 790, 865), outline=INK, width=5)
        draw.line((810, 825, 970, 825), fill=INK, width=6)
        draw.line((810, 885, 950, 885), fill=INK, width=6)
        draw.line((810, 945, 920, 945), fill=INK, width=6)
        draw.line((965, 770, 965, 800), fill=INK, width=4)
        draw.line((950, 785, 980, 785), fill=INK, width=4)
        draw.text((180, 1040), scene.get("before_note", "网页 → 结果 → 点击"), font=font("regular", 30), fill=SEC)
        draw.text((680, 1090), scene.get("after_note", "网页 → 总结 → 回答"), font=font("regular", 30), fill=SEC)
    elif kind == "clock":
        draw.ellipse((650, 680, 930, 960), fill=SAGE, outline=INK, width=7)
        draw.ellipse((770, 585, 820, 635), outline=INK, width=7)
        draw.line((795, 635, 795, 680), fill=INK, width=7)
        draw.line((790, 820, 850, 750), fill=INK, width=7)
        draw.line((790, 820, 740, 870), fill=INK, width=7)
    else:  # loop
        cx, cy, radius = 670, 900, 250
        nodes = [(cx, cy - radius), (cx + radius, cy - 70), (cx + 150, cy + 190), (cx - 150, cy + 190), (cx - radius, cy - 70)]
        focus_idx = scene.get("focus_index", 0)
        support_idxs = set(scene.get("support_indices", [len(nodes) - 1]))
        for i, (x, y) in enumerate(nodes):
            fill_col = PEACH if i == focus_idx else (SAGE if i in support_idxs else CARD)
            rr(draw, (x - 52, y - 52, x + 52, y + 52), 52, fill_col, INK, 4)
            draw.ellipse((x - 24, y - 28, x + 24, y + 20), outline=INK, width=4)
            target = nodes[(i + 1) % len(nodes)]
            arrow(draw, bezier((x, y), (x + 40, y), (target[0] - 40, target[1]), target))
        draw.text((cx - 55, cy - 22), "</>", font=font("latin", 48), fill=INK)


def draw_footer_icon(draw, icon_name):
    # All footer icons are vertically centered around cy=1446 (y: 1422..1470) and x: 112..192
    cy = 1446
    name = (icon_name or "network").lower()
    if name == "route":
        draw.ellipse((114, cy + 4, 134, cy + 24), outline=INK, width=4)
        draw.ellipse((174, cy - 24, 194, cy - 4), fill=PEACH, outline=INK, width=4)
        draw.line((134, cy + 14, 156, cy + 14), fill=INK, width=4)
        draw.line(bezier((156, cy + 14), (186, cy + 14), (150, cy - 14), (174, cy - 14), n=20), fill=INK, width=4, joint="curve")
    elif name == "scale":
        draw.line((120, cy - 10, 188, cy + 2), fill=INK, width=4)
        draw.line((154, cy - 4, 154, cy + 22), fill=INK, width=4)
        draw.line((134, cy + 22, 174, cy + 22), fill=INK, width=4)
        draw.ellipse((116, cy - 16, 128, cy - 4), fill=SAGE, outline=INK, width=3)
        draw.ellipse((180, cy - 4, 192, cy + 8), fill=PEACH, outline=INK, width=3)
    elif name == "bars":
        draw.line((116, cy + 20, 192, cy + 20), fill=INK, width=4)
        rr(draw, (120, cy - 22, 142, cy + 20), 5, PEACH, INK, 3)
        rr(draw, (148, cy - 6, 170, cy + 20), 5, CARD, INK, 3)
        rr(draw, (176, cy + 6, 194, cy + 20), 4, SAGE, INK, 3)
    elif name == "split":
        draw.ellipse((114, cy - 9, 132, cy + 9), outline=INK, width=4)
        draw.line(bezier((132, cy), (154, cy), (156, cy - 16), (174, cy - 16), n=16), fill=INK, width=4, joint="curve")
        draw.line(bezier((132, cy), (154, cy), (156, cy + 16), (174, cy + 16), n=16), fill=INK, width=4, joint="curve")
        draw.ellipse((174, cy - 23, 188, cy - 9), fill=SAGE, outline=INK, width=3)
        draw.ellipse((174, cy + 9, 188, cy + 23), fill=PEACH, outline=INK, width=3)
    elif name == "check":
        draw.ellipse((128, cy - 22, 172, cy + 22), fill=SAGE, outline=INK, width=4)
        draw.line((140, cy + 1, 148, cy + 9, 162, cy - 8), fill=INK, width=4, joint="curve")
    elif name == "vs" or name == "drama":
        rr(draw, (114, cy - 18, 146, cy + 18), 8, SAGE, INK, 3)
        rr(draw, (158, cy - 18, 190, cy + 18), 8, PEACH, INK, 3)
        draw.ellipse((142, cy - 10, 162, cy + 10), fill=INK, outline=CARD, width=2)
    elif name == "clock" or name == "timer":
        draw.ellipse((128, cy - 20, 172, cy + 24), fill=PEACH, outline=INK, width=4)
        draw.line((144, cy - 25, 156, cy - 25), fill=INK, width=4)
        draw.line((150, cy - 25, 150, cy - 20), fill=INK, width=3)
        draw.line((150, cy + 2, 150, cy - 10), fill=INK, width=3)
        draw.line((150, cy + 2, 162, cy + 6), fill=INK, width=3)
    elif name == "board" or name == "table":
        rr(draw, (122, cy - 20, 184, cy + 22), 7, CARD, INK, 3)
        rr(draw, (122, cy - 20, 184, cy - 6), 5, INK, INK, 2)
        draw.line((122, cy + 8, 184, cy + 8), fill=DIV, width=2)
        draw.line((146, cy - 6, 146, cy + 22), fill=DIV, width=2)
    elif name == "shield":
        pts = [(152, cy - 22), (176, cy - 14), (172, cy + 8), (152, cy + 24), (132, cy + 8), (128, cy - 14)]
        draw.polygon(pts, fill=SAGE, outline=INK)
        draw.line(pts + [pts[0]], fill=INK, width=3, joint="curve")
        draw.line((142, cy + 1, 149, cy + 8, 163, cy - 7), fill=INK, width=3, joint="curve")
    elif name == "traffic" or name == "alert":
        rr(draw, (134, cy - 24, 170, cy + 24), 10, CARD, INK, 3)
        draw.ellipse((144, cy - 18, 160, cy - 2), fill=SAGE, outline=INK, width=2)
        draw.ellipse((144, cy - 6, 160, cy + 10), fill=PEACH, outline=INK, width=2)
        draw.ellipse((144, cy + 6, 160, cy + 22), fill=INK, outline=INK, width=2)
    elif name == "gavel" or name == "policy":
        rr(draw, (126, cy - 22, 176, cy + 22), 6, CARD, INK, 3)
        draw.line((136, cy - 10, 166, cy - 10), fill=INK, width=3)
        draw.line((136, cy, 166, cy), fill=INK, width=3)
        draw.line((136, cy + 10, 156, cy + 10), fill=PEACH, width=4)
    elif name == "doc" or name == "folder":
        rr(draw, (122, cy - 14, 184, cy + 20), 6, PEACH, INK, 3)
        draw.polygon([(122, cy - 14), (144, cy - 14), (150, cy - 22), (122, cy - 22)], fill=SAGE, outline=INK)
        draw.line((122, cy - 14, 150, cy - 14), fill=INK, width=3)
    elif name == "stairs" or name == "growth":
        draw.line((120, cy + 20, 186, cy + 20), fill=INK, width=3)
        rr(draw, (122, cy + 6, 142, cy + 20), 3, CARD, INK, 3)
        rr(draw, (142, cy - 7, 162, cy + 20), 3, SAGE, INK, 3)
        rr(draw, (162, cy - 21, 182, cy + 20), 3, PEACH, INK, 3)
    elif name == "calendar":
        rr(draw, (126, cy - 18, 178, cy + 22), 7, CARD, INK, 3)
        rr(draw, (126, cy - 18, 178, cy - 5), 5, PEACH, INK, 3)
        draw.line((138, cy - 23, 138, cy - 13), fill=INK, width=3)
        draw.line((166, cy - 23, 166, cy - 13), fill=INK, width=3)
        for rx in (138, 152, 166):
            for ry in (cy + 3, cy + 13):
                draw.ellipse((rx - 2, ry - 2, rx + 2, ry + 2), fill=INK)
    elif name == "grid" or name == "matrix":
        rr(draw, (124, cy - 20, 148, cy - 2), 4, SAGE, INK, 3)
        rr(draw, (154, cy - 20, 178, cy - 2), 4, CARD, INK, 3)
        rr(draw, (124, cy + 4, 148, cy + 22), 4, CARD, INK, 3)
        rr(draw, (154, cy + 4, 178, cy + 22), 4, INK, INK, 3)
    elif name == "coin" or name == "price":
        draw.ellipse((128, cy - 22, 174, cy + 22), fill=PEACH, outline=INK, width=4)
        draw.text((151, cy), "$", font=font("bold", 26), fill=INK, anchor="mm")
    elif name == "target" or name == "compass":
        draw.ellipse((128, cy - 22, 174, cy + 22), outline=INK, width=3)
        draw.ellipse((138, cy - 12, 164, cy + 12), fill=SAGE, outline=INK, width=3)
        draw.ellipse((147, cy - 3, 155, cy + 3), fill=INK)
    elif name == "chip" or name == "version":
        rr(draw, (132, cy - 16, 172, cy + 16), 6, SAGE, INK, 3)
        for offset in (-8, 0, 8):
            draw.line((132 + offset + 16, cy - 22, 132 + offset + 16, cy - 16), fill=INK, width=3)
            draw.line((132 + offset + 16, cy + 16, 132 + offset + 16, cy + 22), fill=INK, width=3)
            draw.line((124, cy + offset, 132, cy + offset), fill=INK, width=3)
            draw.line((172, cy + offset, 180, cy + offset), fill=INK, width=3)
    elif name == "spark":
        pts = [(152, cy - 22), (158, cy - 6), (174, cy), (158, cy + 6), (152, cy + 22), (146, cy + 6), (130, cy), (146, cy - 6)]
        draw.polygon(pts, fill=PEACH, outline=INK)
        draw.line(pts + [pts[0]], fill=INK, width=3, joint="curve")
    elif name == "people":
        draw.ellipse((120, cy - 18, 145, cy + 7), fill=SAGE, outline=INK, width=3)
        draw.ellipse((157, cy - 12, 180, cy + 11), fill=PEACH, outline=INK, width=3)
        draw.arc((108, cy + 4, 157, cy + 49), 180, 360, fill=INK, width=3)
        draw.arc((145, cy + 4, 190, cy + 49), 180, 360, fill=INK, width=3)
    else:
        for px, py in ((118, cy - 24), (174, cy - 24), (146, cy + 8)):
            draw.ellipse((px, py, px + 18, py + 18), outline=INK, width=4)
        draw.line((130, cy - 8, 152, cy + 10), fill=INK, width=4)
        draw.line((180, cy - 8, 158, cy + 10), fill=INK, width=4)


def wrap_lines(draw, text, text_font, max_width):
    lines = []
    for source_line in str(text).splitlines() or [""]:
        tokens = re.findall(r"[A-Za-z0-9._-]+|.", source_line)
        current = ""
        for tok in tokens:
            candidate = current + tok
            if current and draw.textlength(candidate, font=text_font) > max_width:
                if len(tok) == 1 and tok in NO_LINE_START and len(current) > 1:
                    lines.append(current + tok)
                    current = ""
                else:
                    lines.append(current.rstrip())
                    current = tok.lstrip()
            else:
                current = candidate
        if current or not lines:
            lines.append(current.rstrip())
    return lines


def wrap_text(draw, text, text_font, max_width):
    return "\n".join(wrap_lines(draw, text, text_font, max_width))


def draw_paragraphs(draw, xy, text, text_font, fill, max_width, line_spacing=18, para_gap=20):
    x, y = xy
    paragraphs = re.split(r"\n\s*\n", str(text).strip()) if str(text).strip() else [""]
    for idx, para in enumerate(paragraphs):
        wrapped = wrap_text(draw, para, text_font, max_width)
        bbox = draw.multiline_textbbox((x, y), wrapped, font=text_font, spacing=line_spacing)
        draw.multiline_text((x, y), wrapped, font=text_font, fill=fill, spacing=line_spacing)
        y = bbox[3] + (para_gap if idx < len(paragraphs) - 1 else 0)
    return y


def paste_signature(image, draw, signature, signature_svg_path, header_cy):
    svg_path = resolve_asset_path(signature_svg_path, SKILL_DIR) or DEFAULT_SIGNATURE_SVG
    if resvg_py is not None and svg_path.exists():
        svg_text = svg_path.read_text(encoding="utf-8")
        # Render at 2x height for crisp anti-aliasing, then trim transparent margins
        raw_png = resvg_py.svg_to_bytes(svg_string=svg_text, height=120)
        sig_img = Image.open(io.BytesIO(raw_png)).convert("RGBA")
        bbox = sig_img.getbbox()
        if bbox:
            sig_img = sig_img.crop(bbox)
        target_h = 52
        target_w = max(1, round(sig_img.width * (target_h / sig_img.height)))
        sig_img = sig_img.resize((target_w, target_h), Image.Resampling.LANCZOS)
        sig_x = 111
        sig_y = round(header_cy - target_h / 2)
        image.paste(sig_img, (sig_x, sig_y), sig_img)
        return sig_x + target_w
    sig_font = font("script", 44)
    draw.text((111, header_cy), signature, font=sig_font, fill=INK, anchor="lm")
    return round(111 + draw.textlength(signature, font=sig_font))


def paste_corner_svg(image, corner_svg_path, title_bbox):
    if resvg_py is None or not corner_svg_path:
        return
    svg_path = resolve_asset_path(corner_svg_path, CORNER_SVG_DIR)
    if not svg_path or not svg_path.exists():
        return
    svg_text = svg_path.read_text(encoding="utf-8")
    # Blend pure white fills into the warm cream card background
    svg_text = re.sub(r'fill="(?:#fff|#ffffff|white)"', f'fill="{CARD}"', svg_text, flags=re.IGNORECASE)
    raw_png = resvg_py.svg_to_bytes(svg_string=svg_text, width=220, height=220)
    art = Image.open(io.BytesIO(raw_png)).convert("RGBA")
    bbox = art.getbbox()
    if bbox:
        art = art.crop(bbox)
    art.thumbnail((168, 168), Image.Resampling.LANCZOS)
    title_cy = round((title_bbox[1] + title_bbox[3]) / 2)
    x = 1089 - art.width
    y = max(196, round(title_cy - art.height / 2))
    image.paste(art, (x, y), art)


def slug(value, fallback):
    value = re.sub(r"[^a-zA-Z0-9_-]+", "-", value).strip("-").lower()
    return value or fallback


def render_card(index, card, series, signature, output_dir, signature_svg=None, base_dir=None):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    rr(draw, (44, 46, 1156, 1556), 40, CARD, "#d8d4cc", 2)

    # Header: signature + muted Article + muted series/index, all vertically centered
    header_cy = 114
    sig_right = paste_signature(image, draw, signature, signature_svg, header_cy)
    div_x = max(240, sig_right + 32)
    draw.line((div_x, header_cy - 20, div_x, header_cy + 20), fill=DIV, width=2)
    header_font = font("latin", 30)
    draw.text((div_x + 32, header_cy), "Article", font=header_font, fill=MUTED, anchor="lm")
    draw.text((1089, header_cy), f"{series} / {index:02d}", font=header_font, fill=MUTED, anchor="rm")
    draw.line((80, 178, 1120, 178), fill=DIV, width=2)

    # Title (editorial serif) + optional top-right corner SVG + dynamic flow body
    corner_svg = card.get("corner_svg")
    default_title_width = 760 if corner_svg else 978
    title_font = font("title", card.get("title_size", 66 if corner_svg else 70))
    title_spacing = card.get("title_spacing", 20)
    title_wrapped = wrap_text(draw, card["title"], title_font, card.get("title_width", default_title_width))
    title_xy = (111, 232)
    title_bbox = draw.multiline_textbbox(title_xy, title_wrapped, font=title_font, spacing=title_spacing)
    draw.multiline_text(title_xy, title_wrapped, font=title_font, fill=INK, spacing=title_spacing)
    if corner_svg:
        paste_corner_svg(image, corner_svg, title_bbox)

    body_font = font("regular", card.get("body_size", 34))
    body_y = title_bbox[3] + card.get("title_body_gap", 42)
    body_bottom = draw_paragraphs(
        draw,
        (111, body_y),
        card.get("body", ""),
        body_font,
        SEC,
        max_width=card.get("body_width", 978),
        line_spacing=card.get("body_spacing", 18),
        para_gap=card.get("para_gap", 22),
    )

    draw_illustration(draw, card.get("illustration", {"kind": "loop"}), image, body_bottom=body_bottom, base_dir=base_dir)

    # Footer: vertically centered icon + divider + semantic label aligned to x=111
    footer_cy = 1446
    draw_footer_icon(draw, card.get("icon", "network"))
    draw.line((224, footer_cy - 24, 224, footer_cy + 24), fill=DIV, width=2)
    draw.text((258, footer_cy), card.get("footer", ""), font=font("medium", card.get("footer_size", 34)), fill=FOOTER_INK, anchor="lm")

    output_dir.mkdir(parents=True, exist_ok=True)
    out = output_dir / f"{index:02d}-{slug(card.get('id', card.get('title', 'card')), 'card')}.png"
    image.save(out)
    return out


def main():
    parser = argparse.ArgumentParser(description="Render configurable Zia editorial cards")
    parser.add_argument("--cards", type=Path, default=Path(__file__).with_name("cards.json"))
    parser.add_argument("--output", type=Path, default=Path("./output"))
    parser.add_argument("--check", action="store_true", help="Check runtime dependencies, fonts, and bundled SVG assets")
    args = parser.parse_args()
    if args.check:
        resolved_fonts = {}
        for role in ("title", "regular", "bold"):
            found = next((p for p, _ in FONT_CANDIDATES[role] if p and Path(p).exists()), None)
            resolved_fonts[role] = found
        corner_count = len(list(CORNER_SVG_DIR.glob("*.svg"))) if CORNER_SVG_DIR.exists() else 0
        print(json.dumps({
            "ok": resvg_py is not None and all(resolved_fonts.values()),
            "resvg_py": resvg_py is not None,
            "signature_svg": DEFAULT_SIGNATURE_SVG.exists(),
            "corner_svgs": corner_count,
            "fonts": resolved_fonts,
        }, ensure_ascii=False, indent=2))
        return
    data = json.loads(args.cards.read_text(encoding="utf-8"))
    cards = data.get("cards", [])
    signature_svg = data.get("signature_svg", str(DEFAULT_SIGNATURE_SVG))
    for index, card in enumerate(cards, 1):
        print(render_card(index, card, data.get("series", "SERIES"), data.get("signature", "zia"), args.output, signature_svg=signature_svg, base_dir=args.cards.resolve().parent))


if __name__ == "__main__":
    main()