"""Draws the pictures in assets/ and writes README.md. Run: python3 src/build.py [tile ...]

Needs Google Chrome and Pillow. update.py runs this on GitHub when an app changed, so `git pull` before you edit. Every project is a coloured tile with its whole, current interface in it.
To add a project: a line in TILES, its place in ROWS, its screenshot in shots/. To change a text, change it here, not in README.md.
"""
import json
import subprocess
import sys
import tempfile
from io import BytesIO
from pathlib import Path

from PIL import Image

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
OUT = ROOT / "assets"
# GitHub may rewrite a relative address in srcset together with its "2x", so these are full ones.
RAW = "https://raw.githubusercontent.com/teslaoruz/teslaoruz/main/assets/"
GH = "https://github.com/teslaoruz/"
BIO = "Offline-first apps, Linux desktop tools and small ML that runs locally."
FULL, GAP, PHONE = 846, 16, 423  # the README column on a wide screen, the space between tiles, a tile on a phone
# From this window width on, a row may be this wide. GitHub drops width on <source>, so the density of the picture sets its size.
STEPS = ((1295, 846), (1200, 750), (1100, 650), (930, 544), (850, 464))
SHADOW = "box-shadow:0 12px 26px -8px rgba(0,0,0,.5)"

# id: name, what it does, what it runs on, background, text colour, link
TILES = {
    "baaaar": ("baaaar", "A desktop bar you can change completely", "Windows and Linux", "#ffc933", "#2b2540", GH + "baaaar"),
    "bloom": ("Bloom", "Claude Code's limits in your desktop bar", "", "#c3b5f5", "#1d1930", GH + "bloom-bar"),
    "lexika": ("Lexika", "Learn English from Russian, Kazakh or Persian", "", "#12b8a6", "#04211d", GH + "lexika-releases/releases/latest"),
    "cove": ("Cove", "Opens any project with a coding agent", "Rust and Slint, for Linux, Windows and macOS", "#7aa2ff", "#11131a", GH + "cove"),
    "mizan": ("Mizan", "Offline accounting for shops in Afghanistan", "C# and Avalonia, for Windows, with an Android app", "#1b5e20", "#faf8f4", "https://mzn.af/mizan/en/"),
    "emba": ("Emba", "Allow or deny your coding agents in one click", "", "#e5673b", "#2a0f04", GH + "emba"),
    "tfcs": ("TFCS-IELTS", "Scores IELTS essays without the internet.<br>Only the uncertain ones reach the LLM.", "", "#ff8fa3", "#3a0a14", GH + "TFCS-IELTS"),
    "bounce": ("bounce-saver", "A screensaver that is kind to OLED screens", "", "#b9e34b", "#17200a", GH + "bounce-saver"),
    "gidro": ("GidroAtlas", "Kazakhstan's lakes, canals and dams on one map", "", "#0f6f96", "#ffffff", "https://teslaoruz.github.io/gidroatlas/"),
    "flood": ("Flood maps", "How far elevation data can improve flood maps made from radar", "", "#ead9a8", "#2b2410", GH + "sar-flood-dem-oracle"),
}
# height, then the tiles with their widths
ROWS = ((400, ("baaaar", 556), ("bloom", 274)), (400, ("lexika", 274), ("cove", 556)), (400, ("mizan", 556), ("emba", 274)),
        (150, ("tfcs", 846)), (256, ("bounce", 271), ("gidro", 271), ("flood", 272)))
LOGOS = {"baaaar": "baaaar.svg", "cove": "cove.svg", "mizan": "mizan.svg", "lexika": "lexika.svg", "emba": "emba.png"}


def img(name, css):
    return f'<img src="shots/{name}.webp" style="position:absolute;{css}">'


def fit(size, x, y, w, h):
    """Left, top and width of a picture of this size, as large as possible in the middle of a w x h place."""
    scale = min(w / size[0], h / size[1])
    return x + (w - size[0] * scale) / 2, y + (h - size[1] * scale) / 2, size[0] * scale


def shot(name, x, y, w, h, r=9):
    left, top, width = fit(Image.open(SRC / f"shots/{name}.webp").size, x, y, w, h)
    return img(name, f"left:{left:.2f}px;top:{top:.2f}px;width:{width:.2f}px;border-radius:{r}px;{SHADOW}")


def bar(css, *place):
    """The picture of the bar on the yellow of its tile stands on the edge, one with another background gets a place like the others."""
    corner = Image.open(SRC / "shots/baaaar.webp").convert("RGB").getpixel((0, 0))
    on_yellow = all(abs(a - b) < 12 for a, b in zip(corner, bytes.fromhex(TILES["baaaar"][3][1:])))
    return img("baaaar", css) if on_yellow else shot("baaaar", *place)


def squares(width, across):
    """100 squares for the 486 test essays: 11 scored by word statistics, 84 by a small model, 5 by a local LLM."""
    parts = (("#b3304f", 11, "word statistics"), ("#3a0a14", 84, "small model"), ("#fff", 5, "local LLM"))
    size = (width + 4) // across - 4
    dots = "".join(f'<i style="width:{size}px;height:{size}px;border-radius:3px;background:{c}"></i>' * n for c, n, _ in parts)
    key = "".join(f'<span style="display:flex;gap:6px;align-items:center"><i style="width:11px;height:11px;border-radius:3px;background:{c}"></i>{t} {n}%</span>' for c, n, t in parts)
    return (f'<div style="width:{across * (size + 4)}px;margin-right:-4px;display:flex;flex-wrap:wrap;gap:4px">{dots}</div>'
            f'<div style="margin-top:16px;display:flex;justify-content:space-between;font-size:13px;font-weight:600">{key}</div>')


def flood(x, y, w, gap):
    return "".join(shot(n, x + i * (w + gap), y, w, w * 380 / 408, 7) + f'<span style="position:absolute;left:{x + i * (w + gap)}px;top:{y + w * 380 // 408 + 5}px;font-size:12px;font-weight:600">{t}</span>'
                   for i, (n, t) in enumerate((("radar", "Sentinel-1 radar"), ("elevation", "Elevation"))))


WIDE = {  # the interface inside each tile, on a wide screen: left, top, width and height of its place, roundness
    "baaaar": bar("left:60px;bottom:0;width:490px", 33, 78, 490, 306), "bloom": shot("bloom", 52, 106, 170, 284, 11),
    "lexika": shot("lexika-word", 12, 112, 122, 265, 12) + shot("lexika-packs", 140, 112, 122, 265, 12), "cove": shot("cove", 33, 78, 490, 306),
    "mizan": shot("mizan", 35, 76, 486, 313), "emba": shot("emba-ask", 13, 112, 248, 77, 14) + shot("emba-list", 13, 206, 248, 171, 14),
    "tfcs": f'<div style="position:absolute;right:24px;top:22px;width:421px">{squares(421, 25)}</div>',
    "bounce": shot("bounce", 14, 90, 243, 152, 7), "gidro": shot("gidro", 14, 94, 243, 148, 7), "flood": flood(14, 100, 118, 7),
}
TALL = {  # height of the tile and the interface inside it, on a phone
    "baaaar": (400, bar("left:8px;bottom:0;width:423px", 20, 106, 383, 274)), "bloom": (526, shot("bloom", 91, 106, 241, 402, 14)),
    "lexika": (526, shot("lexika-word", 20, 106, 186, 403, 14) + shot("lexika-packs", 217, 106, 186, 403, 14)), "cove": (366, shot("cove", 20, 106, 383, 239)),
    "mizan": (372, shot("mizan", 20, 106, 383, 247)), "emba": (520, shot("emba-ask", 20, 106, 383, 119, 18) + shot("emba-list", 20, 242, 383, 264, 18)),
    "tfcs": (246, f'<div style="position:absolute;left:20px;top:122px;width:383px">{squares(383, 25)}</div>'),
    "bounce": (364, shot("bounce", 20, 106, 383, 240)), "gidro": (376, shot("gidro", 20, 124, 383, 233)), "flood": (330, flood(20, 122, 186, 11)),
}
VERSIONS = json.loads((SRC / "seen.json").read_text())["versions"]  # kept up to date by update.py


def logo(k):
    if k == "bloom":  # its mark, an asterisk
        return ('<svg width="38" height="38" viewBox="-12 -12 24 24" stroke="#1d1930" stroke-width="2.6" stroke-linecap="round">'
                + "".join(f'<path d="M0 3V10" transform="rotate({a})"/>' for a in range(0, 360, 45)) + "</svg>")
    plate = "" if k in ("baaaar", "cove") else "background:#fffaf0;border-radius:10px;padding:4px;"
    return f'<img src="logos/{LOGOS[k]}" style="width:40px;height:40px;object-fit:contain;{plate}">' if k in LOGOS else ""


def tile(k, w, h, inside, x, y, phone=False):
    name, line, runs, bg, ink, _ = TILES[k]
    version = VERSIONS.get(k, "")
    small = w < 274 or k == "flood" and not phone
    size, top, left = (25, 10, 16) if small else (33, 16, 18 if logo(k) else 22)
    head = f'<div style="position:absolute;left:{left}px;top:{top}px;display:flex;gap:10px;align-items:center;white-space:nowrap">{logo(k)}<b style="font-size:{size}px;line-height:{30 if small else 40}px;font-weight:800;letter-spacing:-.03em">{name}</b></div>'
    if w == 556:
        text = f'<div style="position:absolute;right:22px;top:17px;text-align:right;font-size:15.5px;font-weight:600;line-height:20px">{line}<br><span style="font-size:13px;font-weight:500">{" · ".join(filter(None, (runs, version)))}</span></div>'
    else:
        fs, ty = (13.5, 43) if small else (17, 63) if phone else (15.5, 62) if w == FULL else (14.5, 61)
        text = f'<div style="position:absolute;left:{left + 2 if not small else left}px;top:{ty}px;width:{w - 34}px;font-size:{fs}px;font-weight:600;line-height:1.3">{line}</div>'
        text += f'<span style="position:absolute;right:18px;top:{top + (6 if small else 11)}px;font-size:13px;font-weight:500;line-height:18px">{version}</span>'
    return f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:14px;overflow:hidden;background:{bg};color:{ink}">{inside}{head}{text}</div>'


def header(w, h, y, phone):
    way = "flex-direction:column;justify-content:center;gap:12px;padding:0 24px" if phone else "align-items:center;justify-content:space-between;padding:0 30px 6px 26px"
    return (f'<div style="position:absolute;left:0;top:{y}px;width:{w}px;height:{h}px;border-radius:14px;background:#2b2540;color:#fbf5e6;display:flex;{way}">'
            f'<b style="font-size:84px;font-weight:800;letter-spacing:-.035em;color:#ffc933;line-height:1">tesla</b><span style="font-size:19px;font-weight:500;line-height:1.35;width:350px">{BIO}</span></div>')


def render(body, w, h):
    """The page at twice its size, as a picture with a transparent background."""
    with tempfile.TemporaryDirectory() as tmp:
        page = SRC / "page.html"  # beside shots/ and logos/, so that Chrome finds them
        page.write_text(f'<!DOCTYPE html><meta charset="utf-8"><style>@font-face{{font-family:Tile;src:url(Rubik.ttf);font-weight:300 900}}*{{box-sizing:border-box;margin:0}}body{{font-family:Tile}}</style>{body}')
        try:
            subprocess.run(["google-chrome-stable", "--headless=new", f"--user-data-dir={tmp}/profile", "--no-first-run", "--hide-scrollbars",
                            "--force-device-scale-factor=2", "--default-background-color=00000000", f"--window-size={w},{h}",
                            f"--screenshot={tmp}/page.png", page.as_uri()], check=True, timeout=60, capture_output=True)
        finally:
            page.unlink()
        return Image.open(BytesIO(Path(tmp, "page.png").read_bytes())).convert("RGBA")


def cut(sheet, name, x, y, w, h):
    sheet.crop((x * 2, y * 2, (x + w) * 2, (y + h) * 2)).save(OUT / f"{name}.webp", quality=88, method=6)


def picture(k, alt, link):
    steps = "".join(f'<source media="(min-width: {at}px)" srcset="{RAW}{k}.webp {FULL * 2 / width:.4f}x">' for at, width in STEPS)
    pic = f'<picture>{steps}<img align="top" src="assets/{k}-phone.webp" alt="{alt}"></picture>'
    return f'<a href="{link}">{pic}</a>' if link else pic


def build(only=()):
    """Draws all pictures, or only those of the tiles in `only`: another Chrome would change every file a little."""
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.webp"):
        if not only:
            old.unlink()
    # Pictures carry the space around them, because a space between two of them would push the second to the next line.
    body, cuts, y = header(FULL, 116, 0, False), [("header", 0, 0, FULL, 116 + GAP)], 116 + GAP
    lines = [picture("header", f"tesla. {BIO}", "")]
    for row in ROWS:
        h, tiles, x, cell, line = row[0], row[1:], 0, 0, ""
        for i, (k, w) in enumerate(tiles):
            body += tile(k, w, h, WIDE[k], x, y)
            x += w + GAP
            end = FULL if i == len(tiles) - 1 else x - GAP // 2
            cuts.append((k, cell, y, end - cell, h + GAP))
            cell = end
            line += picture(k, f'{TILES[k][0]}: {TILES[k][1].replace("<br>", " ")}', TILES[k][5])
        assert x - GAP == FULL, f"this row is {x - GAP} wide, not {FULL}: {tiles}"
        lines.append(line)
        y += h + GAP
    sheet = render(body, FULL, y)
    for c in cuts:
        if not only or c[0].removesuffix("-phone") in only:
            cut(sheet, *c)
    body, cuts, y = header(PHONE, 196, 0, True), [("header-phone", 0, 0, PHONE, 196 + 12)], 196 + 12
    for k in (k for row in ROWS for k, _ in row[1:]):
        h, inside = TALL[k]
        body += tile(k, PHONE, h, inside, 0, y, True)
        cuts.append((f"{k}-phone", 0, y, PHONE, h + 12))
        y += h + 12
    sheet = render(body, PHONE, y)
    for c in cuts:
        if not only or c[0].removesuffix("-phone") in only:
            cut(sheet, *c)
    (ROOT / "README.md").write_text("<br>\n".join(lines) + f"\n\nAlso here: [fl-health]({GH}fl-health), federated learning across simulated hospitals\n")


if __name__ == "__main__":
    assert set(sys.argv[1:]) <= set(TILES), f"tiles are {list(TILES)}"
    build(sys.argv[1:])
