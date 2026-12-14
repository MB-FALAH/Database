"""
Render a PNG from a MySQL Workbench model file (.mwb).

Reads document.mwb.xml from the model, takes table positions and sizes from the
diagram figures, and draws an EER diagram with Pillow. The PNG therefore always
matches the editable model file.

Usage:
    python scripts/render_mwb_png.py [model.mwb] [output.png]
"""

import os
import sys
import zipfile
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

MODEL = os.path.join("diagrams", "Moraa_University_Model.mwb")
OUT = os.path.join("diagrams", "Moraa_University_ERD.png")

NAVY = (31, 56, 100)
ROW_A = (255, 255, 255)
ROW_B = (246, 248, 252)
BORDER = (150, 162, 186)
INK = (32, 38, 51)
MUTED = (110, 120, 138)
PK_GOLD = (176, 122, 6)
FK_BLUE = (13, 92, 173)
UQ_GREEN = (22, 122, 74)
LINE = (58, 76, 112)
CANVAS_BG = (250, 251, 253)

SCALE = 2.2
MARGIN = 50
HEADER = 120
ROW_H = 44      # 20 Workbench units * SCALE
HEAD_H = 66     # 30 Workbench units * SCALE

FONT_DIR = r"C:\Windows\Fonts"


def font(name, size):
    try:
        return ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    except OSError:
        return ImageFont.load_default()


F_TITLE = font("segoeuib.ttf", 34)
F_SUB = font("segoeui.ttf", 18)
F_HEAD = font("segoeuib.ttf", 22)
F_COL = font("segoeui.ttf", 20)
F_TYPE = font("consola.ttf", 16)
F_BADGE = font("segoeuib.ttf", 13)
F_LINK = font("segoeui.ttf", 16)
F_LEGEND = font("segoeui.ttf", 17)


def child(element, key):
    for c in element:
        if c.get("key") == key:
            return c
    return None


def text_of(element, key, default=""):
    c = child(element, key)
    if c is None or c.text is None:
        return default
    return c.text


def num_of(element, key, default=0.0):
    try:
        return float(text_of(element, key, str(default)))
    except ValueError:
        return default


def link_of(element, key):
    c = child(element, key)
    if c is None:
        return None
    return (c.text or "").strip() or None


def read_model(path):
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("document.mwb.xml"))

    by_id = {}
    for e in root.iter("value"):
        if e.get("id"):
            by_id[e.get("id")] = e

    schema = None
    for e in root.iter("value"):
        if e.get("struct-name") == "db.mysql.Schema":
            schema = e
            break
    if schema is None:
        raise SystemExit("no schema in the model")

    table_elements = []
    tables = {}
    tables_node = child(schema, "tables")
    if tables_node is None:
        raise SystemExit("the model has no table list")
    for tbl in tables_node:
        if tbl.get("struct-name") != "db.mysql.Table":
            continue
        name = text_of(tbl, "name")
        info = {"name": name, "columns": [], "col_by_id": {}, "fks": []}
        for col in child(tbl, "columns"):
            base = (link_of(col, "simpleType") or "").rsplit(".", 1)[-1]
            length = int(num_of(col, "length", -1))
            precision = int(num_of(col, "precision", -1))
            scale = int(num_of(col, "scale", -1))
            if base in ("varchar", "char") and length > 0:
                ctype = f"{base}({length})"
            elif base == "decimal" and precision > 0:
                ctype = f"decimal({precision},{scale})"
            else:
                ctype = base
            entry = {"name": text_of(col, "name"), "type": ctype.upper(),
                     "pk": False, "fk": False, "uq": False}
            info["columns"].append(entry)
            info["col_by_id"][col.get("id")] = entry
        tables[name] = info
        table_elements.append((tbl, info))

    # second pass: keys now that every column of every table is known
    for tbl, info in table_elements:
        for idx in child(tbl, "indices"):
            is_primary = text_of(idx, "isPrimary", "0") == "1"
            is_unique = text_of(idx, "unique", "0") == "1"
            if not (is_primary or is_unique):
                continue
            index_columns = list(child(idx, "columns"))
            # a badge on every column of a multi-column unique key would be
            # wrong: only a single-column unique key makes that column unique
            if is_unique and not is_primary and len(index_columns) != 1:
                continue
            for ic in index_columns:
                col = info["col_by_id"].get(link_of(ic, "referencedColumn"))
                if col is None:
                    continue
                if is_primary:
                    col["pk"] = True
                else:
                    col["uq"] = True

        for fk in child(tbl, "foreignKeys"):
            ref = by_id.get(link_of(fk, "referencedTable"))
            ref_name = text_of(ref, "name") if ref is not None else None
            local, ref_cols = [], []
            for c in child(fk, "columns"):
                col = info["col_by_id"].get((c.text or "").strip())
                if col is not None:
                    col["fk"] = True
                    local.append(col["name"])
            for c in child(fk, "referencedColumns"):
                target = by_id.get((c.text or "").strip())
                if target is not None:
                    ref_cols.append(text_of(target, "name"))
            info["fks"].append({"name": text_of(fk, "name"), "columns": local,
                                "ref_table": ref_name, "ref_columns": ref_cols})

    figures = {}
    for fig in root.iter("value"):
        if fig.get("struct-name") != "workbench.physical.TableFigure":
            continue
        figures[text_of(fig, "name")] = {
            "left": num_of(fig, "left"), "top": num_of(fig, "top"),
            "width": num_of(fig, "width"), "height": num_of(fig, "height"),
        }
    return schema, tables, figures


TABLES = {}
FIGURES = {}


def px(v):
    return MARGIN + int(v * SCALE)


def box(name):
    f = FIGURES[name]
    x0 = px(f["left"])
    y0 = HEADER + px(f["top"])
    return (x0, y0, x0 + int(f["width"] * SCALE), y0 + box_height(name))


def head_height(name):
    return HEAD_H


def box_height(name):
    return HEAD_H + len(TABLES[name]["columns"]) * ROW_H + 14


def row_center(name, column):
    info = TABLES[name]
    y0 = HEADER + px(FIGURES[name]["top"])
    index = [c["name"] for c in info["columns"]].index(column)
    return y0 + head_height(name) + index * ROW_H + ROW_H // 2


def crow_foot(draw, x, y, toward, scale=18):
    """Three prongs that touch the table edge and meet on the line side."""
    dx = scale if toward == "right" else -scale
    for dy in (-12, 0, 12):
        draw.line([(x, y + dy), (x + dx, y)], fill=LINE, width=3)


def one_tick(draw, x, y):
    draw.line([(x, y - 12), (x, y + 12)], fill=LINE, width=4)
    draw.line([(x, y - 12), (x, y + 12)], fill=LINE, width=4)


def draw_table(draw, name):
    info = TABLES[name]
    x0, y0, x1, y1 = box(name)
    head_h = head_height(name)

    draw.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=ROW_A,
                           outline=BORDER, width=2)
    draw.rounded_rectangle([x0, y0, x1, y0 + head_h], radius=12, fill=NAVY)
    draw.rectangle([x0, y0 + head_h - 12, x1, y0 + head_h], fill=NAVY)
    draw.text((x0 + 16, y0 + head_h // 2 - 14), name.upper(), font=F_HEAD,
              fill=(255, 255, 255))
    count = f"{len(info['columns'])} cols"
    draw.text((x1 - 16 - draw.textlength(count, font=F_LINK), y0 + head_h // 2 - 10),
              count, font=F_LINK, fill=(178, 198, 232))

    for i, c in enumerate(info["columns"]):
        ry = y0 + head_h + i * ROW_H
        if i % 2:
            draw.rectangle([x0 + 2, ry, x1 - 2, ry + ROW_H], fill=ROW_B)
        draw.text((x0 + 18, ry + 10), c["name"], font=F_COL, fill=INK)

        tx = x1 - 16
        draw.text((tx - draw.textlength(c["type"], font=F_TYPE), ry + 13),
                  c["type"], font=F_TYPE, fill=MUTED)
        bx = tx - draw.textlength(c["type"], font=F_TYPE) - 14
        badges = []
        if c["pk"]:
            badges.append(("PK", PK_GOLD))
        if c["fk"]:
            badges.append(("FK", FK_BLUE))
        if c["uq"]:
            badges.append(("UQ", UQ_GREEN))
        for text, color in reversed(badges):
            tw = draw.textlength(text, font=F_BADGE)
            bx -= tw + 12
            draw.rounded_rectangle([bx, ry + 11, bx + tw + 12, ry + 31], radius=5,
                                   fill=color)
            draw.text((bx + 6, ry + 13), text, font=F_BADGE, fill=(255, 255, 255))
            bx -= 6


def draw_relations(draw):
    used = {}
    for name, info in TABLES.items():
        for fk in info["fks"]:
            ref_name = fk["ref_table"]
            if ref_name not in FIGURES or not fk["columns"] or not fk["ref_columns"]:
                continue
            child_box = box(name)
            parent_box = box(ref_name)

            sy = row_center(name, fk["columns"][0])
            py = row_center(ref_name, fk["ref_columns"][0])

            if child_box[0] > parent_box[2]:
                start = (parent_box[2], py)
                end = (child_box[0], sy)
                mx = (parent_box[2] + child_box[0]) // 2
            elif child_box[2] < parent_box[0]:
                start = (parent_box[0], py)
                end = (child_box[2], sy)
                mx = (parent_box[0] + child_box[2]) // 2
            else:
                start = (parent_box[0], py)
                end = (child_box[0], sy)
                mx = min(parent_box[0], child_box[0]) - 32

            # step the channel away from any channel already in use
            key = (start[0], end[0])
            used[key] = used.get(key, 0) + 1
            if used[key] > 1:
                mx += (22 * (used[key] - 1)) * (1 if mx > start[0] else -1)

            draw.line([start, (mx, start[1]), (mx, end[1]), end], fill=LINE,
                      width=3, joint="curve")
            one_tick(draw, start[0] + (14 if mx > start[0] else -14), start[1])
            crow_foot(draw, end[0], end[1], "left" if mx < end[0] else "right")


def draw_header(draw, schema_name, n_tables, n_fks, n_cols):
    draw.text((MARGIN, 18), "Moraa University - Enhanced Entity-Relationship (EER) Diagram",
              font=F_TITLE, fill=NAVY)
    draw.text((MARGIN + 2, 58),
              f"Schema: {schema_name}   |   MySQL Server 26.10   |   127.0.0.1:3307   |   "
              f"{n_tables} tables, {n_cols} columns, {n_fks} foreign keys   |   "
              "source: diagrams/Moraa_University_Model.mwb",
              font=F_SUB, fill=MUTED)

    lx, ly = MARGIN, 86
    x = lx
    for text, color in (("PK", PK_GOLD), ("FK", FK_BLUE), ("UQ", UQ_GREEN)):
        tw = draw.textlength(text, font=F_BADGE)
        draw.rounded_rectangle([x, ly + 2, x + tw + 8, ly + 15], radius=4, fill=color)
        draw.text((x + 4, ly + 3), text, font=F_BADGE, fill=(255, 255, 255))
        x += tw + 16
    draw.text((x, ly - 1), "= primary key / foreign key / unique key", font=F_LEGEND,
              fill=INK)
    x += 330
    draw.line([(x, ly + 8), (x + 58, ly + 8)], fill=LINE, width=3)
    crow_foot(draw, x + 58, ly + 8, "left", scale=14)
    one_tick(draw, x + 4, ly + 8)
    draw.text((x + 84, ly - 1), "one-to-many (1 : N)", font=F_LEGEND, fill=INK)


def main():
    global TABLES, FIGURES
    model = sys.argv[1] if len(sys.argv) > 1 else MODEL
    out = sys.argv[2] if len(sys.argv) > 2 else OUT

    schema, tables, figures = read_model(model)
    TABLES, FIGURES = tables, figures
    for name in tables:
        if name not in figures:
            raise SystemExit(f"table {name} has no figure in the diagram")

    width = max(box(n)[2] for n in figures) + MARGIN
    height = max(box(n)[3] for n in figures) + MARGIN

    img = Image.new("RGB", (width, height), CANVAS_BG)
    draw = ImageDraw.Draw(img)

    n_cols = sum(len(t["columns"]) for t in tables.values())
    n_fks = sum(len(t["fks"]) for t in tables.values())
    draw_header(draw, text_of(schema, "name"), len(tables), n_fks, n_cols)
    draw_relations(draw)
    for name in tables:
        draw_table(draw, name)

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out, "PNG")
    print(f"wrote {out} ({os.path.getsize(out):,} bytes, {width}x{height})")


if __name__ == "__main__":
    main()
