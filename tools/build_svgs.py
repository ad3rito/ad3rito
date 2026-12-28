# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools"]
# ///
"""Draw every profile SVG into assets/. Run: uv run tools/build_svgs.py

Text becomes outlines because GitHub can block fonts inside SVGs.
Needs iA Writer Duospace (OFL) installed; set FONT_DIR if it lives elsewhere.
"""

import math
import os
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = Path(os.environ.get("FONT_DIR", "/usr/share/fonts/ttf-ia-writer"))
FONTS = {w: TTFont(FONT_DIR / f"iAWriterDuospace-{n}.ttf") for w, n in (("r", "Regular"), ("b", "Bold"))}
PORTRAIT = (ROOT / "tools/portrait.txt").read_text().splitlines()

NAVY, IVORY = "#090c18", "#efe9da"
THEMES = {
    "dark": dict(bg=NAVY, panel="#11172a", line="#2e3a66", thin="#5f70a8", label="#8293c9", text="#a9b6e0",
                 hi=IVORY, solid=IVORY, on_solid=NAVY, on_solid2="#2e3a66", second="#2e3a66", on_second=IVORY),
    "light": dict(bg="#f6f3ea", panel="#e2e4ee", line="#a9b6e0", thin="#5f70a8", label="#4a5a92", text="#2e3a66",
                  hi="#11172a", solid="#11172a", on_solid=IVORY, on_solid2="#a9b6e0", second="#c5cee9", on_second="#11172a"),
}


class Svg:
    def __init__(self, width, height, title, theme, bg=None):
        self.w, self.h, self.title, self.c = width, height, title, THEMES[theme]
        self.parts, self.glyphs, self.style, self.defs = [], {}, "", ""
        self.bg = self.c["bg"] if bg is None else bg

    def add(self, markup):
        self.parts.append(markup)

    def rect(self, x, y, w, h, fill, rx=12):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"/>')

    def path(self, d, stroke, width=2):
        self.add(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')

    def text(self, x, y, value, size, fill, bold=False, anchor="start", tracking=0.0):
        """Place outlined text and return its width. Fails if it would leave the drawing."""
        key = "b" if bold else "r"
        font = FONTS[key]
        cmap, metrics, em = font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm
        uses, pen_x = [], 0
        for char in value:
            name = cmap[ord(char)]
            gid = f"{key}{ord(char):x}"
            if char != " ":
                if gid not in self.glyphs:
                    pen = SVGPathPen(font.getGlyphSet(), ntos=lambda n: str(round(n)))
                    font.getGlyphSet()[name].draw(pen)
                    self.glyphs[gid] = pen.getCommands()
                uses.append(f'<use href="#{gid}" x="{round(pen_x)}"/>')
            pen_x += metrics[name][0] + tracking * em
        width = pen_x * size / em
        x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
        if x < 8 or x + width > self.w - 8:
            raise ValueError(f"{value!r} does not fit: {x:.0f} to {x + width:.0f} of {self.w}")
        scale = size / em
        self.add(f'<g fill="{fill}" transform="translate({x:.1f} {y}) scale({scale:.5f} {-scale:.5f})">{"".join(uses)}</g>')
        return width

    def lines(self, x, y, values, size, fill, step=22, **kw):
        for i, value in enumerate(values):
            self.text(x, y + i * step, value, size, fill, **kw)

    def render(self):
        glyphs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.glyphs.items())
        style = f"<style>{self.style}</style>" if self.style else ""
        back = f'<rect width="{self.w}" height="{self.h}" rx="14" fill="{self.bg}"/>' if self.bg != "none" else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img">'
                f"<title>{escape(self.title)}</title>{style}<defs>{self.defs}{glyphs}</defs>{back}{''.join(self.parts)}</svg>\n")


# --- Opening card -----------------------------------------------------------

# Portrait tones: (character, ink, cell colour). Digits come from portrait.txt; E marks the eyes.
TONES = [("", "", "#05070f"), (".", "#2e3a66", "#080b17"), (":", "#4a5a92", "#10162c"), ("-", "#6474ae", "#192242"),
         ("=", "#8293c9", "#232e57"), ("+", "#94a3d5", "#2e3a66"), ("*", "#a9b6e0", "#3a4a80"),
         ("#", "#bcc7ea", "#4a5c98"), ("#", "#bcc7ea", "#5a6dab"), ("#", "#bcc7ea", "#5a6dab")]
# ASCII characters as strokes in a 1 x 2 cell, relative to the cell origin.
INK = {".": [(.4, 1.5, "h.2")], ":": [(.4, .8, "h.2"), (.4, 1.5, "h.2")], "-": [(.2, 1, "h.6")],
       "=": [(.2, .75, "h.6"), (.2, 1.3, "h.6")], "+": [(.15, 1, "h.7"), (.5, .6, "v.8")],
       "*": [(.15, 1, "h.7"), (.25, .65, "l.5 .7"), (.75, .65, "l-.5 .7")],
       "#": [(.1, .75, "h.8"), (.1, 1.3, "h.8"), (.35, .5, "v1.1"), (.65, .5, "v1.1")]}
ROWS = [("AI", "OpenCode, DeepSeek Harness"), ("Homelab", "Umbrel"), ("OS", "Omarchy"),
        ("Side hustle", "Upsite Labs"), ("", "Game development")]
HERO_ALT = ("Adérito. I’m the painter, AI is the brush. AI: OpenCode, DeepSeek Harness. Homelab: Umbrel. OS: Omarchy. "
            "Side hustle: Upsite Labs, game development. ASCII portrait of a masked face in navy with ivory eyes.")


def num(value):
    return f"{value:.2f}".rstrip("0").rstrip(".").replace("0.", ".", 1) if 0 < value < 1 else f"{value:.2f}".rstrip("0").rstrip(".")


def ink(cells):
    """Stroke paths for {(col, row): (char, colour)}, one path per colour."""
    by_colour = {}
    for (x, y), (char, colour) in cells.items():
        for dx, dy, stroke in INK.get(char, ()):
            by_colour.setdefault(colour, []).append(f"M{num(x + dx)} {num(y * 2 + dy)}{stroke}")
    return "".join(f'<path stroke="{c}" d="{"".join(d)}"/>' for c, d in by_colour.items())


def plasma(x, y, fade_from, last_row):
    v = math.sin(x * .055 + 2.2 * math.sin(y * .075)) + math.sin(y * .13 - x * .035) + math.sin((x + y * 2) * .045)
    k = 1 - abs(math.sin(v * 2.1))
    if 4 <= y <= last_row:  # keep the field away from the copy
        k *= min(1, max(0, (fade_from - x) / 22))
    k *= 1 - .38 * min(1, max(0, (x - 70) / 60))
    for limit, cell in ((.82, ("=", "#3f4e84")), (.6, ("-", "#36447a")), (.38, (":", "#2e3a66")), (.2, (".", "#222c50"))):
        if k > limit:
            return cell
    return None


def hero(theme, compact):
    width, height = (360, 640) if compact else (850, 500)
    s = Svg(width, height, HERO_ALT, theme)
    c, light = s.c, theme == "light"
    # Navy area behind the portrait. On light it is an inset; ivory eyes need the dark.
    art_w, art_h = (360, 350) if compact else (398 if light else 850, 500)
    cell, top, left = (3.75, 2, 0) if compact else (4.6, 7, -6)
    s.defs = f'<clipPath id="card"><rect width="{width}" height="{height}" rx="14"/></clipPath><clipPath id="art"><rect width="{art_w}" height="{art_h}"/></clipPath>'
    s.add('<g clip-path="url(#card)">')
    s.add(f'<g clip-path="url(#art)"><rect width="{art_w}" height="{art_h}" fill="{NAVY}"/><g transform="translate({left}) scale({cell})" fill="none" stroke-width=".17">')

    face = {(x, y + top): ch for y, row in enumerate(PORTRAIT) for x, ch in enumerate(row) if ch != " "}
    cols, rows = math.ceil((art_w - left) / cell), math.ceil(art_h / cell / 2)
    fade = 999 if compact or light else 92
    field = {(x, y): p for y in range(rows) for x in range(cols) if (x, y) not in face and (p := plasma(x, y, fade, 50))}
    s.add(f'<g class="plasma">{ink(field)}</g>')

    for band in range(top, rows, 2):  # two lines at a time, like a slow terminal
        cells, blocks = {}, {}
        for y in (band, band + 1):
            x = 0
            while x < cols:
                ch = face.get((x, y))
                end = x + 1
                while ch and face.get((end, y)) == ch:
                    end += 1
                if ch:
                    char, colour, fill = ("", "", "#05070f") if ch == "E" else TONES[int(ch)]
                    blocks.setdefault(fill, []).append(f"M{x} {y * 2}h{end - x}v2h{x - end}z")
                    cells.update({(i, y): (char, colour) for i in range(x, end)})
                x = end
        fills = "".join(f'<path fill="{f}" d="{"".join(d)}"/>' for f, d in blocks.items())
        s.add(f'<g class="scan" style="animation-delay:{.9 + (band - top) * .022:.2f}s"><g stroke="none" shape-rendering="crispEdges">{fills}</g>{ink(cells)}</g>')
    eyes = "".join(f"M{x} {y * 2}h1v2h-1z" for (x, y), ch in face.items() if ch == "E")
    s.add(f'<path class="eyes" fill="{IVORY}" shape-rendering="crispEdges" d="{eyes}"/></g></g>')

    if compact:
        x, name_y, name, tag_y, tag, row_y, step, size, col = 18, 414, 66, 450, 20, 516, 25, 14, 106
    else:
        x, name_y, name, tag_y, tag, row_y, step, size, col = 424, 136, 82, 190, 28, 286, 33, 17, 130
    s.add('<g class="name">')
    s.text(x - 3, name_y, "Adérito", name, c["hi"], bold=True, tracking=-.045)
    s.lines(x, tag_y, ["I’m the painter,", "AI is the brush."], tag, c["hi"], step=tag * 1.32)
    s.add("</g>")
    s.add(f'<rect class="boot" x="{x}" y="{name_y - name * .74:.0f}" width="{name * .42:.0f}" height="{name * .78:.0f}" fill="{c["hi"]}"/>')
    delay = 2.6
    for i, (label, value) in enumerate(ROWS):
        y = row_y + i * step
        s.add(f'<g class="row" style="animation-delay:{delay:.2f}s">')
        if label:
            s.text(x, y, label, size, c["label"])
        s.add("</g>")
        w = s.text(x + col, y, value, size, c["text"])
        took = len(value) * .017
        timing = f"animation-delay:{delay:.2f}s;animation-duration:{took:.2f}s"
        s.add(f'<g class="type" style="--w:{w:.0f}px;{timing};animation-timing-function:steps({len(value)})">'
              f'<rect x="{x + col}" y="{y - size}" width="{w + 6:.0f}" height="{size * 1.5:.0f}" fill="{c["bg"]}"/>'
              f'<rect class="typing" style="{timing}" x="{x + col}" y="{y - size * .84:.1f}" width="{size * .55:.0f}" height="{size * 1.08:.0f}" fill="{c["hi"]}"/></g>')
        delay += took + .02
    s.add(f'<rect class="cursor" style="animation-delay:{delay:.2f}s" x="{x + col + w + size * .5:.0f}" y="{y - size * .84:.1f}" width="{size * .55:.0f}" height="{size * 1.08:.0f}" fill="{c["hi"]}"/></g>')
    # Everything rests in its final state; motion is only added when the reader allows it.
    s.style = (".boot,.type,.typing{opacity:0}@media (prefers-reduced-motion:no-preference){"
               ".plasma{animation:show .7s .3s ease-out both}.scan,.row{animation:show .01s both}"
               ".eyes{animation:eyes .5s 2s both}.name{animation:show .25s 2s ease-out both}"
               ".boot{animation:boot 2s steps(1) both}.type{animation:type 1s both}.typing{animation:on 1s}"
               ".cursor{animation:show .01s both,blink 1.1s steps(1) infinite}}"
               "@keyframes show{from{opacity:0}}@keyframes on{from,to{opacity:1}}@keyframes eyes{0%{opacity:0}30%{opacity:1}45%{opacity:.35}}"
               "@keyframes boot{0%{opacity:1}30%{opacity:0}50%{opacity:1}80%{opacity:0}90%{opacity:1}to{opacity:0}}"
               "@keyframes type{0%{opacity:1;transform:translateX(0)}99%{opacity:1;transform:translateX(var(--w))}to{opacity:0;transform:translateX(var(--w))}}"
               "@keyframes blink{50%{opacity:0}}")
    return s


# --- Project drawings -------------------------------------------------------

def assistant(theme, compact):
    title = "Sample messages: the assistant replies on its own to an Instagram DM and a WhatsApp DM."
    s = Svg(*((360, 486) if compact else (850, 320)), title, theme)
    c = s.c
    ask = [("Instagram DM", ["Hi! Are you open", "on Saturday?"]), ("WhatsApp DM", ["Can I change", "my booking?"])]
    answers = [["Yes, we are.", "Want to book?"], ["Sure. Which day", "works for you?"]]
    if compact:
        s.path("M94 116C94 170 180 160 180 232C180 310 94 300 94 354", c["hi"])
        s.path("M266 116C266 170 180 160 180 232C180 310 266 300 266 354", c["hi"])
        for i in (0, 1):
            x = 12 + i * 172
            s.text(x + 2, 34, ask[i][0], 13, c["label"])
            s.rect(x, 46, 164, 70, c["panel"])
            s.lines(x + 12, 77, ask[i][1], 14, c["text"])
            s.text(x + 2, 444, "Replies on its own", 13, c["label"])
            s.rect(x, 354, 164, 70, c["solid"])
            s.lines(x + 12, 385, answers[i], 14, c["on_solid"])
        cx, cy = 180, 232
    else:
        s.path("M262 92C340 92 330 160 425 160C520 160 510 92 588 92", c["hi"])
        s.path("M262 236C340 236 330 160 425 160C520 160 510 236 588 236", c["hi"])
        for i in (0, 1):
            y = i * 144
            s.text(32, y + 42, ask[i][0], 15, c["label"])
            s.rect(32, y + 56, 230, 72, c["panel"])
            s.lines(50, y + 87, ask[i][1], 17, c["text"])
            s.text(588, y + 42, "Replies on its own", 15, c["label"])
            s.rect(588, y + 56, 230, 72, c["solid"])
            s.lines(606, y + 87, answers[i], 17, c["on_solid"])
        cx, cy = 425, 160
    s.add(f'<circle cx="{cx}" cy="{cy}" r="70" fill="{c["bg"]}"/><circle cx="{cx}" cy="{cy}" r="60" fill="{c["solid"]}"/>')
    s.text(cx, cy - 3, "Assistant", 17, c["on_solid"], bold=True, anchor="middle")
    s.text(cx, cy + 18, "understands", 14, c["on_solid2"], anchor="middle")
    s.text(s.w - (14 if compact else 32), s.h - 18, "Sample messages", 13, c["label"], anchor="end")
    return s


TEAM = [("Hestia", "turn on the evening lights.", "Home Assistant"), ("Daedalus", "check the containers.", "Docker"),
        ("Hephaestus", "fix this script.", "Code"), ("Apollo", "look this up in the docs.", "Research"),
        ("Orpheus", "find something to watch.", "Media")]


def olympus(theme, compact):
    title = "Zeus sends sample messages to five specialist agents: " + ", ".join(f"{n} for {r}" for n, _, r in TEAM) + "."
    s = Svg(*((360, 540) if compact else (850, 372)), title, theme)
    c = s.c
    if compact:
        for i in range(5):
            y = 150 + i * 72
            s.path(f"M42 100V{y - 14}Q42 {y} 56 {y}H64", c["line"])
        s.add(f'<circle cx="54" cy="58" r="42" fill="{c["solid"]}"/>')
        s.text(54, 65, "Zeus", 20, c["on_solid"], bold=True, anchor="middle")
        s.text(110, 63, "coordinator", 15, c["label"])
        for i, (name, message, role) in enumerate(TEAM):
            y = 118 + i * 72
            s.rect(64, y, 284, 64, c["panel"], 10)
            s.text(78, y + 26, f"{name},", 15, c["hi"], bold=True)
            s.text(336, y + 26, role, 13, c["label"], anchor="end")
            s.text(78, y + 49, message, 15, c["text"])
    else:
        for i in range(5):
            s.path(f"M98 168C178 168 160 {48 + i * 60} 232 {48 + i * 60}", c["line"])
        s.add(f'<circle cx="98" cy="168" r="62" fill="{c["bg"]}"/><circle cx="98" cy="168" r="52" fill="{c["solid"]}"/>')
        s.text(98, 176, "Zeus", 24, c["on_solid"], bold=True, anchor="middle")
        s.text(98, 250, "coordinator", 15, c["label"], anchor="middle")
        for i, (name, message, role) in enumerate(TEAM):
            y = 24 + i * 60
            s.rect(232, y, 430, 48, c["panel"], 10)
            w = s.text(250, y + 30, f"{name},", 17, c["hi"], bold=True)
            s.text(250 + w + 10, y + 30, message, 17, c["text"])
            s.text(682, y + 30, role, 16, c["label"])
    s.text(s.w - (14 if compact else 32), s.h - 20, "Sample messages", 13, c["label"], anchor="end")
    return s


def council(theme, compact):
    title = "One question goes to Claude, GPT and DeepSeek. They debate it and give one answer."
    s = Svg(*((360, 470) if compact else (850, 290)), title, theme)
    c = s.c
    dx, dy = (-245, 90) if compact else (0, 0)
    if compact:
        s.path("M180 74V114M180 356V396", c["text"])
        boxes = (87, 18), (87, 396)
    else:
        s.path("M218 145H262M588 145H632", c["text"])
        boxes = (32, 109), (632, 109)
    s.rect(17 if compact else 262, 24 + dy, 326, 242, c["panel"], 14)
    s.path(f"M{350 + dx} {86 + dy}H{500 + dx}L{425 + dx} {206 + dy}z", c["thin"])
    for name, x, y in (("Claude", 350, 86), ("GPT", 500, 86), ("DeepSeek", 425, 206)):
        s.add(f'<circle cx="{x + dx}" cy="{y + dy}" r="50" fill="{c["panel"]}"/><circle cx="{x + dx}" cy="{y + dy}" r="44" fill="{c["second"]}"/>')
        s.text(x + dx, y + dy + 5, name, 16, c["on_second"], bold=True, anchor="middle")
    s.text(425 + dx, 130 + dy, "debate", 14, c["text"], anchor="middle")
    for (x, y), label, fill, colour, bold in ((boxes[0], "One question", "panel", "text", False), (boxes[1], "One answer", "solid", "on_solid", True)):
        h = 56 if compact else 72
        s.rect(x, y, 186, h, c[fill])
        s.text(x + 93, y + h / 2 + 6, label, 18, c[colour], bold=bold, anchor="middle")
    return s


def room(s):
    """An invented room in isometric projection. Not the real home."""
    def p(x, y, z=0):
        return f"{205 + (x - y) * 18:.1f},{98 + (x + y) * 9 - z:.1f}"

    def poly(points, fill):
        s.add(f'<polygon points="{" ".join(p(*q) for q in points)}" fill="{fill}"/>')

    def box(x, y, w, d, h, top, left, right, z=0):
        a, b, t = x + w, y + d, z + h
        poly([(x, b, z), (a, b, z), (a, b, t), (x, b, t)], left)
        poly([(a, y, z), (a, b, z), (a, b, t), (a, y, t)], right)
        poly([(x, y, t), (a, y, t), (a, b, t), (x, b, t)], top)

    pale, mid, deep, dark = "#8293c9", "#4a5c98", "#3a4a80", "#2e3a66"
    s.defs += (f'<radialGradient id="warm" cx=".38" cy=".62" r=".6"><stop offset="0" stop-color="{IVORY}" stop-opacity=".75"/>'
               f'<stop offset="1" stop-color="{IVORY}" stop-opacity="0"/></radialGradient>')
    box(0, 0, 10, 8, 6, "#1a2342", "#0f1530", "#0c1126", -6)
    poly([(0, 0), (5, 0), (5, 8), (0, 8)], "url(#warm)")
    poly([(0, 0, 0), (0, 8, 0), (0, 8, 54), (0, 0, 54)], deep)
    poly([(0, 0, 0), (10, 0, 0), (10, 0, 54), (0, 0, 54)], dark)
    poly([(0, 2, 14), (0, 6, 14), (0, 6, 46), (0, 2, 46)], NAVY)
    for z in (43, 39, 35, 31):
        poly([(0, 2, z), (0, 6, z), (0, 6, z + 2.6), (0, 2, z + 2.6)], "#a9b6e0")
    poly([(6.4, 0, 14), (9, 0, 14), (9, 0, 46), (6.4, 0, 46)], NAVY)
    for z in (43, 39):
        poly([(6.4, 0, z), (9, 0, z), (9, 0, z + 2.6), (6.4, 0, z + 2.6)], "#a9b6e0")
    box(5, 0, .2, 4.6, 34, pale, mid, deep)
    box(6.6, .6, 2.6, 3.2, 8, pale, deep, dark)
    box(6.6, .6, 2.6, .7, 12, "#a9b6e0", mid, deep)
    box(.5, 2.2, 1.2, 3.6, 9, "#6474ae", deep, dark)
    box(.5, 2.2, .4, 3.6, 16, pale, mid, deep)
    box(2.7, 3.2, 1.2, 1.6, 5, "#a9b6e0", mid, deep)
    s.add(f'<path d="M98.8 129.1v40" stroke="#a9b6e0" stroke-width="2"/><path d="M89.8 129.1h18l-5-14h-8z" fill="{IVORY}"/>')
    box(6.4, 5.6, 2.4, 1.2, 10, "#6474ae", deep, dark)


def home3d(theme, compact):
    title = "Illustration of a 3D room with a lamp on, blinds half down and rain outside. The layout is invented."
    s = Svg(*((360, 356) if compact else (850, 330)), title, theme)
    c = s.c
    s.add(f'<g transform="translate({-25 if compact else 10} {-22 if compact else -24}) scale({.92 if compact else 1.22})">')
    room(s)
    s.add("</g>")
    facts = (("Weather", "Rain"), ("Lights", "On"), ("Blinds", "Half down"))
    for i, (label, value) in enumerate(facts):
        if compact:
            x, y = (18, 128, 226)[i], 264
            s.text(x, y, label, 13, c["label"])
            s.text(x, y + 25, value, 18, c["hi"], bold=True)
        else:
            y = 74 + i * 78
            s.text(588, y, label, 15, c["label"])
            s.text(588, y + 32, value, 26, c["hi"], bold=True)
    s.text(18 if compact else 588, s.h - 26, "Invented layout, sample values", 13, c["label"])
    return s


def command_center(theme, compact):
    s = Svg(*((360, 300) if compact else (850, 170)), "A social post moves from idea to draft, image, review and scheduled.", theme)
    c, bar = s.c, "#5f70a8" if theme == "light" else "#4a5c98"
    for i, label in enumerate(("Idea", "Draft", "Image", "Review", "Scheduled")):
        last = i == 4
        x, y, k = (16 + i * 28, 18 + i * 54, 1) if compact else (32 + i * 162, 30, 1.232)
        s.add(f'<g transform="translate({x} {y}) scale({k})">')
        s.rect(0, 0, 112, 44, c["solid" if last else "panel"], 7)
        rows = [["M12 22h46"], ["M12 13h84", "M12 22h66", "M12 31h76"], ["M50 16h50", "M50 28h38"], ["M50 16h30", "M50 28h22"], ["M50 16h30", "M50 28h22"]][i]
        s.add(f'<path d="{"".join(rows)}" stroke="{bar}" stroke-width="5"/>')
        if i >= 2:
            s.rect(9, 9, 32, 26, c["on_solid2" if last else "text"], 3)
            s.add(f'<path d="M9 32l10-11 7 7 5-4 10 9z" fill="{c["solid" if last else "panel"]}"/>')
        if i >= 3:
            s.path("M88 22l5 5 9-10", c["on_solid" if last else "hi"], 2.5)
        s.add("</g>")
        if compact:
            s.text(x + 124, y + 28, label, 16, c["hi" if last else "text"])
        else:
            s.text(x, 116, label, 17, c["hi" if last else "text"], bold=last)
            if not last:
                s.path(f"M{x + 142} 57h16", c["line"])
    if not compact:
        s.text(818, 150, "Sample post", 13, c["label"], anchor="end")
    return s


# --- Umbrel and Upsite Labs -------------------------------------------------

APPS = [
    ("Home Assistant", ["Runs my home", "automations"], "M4 13 14 4l10 9v11H4zM11 24v-7h6v7"),
    ("Hermes / Olympus", ["My Hermes bot", "and its agents"], "M4 5h20v14H13l-6 5v-5H4zM9 12h.1M14 12h.1M19 12h.1"),
    ("Immich", ["Replaces iCloud and", "Google Photos"], "M4 5h20v18H4zM4 19l6-6 5 5 3-3 6 5M18 10h.1"),
    ("Music Assistant", ["Replaces Spotify"], "M10 21V6l13-2v14M10 21a3 3 0 1 1-6 0 3 3 0 0 1 6 0zM23 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0z"),
    ("Pi-hole", ["Blocks ads across", "my network"], "M14 3 24 7v7c0 6-4 9-10 11C8 23 4 20 4 14V7zM10 10l8 8M18 10l-8 8"),
    ("Unbound", ["My own recursive", "DNS resolver"], "M10 3h8v7h-8zM14 10v4M7 18v-4h14v4M3 18h8v7H3zM17 18h8v7h-8z"),
    ("Tailscale", ["Private access", "from anywhere"], "M13 14a5 5 0 1 1-10 0 5 5 0 0 1 10 0zM13 14h12v6M20 14v5"),
]


def umbrel(theme, compact):
    title = ". ".join(f"{name}: {' '.join(text)}" for name, text, _ in APPS) + "."
    s = Svg(*((360, 7 * 80 - 8) if compact else (850, 314)), title, theme, bg="none")
    c = s.c
    for i, (name, text, icon) in enumerate(APPS):
        if compact:
            x, y, w, h = 0, i * 80, 360, 72
        elif i < 3:
            x, y, w, h = i * 286, 0, 278, 154
        else:
            x, y, w, h = (i - 3) * 214, 160, 208, 154
        s.rect(x, y, w, h, c["bg"])
        s.add(f'<g transform="translate({x + 18} {y + (22 if compact else 18)})">')
        s.path(icon, c["hi"])
        s.add("</g>")
        if compact:
            s.text(64, y + 31, name, 16, c["hi"], bold=True)
            s.text(64, y + 54, " ".join(text), 14, c["text"])
        else:
            s.text(x + 18, y + 80, name, 17, c["hi"], bold=True)
            s.lines(x + 18, y + 106, text, 15, c["text"], step=21)
    return s


def upsite(theme, compact):
    services = ("Web", "E-commerce", "Branding", "Software", "Automation", "AI")
    s = Svg(*((360, 236) if compact else (850, 210)), "Upsite Labs, one of my businesses: " + ", ".join(services) + ".", theme, bg=THEMES[theme]["solid"])
    c = s.c
    if compact:
        s.text(20, 44, "One of my businesses", 14, c["on_solid2"])
        s.text(18, 98, "Upsite Labs", 48, c["on_solid"], bold=True, tracking=-.045)
    else:
        s.text(33, 66, "One of my businesses", 16, c["on_solid2"])
        s.text(30, 136, "Upsite Labs", 62, c["on_solid"], bold=True, tracking=-.045)
    for i, service in enumerate(services):
        x, y = ((20, 190)[i % 2], 146 + i // 2 * 32) if compact else ((530, 690)[i % 2], 66 + i // 2 * 46)
        s.text(x, y, service, 17 if compact else 19, c["on_solid"])
    return s


DRAWINGS = {"hero": hero, "upsite-assistant": assistant, "olympus": olympus, "council": council,
            "home-3d-wall": home3d, "command-center": command_center, "umbrel": umbrel, "upsite-labs": upsite}


def main():
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    for name, draw in DRAWINGS.items():
        for theme in THEMES:
            for compact in (False, True):
                (out / f"{name}-{theme}{'-compact' if compact else ''}.svg").write_text(draw(theme, compact).render(), encoding="utf-8")


if __name__ == "__main__":
    main()
