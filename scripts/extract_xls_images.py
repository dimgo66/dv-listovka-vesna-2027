# -*- coding: utf-8 -*-
"""Extract the original raster images from the Dolche Vita Spring-2027 price list.

The legacy .xls stores the original JPEG/PNG bytes in OfficeArt BSE records
inside the OLE «Workbook» stream.  This script reads those bytes directly:
no screen capture, resampling, format conversion, colour conversion, or
re-compression is performed.

Usage (from the project root):
    python scripts/extract_xls_images.py

Requirements: olefile, Pillow, numpy (for the QA report only).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
import olefile
from PIL import Image


PROJECT = Path(__file__).resolve().parent.parent
SOURCE = PROJECT / "Копия Прайс DV КП ВЕСНА 2027  (4).xls"
IMAGES = PROJECT / "source-images"
AUDIT = IMAGES / "_audit"
ROW_METADATA = Path(__file__).resolve().parent / "spring2027_rows.json"

EXPECTED_SHA256 = "ac1bc11c2f1fb2a31f7e467222e51b54bff64b99af3d62e863ccfeb08e08ddba"
EXPECTED_SOURCE_SIZE = 15495168
EXPECTED_BLIPS = 154
EXPECTED_PRODUCT_FILES = 143
EXPECTED_POSITIONED_PICTURES = 146
EXPECTED_HIDDEN = 9

# OfficeArt BSE indexes, zero-based.  145 of the 154 stored images are used in
# the current worksheet layout.  The remaining nine are obsolete/covered or
# placed far outside the catalogue and are kept separately.
HEADER_ORIG = 2       # wide Dolce Vita header, Excel row 1
STRAY_ORIG = 20       # unidentifiable tiny fragment anchored at Excel row 1367
HIDDEN_ORIGS = (3, 4, 5, 6, 7, 8, 79, 80, 81)

# Primary price-list row for each of the 145 positioned originals.  Row 77 is
# the same embedded picture as row 76 and is intentionally stored once.
ROW_BY_ORIG = {
    0: 29, 1: 28, 2: 1, 9: 23, 10: 26, 11: 27, 12: 31, 13: 4, 14: 4, 15: 4,
    16: 14, 17: 14, 18: 14, 19: 102, 20: 1367, 21: 79, 22: 80, 23: 106,
    24: 62, 25: 64, 26: 7, 27: 7, 28: 7, 29: 9, 30: 9, 31: 9, 32: 13, 33: 13,
    34: 13, 35: 11, 36: 11, 37: 11, 38: 12, 39: 12, 40: 12, 41: 10, 42: 10,
    43: 10, 44: 24, 45: 25, 46: 40, 47: 41, 48: 43, 49: 42, 50: 44, 51: 54,
    52: 55, 53: 56, 54: 57, 55: 59, 56: 58, 57: 63, 58: 68, 59: 71, 60: 72,
    61: 73, 62: 66, 63: 83, 64: 84, 65: 85, 66: 86, 67: 88, 68: 89, 69: 103,
    70: 104, 71: 105, 72: 112, 73: 109, 74: 111, 75: 110, 76: 108, 77: 107,
    78: 127, 82: 115, 83: 114, 84: 116, 85: 129, 86: 118, 87: 125, 88: 120,
    89: 121, 90: 120, 91: 122, 92: 8, 93: 8, 94: 8, 95: 5, 96: 5, 97: 5,
    98: 120, 99: 120, 100: 121, 101: 121, 102: 121, 103: 122, 104: 122,
    105: 122, 106: 123, 107: 123, 108: 123, 109: 123, 110: 45, 111: 46,
    112: 47, 113: 48, 114: 16, 115: 16, 116: 16, 117: 16, 118: 16, 119: 6,
    120: 6, 121: 6, 122: 22, 123: 21, 124: 20, 125: 18, 126: 33, 127: 34,
    128: 66, 129: 69, 130: 70, 131: 81, 132: 82, 133: 35, 134: 36, 135: 37,
    136: 38, 137: 91, 138: 92, 139: 94, 140: 95, 141: 96, 142: 97, 143: 98,
    144: 99, 145: 100, 146: 67, 147: 50, 148: 49, 149: 51, 150: 52, 151: 75,
    152: 76, 153: 78,
}
DUPLICATE_PLACEMENT_ROWS = {152: (76, 77)}

# A concise, human-readable product title for every illustrated price-row.
# Weight, article and multi-image suffix are appended by the script.
ROW_NAMES = {
    4: "«Поздравляю!» — молочный шоколад, ассорти из 3 дизайнов",
    5: "«Для самой прекрасной!» — молочный шоколад, ассорти из 3 дизайнов",
    6: "«Для самой дорогой!» — молочный шоколад, ассорти из 3 дизайнов",
    7: "«Настоящему мужчине» — молочный шоколад, ассорти из 3 дизайнов",
    8: "«С днем Рождения!» — молочный шоколад, ассорти из 3 дизайнов",
    9: "«Исполнения желаний!» — молочный шоколад, ассорти из 3 дизайнов",
    10: "«Желаю море всего!» — молочный шоколад, ассорти из 3 дизайнов",
    11: "«Ярких моментов и приключений!» — молочный шоколад, ассорти из 3 дизайнов",
    12: "«Душевного тепла и уюта!» — молочный шоколад, ассорти из 3 дизайнов",
    13: "«Благодарю!» — молочный шоколад, ассорти из 3 дизайнов",
    14: "«Пусть все будет в шоколаде!» — молочный шоколад, ассорти из 3 дизайнов",
    16: "Ассорти «Весенняя коллекция» — шоколад, 5 дизайнов",
    18: "«Счастья и Удачи» — шоколад молочный",
    20: "«Нежность» — шоколад молочный",
    21: "«Наслаждение» — шоколад молочный",
    22: "«Сладкие грезы» — шоколад молочный",
    23: "«Богема» — шоколад молочный",
    24: "«История любви» — шоколад молочный",
    25: "«Небо Венеции» — шоколад молочный",
    26: "«Рандеву» — шоколад молочный",
    27: "«Утро в Париже» — шоколад молочный",
    28: "«Счастья, здоровья, удачи» — шоколад молочный",
    29: "«Счастья и Удачи» — шоколад молочный",
    31: "«Россия» — шоколад молочный",
    33: "Шоколадные конфеты «Нежная малина, Шоколадный крем, Арахис и Карамель» — ассорти",
    34: "Шоколадные конфеты «Абрикосовый десерт, Хрустящая вафля, Кокосовый крем» — ассорти",
    35: "№1 «Удачи во всём!» — конфеты «Апельсин в шоколаде»",
    36: "№2 «Поздравляю!» — конфеты «Клубника в шоколаде»",
    37: "№3 «От всего сердца, от всей души!» — конфеты «Малина в шоколаде»",
    38: "№4 «Счастье ждёт тебя!» — шоколадные конфеты, ассорти",
    40: "Мармелад малиновый «Счастья, здоровья, удачи»",
    41: "Мармелад малиновый «Поздравляю»",
    42: "Мармелад малиновый «Сладкие грезы»",
    43: "Мармелад малиновый «Волшебное путешествие»",
    44: "Мармелад малиновый «Римские каникулы»",
    45: "Мармелад лимонный на агар-агаре «Желаю счастья вам»",
    46: "Мармелад манго-маракуйя на агар-агаре «Сладкие грезы»",
    47: "Мармелад грушевый на агар-агаре «Мечты сбываются»",
    48: "Мармелад малиновый на агар-агаре «Лучший подарок»",
    49: "Мармелад лимонный на агар-агаре «Для самой дорогой»",
    50: "Мармелад малиновый на агар-агаре «Поздравляю»",
    51: "Мармелад грушевый на агар-агаре «Удачи во всём»",
    52: "Мармелад манго-маракуйя на агар-агаре «Настоящему мужчине»",
    54: "Мармелад грушевый, баночный",
    55: "Мармелад малиновый, баночный",
    56: "Мармелад лесные ягоды, баночный",
    57: "Мармелад клубничный, баночный",
    58: "Мармелад лимон-фейхоа, баночный",
    59: "Мармелад слива Бахчисарая, баночный",
    62: "Чай «Цветок 1002 ночи» — черный и зеленый, крупнолистовой",
    63: "Чай «Черника с малиной» — черный цейлонский, крупнолистовой",
    64: "Чай «Екатерина Великая» — черный индийский и цейлонский, крупнолистовой",
    66: "Чай «Веселого настроения» — черный, крупнолистовой",
    67: "Чай «Рандеву» — черный, крупнолистовой",
    68: "Чай элитный «Дорогой Любимой Единственной»",
    69: "Чай элитный «От всего сердца, от всей души»",
    70: "Чай элитный «Поздравляю!»",
    71: "Чай элитный «Желаю счастья!»",
    72: "Чай элитный «Пусть сбываются мечты»",
    73: "Чай элитный «Счастья и радости»",
    75: "Чай «Роза Венеции» — черный, листовой",
    76: "Чай «Римские каникулы» — зеленый, листовой",
    77: "Чай «Римские каникулы» — зеленый, листовой",
    78: "Чай «Сицилийское печенье» — черный, листовой",
    79: "Чай «Радостной жизни» — черный, крупнолистовой",
    80: "Чай «Исполнения желаний» — черный и зеленый, крупнолистовой",
    81: "Чай «Желаю Счастья Вам»",
    82: "Чай «От всего сердца» — черный и зеленый, крупнолистовой",
    83: "Чай «Счастья и Удачи» — черный и зеленый, крупнолистовой",
    84: "Чай «Аристократический» — черный и зеленый, крупнолистовой",
    85: "Чай «Счастье мое» — черный цейлонский, крупнолистовой",
    86: "Чай «Поздравляю!» — черный цейлонский и индийский, крупнолистовой",
    88: "Чай «Успешной жизни» — черный цейлонский и индийский",
    89: "Чай «Волшебный Эликсир» — черный цейлонский и китайский",
    91: "Подарочный набор «Юй Лун Тао»",
    92: "Подарочный набор «Юй Лун Тао»",
    94: "Исполнения желаний, №1 — чай в картоне Golden Present, ассорти из 3 дизайнов",
    95: "Поздравляю!, №2 — чай в картоне Golden Present, ассорти из 3 дизайнов",
    96: "Настоящему мужчине, №3 — чай в картоне Golden Present, ассорти из 3 дизайнов",
    97: "Благодарю!, №6 — чай в картоне Elite Present, ассорти из 3 дизайнов",
    98: "Для самой прекрасной!, №7 — чай в картоне Elite Present, ассорти из 3 дизайнов",
    99: "Счастье ждет тебя!, №8 — чай в картоне Elite Present, ассорти из 3 дизайнов",
    100: "Душевного тепла и уюта!, №9 — чай в картоне Elite Present, ассорти из 3 дизайнов",
    102: "Самовар «Цветы любви» — черный чай",
    103: "Самовар «Волшебный» — черный чай",
    104: "Самовар «Бордо» — черный чай",
    105: "Самовар «Жар-птица» — черный чай",
    106: "Самовар «С праздником» — черный чай",
    107: "Самовар «Весенний цветок» — черный чай",
    108: "Самовар «Золотой» — черный и зеленый чай",
    109: "Самовар «Черный» — черный и зеленый чай",
    110: "Самовар «Черный №1» — черный и зеленый чай",
    111: "Самовар «Красный» — черный и зеленый чай",
    112: "Самовар «Аристократ» — черный чай",
    114: "Чай «Для самой дорогой» — треугольник, черный цейлонский",
    115: "Чай «Для самой красивой» — треугольник, черный цейлонский",
    116: "Чай «Для самой любимой» — треугольник, черный цейлонский",
    118: "Чай «Морячка» — черный цейлонский, крупнолистовой",
    120: "Подарочная шкатулка с магнитом «Поздравляю!» — чай черный",
    121: "Подарочная шкатулка с магнитом «Для Тебя!» — чай черный",
    122: "Подарочная шкатулка с магнитом «С Праздником!» — чай черный",
    123: "Подарочная шкатулка с магнитом «Дорогой, Любимой, Единственной!» — чай черный",
    125: "DV «Каппучино Леди» — чай черный с корицей и кокосом",
    127: "Чайный набор в сумке «RESPECT» — черный чай, кружка",
    129: "Чай «Мечты сбываются» — черный и зеленый, картонная пачка",
}

# Left-to-right, then top-to-bottom as seen in the workbook.  For rows 4–14,
# 16 and 120–123 these are separate designs/variants of one price-list item.
VARIANT_ORDER = {
    4: (15, 13, 14),
    5: (95, 96, 97),
    6: (119, 120, 121),
    7: (26, 28, 27),
    8: (92, 94, 93),
    9: (31, 30, 29),
    10: (41, 42, 43),
    11: (36, 37, 35),
    12: (40, 39, 38),
    13: (32, 34, 33),
    14: (16, 17, 18),
    16: (114, 115, 116, 117, 118),
    66: (62, 128),
    120: (88, 98, 90, 99),
    121: (89, 100, 101, 102),
    122: (91, 103, 104, 105),
    123: (106, 107, 108, 109),
}

WEIGHT_ALREADY_IN_TITLE = {91, 92}
EXTRA_TITLE_DETAIL = {91: "50 г, 5 ячеек", 92: "60 г, 6 ячеек"}
VIP_VIEW_LABELS = {62: "вид 01 — банка", 128: "вид 02 — крышка"}
INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_biff_records(stream: bytes):
    records = []
    p = 0
    while p + 4 <= len(stream):
        sid, size = struct.unpack_from("<HH", stream, p)
        if p + 4 + size > len(stream):
            raise ValueError(f"Truncated BIFF record at {p}")
        records.append((p, sid, size))
        p += 4 + size
    if p != len(stream):
        raise ValueError("BIFF stream was not consumed exactly")
    return records


def record_header(blob: bytes, offset: int):
    ver_inst, rec_type, rec_len = struct.unpack_from("<HHI", blob, offset)
    return ver_inst & 0xF, ver_inst >> 4, rec_type, rec_len


def extract_original_blips(source: Path):
    with olefile.OleFileIO(str(source)) as ole:
        workbook = ole.openstream("Workbook").read()
    records = parse_biff_records(workbook)

    # The drawing-group is split into a long run of MSODRAWINGGROUP (0x00EB)
    # and CONTINUE (0x003C) records.
    group_start = next(i for i, (_, sid, _) in enumerate(records) if sid == 0x00EB)
    parts = []
    for pos, sid, size in records[group_start:]:
        if sid not in (0x00EB, 0x003C):
            break
        parts.append(workbook[pos + 4:pos + 4 + size])
    group = b"".join(parts)
    ver, inst, typ, declared = record_header(group, 0)
    assert (ver, typ, declared + 8) == (0xF, 0xF000, len(group))

    # Find OfficeArtBStoreContainer.
    bstore = None
    q = 8
    while q < 8 + declared:
        ver, inst, typ, size = record_header(group, q)
        if typ == 0xF001:
            bstore = (q + 8, q + 8 + size)
            break
        q += 8 + size
    if bstore is None:
        raise ValueError("OfficeArtBStoreContainer not found")

    blips = []
    c, end = bstore
    while c < end:
        ver, inst, typ, size = record_header(group, c)
        if typ != 0xF007:
            raise ValueError(f"Expected BSE at {c}, got {typ:#x}")
        payload = group[c + 8:c + 8 + size]
        name_len = payload[33]
        blip_offset = c + 8 + 36 + name_len
        bv, bi, bt, blen = record_header(group, blip_offset)
        bpayload = group[blip_offset + 8:blip_offset + 8 + blen]
        if bt == 0xF01E:
            marker, ext = b"\x89PNG\r\n\x1a\n", "png"
        elif bt == 0xF01D:
            marker, ext = b"\xff\xd8\xff", "jpg"
        else:
            raise ValueError(f"Unexpected BLIP type {bt:#x}")
        data_offset = bpayload.index(marker)
        data = bpayload[data_offset:]
        if ext == "jpg":
            assert data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9")
        else:
            assert data.startswith(marker) and data.endswith(b"IEND\xaeB`\x82")
        blips.append({"orig": len(blips), "ext": ext, "data": data})
        c += 8 + size
    if c != end:
        raise ValueError("BSE container did not end on a record boundary")
    return blips


def normalise_picture(blip):
    """Decode for QA; keep the original byte stream completely untouched."""
    data = blip["data"]
    im = Image.open(io.BytesIO(data))
    fmt = im.format
    im.verify()                         # structural check
    im = Image.open(io.BytesIO(data))   # fresh object after verify()
    im.load()                           # full pixel decode
    w, h = im.size
    if (blip["ext"] == "png" and fmt != "PNG") or (blip["ext"] == "jpg" and fmt != "JPEG"):
        raise ValueError(f"Container/decoder format mismatch for {blip['orig']}")

    rgba = im.convert("RGBA")
    alpha = rgba.getchannel("A")
    amin, amax = alpha.getextrema()
    transparent = amin < 255
    if transparent:
        bb = alpha.point(lambda x: 255 if x > 16 else 0).getbbox()
        bbox_basis = "alpha"
    else:
        rgb = im.convert("RGB")
        arr = np.asarray(rgb)
        # The supplier's packshots on an opaque background use white/near-white.
        # Ignore only the empty margin; this does not change the saved picture.
        mask = arr.min(axis=2) < 238
        yy, xx = np.where(mask)
        bb = (int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1) if len(xx) else (0, 0, w, h)
        bbox_basis = "non_white"
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    dpi = im.info.get("dpi")
    dpi_value = ""
    if dpi:
        try:
            dpi_value = f"{float(dpi[0]):.0f}×{float(dpi[1]):.0f}"
        except (TypeError, ValueError, IndexError):
            dpi_value = ""
    return {
        "format": fmt,
        "width": w,
        "height": h,
        "content_width": bw,
        "content_height": bh,
        "content_long": max(bw, bh),
        "bbox_basis": bbox_basis,
        "dpi": dpi_value,
        "mode": im.mode,
        "transparent": transparent,
        "bytes": len(data),
        "sha256": sha256_bytes(data),
    }


def safe_filename(name: str) -> str:
    name = INVALID_FILENAME_CHARS.sub("—", name)
    name = re.sub(r"\s+", " ", name).strip().rstrip(". ")
    if not name:
        raise ValueError("Empty filename")
    return name


def quality_for(qa):
    if qa["content_long"] < 400:
        return "МАЛО", "ДА", (
            f"Полезный размер {qa['content_width']}×{qa['content_height']} px — "
            "меньше 400 px: слишком мелкий исходник для качественной карточки или печати."
        )
    if qa["content_long"] < 900:
        return "УСЛОВНО", "НЕТ", (
            f"Полезный размер {qa['content_width']}×{qa['content_height']} px: "
            "допустимо для экрана без крупного увеличения; для печати и 2×-карточек мало."
        )
    return "ХОРОШО", "НЕТ", (
        f"Полезный размер {qa['content_width']}×{qa['content_height']} px: "
        "пригодно для экранного каталога; для печати 300 dpi проверять размер размещения."
    )


def build_plan(blips, row_meta):
    product_origs = sorted(set(ROW_BY_ORIG) - {HEADER_ORIG, STRAY_ORIG})
    assert set(ROW_BY_ORIG) | set(HIDDEN_ORIGS) == set(range(len(blips)))
    assert len(product_origs) == 143
    assert set(HIDDEN_ORIGS) == set(range(len(blips))) - set(ROW_BY_ORIG)
    used_rows = {ROW_BY_ORIG[k] for k in product_origs}
    assert used_rows <= set(ROW_NAMES)
    assert set(ROW_NAMES) - used_rows <= {77}
    assert set(used_rows) <= {int(k) for k in row_meta}

    variant_index = {}
    for row, order in VARIANT_ORDER.items():
        assert set(order) == {k for k in product_origs if ROW_BY_ORIG[k] == row}
        for n, orig in enumerate(order, 1):
            variant_index[orig] = (row, n)

    files = []
    for orig in product_origs:
        b = blips[orig]
        row = ROW_BY_ORIG[orig]
        meta = row_meta[str(row)]
        title = ROW_NAMES[row]
        if row in EXTRA_TITLE_DETAIL:
            title += ", " + EXTRA_TITLE_DETAIL[row]
        elif row not in WEIGHT_ALREADY_IN_TITLE:
            title += " — " + meta["weight"]
        name = f"{title} — арт. {meta['article']}"
        if orig in variant_index:
            _, n = variant_index[orig]
            if orig in VIP_VIEW_LABELS:
                name += " — " + VIP_VIEW_LABELS[orig]
            elif row in (120, 121, 122, 123):
                name += f" — вариант {n:02d}"
            else:
                name += f" — дизайн {n:02d}"
        qa = normalise_picture(b)
        cls, flag, comment = quality_for(qa)
        if flag == "ДА":
            name += " [МАЛО]"
        if orig in DUPLICATE_PLACEMENT_ROWS:
            rs = ", ".join(str(x) for x in DUPLICATE_PLACEMENT_ROWS[orig])
            comment += f" Один исходный кадр использован в строках {rs}; сохранён один раз."
        filename = safe_filename(name) + "." + b["ext"]
        if len(filename) > 170:
            raise ValueError(f"Filename too long ({len(filename)}): {filename}")
        files.append({
            "orig": orig, "row": row, "relpath": filename,
            "title": title, "article": meta["article"], "weight": meta["weight"],
            "source_name": meta["source_name"], "qa": qa, "class": cls,
            "small": flag, "comment": comment,
        })

    # Service images, intentionally kept out of the product root.
    for orig, subdir, filename, comment in [
        (HEADER_ORIG, "_служебные", "Логотип Dolce Vita — шапка прайса.jpg",
         "Широкий логотип из шапки исходного прайса. Не товарное фото."),
        (STRAY_ORIG, "_служебные", "Фрагмент без названия — строка 1367.jpg",
         "Неопознанный мелкий фрагмент далеко ниже таблицы (строка 1367). В каталог не включать."),
    ]:
        b = blips[orig]
        ext = "." + b["ext"]
        assert filename.lower().endswith(ext)
        files.append({
            "orig": orig, "row": None, "relpath": subdir + "/" + filename,
            "title": "", "article": "", "weight": "", "source_name": "",
            "qa": normalise_picture(b), "class": "СЛУЖЕБНОЕ", "small": "",
            "comment": comment,
        })

    for orig in HIDDEN_ORIGS:
        b = blips[orig]
        filename = f"невидимый_слой_{orig:03d}.{b['ext']}"
        files.append({
            "orig": orig, "row": None,
            "relpath": "_служебные/архив_слоёв_XLS/" + filename,
            "title": "", "article": "", "weight": "", "source_name": "",
            "qa": normalise_picture(b), "class": "АРХИВ", "small": "",
            "comment": "Старый/перекрытый либо вынесенный за таблицу слой XLS; в актуальную видимую вёрстку не входит.",
        })

    names = [r["relpath"].lower() for r in files]
    assert len(names) == len(set(names)) == 154
    assert sum(r["class"] in ("МАЛО", "УСЛОВНО", "ХОРОШО") for r in files) == 143
    assert sum(r["small"] == "ДА" for r in files) == 118
    return files


CSV_COLUMNS = [
    "Файл", "Расположение", "Строка_прайса", "Исходный_BLIP", "Артикул",
    "Наименование_в_прайсе", "Краткое_название", "Формат", "Ширина_px", "Высота_px",
    "Полезная_ширина_px", "Полезная_высота_px", "Полезная_длинная_сторона_px",
    "Основа_оценки_полезной_области", "DPI_метаданные", "Цветовой_режим", "Прозрачность",
    "Размер_байт", "SHA256_оригинала", "Класс_качества", "Пометка_МАЛО", "Комментарий",
]


def report_row(rec):
    qa = rec["qa"]
    orig_name = f"orig_{rec['orig']:03d}.{ 'png' if qa['format']=='PNG' else 'jpg' }"
    where = "корень images" if rec["row"] is not None else str(Path(rec["relpath"]).parent).replace("\\", "/")
    return [
        Path(rec["relpath"]).name, where, rec["row"] if rec["row"] is not None else "",
        orig_name, rec["article"], rec["source_name"], rec["title"], qa["format"],
        qa["width"], qa["height"], qa["content_width"], qa["content_height"], qa["content_long"],
        "alpha > 16" if qa["bbox_basis"] == "alpha" else "не-белый контур (min RGB < 238)",
        qa["dpi"], qa["mode"], "да" if qa["transparent"] else "нет", qa["bytes"],
        qa["sha256"], rec["class"], rec["small"], rec["comment"],
    ]


def write_summary(files, blips):
    store = [f for f in files if f["class"] in ("МАЛО", "УСЛОВНО", "ХОРОШО")]
    classes = {name: [f for f in store if f["class"] == name] for name in ("МАЛО", "УСЛОВНО", "ХОРОШО")}
    hidden = [f for f in files if f["class"] == "АРХИВ"]
    lines = [
        "# Весна 2027 — инвентаризация изображений прайса",
        "",
        f"Исходник: `{SOURCE.name}`.",
        f"SHA-256 исходника: `{EXPECTED_SHA256}`; размер: {EXPECTED_SOURCE_SIZE:,} байт.".replace(",", " "),
        "",
        "## Что извлечено",
        "",
        f"- Из OLE-потока `Workbook` извлечено **{len(blips)} оригинальных вложений**: 100 PNG и 54 JPEG.",
        "- Это исходные байты картинок, без перекодирования, апскейла, удаления фона и цветокоррекции.",
        f"- В актуальной вёрстке прайса — **{EXPECTED_POSITIONED_PICTURES} размещений** картинок: "
        "**143 уникальных товарных файла** для 105 проиллюстрированных строк, логотип в шапке и случайный фрагмент.",
        "- У товарного кадра «Чай „Римские каникулы“» (строки 76 и 77) один и тот же вложенный файл; он сохранён один раз.",
        "- 9 старых/перекрытых либо вынесенных за таблицу слоёв XLS сохранены отдельно в `_служебные/архив_слоёв_XLS`.",
        "",
        "## Качество исходников",
        "",
        "Оценка — по реальной длинной стороне содержимого без прозрачных и белых полей. "
        "Размер холста файла и DPI из метаданных для этого не используются: например, три круглые крышки "
        "имеют холст 307–339 px, но само изображение всего 74–83 px.",
        "",
        "| Класс | Файлов | Полезная длинная сторона | Пометка в имени | Назначение |",
        "|---|---:|---|---|---|",
    ]
    for name in ("МАЛО", "УСЛОВНО", "ХОРОШО"):
        vals = [f["qa"]["content_long"] for f in classes[name]]
        rng = f"{min(vals)}–{max(vals)} px"
        if name == "МАЛО":
            note = "Не годится для качественной карточки; только как референс/миниатюра."
            flag = "`[МАЛО]`"
        elif name == "УСЛОВНО":
            note = "Для экрана без крупного увеличения; для печати и 2×-карточек недостаточно."
            flag = "—"
        else:
            note = "Для экранного каталога; для печати 300 dpi проверять размер размещения."
            flag = "—"
        lines.append(f"| **{name}** | {len(classes[name])} | {rng} | {flag} | {note} |")
    lines += [
        "",
        f"**Итого: {len(store)} уникальных товарных файлов.** Из них "
        f"**{len(classes['МАЛО'])} помечены `[МАЛО]`**, {len(classes['УСЛОВНО'])} условно пригодны, "
        f"{len(classes['ХОРОШО'])} с полезной стороной от 900 px.",
        "",
        "Важно: даже «хорошие» исходники — это небольшие растровые иллюстрации 0,7–1,6 Мп; "
        "для печати A4/300 dpi без увеличения они подходят только на небольшой формат. "
        "Для интернет-каталога без оговорок пригодны 12 позиций, ещё 13 — только для умеренного экранного размера, "
        "а 118 мелких требуют получения лучших исходников.",
        "",
        "## Как названы файлы",
        "",
        "`Краткое название из колонки «Наименование» — вес из прайса — арт. АРТИКУЛ — дизайн/вариант [МАЛО].расширение`",
        "",
        "- Товарные файлы лежат прямо в `source-images/`.",
        "- Для ассорти из 3/5 дизайнов добавлены сквозные номера по расположению в прайсе (слева направо, сверху вниз).",
        "- Для шкатулок строк 120–123 — `вариант 01…04`; у чая «Веселого настроения» — `вид 01 — банка` и `вид 02 — крышка`.",
        "- Артикулы сохранены как в прайсе; вес указан в привычном виде `г`.",
        "",
        "## Файлы отчёта и служебные материалы",
        "",
        "- `_audit/quality-report.csv` — по строке на каждое из 154 вложений: путь, строка, артикул, исходное наименование, "
        "полный размер, полезная область, DPI-метаданные, режим, прозрачность, размер и SHA-256 исходных байт, класс и комментарий.",
        "- `_audit/SUMMARY.md` — этот отчёт.",
        "- `_служебные/` — логотип шапки, неопознанный фрагмент из строки 1367 и 9 слоёв архива. "
        "Эти файлы не входят в 143 товарных и не учитываются в статистике качества.",
        "",
        "## Технические примечания",
        "",
        "- Форматы и цветовые режимы оригиналов сохранены: у части PNG альфа-канал есть, у части фон белый/непрозрачный; "
        "JPEG остались JPEG. Конвертация исходного XLS в XLSX меняла байты/упаковку части картинок, поэтому она для выдачи не использовалась.",
        "- DPI в метаданных различается (часто 72–220; у части файлов отсутствует) и не влияет на пиксельное качество. "
        "Для оценки использованы фактические пиксели.",
        "- Столбец «Полезная область» — эвристика для оценки: bbox альфа-канала либо отступ от белого фона. "
        "Исходные файлы не обрезались.",
        "- Повторная генерация: `python scripts/extract_xls_images.py` (нужны `olefile`, `Pillow`, `numpy`).",
        "",
    ]
    (AUDIT / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    if not SOURCE.is_file():
        raise SystemExit(f"Source not found: {SOURCE}")
    raw = SOURCE.read_bytes()
    if len(raw) != EXPECTED_SOURCE_SIZE or sha256_bytes(raw) != EXPECTED_SHA256:
        raise SystemExit("Source XLS does not match the audited file (size/SHA-256).")

    blips = extract_original_blips(SOURCE)
    if len(blips) != EXPECTED_BLIPS:
        raise SystemExit(f"Expected {EXPECTED_BLIPS} blips, got {len(blips)}")
    row_meta = json.loads(ROW_METADATA.read_text(encoding="utf-8"))
    plan = build_plan(blips, row_meta)

    # Refuse to mix with a pre-existing unrelated images folder.
    existing = [p for p in IMAGES.rglob("*") if p.is_file()] if IMAGES.exists() else []
    expected_paths = {IMAGES / r["relpath"] for r in plan} | {AUDIT / "quality-report.csv", AUDIT / "SUMMARY.md"}
    foreign = [p for p in existing if p not in expected_paths]
    if foreign:
        raise SystemExit("Refusing to clean a non-empty images folder with foreign files: " + str(foreign[:5]))
    # A re-run may replace only the files this script owns.
    for p in existing:
        if p.is_file():
            p.unlink()

    AUDIT.mkdir(parents=True, exist_ok=True)
    for rec in plan:
        target = IMAGES / rec["relpath"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blips[rec["orig"]]["data"])

    with (AUDIT / "quality-report.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(CSV_COLUMNS)
        for rec in plan:
            writer.writerow(report_row(rec))
    write_summary(plan, blips)

    print(f"Extracted original blips: {len(blips)}")
    for cls in ("МАЛО", "УСЛОВНО", "ХОРОШО", "СЛУЖЕБНОЕ", "АРХИВ"):
        print(f"  {cls}: {sum(r['class'] == cls for r in plan)}")
    print(f"  product files: {sum(r['small'] != '' for r in plan)}")
    print(f"Output: {IMAGES}")


if __name__ == "__main__":
    main()
