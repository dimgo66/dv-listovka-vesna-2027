# -*- coding: utf-8 -*-
"""Build the Spring 2027 catalogue and web-optimised product artwork.

The source of truth for products is the audited spring price workbook and the
untouched image files extracted from it. Prices are stored separately and are
not written into the public catalogue (the NY 2027 site shows no prices either).

Run with the bundled Python from the project root:
    python scripts/prepare_catalog.py

Requirements: openpyxl, Pillow (both included in the bundled runtime).
"""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict, deque
from pathlib import Path

import openpyxl
from PIL import Image, ImageFilter


ROOT = Path(__file__).resolve().parent.parent
WORKBOOK = ROOT / "research" / "price-source.xlsx"
RAW_IMAGES = ROOT / "source-images"
QUALITY_REPORT = RAW_IMAGES / "_audit" / "quality-report.csv"
ROW_META = ROOT / "scripts" / "spring2027_rows.json"
ROW_NAMES = ROOT / "scripts" / "spring2027_names.json"
OUT_IMAGES = ROOT / "images" / "products"
OUT_JSON = ROOT / "src" / "data" / "catalog.json"
OUT_PRICES = ROOT / "research" / "catalog-prices.json"
OUT_IMAGE_MAP = ROOT / "research" / "image-map.json"
UPDATES = ROOT / "scripts" / "image-updates.json"

GRID_W, GRID_H = 420, 500
ZOOM_W, ZOOM_H = 1000, 1180
BG_TOLERANCE = 38
FEATHER = 1.1


# The navigation mirrors the working NY 2027 catalogue: nine visible groups,
# each with compact subgroups where the price list changes its section.
GROUPS = [
    (
        "konfety",
        "Шоколадные конфеты",
        [("assorti", None, [33, 34, 35, 36, 37, 38])],
    ),
    (
        "shokolad",
        "Шоколад",
        [
            ("otkrytka", "С подарочной открыткой", list(range(4, 15))),
            ("vesna", "Весенняя коллекция", [16]),
            ("g40", "Шоколад 40 г", [18]),
            ("magnit", "С подарочным магнитом", list(range(20, 30))),
            ("rossiya", "Коллекция «Россия»", [31]),
        ],
    ),
    (
        "marmelad",
        "Мармелад",
        [
            ("carton", "В картонной упаковке", list(range(40, 53))),
            ("glass", "В стекле 285 г", list(range(54, 60))),
        ],
    ),
    (
        "chay-steklo",
        "Чай в стекле",
        [
            ("50g", "50 г", list(range(66, 74))),
            ("125g", "125 г", [75, 76, 78] + list(range(79, 87))),
            ("320g", "320 г", [88, 89]),
        ],
    ),
    (
        "chay-soft",
        "Чай в мягкой упаковке",
        [("soft", None, [62, 63, 64])],
    ),
    (
        "samovary",
        "Чай в самоварах",
        [("samovary", None, list(range(102, 113)))],
    ),
    (
        "chay-karton",
        "Чай в картоне",
        [
            ("present", "Golden Present и Elite Present", list(range(94, 101))),
            ("packs", "Картонные пачки", [129]),
        ],
    ),
    (
        "chay-tubes",
        "Чай в тубах и банках",
        [
            ("tubes", "Треугольные тубы", [114, 115, 116]),
            ("kids", "Коллекция «Дети»", [118]),
        ],
    ),
    (
        "podarki",
        "Шкатулки и подарки",
        [
            ("caskets", "Шкатулки с магнитом", list(range(120, 124))),
            ("vintage", "Шкатулка «Vintage»", [125]),
            ("green", "Зелёный вязаный чай", [91, 92]),
            ("respect", "Подарочный набор RESPECT", [127]),
        ],
    ),
]


# Human editing of the price-list text. Everything here is a clean-up or a
# structured restatement of facts present in that row of the workbook.
COMPOSITION_OVERRIDES = {
    16: "Тёмный шоколад. Дизайны: «Верные друзья», «Рандеву», «Утро в Париже», «Мон Амур», «Счастья и удачи».",
    33: "Ассорти из 3 видов: нежная малина, шоколадный крем, арахис и карамель.",
    34: "Ассорти из 3 видов: абрикосовый десерт, хрустящая вафля, кокосовый крем.",
    35: "Шоколадные конфеты из тёмного шоколада с желейной начинкой «апельсин».",
    36: "Шоколадные конфеты из молочного шоколада с желейной начинкой «клубника».",
    37: "Шоколадные конфеты из белого шоколада с желейной начинкой «малина».",
    38: "Ассорти из 3 видов: «Клубника в шоколаде», «Малина в шоколаде», «Апельсин в шоколаде».",
    66: "Купаж чёрного цейлонского и индийского крупнолистового чая с добавлением лепестков василька, мальвы, лаванды, цветов апельсина, шалфея, кусочков и ягод малины; натуральный ароматизатор бергамота.",
    76: "Китайский зелёный крупнолистовой чай с добавлением кусочков ананаса, лепестков календулы и мальвы, листьев гинкго билоба; натуральные масла дыни и ванили.",
    86: "Чёрный цейлонский и индийский крупнолистовой чай с ягодами и кусочками ежевики, шиповника, клубники, лепестками розы, ягодами и листочками малины и вишни, грецким орехом; натуральный ароматизатор клубники, малины и ежевики.",
    102: "Чёрный чай с натуральными добавками.",
    103: "Чёрный чай с натуральными добавками.",
    104: "Чёрный чай с натуральными добавками.",
    105: "Чёрный чай с натуральными добавками.",
    106: "Чёрный чай с натуральными добавками.",
    107: "Чёрный чай с натуральными добавками.",
    108: "Чёрный и зелёный чай с натуральными добавками.",
    109: "Чёрный и зелёный чай с натуральными добавками.",
    110: "Чёрный и зелёный чай с натуральными добавками.",
    111: "Чёрный и зелёный чай с натуральными добавками.",
    112: "Чёрный чай с натуральными добавками.",
    114: "Цейлонский чёрный крупнолистовой байховый чай.",
    115: "Цейлонский чёрный крупнолистовой байховый чай.",
    116: "Цейлонский чёрный крупнолистовой байховый чай.",
    118: "Чёрный байховый цейлонский крупнолистовой чай с натуральными растительными добавками: лепестки розы и василька, ягоды клубники.",
    120: "Индийский и цейлонский чёрный крупнолистовой чай с добавлением лепестков розы и гибискуса, листочков и ягод клубники и ежевики; ароматизирован натуральным маслом клубники.",
    121: "Индийский и цейлонский чёрный крупнолистовой чай с добавлением лепестков розы и гибискуса, листочков и ягод клубники и ежевики; ароматизирован натуральным маслом клубники.",
    122: "Индийский и цейлонский чёрный крупнолистовой чай с добавлением лепестков розы и гибискуса, листочков и ягод клубники и ежевики; ароматизирован натуральным маслом клубники.",
    123: "Индийский и цейлонский чёрный крупнолистовой чай с добавлением лепестков розы и гибискуса, листочков и ягод клубники и ежевики; ароматизирован натуральным маслом клубники.",
    125: "Купаж цейлонского и индийского чёрного чая с добавлением кусочков корицы и кокоса; аромат натурального масла какао и ванили.",
    127: "Чёрный цейлонский крупнолистовой чай 100 г в жестяной банке и кружка.",
}

NO_COMPOSITION_ROWS = {
    18, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 31, 91, 92,
    *range(40, 60),
}

ELITE_TEA_97_100 = (
    "Чай чёрный цейлонский и индийский крупнолистовой, кусочки и ягоды ежевики, "
    "клюквы и чёрной смородины, лист брусники, чёрной смородины и малины, лепестки "
    "розы и мальвы, натуральный ароматизатор малины, черники и земляники."
)


def norm(value) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value).replace("\u00a0", " ")).strip()


def typographic(text: str) -> str:
    text = norm(text)
    text = re.sub(
        r'"\s*([^"]+?)\s*"',
        lambda m: "«" + re.sub(r"\s+([,.;:!?])", r"\1", m.group(1)) + "»",
        text,
    )
    text = text.replace("« ", "«").replace(" »", "»")
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"\s*\(\s*", " (", text)
    text = text.replace("( ", "(")
    text = re.sub(r"\s*\)", ")", text)
    text = text.replace(" ,", ",").replace(" ;", ";").replace(" :", ":")
    text = text.replace("можевельника", "можжевельника")
    text = text.replace("листьв", "листьев")
    text = text.replace("лепесков", "лепестков")
    text = text.replace("посолнечника", "подсолнечника")
    text = text.replace("лепествов", "лепестков")
    text = text.replace("индийско - цейлонского", "индийско-цейлонского")
    text = text.replace("папаи", "папайи")
    text = text.replace("сафлора, мальвы листа", "сафлора, лепестков мальвы, листьев")
    text = text.replace("черный", "чёрный").replace("Черный", "Чёрный")
    text = text.replace("черного", "чёрного").replace("черной", "чёрной").replace("черную", "чёрную")
    text = text.replace("зеленый", "зелёный").replace("Зеленый", "Зелёный")
    text = text.replace("зеленого", "зелёного").replace("зеленой", "зелёной")
    text = text.replace("темный", "тёмный").replace("Темный", "Тёмный")
    text = text.replace("желтой", "жёлтой").replace("Желтой", "Жёлтой")
    text = text.replace("сушеного", "сушёного")
    text = re.sub(r",(?=\S)", ", ", text)
    text = re.sub(r";(?=\S)", "; ", text)
    return text.strip(" ,;")


def raw_composition(row: int, raw: str) -> str:
    if row in COMPOSITION_OVERRIDES:
        return COMPOSITION_OVERRIDES[row]
    if row in NO_COMPOSITION_ROWS:
        return ""
    if 4 <= row <= 14:
        return "Молочный шоколад, набор ассорти из 3 дизайнов."
    if 94 <= row <= 96:
        return "Чёрный цейлонский крупнолистовой чай стандарт Super OPA."
    if 97 <= row <= 100:
        return ELITE_TEA_97_100

    text = typographic(raw)
    if 68 <= row <= 73 or 79 <= row <= 89:
        m = re.match(r"^.*?«[^»]+»\s*(.*)$", text)
        if m and m.group(1):
            text = m.group(1)
    elif 62 <= row <= 64 or row == 67 or row == 75 or row == 78 or row == 129:
        m = re.match(r"^[^«]*«[^»]+»\s*[—:-]?\s*(.*)$", text)
        if m and m.group(1):
            text = m.group(1)
    elif 120 <= row <= 123 or row == 125:
        m = re.match(r"^.*?\((.*)\)\s*$", text)
        if m:
            text = m.group(1)
    elif row == 127:
        text = re.sub(r"^.*?-\s*", "", text, count=1)
        text = re.sub(r"\(РАСПРОДАЖА\)", "", text, flags=re.I)
    text = text.strip(' "«»—:-')
    text = text.rstrip(")")
    text = text.strip()
    if len(text) >= 2:
        text = text[0].upper() + text[1:]
        if not text.endswith("."):
            text += "."
    return text


def clean_weight(value: str) -> str:
    text = norm(value).lower().rstrip(".")
    m = re.fullmatch(r"(\d+)\s*(?:гр|г|мл)", text)
    if m:
        unit = "мл" if "мл" in text else "г"
        return f"{m.group(1)} {unit}"
    return text


def variant_from_filename(filename: str) -> tuple[str | None, int]:
    m = re.search(r"дизайн\s*(\d+)", filename)
    if m:
        n = int(m.group(1))
        return f"Дизайн {n:02d}", n
    m = re.search(r"вариант\s*(\d+)", filename)
    if m:
        n = int(m.group(1))
        return f"Вариант {n:02d}", n
    m = re.search(r"вид\s*(\d+)\s*—\s*(.+?)(?:\s*\[|\.\w+$)", filename)
    if m:
        n = int(m.group(1))
        label = m.group(2).strip().lower()
        return f"Вид {n:02d} · {label}", n
    return None, 0


def border_colour(im: Image.Image) -> tuple[float, float, float]:
    w, h = im.size
    strip = max(2, min(w, h) // 60)
    px = im.load()
    samples = []
    for x in range(0, w, strip):
        for y in (0, 1, h - 2, h - 1):
            samples.append(px[x, y])
    for y in range(0, h, strip):
        for x in (0, 1, w - 2, w - 1):
            samples.append(px[x, y])
    r = sum(c[0] for c in samples) / len(samples)
    g = sum(c[1] for c in samples) / len(samples)
    b = sum(c[2] for c in samples) / len(samples)
    return r, g, b


def remove_outer_background(im: Image.Image) -> Image.Image:
    rgb = im.convert("RGB")
    w, h = rgb.size
    small = rgb.copy()
    small.thumbnail((900, 900))
    sw, sh = small.size
    bg = border_colour(small)
    data = list(small.getdata())

    def is_bg(p):
        return abs(p[0] - bg[0]) + abs(p[1] - bg[1]) + abs(p[2] - bg[2]) < BG_TOLERANCE

    seen = bytearray(sw * sh)
    queue: deque[int] = deque()
    for x in range(sw):
        for y in (0, sh - 1):
            i = y * sw + x
            if not seen[i] and is_bg(data[i]):
                seen[i] = 1
                queue.append(i)
    for y in range(sh):
        for x in (0, sw - 1):
            i = y * sw + x
            if not seen[i] and is_bg(data[i]):
                seen[i] = 1
                queue.append(i)
    while queue:
        i = queue.popleft()
        y, x = divmod(i, sw)
        if x > 0:
            j = i - 1
            if not seen[j] and is_bg(data[j]):
                seen[j] = 1
                queue.append(j)
        if x + 1 < sw:
            j = i + 1
            if not seen[j] and is_bg(data[j]):
                seen[j] = 1
                queue.append(j)
        if y > 0:
            j = i - sw
            if not seen[j] and is_bg(data[j]):
                seen[j] = 1
                queue.append(j)
        if y + 1 < sh:
            j = i + sw
            if not seen[j] and is_bg(data[j]):
                seen[j] = 1
                queue.append(j)

    # If almost nothing matched, the picture already has its own background.
    if sum(seen) < sw * sh * 0.008:
        return im
    alpha = Image.new("L", (sw, sh))
    alpha.putdata([0 if seen[i] else 255 for i in range(sw * sh)])
    alpha = alpha.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(FEATHER))
    alpha = alpha.resize((w, h), Image.LANCZOS)
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


def trim_transparent(im: Image.Image, pad_ratio: float = 0.018) -> Image.Image:
    bbox = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if not bbox:
        return im
    im = im.crop(bbox)
    pad = max(1, int(max(im.size) * pad_ratio))
    canvas = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    canvas.paste(im, (pad, pad), im)
    return canvas


def fit_box(im: Image.Image, box_w: int, box_h: int) -> Image.Image:
    if im.width <= box_w and im.height <= box_h:
        return im.copy()
    scale = min(box_w / im.width, box_h / im.height)
    return im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)


def prepare_picture(src: Path, slug: str) -> dict:
    im = Image.open(src)
    rgba = im.convert("RGBA")
    alpha_min, _ = rgba.getchannel("A").getextrema()
    if alpha_min > 250:
        rgba = remove_outer_background(rgba)
    rgba = trim_transparent(rgba)

    grid = fit_box(rgba, GRID_W, GRID_H)
    zoom = fit_box(rgba, ZOOM_W, ZOOM_H)
    grid_path = OUT_IMAGES / f"{slug}.webp"
    zoom_path = OUT_IMAGES / f"{slug}@2x.webp"
    grid.save(grid_path, "WEBP", quality=84, method=6)
    zoom.save(zoom_path, "WEBP", quality=90, method=6)
    return {
        "src": f"/images/products/{grid_path.name}",
        "src2x": f"/images/products/{zoom_path.name}",
        "w": grid.width,
        "h": grid.height,
        "w2x": zoom.width,
        "h2x": zoom.height,
        "source": src.name,
    }


def main():
    wb = openpyxl.load_workbook(WORKBOOK, data_only=True, read_only=True)
    ws = wb.active
    names = json.loads(ROW_NAMES.read_text(encoding="utf-8"))["ROW_NAMES"]
    meta = json.loads(ROW_META.read_text(encoding="utf-8"))
    updates = json.loads(UPDATES.read_text(encoding="utf-8"))["items"]

    report_rows = list(
        csv.DictReader(QUALITY_REPORT.open(encoding="utf-8-sig", newline=""), delimiter=";")
    )
    images_by_row: dict[int, list[dict]] = defaultdict(list)
    for rec in report_rows:
        if rec["Расположение"] != "корень images":
            continue
        images_by_row[int(rec["Строка_прайса"])].append(rec)

    OUT_IMAGES.mkdir(parents=True, exist_ok=True)
    for stale in OUT_IMAGES.glob("*.webp"):
        stale.unlink()

    prices = []
    image_map = []
    groups_out = []
    seen_rows = []
    all_skus = []
    total_cards = 0
    total_images = 0

    for gid, gtitle, sections in GROUPS:
        out_sections = []
        for sid, stitle, row_numbers in sections:
            items = []
            for row in row_numbers:
                key = str(row)
                if key not in meta or key not in names:
                    raise ValueError(f"Нет метаданных для строки {row}")
                if row in seen_rows:
                    raise ValueError(f"Строка {row} включена в каталог дважды")
                seen_rows.append(row)
                recs = images_by_row.get(row, [])
                if not recs:
                    raise ValueError(f"Нет изображения для строки {row}")
                recs.sort(key=lambda r: (variant_from_filename(r["Файл"])[1], r["Исходный_BLIP"]))

                raw_name = norm(ws.cell(row, 4).value)
                sku = norm(ws.cell(row, 2).value)
                barcode = norm(ws.cell(row, 1).value)
                pack = norm(ws.cell(row, 5).value).lower()
                weight = clean_weight(ws.cell(row, 6).value)
                pcs = ws.cell(row, 7).value
                price_piece = ws.cell(row, 8).value
                price_box = ws.cell(row, 9).value
                title = names[key].replace("С днем Рождения!", "С днём рождения!")
                title = title.replace("Чай «Веселого настроения»", "Чай «Весёлого настроения»")
                title = (
                    title.replace("черный", "чёрный").replace("Черный", "Чёрный")
                    .replace("зеленый", "зелёный").replace("Зеленый", "Зелёный")
                    .replace("желтый", "жёлтый").replace("Желтый", "Жёлтый")
                )
                title = re.sub(r"№\s*(\d)", r"№ \1", title)
                if sku == "LITE-QRHLZ5":
                    title = "Подарочный набор «Юй Лун Тао», 5 ячеек"
                    weight = "50 г · 5 ячеек"
                elif sku == "LITE-QRHLZ6":
                    title = "Подарочный набор «Юй Лун Тао», 6 ячеек"
                    weight = "60 г · 6 ячеек"

                composition = raw_composition(row, raw_name)
                all_skus.append(sku)
                prices.append({
                    "row": row,
                    "sku": sku,
                    "barcode": barcode,
                    "name": raw_name,
                    "pack": pack,
                    "weight": norm(ws.cell(row, 6).value),
                    "pcsPerBox": pcs,
                    "pricePerPiece": price_piece,
                    "pricePerBox": price_box,
                })

                pictures = []
                picture_map = []
                for n, rec in enumerate(recs, 1):
                    has_variants = len(recs) > 1
                    suffix = f"-{n:02d}" if has_variants else ""
                    slug = f"{sku}{suffix}"
                    update = updates.get(slug)
                    if update:
                        src = RAW_IMAGES / update["file"]
                        used_source = update["file"]
                    else:
                        src = RAW_IMAGES / rec["Файл"]
                        used_source = rec["Файл"]
                    pic = prepare_picture(src, slug)
                    if update:
                        # A changed file keeps its canonical path, so add a short
                        # content version to make browsers request the new image
                        # instead of showing a cached old thumbnail.
                        version = update["sha256"][:10]
                        pic["src"] = f"{pic['src']}?v={version}"
                        pic["src2x"] = f"{pic['src2x']}?v={version}"
                    pictures.append({**pic, "source": used_source})
                    picture_map.append({
                        "source": used_source,
                        "src": pic["src"],
                        "src2x": pic["src2x"],
                    })
                    total_images += 1
                item = {
                    "id": sku.lower(),
                    "row": row,
                    "sku": sku,
                    "barcode": barcode,
                    "title": title,
                    "composition": composition,
                    "weight": weight,
                    "pack": pack,
                    "pcsPerBox": pcs,
                    "sale": "распродажа" in raw_name.lower() or row == 127,
                    "images": pictures,
                }
                items.append(item)
                image_map.append({
                    "id": item["id"],
                    "row": row,
                    "sku": sku,
                    "title": title,
                    "images": picture_map,
                })
                total_cards += 1
            out_sections.append({"id": sid, "title": stitle, "items": items})
        groups_out.append({"id": gid, "title": gtitle, "sections": out_sections})

    expected_rows = set(range(4, 130)) - {
        15, 17, 19, 30, 32, 39, 53, 60, 61, 65, 74, 77, 87, 90, 93, 101, 113, 117, 119, 124, 126, 128,
    }
    missing = sorted(expected_rows - set(seen_rows))
    if missing:
        raise ValueError(f"В каталоге не использованы строки прайса: {missing}")

    catalog = {
        "meta": {
            "title": "Dolche Vita · Весенняя коллекция 2027",
            "season": "Весна 2027",
            "source": "Копия Прайс DV КП ВЕСНА 2027  (4).xls",
            "totalCards": total_cards,
            "totalSkus": len(set(all_skus)),
            "totalImages": total_images,
            "groups": len(groups_out),
        },
        "groups": groups_out,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    OUT_PRICES.write_text(json.dumps(prices, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    OUT_IMAGE_MAP.write_text(json.dumps(image_map, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    by_group = [(g["title"], sum(len(s["items"]) for s in g["sections"])) for g in groups_out]
    print(f"Каталог: карточек — {total_cards}, артикулов — {len(set(all_skus))}, "
          f"изображений — {total_images}, групп — {len(groups_out)}")
    for name, count in by_group:
        print(f"  {name}: {count}")
    print(f"WebP: {len(list(OUT_IMAGES.glob('*.webp')))} файлов, "
          f"{sum(p.stat().st_size for p in OUT_IMAGES.glob('*.webp')) / 1024 / 1024:.1f} МБ")
    print(f"JSON: {OUT_JSON}")


if __name__ == "__main__":
    main()
