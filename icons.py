"""Оригинальный генератор пиксель-арт иконок для Minecraft Craft Helper.

Все встроенные текстуры и спрайты рисуются программно в этом модуле
(под лицензией MIT проекта) и не используют файлы Mojang или сторонние зеркала.
При желании пользователь может положить свои PNG-файлы в локальную папку icons/
рядом с программой — они будут подхватываться автоматически.
"""

import colorsys
import hashlib
import random
import re
from pathlib import Path

try:
    from PIL import Image, ImageDraw
    HAS_PIL = True
except ImportError:
    Image = None
    ImageDraw = None
    HAS_PIL = False

ICON_SIZE = 44

# Базовые палитры цветов (красители, шерсть, бетон, стекло, кровати и т. д.)
COLOR_PALETTES = {
    "white": (238, 240, 242),
    "orange": (234, 128, 36),
    "magenta": (196, 82, 186),
    "light_blue": (92, 178, 224),
    "yellow": (242, 206, 56),
    "lime": (118, 202, 46),
    "pink": (238, 138, 172),
    "gray": (82, 88, 94),
    "light_gray": (162, 166, 170),
    "silver": (162, 166, 170),
    "cyan": (42, 156, 168),
    "purple": (132, 62, 184),
    "blue": (56, 82, 186),
    "brown": (122, 82, 52),
    "green": (82, 124, 48),
    "red": (192, 52, 48),
    "black": (36, 38, 44),
}

RU_COLOR_KEYWORDS = [
    ("светло-сер", "light_gray"),
    ("светло-син", "light_blue"),
    ("светло-гол", "light_blue"),
    ("оранжев", "orange"),
    ("пурпурн", "magenta"),
    ("сиренев", "magenta"),
    ("голуб", "light_blue"),
    ("желт", "yellow"),
    ("жёлт", "yellow"),
    ("лаймов", "lime"),
    ("розов", "pink"),
    ("бирюз", "cyan"),
    ("фиолет", "purple"),
    ("коричн", "brown"),
    ("зелен", "green"),
    ("зелён", "green"),
    ("красн", "red"),
    ("черн", "black"),
    ("чёрн", "black"),
    ("сер", "gray"),
    ("син", "blue"),
    ("бел", "white"),
]

WOOD_PALETTES = {
    "oak": ((182, 140, 84), (104, 76, 48)),
    "spruce": ((118, 86, 52), (66, 46, 28)),
    "birch": ((206, 192, 134), (218, 214, 206)),
    "jungle": ((176, 128, 92), (96, 76, 42)),
    "acacia": ((182, 102, 62), (106, 98, 92)),
    "dark_oak": ((76, 52, 30), (54, 38, 24)),
    "mangrove": ((124, 62, 52), (88, 56, 44)),
    "cherry": ((222, 174, 170), (74, 48, 52)),
    "bamboo": ((214, 192, 86), (112, 152, 56)),
    "crimson": ((128, 56, 86), (92, 36, 58)),
    "warped": ((48, 126, 124), (36, 92, 92)),
    "pale_oak": ((222, 216, 212), (104, 98, 96)),
}

RU_WOOD_KEYWORDS = [
    ("бледн", "pale_oak"),
    ("темн", "dark_oak"),
    ("тёмн", "dark_oak"),
    ("елов", "spruce"),
    ("берез", "birch"),
    ("берёз", "birch"),
    ("тропич", "jungle"),
    ("акаци", "acacia"),
    ("мангр", "mangrove"),
    ("вишн", "cherry"),
    ("бамбук", "bamboo"),
    ("багров", "crimson"),
    ("искаж", "warped"),
    ("дуб", "oak"),
]

MATERIAL_PALETTES = {
    "netherite": (82, 74, 80),
    "diamond": (58, 224, 218),
    "emerald": (56, 206, 102),
    "gold": (244, 198, 54),
    "iron": (204, 212, 222),
    "copper": (208, 118, 76),
    "amethyst": (166, 112, 214),
    "lapis": (48, 92, 198),
    "redstone": (222, 38, 32),
    "quartz": (236, 232, 224),
    "prismarine": (88, 168, 158),
    "resin": (228, 118, 42),
    "stone": (132, 136, 142),
    "cobblestone": (122, 126, 132),
    "deepslate": (78, 82, 92),
    "blackstone": (50, 46, 56),
    "basalt": (86, 86, 94),
    "granite": (162, 108, 92),
    "diorite": (212, 212, 214),
    "andesite": (144, 148, 150),
    "tuff": (108, 112, 106),
    "calcite": (226, 226, 222),
    "sandstone": (218, 202, 156),
    "red_sandstone": (188, 102, 48),
    "netherrack": (118, 54, 54),
    "nether_brick": (72, 36, 42),
    "end_stone": (218, 218, 162),
    "purpur": (172, 126, 174),
    "obsidian": (38, 24, 58),
    "mud": (76, 62, 58),
    "clay": (162, 168, 182),
    "sand": (224, 210, 154),
    "red_sand": (192, 106, 48),
    "gravel": (136, 132, 130),
    "dirt": (136, 96, 64),
    "grass": (106, 168, 68),
    "soul": (92, 72, 58),
    "snow": (244, 248, 252),
    "ice": (152, 204, 244),
    "slime": (122, 206, 92),
    "honey": (236, 168, 42),
    "blaze": (246, 176, 44),
    "breeze": (156, 188, 232),
    "ender": (36, 126, 116),
    "glowstone": (242, 212, 104),
    "coal": (58, 60, 70),
    "charcoal": (68, 60, 56),
    "bone": (234, 232, 218),
    "wooden": (176, 134, 78),
    "wood": (176, 134, 78),
    "leather": (168, 96, 52),
    "chainmail": (146, 154, 166),
    "paper": (242, 240, 232),
    "brick": (168, 86, 68),
    "terracotta": (162, 104, 82),
    "moss": (92, 128, 56),
    "sculk": (24, 62, 74),
    "magma": (168, 68, 36),
    "sponge": (208, 198, 76),
    "hay": (212, 172, 52),
    "pumpkin": (212, 122, 34),
    "melon": (118, 174, 52),
    "cactus": (82, 138, 54),
    "kelp": (72, 122, 48),
}

RU_MATERIAL_KEYWORDS = [
    ("незерит", "netherite"),
    ("алмаз", "diamond"),
    ("изумруд", "emerald"),
    ("золот", "gold"),
    ("желез", "iron"),
    ("медн", "copper"),
    ("медь", "copper"),
    ("аметист", "amethyst"),
    ("лазурит", "lapis"),
    ("редстоун", "redstone"),
    ("красн пыл", "redstone"),
    ("красная пыль", "redstone"),
    ("кварц", "quartz"),
    ("призмарин", "prismarine"),
    ("смол", "resin"),
    ("глубинн сланец", "deepslate"),
    ("чернокамен", "blackstone"),
    ("базальт", "basalt"),
    ("гранит", "granite"),
    ("диорит", "diorite"),
    ("андезит", "andesite"),
    ("туф", "tuff"),
    ("кальцит", "calcite"),
    ("песчаник", "sandstone"),
    ("адск кирпич", "nether_brick"),
    ("незер кирпич", "nether_brick"),
    ("незерак", "netherrack"),
    ("эндерняк", "end_stone"),
    ("пурпур", "purpur"),
    ("обсидиан", "obsidian"),
    ("булыжник", "cobblestone"),
    ("камен", "stone"),
    ("камн", "stone"),
    ("глин", "clay"),
    ("гряз", "mud"),
    ("песок", "sand"),
    ("грави", "gravel"),
    ("земл", "dirt"),
    ("дерн", "grass"),
    ("трав", "grass"),
    ("снег", "snow"),
    ("лед", "ice"),
    ("лёд", "ice"),
    ("слиз", "slime"),
    ("мед", "honey"),
    ("мёд", "honey"),
    ("ифрит", "blaze"),
    ("вихр", "breeze"),
    ("эндер", "ender"),
    ("светокам", "glowstone"),
    ("древесн угол", "charcoal"),
    ("угол", "coal"),
    ("кост", "bone"),
    ("деревян", "wooden"),
    ("кож", "leather"),
    ("кольчуж", "chainmail"),
    ("бумаг", "paper"),
    ("кирпич", "brick"),
    ("терракот", "terracotta"),
    ("керамик", "terracotta"),
    ("мох", "moss"),
    ("скалк", "sculk"),
    ("магм", "magma"),
    ("губк", "sponge"),
    ("сено", "hay"),
    ("тыкв", "pumpkin"),
    ("арбуз", "melon"),
    ("кактус", "cactus"),
]

# Точное соответствие русских названий из базового офлайн-recipes.json
BASE_RU_ALIASES = {
    "алмаз": "diamond",
    "блок железа": "iron_block",
    "бревно": "oak_log",
    "булыжник": "cobblestone",
    "бумага": "paper",
    "доски": "oak_planks",
    "железный слиток": "iron_ingot",
    "книга": "book",
    "кожа": "leather",
    "красная пыль": "redstone",
    "кремень": "flint",
    "нитка": "string",
    "обсидиан": "obsidian",
    "палка": "stick",
    "перо": "feather",
    "пшеница": "wheat",
    "сахарный тростник": "sugar_cane",
    "уголь": "coal",
    "древесный уголь": "charcoal",
    "шерсть": "white_wool",
}


def _norm(text):
    cleaned = str(text).lower().replace("ё", "е")
    cleaned = re.sub(r"[^a-zа-я0-9_\s-]+", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _clamp_color(rgb, factor=1.0, offset=0):
    return (
        max(0, min(255, int(rgb[0] * factor + offset))),
        max(0, min(255, int(rgb[1] * factor + offset))),
        max(0, min(255, int(rgb[2] * factor + offset))),
    )


def _shade_rgba(rgba, factor):
    r, g, b, a = rgba
    return (*_clamp_color((r, g, b), factor), a)


def _make_swatch(base_rgb):
    return {
        "o": (*_clamp_color(base_rgb, 0.34), 255),
        "D": (*_clamp_color(base_rgb, 0.60), 255),
        "d": (*_clamp_color(base_rgb, 0.76), 255),
        "M": (*base_rgb, 255),
        "L": (*_clamp_color(base_rgb, 1.08, 18), 255),
        "W": (*_clamp_color(base_rgb, 1.15, 48), 255),
        "w": (168, 122, 68, 255),
        "h": (116, 78, 38, 255),
        "b": (56, 36, 18, 255),
    }


def _from_grid(rows, palette):
    h = len(rows)
    w = len(rows[0])
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in palette:
                px[x, y] = palette[ch]
    return img


def _render_sprite(img, size=ICON_SIZE, pad=3):
    inner = max(8, size - pad * 2)
    scaled = img.resize((inner, inner), Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(scaled, (pad, pad), scaled)
    return canvas


def _render_iso_cube(top_img, left_img, right_img, size=ICON_SIZE, ss=3, height_ratio=1.0):
    tw, th = top_img.size
    lw, lh = left_img.size
    rw, rh = right_img.size
    tp, lp, rp = top_img.load(), left_img.load(), right_img.load()

    W = size * ss
    canvas = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    out = canvas.load()

    cx = W / 2.0
    hw = W * 0.40
    hh = W * 0.20
    sh = W * 0.44 * height_ratio
    y0 = (W - (2 * hh + sh)) / 2.0

    for py in range(W):
        for px in range(W):
            x = px + 0.5
            y = py + 0.5

            du = (x - cx) / hw
            dv = (y - y0) / hh
            u = (du + dv) * 0.5
            v = (dv - du) * 0.5
            if 0.0 <= u < 1.0 and 0.0 <= v < 1.0:
                tx = min(tw - 1, int(u * tw))
                ty = min(th - 1, int(v * th))
                rgba = tp[tx, ty]
                if rgba[3] > 0:
                    out[px, py] = _shade_rgba(rgba, 1.00)
                continue

            u = (x - (cx - hw)) / hw
            if 0.0 <= u < 1.0:
                v = (y - (y0 + hh) - u * hh) / sh
                if 0.0 <= v < 1.0:
                    tx = min(lw - 1, int(u * lw))
                    ty = min(lh - 1, int(v * lh))
                    rgba = lp[tx, ty]
                    if rgba[3] > 0:
                        out[px, py] = _shade_rgba(rgba, 0.80)
                    continue

            u = (x - cx) / hw
            if 0.0 <= u < 1.0:
                v = (y - (y0 + 2 * hh) + u * hh) / sh
                if 0.0 <= v < 1.0:
                    tx = min(rw - 1, int(u * rw))
                    ty = min(rh - 1, int(v * rh))
                    rgba = rp[tx, ty]
                    if rgba[3] > 0:
                        out[px, py] = _shade_rgba(rgba, 0.62)
                    continue

    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def _seed(key):
    return int.from_bytes(hashlib.blake2b(key.encode("utf-8"), digest_size=4).digest(), "big")


# --- Процедурные 16x16 текстуры блоков ---

def _tex_planks(base_rgb, seed_val=101):
    rng = random.Random(seed_val)
    img = Image.new("RGBA", (16, 16))
    px = img.load()
    seam = _clamp_color(base_rgb, 0.58)
    for y in range(16):
        pi = y // 4
        tint = (pi % 2) * 8 - 4
        for x in range(16):
            if y % 4 == 3:
                px[x, y] = (*seam, 255)
            elif (
                (pi == 0 and x == 10)
                or (pi == 1 and x == 4)
                or (pi == 2 and x == 12)
                or (pi == 3 and x == 6)
            ):
                px[x, y] = (*_clamp_color(base_rgb, 0.65), 255)
            else:
                n = rng.randint(-9, 9) + tint
                px[x, y] = (*_clamp_color(base_rgb, 1.0, n), 255)
        if y % 4 == 0:
            for x in range(16):
                r, g, b, a = px[x, y]
                px[x, y] = (*_clamp_color((r, g, b), 1.0, 14), a)
    return img


def _tex_log_side(bark_rgb, seed_val=102):
    rng = random.Random(seed_val)
    img = Image.new("RGBA", (16, 16))
    px = img.load()
    for x in range(16):
        ridge = 14 if x in (1, 2, 5, 6, 9, 10, 13, 14) else -16
        for y in range(16):
            n = rng.randint(-7, 7) + ridge
            if (x == 3 and y in (4, 5, 6)) or (x == 11 and y in (9, 10, 11)):
                n -= 18
            px[x, y] = (*_clamp_color(bark_rgb, 1.0, n), 255)
    return img


def _tex_log_top(wood_rgb, bark_rgb, seed_val=103):
    rng = random.Random(seed_val)
    img = Image.new("RGBA", (16, 16))
    px = img.load()
    ring_dark = _clamp_color(wood_rgb, 0.78)
    ring_light = _clamp_color(wood_rgb, 1.05)
    for y in range(16):
        for x in range(16):
            d = max(abs(x - 7.5), abs(y - 7.5))
            if d >= 6.8:
                col = bark_rgb
            elif d >= 5.2:
                col = wood_rgb
            elif d >= 3.8:
                col = ring_dark
            elif d >= 2.3:
                col = ring_light
            elif d >= 1.1:
                col = ring_dark
            else:
                col = wood_rgb
            px[x, y] = (*_clamp_color(col, 1.0, rng.randint(-6, 6)), 255)
    return img


def _tex_cobble(base_rgb, seed_val=104):
    rng = random.Random(seed_val)
    mortar = _clamp_color(base_rgb, 0.56)
    img = Image.new("RGBA", (16, 16), (*mortar, 255))
    d = ImageDraw.Draw(img)
    stones = [
        (0, 0, 6, 4, 1.08),
        (7, 0, 15, 5, 0.96),
        (0, 5, 5, 10, 0.90),
        (6, 6, 11, 10, 1.14),
        (12, 6, 15, 11, 1.00),
        (0, 11, 7, 15, 1.06),
        (8, 11, 15, 15, 0.92),
    ]
    for x0, y0, x1, y1, f in stones:
        col = _clamp_color(base_rgb, f)
        d.rectangle([x0, y0, x1, y1], fill=(*col, 255))
        d.line([(x0, y0), (x1 - 1, y0)], fill=(*_clamp_color(col, 1.16, 8), 255))
        d.line([(x0, y0), (x0, y1 - 1)], fill=(*_clamp_color(col, 1.10, 4), 255))
        d.line([(x0, y1), (x1, y1)], fill=(*mortar, 255))
        d.line([(x1, y0), (x1, y1)], fill=(*mortar, 255))
    px = img.load()
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            px[x, y] = (*_clamp_color((r, g, b), 1.0, rng.randint(-6, 6)), a)
    return img


def _tex_bricks(base_rgb, seed_val=107):
    rng = random.Random(seed_val)
    mortar = _clamp_color((196, 192, 184), 0.92)
    img = Image.new("RGBA", (16, 16), (*mortar, 255))
    d = ImageDraw.Draw(img)
    for row in range(4):
        y0 = row * 4
        y1 = y0 + 2
        offset = 0 if row % 2 == 0 else 4
        for col in range(-1, 3):
            x0 = col * 8 + offset
            x1 = x0 + 6
            shade_f = rng.uniform(0.90, 1.10)
            c = _clamp_color(base_rgb, shade_f)
            d.rectangle([x0, y0, x1, y1], fill=(*c, 255))
            d.line([(x0, y0), (x1, y0)], fill=(*_clamp_color(c, 1.12, 6), 255))
    return img


def _tex_metal_block(base_rgb):
    img = Image.new("RGBA", (16, 16), (*base_rgb, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 15, 15], outline=(*_clamp_color(base_rgb, 0.66), 255))
    d.line([(1, 1), (14, 1)], fill=(*_clamp_color(base_rgb, 1.16, 18), 255))
    d.line([(1, 1), (1, 14)], fill=(*_clamp_color(base_rgb, 1.12, 14), 255))
    d.line([(1, 14), (14, 14)], fill=(*_clamp_color(base_rgb, 0.78), 255))
    d.line([(14, 1), (14, 14)], fill=(*_clamp_color(base_rgb, 0.80), 255))
    d.line([(3, 11), (11, 3)], fill=(*_clamp_color(base_rgb, 1.10, 10), 255))
    d.line([(4, 12), (12, 4)], fill=(*_clamp_color(base_rgb, 1.06, 6), 255))
    bolt = (*_clamp_color(base_rgb, 0.60), 255)
    for rx, ry in [(3, 3), (12, 3), (3, 12), (12, 12)]:
        img.putpixel((rx, ry), bolt)
    return img


def _tex_obsidian():
    rng = random.Random(105)
    img = Image.new("RGBA", (16, 16), (24, 18, 36, 255))
    px = img.load()
    for y in range(16):
        for x in range(16):
            n = rng.randint(-6, 10)
            px[x, y] = (max(8, 28 + n), max(6, 18 + n // 2), max(14, 44 + n), 255)
    d = ImageDraw.Draw(img)
    facets = [
        [(2, 2), (4, 1), (3, 4)],
        [(9, 3), (12, 2), (10, 6)],
        [(4, 10), (7, 9), (6, 13)],
        [(11, 11), (13, 10), (12, 14)],
    ]
    for f in facets:
        d.polygon(f, fill=(84, 52, 128, 255))
        d.point(f[0], fill=(134, 92, 192, 255))
    return img


def _tex_wool(base_rgb, seed_val=106):
    rng = random.Random(seed_val)
    img = Image.new("RGBA", (16, 16), (*base_rgb, 255))
    px = img.load()
    for y in range(16):
        for x in range(16):
            weave = 8 if ((x // 2 + y // 2) % 2 == 0) else -8
            edge = -10 if x in (0, 15) or y in (0, 15) else 0
            n = rng.randint(-6, 6) + weave + edge
            px[x, y] = (*_clamp_color(base_rgb, 1.0, n), 255)
    return img


def _tex_noisy(base_rgb, spread=12, seed_val=108):
    rng = random.Random(seed_val)
    img = Image.new("RGBA", (16, 16))
    px = img.load()
    for y in range(16):
        for x in range(16):
            n = rng.randint(-spread, spread)
            px[x, y] = (*_clamp_color(base_rgb, 1.0, n), 255)
    return img


def _tex_leaves(base_rgb, seed_val=109):
    rng = random.Random(seed_val)
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y in range(16):
        for x in range(16):
            r = rng.random()
            if r < 0.18:
                px[x, y] = (*_clamp_color(base_rgb, 0.56), 255)
            elif r < 0.45:
                px[x, y] = (*_clamp_color(base_rgb, 0.80), 255)
            elif r < 0.82:
                px[x, y] = (*base_rgb, 255)
            else:
                px[x, y] = (*_clamp_color(base_rgb, 1.18, 12), 255)
    return img


def _tex_ore(stone_rgb, gem_rgb, seed_val=110):
    img = _tex_noisy(stone_rgb, spread=10, seed_val=seed_val)
    rng = random.Random(seed_val + 1)
    d = ImageDraw.Draw(img)
    bright = (*_clamp_color(gem_rgb, 1.15, 24), 255)
    mid = (*gem_rgb, 255)
    for _ in range(5):
        cx = rng.randint(2, 12)
        cy = rng.randint(2, 12)
        d.rectangle([cx, cy, cx + 2, cy + 1], fill=mid)
        img.putpixel((cx, cy), bright)
    return img


def _tex_glass(tint_rgb):
    fill = (*_clamp_color(tint_rgb, 1.0, 20), 135)
    border = (*_clamp_color(tint_rgb, 0.85, 30), 235)
    glint = (245, 252, 255, 225)
    img = Image.new("RGBA", (16, 16), fill)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 15, 15], outline=border)
    d.line([(3, 6), (6, 3)], fill=glint)
    d.line([(4, 7), (7, 4)], fill=glint)
    d.line([(9, 12), (12, 9)], fill=glint)
    return img


def _tex_crafting_top():
    img = _tex_planks((178, 134, 78), 201)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 15, 15], outline=(98, 66, 34, 255))
    for i in (5, 10):
        d.line([(i, 1), (i, 14)], fill=(86, 56, 28, 255))
        d.line([(1, i), (14, i)], fill=(86, 56, 28, 255))
    return img


def _tex_crafting_side():
    img = _tex_planks((164, 122, 68), 202)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 15, 2], fill=(92, 60, 30, 255))
    d.rectangle([3, 5, 6, 11], fill=(120, 124, 132, 255))
    d.rectangle([9, 5, 12, 11], fill=(82, 86, 94, 255))
    return img


def _tex_furnace_front():
    img = _tex_cobble((132, 136, 142), 203)
    d = ImageDraw.Draw(img)
    d.rectangle([3, 7, 12, 13], fill=(42, 42, 48, 255), outline=(72, 74, 80, 255))
    d.rectangle([5, 9, 10, 12], fill=(224, 112, 34, 255))
    d.rectangle([6, 10, 9, 12], fill=(252, 206, 78, 255))
    return img


def _tex_tnt_side():
    img = Image.new("RGBA", (16, 16), (204, 52, 44, 255))
    d = ImageDraw.Draw(img)
    for x in range(0, 16, 2):
        d.line([(x, 0), (x, 15)], fill=(176, 42, 36, 255))
    d.rectangle([0, 5, 15, 10], fill=(238, 236, 228, 255))
    # Простая оригинальная маркировка
    d.rectangle([2, 6, 4, 9], fill=(38, 38, 42, 255))
    d.rectangle([7, 6, 8, 9], fill=(38, 38, 42, 255))
    d.rectangle([11, 6, 13, 9], fill=(38, 38, 42, 255))
    return img


def _tex_bookshelf_side():
    img = _tex_planks((168, 126, 72), 204)
    d = ImageDraw.Draw(img)
    colors = [(178, 56, 52), (56, 128, 72), (54, 92, 178), (192, 148, 48), (138, 66, 146)]
    for shelf_y in (1, 9):
        d.rectangle([1, shelf_y, 14, shelf_y + 5], fill=(42, 28, 18, 255))
        for i in range(6):
            c = colors[(i + shelf_y) % len(colors)]
            x0 = 2 + i * 2
            d.rectangle([x0, shelf_y + 1, x0 + 1, shelf_y + 5], fill=(*c, 255))
    return img


def _tex_chest_side(front=False):
    img = _tex_planks((172, 118, 54), 205)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 15, 15], outline=(68, 44, 22, 255))
    d.line([(0, 5), (15, 5)], fill=(58, 36, 18, 255))
    if front:
        d.rectangle([6, 4, 9, 8], fill=(218, 212, 188, 255), outline=(68, 44, 22, 255))
    return img


# --- Оригинальные 16x16 шаблоны предметов ---

_SHAPES = {
    "diamond": [
        "................",
        "................",
        "......oooo......",
        "....oobWWboo....",
        "...obWLLLLLbo...",
        "..oWLLMMMMMdDo..",
        "..oWLLMdddDDDo..",
        "..obLLdddDDDDo..",
        "...obddddDDDo...",
        "....odddDDDo....",
        ".....odDDDo.....",
        "......oDDo......",
        ".......oo.......",
        "................",
        "................",
        "................",
    ],
    "ingot": [
        "................",
        "................",
        "................",
        "................",
        "....ooooooooo...",
        "...oWWWWWWWWLo..",
        "..oWLLLLLLLLLMo.",
        ".oLMMMMMMMMMddDo",
        ".oMMMMMMMddddDDo",
        ".oDDDDDDDDDDDDo.",
        ".oDDDDDDDDDDDo..",
        "..ooooooooooo...",
        "................",
        "................",
        "................",
        "................",
    ],
    "nugget": [
        "................",
        "................",
        "................",
        "................",
        ".......ooo......",
        ".....ooWLLoo....",
        "....oWLMMMLLo...",
        "....oLMMddMDDo..",
        ".....odDDddDo...",
        "......oDDDoo....",
        ".......ooo......",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "chunk": [
        "................",
        "................",
        "......oooo......",
        "....ooMMMMo.....",
        "...oMMLLLLMo....",
        "..oMMLddLLMMo...",
        "..oMdddddDMDDo..",
        "..oMDDDDddddo...",
        "...oDDdddddo....",
        "...oDDddddo.....",
        "....oDddoo......",
        ".....ooo........",
        "................",
        "................",
        "................",
        "................",
    ],
    "dust": [
        "................",
        "................",
        ".......oo.......",
        "......oLWo......",
        ".....oLLWLo.....",
        "....oLLMLMLo....",
        "...oLMMMMMDDo...",
        "..oLLWMMMDMDDo..",
        "..oLLMMMDDDDo...",
        "...oMMDDDDDo....",
        "....ooDDDoo.....",
        "..oo..ooo..oo...",
        "..oo.......oo...",
        "................",
        "................",
        "................",
    ],
    "rod": [
        "................",
        "............oo..",
        "...........oLDo.",
        "..........oLDo..",
        ".........oLDo...",
        "........oLDo....",
        ".......oLDo.....",
        "......oLDo......",
        ".....oLDo.......",
        "....oLDo........",
        "...oLDo.........",
        "..oLDo..........",
        ".oLDo...........",
        ".ooo............",
        "................",
        "................",
    ],
    "sword": [
        "................",
        "............oo..",
        "...........oWLo.",
        "..........oWLMo.",
        ".........oWLMDo.",
        "........oWLMDo..",
        "...oo..oWLMDo...",
        "...oLo.oLMDo....",
        "....oLoLMDo.....",
        "....oLMMMoo.....",
        "...bwoLLMo......",
        "..bwo.ooo.......",
        ".bwo............",
        ".bb.............",
        "................",
        "................",
    ],
    "pickaxe": [
        "................",
        ".....oooooo.....",
        "...ooWLLLLLoo...",
        "..oWLMMMMMMMLo..",
        "..oMDoooMMMDDDo.",
        "...oo..bwo.oDDo.",
        "......bwo...oDo.",
        ".....bwo....oo..",
        "....bwo.........",
        "...bwo..........",
        "..bwo...........",
        ".bwo............",
        ".bb.............",
        "................",
        "................",
        "................",
    ],
    "axe": [
        "................",
        "......ooooo.....",
        ".....oWLLLLo....",
        "....oWLMMMMDo...",
        "....oLMMMDDDo...",
        "....oDMDwDDDo...",
        ".....oobwooo....",
        "......bwo.......",
        ".....bwo........",
        "....bwo.........",
        "...bwo..........",
        "..bwo...........",
        ".bwo............",
        ".bb.............",
        "................",
        "................",
    ],
    "shovel": [
        "................",
        "...........ooo..",
        "..........oWLLo.",
        ".........oWLMMDo",
        ".........oLMMDo.",
        "........bwoDDo..",
        ".......bwo.oo...",
        "......bwo.......",
        ".....bwo........",
        "....bwo.........",
        "...bwo..........",
        "..bwo...........",
        ".bwo............",
        ".bb.............",
        "................",
        "................",
    ],
    "hoe": [
        "................",
        "....oooooo......",
        "...oWLLLLLo.....",
        "...oLMMMDDDo....",
        "....oowDDDo.....",
        ".....bwooo......",
        "....bwo.........",
        "...bwo..........",
        "..bwo...........",
        ".bwo............",
        ".bb.............",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "helmet": [
        "................",
        "................",
        "....oooooooo....",
        "...oWLLLLLLLo...",
        "..oWLMMMMMMMDo..",
        "..oLMMDDDDMMDo..",
        "..oLMDo..oDMDo..",
        "..oLMDo..oDMDo..",
        "..oLMDo..oDMDo..",
        "..oDDDo..oDDDo..",
        "...ooo....ooo...",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "chestplate": [
        "................",
        "..oooo....oooo..",
        ".oWLLLo..oLLWLo.",
        ".oWLMMooooMMWDo.",
        ".oLMMMMMMMMMMDo.",
        ".oLMMMMMMMMMMDo.",
        "..ooLMMMMMMDoo..",
        "...oLMMMMMMDo...",
        "...oLMMddMMDo...",
        "...oMMddddMDo...",
        "...oDDDDDDDDo...",
        "....oooooooo....",
        "................",
        "................",
        "................",
        "................",
    ],
    "leggings": [
        "................",
        "...oooooooooo...",
        "..oWLLLLLLLLLo..",
        "..oLMMMMMMMMDo..",
        "..oLMMooooMMDo..",
        "..oLMDo..oDMDo..",
        "..oLMDo..oDMDo..",
        "..oLMDo..oDMDo..",
        "..oLMDo..oDMDo..",
        "..oLMDo..oDMDo..",
        "..oDDDo..oDDDo..",
        "...ooo....ooo...",
        "................",
        "................",
        "................",
        "................",
    ],
    "boots": [
        "................",
        "................",
        "................",
        "..ooo......ooo..",
        ".oLLLo....oLLLo.",
        ".oLMMo....oMMDo.",
        ".oLMMo....oMMDo.",
        ".oLMMoo..ooMMDo.",
        "oWMMMMo..oMMMDD.",
        "oDDDDDo..oDDDDDo",
        ".ooooo....ooooo.",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "orb": [
        "................",
        "................",
        ".....oooooo.....",
        "...ooLLLLLLoo...",
        "..oLLWWMMMMMMo..",
        "..oLWWMMMMMMDo..",
        "..oLMMMMMMMDDDo.",
        "..oMMMMMMDDDDDo.",
        "...oMMMMDDDDDo..",
        "....oDDDDDDoo...",
        ".....oooooo.....",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "bottle": [
        "................",
        "......oooo......",
        "......owwo......",
        "......oooo......",
        "......oWWo......",
        ".....oWLLWo.....",
        "...ooWMMMMWoo...",
        "..oWMMLLLLMMWo..",
        "..oWMMMMMMMMWo..",
        "..oWMMddddMMWo..",
        "..oWDDDDDDDDWo..",
        "...ooWWWWWWoo...",
        ".....oooooo.....",
        "................",
        "................",
        "................",
    ],
    "bucket": [
        "................",
        "................",
        ".....oooooo.....",
        "...ooLLLLLLoo...",
        "..oLLMMMMMMLLo..",
        "..oLMDDDDDDMLo..",
        "..oLMMMMMMMMMo..",
        "...oLMMMMMMDo...",
        "...oLMMMMMMDo...",
        "....oDDDDDDo....",
        ".....oooooo.....",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "arrow": [
        "................",
        "...........ooo..",
        "..........oLLLo.",
        "..........oMMDo.",
        ".........bwDDo..",
        "........bwo.o...",
        ".......bwo......",
        "......bwo.......",
        ".....bwo........",
        "...oobwo........",
        "..oWWWo.........",
        "..oWwo..........",
        "...oo...........",
        "................",
        "................",
        "................",
    ],
    "bow": [
        "................",
        "....ooo.........",
        "...owWo.........",
        "..owo..o........",
        ".owo...o........",
        ".owo...o........",
        ".owo...o........",
        ".owo...o........",
        "..owo..o........",
        "...owWo.........",
        "....ooo.........",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "shield": [
        "................",
        "..oooooooooooo..",
        ".oWLLLLLLLLLLLo.",
        ".oWLMMMMMMMMMDo.",
        ".oWLMMMMMMMMMDo.",
        ".oWLMMooooMMMDo.",
        ".oWLMMoWLoMMMDo.",
        ".oWLMMoMDoMMMDo.",
        "..oLMMooooMMDo..",
        "...oLMMMMMMDo...",
        "....oLMMMMDo....",
        ".....oDDDDoo....",
        "......oooo......",
        "................",
        "................",
        "................",
    ],
    "food_round": [
        "................",
        ".......ooo......",
        "......oGGoo.....",
        ".....oGooo......",
        "....ooLLLLoo....",
        "...oLLWWMMMoo...",
        "..oLMMWMMMMMDo..",
        "..oLMMMMMMMMDo..",
        "..oMMMMMMMMDDo..",
        "...oDDDDDDDDo...",
        "....ooDDDDoo...",
        "......oooo......",
        "................",
        "................",
        "................",
        "................",
    ],
    "bread": [
        "................",
        "................",
        "................",
        "....oooooooo....",
        "..ooLLLLLLLLoo..",
        ".oLWWMLWWMLWMLo.",
        ".oLMMMMMMMMMMDo.",
        ".oMMMMMMMMDDDDo.",
        ".oDDDDDDDDDDDDo.",
        "..oooooooooooo..",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "flower": [
        "................",
        "......oooo......",
        ".....oLLLLo.....",
        "...oooLMMooo....",
        "..oLLLoWwoLLo...",
        "..oLMMoWwoMMo...",
        "...oooMDDooo....",
        ".....oGGGoo.....",
        "......oGo.......",
        "....ooGGGoo.....",
        "...oGGGoGGoo....",
        "....oooGo.......",
        "......oGo.......",
        "......oo........",
        "................",
        "................",
    ],
    "seeds": [
        "................",
        "................",
        "................",
        "......oo........",
        ".....oLLo...oo..",
        ".....oMDo..oLLo.",
        "...oo.oo...oMDo.",
        "..oLLo..oo..oo..",
        "..oMDo.oLLo.....",
        "...oo..oMDo.....",
        "........oo......",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "door": [
        "................",
        "....oooooooo....",
        "....oLMMMMDo....",
        "....oLMMMMDo....",
        "....oLooooDo....",
        "....oLMMMMDo....",
        "....oLMMMMDo....",
        "....oLMMMGo.....",
        "....oLMMMMDo....",
        "....oLMMMMDo....",
        "....oLMMMMDo....",
        "....oLMMMMDo....",
        "....oDDDDDDo....",
        "....oooooooo....",
        "................",
        "................",
    ],
    "sign": [
        "................",
        "..oooooooooooo..",
        ".oWLLLLLLLLLLLo.",
        ".oLMMMMMMMMMMDo.",
        ".oLooMMoooMMMDo.",
        ".oLMMMMMMMMMMDo.",
        ".oDDDDDDDDDDDDo.",
        "..oooooWWooooo..",
        "......oWWo......",
        "......oWWo......",
        "......oWWo......",
        "......oWWo......",
        "......oooo......",
        "................",
        "................",
        "................",
    ],
}

# --- Индивидуальные точные спрайты для всех базовых предметов ---

def _build_exact_base_sprites(size):
    out = {}

    out["oak_log"] = _render_iso_cube(
        _tex_log_top((182, 145, 95), (94, 68, 42)),
        _tex_log_side((104, 76, 48)),
        _tex_log_side((104, 76, 48)),
        size=size,
    )
    out["oak_planks"] = _render_iso_cube(
        _tex_planks((182, 140, 84)),
        _tex_planks((182, 140, 84)),
        _tex_planks((182, 140, 84)),
        size=size,
    )
    out["cobblestone"] = _render_iso_cube(
        _tex_cobble((130, 134, 140)),
        _tex_cobble((130, 134, 140)),
        _tex_cobble((130, 134, 140)),
        size=size,
    )
    out["iron_block"] = _render_iso_cube(
        _tex_metal_block((212, 218, 224)),
        _tex_metal_block((212, 218, 224)),
        _tex_metal_block((212, 218, 224)),
        size=size,
    )
    out["obsidian"] = _render_iso_cube(
        _tex_obsidian(), _tex_obsidian(), _tex_obsidian(), size=size
    )
    out["white_wool"] = _render_iso_cube(
        _tex_wool((236, 236, 232)),
        _tex_wool((236, 236, 232)),
        _tex_wool((236, 236, 232)),
        size=size,
    )
    out["diamond"] = _render_sprite(
        _from_grid(
            _SHAPES["diamond"],
            {
                "o": (16, 72, 86, 255),
                "b": (42, 168, 190, 255),
                "W": (225, 255, 255, 255),
                "L": (106, 242, 238, 255),
                "M": (62, 224, 218, 255),
                "d": (36, 190, 198, 255),
                "D": (24, 134, 152, 255),
            },
        ),
        size=size,
    )
    out["iron_ingot"] = _render_sprite(
        _from_grid(_SHAPES["ingot"], _make_swatch((196, 204, 214))),
        size=size,
    )
    out["coal"] = _render_sprite(
        _from_grid(
            _SHAPES["chunk"],
            {
                "o": (14, 14, 18, 255),
                "M": (76, 78, 90, 255),
                "L": (108, 112, 126, 255),
                "d": (48, 50, 60, 255),
                "D": (30, 32, 38, 255),
            },
        ),
        size=size,
    )
    out["charcoal"] = _render_sprite(
        _from_grid(
            _SHAPES["chunk"],
            {
                "o": (18, 14, 12, 255),
                "M": (82, 70, 62, 255),
                "L": (112, 98, 86, 255),
                "d": (54, 46, 42, 255),
                "D": (36, 30, 28, 255),
            },
        ),
        size=size,
    )
    out["stick"] = _render_sprite(
        _from_grid(
            _SHAPES["rod"],
            {
                "o": (56, 36, 18, 255),
                "L": (168, 122, 68, 255),
                "D": (124, 84, 42, 255),
            },
        ),
        size=size,
    )
    out["book"] = _render_sprite(
        _from_grid(
            [
                "................",
                "...oooooooooo...",
                "..oSBBBBBBBBBo..",
                "..oSBLLLLLLLBo..",
                "..oSBLGGGGGGBo..",
                "..oSBLLLLLLLBo..",
                "..oSBBBBBBBBBo..",
                "..oSBBBBBBBBBo..",
                "..oSBBBBBBBBBo..",
                "..oDoooooooooo..",
                "..oDWWWWpWpWWo..",
                "..oDWWpWWWWWWo..",
                "...oooooooRooo..",
                "..........Ro....",
                "..........oo....",
                "................",
            ],
            {
                "o": (42, 24, 14, 255),
                "S": (96, 52, 28, 255),
                "B": (148, 80, 38, 255),
                "L": (188, 112, 56, 255),
                "G": (236, 196, 86, 255),
                "D": (84, 44, 24, 255),
                "W": (246, 240, 224, 255),
                "p": (206, 196, 174, 255),
                "R": (206, 48, 48, 255),
            },
        ),
        size=size,
    )
    out["paper"] = _render_sprite(
        _from_grid(
            [
                "................",
                ".....ooooooo....",
                "....oWWWWWWWo...",
                "....oWggggWWo...",
                "...oWWWWWWWWo...",
                "...oWgggggWWo...",
                "...oWWWWWWWWo...",
                "..oWggggWWWWo...",
                "..oWWWWWWWWo....",
                "..oWggggWWo.....",
                "..oWWWWWWo......",
                "..oWWssWo.......",
                "..oooooo........",
                "................",
                "................",
                "................",
            ],
            {
                "o": (136, 134, 126, 255),
                "W": (246, 244, 236, 255),
                "g": (196, 194, 184, 255),
                "s": (216, 212, 198, 255),
            },
        ),
        size=size,
    )
    out["leather"] = _render_sprite(
        _from_grid(
            [
                "................",
                "...ooo....ooo...",
                "..oLLo....oLLo..",
                "..oLMLooooLMDo..",
                "...oMMMMMMMMo...",
                "...oMLLLLLMMo...",
                "..oMMLLLLMMMD...",
                "..oMMLLMMMMMDo..",
                "...oMMMMMMMDDo..",
                "...oMMMMMMMMo...",
                "..oMMMDooDMMMo..",
                "..oDDoo..ooDDo..",
                "..ooo......ooo..",
                "................",
                "................",
                "................",
            ],
            {
                "o": (72, 36, 20, 255),
                "L": (202, 128, 76, 255),
                "M": (168, 96, 52, 255),
                "D": (124, 66, 34, 255),
            },
        ),
        size=size,
    )
    out["redstone"] = _render_sprite(
        _from_grid(
            _SHAPES["dust"],
            {
                "o": (86, 10, 10, 255),
                "W": (255, 132, 108, 255),
                "L": (242, 68, 56, 255),
                "M": (212, 28, 24, 255),
                "D": (138, 14, 14, 255),
            },
        ),
        size=size,
    )
    out["flint"] = _render_sprite(
        _from_grid(
            [
                "................",
                "................",
                ".......oo.......",
                "......oLLo......",
                ".....oLMLDo.....",
                "....oLMMMDDo....",
                "...oLMMMMDddo...",
                "...oMMMMDDddo...",
                "..oLMMMDDdddo...",
                "...oMMDDDddo....",
                "....oDDDDoo.....",
                ".....oooo.......",
                "................",
                "................",
                "................",
                "................",
            ],
            {
                "o": (28, 28, 32, 255),
                "L": (146, 150, 158, 255),
                "M": (102, 106, 114, 255),
                "D": (68, 70, 78, 255),
                "d": (48, 50, 56, 255),
            },
        ),
        size=size,
    )
    out["string"] = _render_sprite(
        _from_grid(
            [
                "................",
                "................",
                ".....oooooo.....",
                "...ooWWWWWWoo...",
                "..oWggooooWWWo..",
                "..oWo......oWo..",
                "..oWo.oooo.oWo..",
                "...oWoWWWWooWo..",
                "....ooWggoWWo...",
                ".....oWoooWo....",
                "....oWoooo......",
                "...oWo..........",
                "...oo...........",
                "................",
                "................",
                "................",
            ],
            {
                "o": (132, 134, 140, 255),
                "W": (246, 248, 250, 255),
                "g": (206, 210, 216, 255),
            },
        ),
        size=size,
    )
    out["feather"] = _render_sprite(
        _from_grid(
            [
                "................",
                "..........ooo...",
                ".........oWWWo..",
                "........oWWWWo..",
                ".......oWWsWWo..",
                "......oWWsWWo...",
                ".....oWWsWWo....",
                "....oWWsWgo.....",
                "....oWsWgo......",
                "...oWsWgo.......",
                "...ooso.........",
                "..oo............",
                ".oo.............",
                "................",
                "................",
                "................",
            ],
            {
                "o": (112, 126, 146, 255),
                "W": (250, 252, 255, 255),
                "s": (198, 218, 236, 255),
                "g": (168, 186, 206, 255),
            },
        ),
        size=size,
    )
    out["wheat"] = _render_sprite(
        _from_grid(
            [
                "................",
                "........oo..oo..",
                ".....o.oGGooGG..",
                "....oGooGGooGo..",
                "...oGGooGooGGo..",
                "...oGooGGooGo...",
                "....oGGooGGo....",
                ".....oGooGo.....",
                ".....oRRbRo.....",
                "....oGGooGGo....",
                "...oGo.oo.oGo...",
                "..oGo..oo..oGo..",
                "..oo...oo...oo..",
                "................",
                "................",
                "................",
            ],
            {
                "o": (112, 82, 22, 255),
                "G": (242, 202, 74, 255),
                "R": (196, 62, 42, 255),
                "b": (228, 152, 48, 255),
            },
        ),
        size=size,
    )
    out["sugar_cane"] = _render_sprite(
        _from_grid(
            [
                "................",
                "...oo.....oo....",
                "..oLLo...oLLo...",
                "..oLGo...oGDo...",
                "..oGDo.oo.oLo...",
                "..oLGo.oLo.oo...",
                "..oGDo.oGo.oo...",
                "..oLGo.oDo.oLo..",
                "..oGDo.oLo.oGo..",
                "..oLGo.oGo.oDo..",
                "..oGDo.oDo.oLo..",
                "..oLGo.oLo.oGo..",
                "...oo...oo..oo..",
                "................",
                "................",
                "................",
            ],
            {
                "o": (48, 92, 34, 255),
                "L": (168, 222, 92, 255),
                "G": (124, 186, 68, 255),
                "D": (88, 146, 48, 255),
            },
        ),
        size=size,
    )
    out["crafting_table"] = _render_iso_cube(
        _tex_crafting_top(), _tex_crafting_side(), _tex_crafting_side(), size=size
    )
    out["furnace"] = _render_iso_cube(
        _tex_cobble((132, 136, 142), 203),
        _tex_furnace_front(),
        _tex_cobble((126, 130, 136), 206),
        size=size,
    )
    out["tnt"] = _render_iso_cube(
        _tex_noisy((196, 52, 44), 10, 207),
        _tex_tnt_side(),
        _tex_tnt_side(),
        size=size,
    )
    out["bookshelf"] = _render_iso_cube(
        _tex_planks((168, 126, 72), 204),
        _tex_bookshelf_side(),
        _tex_bookshelf_side(),
        size=size,
    )
    out["chest"] = _render_iso_cube(
        _tex_planks((172, 118, 54), 205),
        _tex_chest_side(front=True),
        _tex_chest_side(front=False),
        size=size,
        height_ratio=0.92,
    )
    return out


def _detect_color(raw_lower, ru_lower):
    combined = f"{raw_lower} {ru_lower}"
    for color_key in (
        "light_blue",
        "light_gray",
        "magenta",
        "orange",
        "yellow",
        "purple",
        "brown",
        "green",
        "silver",
        "black",
        "white",
        "pink",
        "lime",
        "gray",
        "cyan",
        "blue",
        "red",
    ):
        if color_key in combined or color_key.replace("_", " ") in combined:
            return COLOR_PALETTES[color_key]
    for prefix, color_key in RU_COLOR_KEYWORDS:
        if prefix in ru_lower:
            return COLOR_PALETTES[color_key]
    return None


def _detect_wood(raw_lower, ru_lower):
    combined = f"{raw_lower} {ru_lower}"
    for wood_key in (
        "pale_oak",
        "dark_oak",
        "spruce",
        "birch",
        "jungle",
        "acacia",
        "mangrove",
        "cherry",
        "bamboo",
        "crimson",
        "warped",
        "oak",
    ):
        if wood_key in combined or wood_key.replace("_", " ") in combined:
            return WOOD_PALETTES[wood_key]
    for prefix, wood_key in RU_WOOD_KEYWORDS:
        if prefix in ru_lower:
            return WOOD_PALETTES[wood_key]
    if re.search(r"(?:^|\s)ель(?:\s|$)", ru_lower):
        return WOOD_PALETTES["spruce"]
    return None


def _detect_material(raw_lower, ru_lower):
    combined = f"{raw_lower} {ru_lower}"
    for mat_key in MATERIAL_PALETTES:
        if mat_key in combined or mat_key.replace("_", " ") in combined:
            return MATERIAL_PALETTES[mat_key]
    for prefix, mat_key in RU_MATERIAL_KEYWORDS:
        if prefix in ru_lower:
            return MATERIAL_PALETTES[mat_key]
    return None


def _hash_pleasant_rgb(key):
    digest = hashlib.blake2b(key.encode("utf-8"), digest_size=3).digest()
    hue = digest[0] / 255.0
    sat = 0.42 + (digest[1] / 255.0) * 0.28
    val = 0.62 + (digest[2] / 255.0) * 0.22
    r, g, b = colorsys.hsv_to_rgb(hue, sat, val)
    return (int(r * 255), int(g * 255), int(b * 255))


def _render_procedural_icon(raw_name, display_name, base_sprites, size=ICON_SIZE):
    raw_low = _norm(raw_name or "")
    ru_low = _norm(display_name or "")
    combined = f"{raw_low} {ru_low}".strip()

    # 1. Прямой алиас (для базовой офлайн-базы и точных совпадений)
    if ru_low in BASE_RU_ALIASES:
        alias = BASE_RU_ALIASES[ru_low]
        if alias in base_sprites:
            return base_sprites[alias]
    if raw_low in base_sprites:
        return base_sprites[raw_low]

    color_rgb = _detect_color(raw_low, ru_low)
    wood_pair = _detect_wood(raw_low, ru_low)
    mat_rgb = _detect_material(raw_low, ru_low)
    seed_val = _seed(combined or "item")

    # 2. Специальные узнаваемые блоки и защита от ложных срабатываний подстрок
    raw_tokens = set(re.split(r"[\s_-]+", raw_low)) if raw_low else set()

    if "crafting_table" in raw_low or "верстак" in ru_low:
        return base_sprites["crafting_table"]
    if "furnace" in raw_low or "печ" in ru_low or "коптильн" in ru_low or "плавильн" in ru_low:
        return base_sprites["furnace"]
    if "tnt" in raw_tokens or "динамит" in ru_low:
        return base_sprites["tnt"]
    if "bookshelf" in raw_low or "книжн полк" in ru_low:
        return base_sprites["bookshelf"]
    if (
        ("chest" in raw_tokens or "barrel" in raw_tokens or "сундук" in ru_low or "бочк" in ru_low)
        and "chestplate" not in raw_tokens
        and "нагрудник" not in ru_low
    ):
        return base_sprites["chest"]

    # 3. Блоки руд и цельных блоков (проверяем ДО самоцветов/пыли, чтобы алмазная руда и блок железа не стали иконкой предмета)
    if any(k in combined for k in ("_ore", " ore")) or re.search(
        r"(?:^|\s)руд(?:а|ы|е|у|ой|ы|ам|ами|ах)?(?:\s|$)", ru_low
    ):
        stone_rgb = (78, 82, 92) if ("deepslate" in combined or "глубин" in ru_low) else (130, 134, 140)
        gem_rgb = mat_rgb or _hash_pleasant_rgb(combined)
        tex = _tex_ore(stone_rgb, gem_rgb, seed_val)
        return _render_iso_cube(tex, tex, tex, size=size)

    if (
        ("_block" in raw_low or "block_of_" in raw_low or "блок " in ru_low)
        and "note" not in raw_tokens
        and "command" not in raw_tokens
        and mat_rgb
    ):
        if "obsidian" in raw_low or "обсидиан" in ru_low:
            return base_sprites["obsidian"]
        tex = _tex_metal_block(mat_rgb)
        return _render_iso_cube(tex, tex, tex, size=size)

    # 4. Категории предметов (плоские спрайты)
    palette_rgb = mat_rgb or color_rgb or (wood_pair[0] if wood_pair else None)

    def sprite(shape_name, rgb):
        sw = _make_swatch(rgb)
        if shape_name == "food_round":
            sw["G"] = (92, 162, 58, 255)
        if shape_name == "bow":
            sw["w"] = (158, 112, 62, 255)
            sw["W"] = (238, 240, 242, 255)
        if shape_name == "sign":
            sw["W"] = _clamp_color(rgb, 0.72)
        if shape_name == "door":
            sw["G"] = (228, 206, 98, 255)
        if shape_name == "shield":
            sw["W"] = (228, 232, 238, 255)
        if shape_name == "flower":
            sw["W"] = (244, 212, 72, 255)
            sw["G"] = (84, 154, 58, 255)
        return _render_sprite(_from_grid(_SHAPES[shape_name], sw), size=size)

    if any(k in raw_low for k in ("_ingot", "ingot")) or "слиток" in ru_low:
        return sprite("ingot", palette_rgb or (196, 204, 214))
    if any(k in raw_low for k in ("_nugget", "nugget")) or "кусочек" in ru_low:
        return sprite("nugget", palette_rgb or (228, 198, 86))
    if any(k in raw_low for k in ("_dye",)) or "красител" in ru_low:
        return sprite("dust", color_rgb or _hash_pleasant_rgb(combined))
    if any(k in raw_low for k in ("_dust", "powder", "sugar", "gunpowder", "blaze_powder", "glowstone_dust")) or any(
        k in ru_low for k in ("пыль", "порох", "сахар")
    ):
        return sprite("dust", palette_rgb or _hash_pleasant_rgb(combined))
    if any(k in raw_low for k in ("_sword",)) or "меч" in ru_low:
        return sprite("sword", palette_rgb or (192, 200, 212))
    if any(k in raw_low for k in ("_pickaxe",)) or "кирк" in ru_low:
        return sprite("pickaxe", palette_rgb or (192, 200, 212))
    if any(k in raw_low for k in ("_axe",)) or "топор" in ru_low:
        return sprite("axe", palette_rgb or (192, 200, 212))
    if any(k in raw_low for k in ("_shovel",)) or "лопат" in ru_low:
        return sprite("shovel", palette_rgb or (192, 200, 212))
    if any(k in raw_low for k in ("_hoe",)) or "мотыг" in ru_low:
        return sprite("hoe", palette_rgb or (192, 200, 212))
    if any(k in raw_low for k in ("_helmet",)) or "шлем" in ru_low:
        return sprite("helmet", palette_rgb or (192, 200, 212))
    if any(k in raw_low for k in ("_chestplate",)) or "нагрудник" in ru_low:
        return sprite("chestplate", palette_rgb or (192, 200, 212))
    if any(k in raw_low for k in ("_leggings",)) or "понож" in ru_low:
        return sprite("leggings", palette_rgb or (192, 200, 212))
    if any(k in raw_low for k in ("_boots",)) or "ботинк" in ru_low:
        return sprite("boots", palette_rgb or (192, 200, 212))
    if any(k in raw_low for k in ("_rod", "bone", "stick")) or any(k in ru_low for k in ("стержен", "кость", "палк")):
        return sprite("rod", palette_rgb or (172, 128, 72))
    if "bucket" in raw_low or "ведр" in ru_low:
        return sprite("bucket", palette_rgb or (196, 204, 214))
    if any(k in raw_low for k in ("potion", "bottle", "elixir")) or any(k in ru_low for k in ("зель", "бутылоч", "пузыр")):
        return sprite("bottle", color_rgb or (208, 76, 148))
    if "arrow" in raw_low or "стрел" in ru_low:
        return sprite("arrow", palette_rgb or (156, 162, 172))
    if "bow" in raw_tokens or "crossbow" in raw_tokens or re.search(r"(?:^|\s)лук(?:\s|$)", ru_low) or "арбалет" in ru_low:
        return sprite("bow", (162, 114, 62))
    if "shield" in raw_low or "щит" in ru_low:
        return sprite("shield", wood_pair[0] if wood_pair else (168, 124, 72))
    if "book" in raw_low or "книг" in ru_low:
        return base_sprites["book"]
    if any(k in raw_low for k in ("paper", "map")) or any(k in ru_low for k in ("бумаг", "карт")):
        return base_sprites["paper"]
    if "feather" in raw_tokens or re.search(r"(?:^|\s)перо(?:\s|$)", ru_low):
        return base_sprites["feather"]
    if "string" in raw_tokens or "нитк" in ru_low:
        return base_sprites["string"]
    if "leather" in raw_low or "hide" in raw_tokens or "кож" in ru_low or "шкур" in ru_low:
        return base_sprites["leather"]
    if "flint" in raw_tokens or "кремен" in ru_low or "кремн" in ru_low:
        return base_sprites["flint"]
    if any(k in raw_low for k in ("seed", "seeds")) or "семен" in ru_low or "семя" in ru_low:
        return sprite("seeds", color_rgb or (132, 178, 76))
    if "wheat" in raw_tokens or "пшениц" in ru_low:
        return base_sprites["wheat"]
    if "sugar_cane" in raw_low or ("bamboo" in raw_tokens and "planks" not in raw_tokens) or "тростник" in ru_low:
        return base_sprites["sugar_cane"]
    if "bread" in raw_tokens or "хлеб" in ru_low:
        return sprite("bread", (214, 158, 72))
    if any(k in raw_low for k in ("apple", "berry", "berries", "carrot", "potato", "beetroot", "melon", "cookie", "egg", "meat", "beef", "pork", "chicken", "fish", "cod", "salmon")) or any(
        k in ru_low for k in ("яблок", "ягод", "морков", "картоф", "свекл", "печен", "яйц", "мяс", "рыб", "говяд", "свин", "курятин", "треск", "лосос")
    ):
        return sprite("food_round", color_rgb or palette_rgb or (208, 66, 56))
    if any(k in raw_low for k in ("_door",)) or "двер" in ru_low:
        return sprite("door", palette_rgb or (176, 134, 78))
    if any(k in raw_low for k in ("_sign",)) or "табличк" in ru_low:
        return sprite("sign", wood_pair[0] if wood_pair else (176, 134, 78))
    if any(k in raw_low for k in ("flower", "tulip", "poppy", "dandelion", "orchid", "allium", "daisy", "cornflower", "lily", "sapling")) or any(
        k in ru_low for k in ("цвет", "тюльпан", "одуванчик", "орхиде", "ромашк", "ландыш", "васил", "сажен")
    ) or re.search(r"(?:^|\s)мак(?:\s|$)", ru_low):
        flower_color = color_rgb
        if flower_color is None:
            if "poppy" in raw_low or re.search(r"(?:^|\s)мак(?:\s|$)", ru_low):
                flower_color = (212, 48, 48)
            elif "dandelion" in raw_low or "одуванчик" in ru_low:
                flower_color = (242, 212, 56)
            elif "cornflower" in raw_low or "васил" in ru_low:
                flower_color = (72, 118, 224)
            elif "orchid" in raw_low or "орхид" in ru_low:
                flower_color = (76, 186, 226)
            elif "allium" in raw_low:
                flower_color = (188, 108, 218)
            elif "lily" in raw_low or "ландыш" in ru_low or "daisy" in raw_low or "ромашк" in ru_low:
                flower_color = (240, 242, 244)
            else:
                flower_color = _hash_pleasant_rgb(combined)
        return sprite("flower", flower_color)
    if any(k in raw_low for k in ("diamond", "emerald", "amethyst", "shard", "crystal", "quartz", "prismarine_shard", "nether_star", "gem")) or any(
        k in ru_low for k in ("алмаз", "изумруд", "аметист", "оскол", "кристалл", "кварц", "звезд")
    ):
        return sprite("diamond", palette_rgb or _hash_pleasant_rgb(combined))
    if any(k in raw_low for k in ("pearl", "slime_ball", "fire_charge", "magma_cream", "ender_eye", "snowball")) or any(
        k in ru_low for k in ("жемчуг", "сгуст", "слиз", "огнен заряд", "снежок")
    ) or re.search(r"(?:^|\s)(?:шар|око)(?:\s|$)", ru_low):
        return sprite("orb", palette_rgb or _hash_pleasant_rgb(combined))

    # 5. Остальные категории блоков (3D изометрические кубы)
    if any(k in combined for k in ("_log", "_stem", "_wood", "_hyphae", " log", " stem")) or any(
        k in ru_low for k in ("бревн", "брёвн", "древесин", "стебл", "гиф")
    ):
        wood_col, bark_col = wood_pair or ((182, 140, 84), (104, 76, 48))
        if "stripped" in combined or "обтес" in ru_low or "обтёс" in ru_low:
            bark_col = _clamp_color(wood_col, 0.90)
        return _render_iso_cube(
            _tex_log_top(wood_col, bark_col, seed_val),
            _tex_log_side(bark_col, seed_val + 1),
            _tex_log_side(bark_col, seed_val + 2),
            size=size,
        )

    if any(k in combined for k in ("_planks", "planks")) or "доск" in ru_low:
        wood_col = wood_pair[0] if wood_pair else (182, 140, 84)
        tex = _tex_planks(wood_col, seed_val)
        return _render_iso_cube(tex, tex, tex, size=size)

    if any(k in combined for k in ("_slab", " slab")) or "плит" in ru_low:
        rgb = wood_pair[0] if wood_pair else (mat_rgb or color_rgb or (156, 160, 166))
        tex = _tex_planks(rgb, seed_val) if wood_pair else _tex_cobble(rgb, seed_val)
        return _render_iso_cube(tex, tex, tex, size=size, height_ratio=0.52)

    if any(k in combined for k in ("_leaves", "leaves")) or "листв" in ru_low:
        rgb = color_rgb or (92, 152, 58)
        if "cherry" in combined or "вишн" in ru_low:
            rgb = (232, 164, 186)
        elif "spruce" in combined or "елов" in ru_low:
            rgb = (68, 108, 66)
        elif "birch" in combined or "берез" in ru_low or "берёз" in ru_low:
            rgb = (122, 168, 72)
        tex = _tex_leaves(rgb, seed_val)
        return _render_iso_cube(tex, tex, tex, size=size)

    if any(k in combined for k in ("glass", "pane")) or "стекл" in ru_low:
        tex = _tex_glass(color_rgb or (208, 232, 242))
        return _render_iso_cube(tex, tex, tex, size=size, height_ratio=0.88 if "pane" in combined else 1.0)

    if any(k in combined for k in ("_wool", "wool", "_carpet", "carpet")) or any(
        k in ru_low for k in ("шерст", "ковер", "ковёр")
    ):
        tex = _tex_wool(color_rgb or (236, 236, 232), seed_val)
        is_carpet = "carpet" in combined or "ковер" in ru_low or "ковёр" in ru_low
        return _render_iso_cube(tex, tex, tex, size=size, height_ratio=0.28 if is_carpet else 1.0)

    if any(k in raw_low for k in ("_ore",)) or "руд" in ru_low:
        stone_rgb = (78, 82, 92) if ("deepslate" in raw_low or "глубин" in ru_low) else (130, 134, 140)
        gem_rgb = mat_rgb or _hash_pleasant_rgb(combined)
        tex = _tex_ore(stone_rgb, gem_rgb, seed_val)
        return _render_iso_cube(tex, tex, tex, size=size)

    if any(k in raw_low for k in ("bricks", "_brick")) or "кирпич" in ru_low:
        tex = _tex_bricks(mat_rgb or color_rgb or (168, 86, 68), seed_val)
        return _render_iso_cube(tex, tex, tex, size=size)

    if any(k in raw_low for k in ("_block",)) and mat_rgb:
        tex = _tex_metal_block(mat_rgb)
        return _render_iso_cube(tex, tex, tex, size=size)

    if "concrete" in raw_low or "terracotta" in raw_low or any(k in ru_low for k in ("бетон", "терракот", "керамик")):
        rgb = color_rgb or mat_rgb or (162, 104, 82)
        tex = _tex_noisy(rgb, spread=12 if "powder" in raw_low else 6, seed_val=seed_val)
        return _render_iso_cube(tex, tex, tex, size=size)

    if "obsidian" in raw_low or "обсидиан" in ru_low:
        return base_sprites["obsidian"]

    if any(k in raw_low for k in ("cobblestone", "stone", "deepslate", "blackstone", "basalt", "granite", "diorite", "andesite", "tuff")) or any(
        k in ru_low for k in ("булыжн", "камен", "сланец", "базальт", "гранит", "диорит", "андезит", "туф")
    ):
        tex = _tex_cobble(mat_rgb or (130, 134, 140), seed_val)
        return _render_iso_cube(tex, tex, tex, size=size)

    # 5. Универсальный фолбэк: для любого неизвестного или нового предмета (включая 26.x+)
    # создаём аккуратный 3D-кубик приятного детерминированного оттенка.
    fallback_rgb = palette_rgb or _hash_pleasant_rgb(combined or "unknown")
    tex = _tex_noisy(fallback_rgb, spread=10, seed_val=seed_val)
    if mat_rgb or color_rgb or wood_pair:
        return _render_iso_cube(tex, tex, tex, size=size)
    return _render_sprite(_from_grid(_SHAPES["orb"], _make_swatch(fallback_rgb)), size=size)


class IconManager:
    """Кэширует готовые CTkImage/PIL.Image и опционально читает локальные PNG из icons/."""

    def __init__(self, user_icons_dir=None, size=ICON_SIZE):
        self.user_icons_dir = Path(user_icons_dir) if user_icons_dir else None
        self.size = size
        self._base_sprites = _build_exact_base_sprites(size) if HAS_PIL else {}
        self._pil_cache = {}
        self._ctk_cache = {}

    def _load_user_icon(self, raw_name, display_name):
        if not HAS_PIL or not self.user_icons_dir or not self.user_icons_dir.is_dir():
            return None
        candidates = []
        if raw_name:
            candidates.append(str(raw_name).strip().lower())
        if display_name:
            norm_ru = _norm(display_name).replace(" ", "_")
            candidates.append(norm_ru)
            candidates.append(str(display_name).strip().lower())
        for stem in candidates:
            if not stem or "/" in stem or "\\" in stem or ".." in stem:
                continue
            path = self.user_icons_dir / f"{stem}.png"
            if path.is_file():
                try:
                    img = Image.open(path).convert("RGBA")
                    return _render_sprite(img, size=self.size, pad=2)
                except OSError:
                    pass
        return None

    def get_pil_icon(self, display_name, raw_name=None):
        if not HAS_PIL:
            return None
        cache_key = (raw_name or "", display_name or "")
        if cache_key in self._pil_cache:
            return self._pil_cache[cache_key]

        img = self._load_user_icon(raw_name, display_name)
        if img is None:
            img = _render_procedural_icon(
                raw_name, display_name, self._base_sprites, size=self.size
            )
        self._pil_cache[cache_key] = img
        return img

    def get_ctk_icon(self, display_name, raw_name=None):
        if not HAS_PIL:
            return None
        cache_key = (raw_name or "", display_name or "")
        if cache_key in self._ctk_cache:
            return self._ctk_cache[cache_key]
        import customtkinter as ctk

        pil_img = self.get_pil_icon(display_name, raw_name)
        ctk_img = ctk.CTkImage(
            light_image=pil_img, dark_image=pil_img, size=(self.size, self.size)
        )
        self._ctk_cache[cache_key] = ctk_img
        return ctk_img
