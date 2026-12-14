"""
Generate an EER (Enhanced Entity-Relationship) diagram PNG from the live
moraa_university schema on MySQL Server 26.10 (port 3307).

Reads tables, columns, keys and foreign keys from information_schema, then
draws a crow's-foot diagram with Pillow.

Usage:
    python scripts/generate_erd_png.py [output.png]
"""

import os
import subprocess
import sys
from datetime import date

from PIL import Image, ImageDraw, ImageFont

MYSQL = r"C:\Program Files\MySQL\MySQL Server 26.10\bin\mysql.exe"
HOST, PORT, USER, PASSWORD = "127.0.0.1", "3307", "root", "1234"
SCHEMA = "moraa_university"

TABLES = ["department", "student", "instructor", "course", "enrollment", "grade"]

# ---- palette ---------------------------------------------------------------
NAVY = (31, 56, 100)
NAVY_LIGHT = (238, 242, 250)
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

FONT_DIR = r"C:\Windows\Fonts"


def font(name, size):
    try:
        return ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    except OSError:
        return ImageFont.load_default()


F_TITLE = font("segoeuib.ttf", 34)
F_SUB = font("segoeui.ttf", 19)
F_HEAD = font("segoeuib.ttf", 23)
F_COL = font("segoeui.ttf", 20)
F_TYPE = font("consola.ttf", 17)
F_BADGE = font("segoeuib.ttf", 15)
F_LINK = font("segoeuib.ttf", 16)
F_LEGEND = font("segoeui.ttf", 17)


def query(sql):
    out = subprocess.run(
        [MYSQL, "-h", HOST, "-P", PORT, "-u", USER, f"-p{PASSWORD}",
         "-N", "-B", "-e", sql],
        capture_output=True, text=True, check=True,
    )
    rows = []
    for line in out.stdout.splitlines():
        if line.strip():
            rows.append(line.split("\t"))
    return rows


def load_schema():
    cols = {t: [] for t in TABLES}
    for table, name, ctype, key, nullable, extra in query(
        "SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE, COLUMN_KEY, IS_NULLABLE, EXTRA "
        "FROM information_schema.COLUMNS "
        f"WHERE TABLE_SCHEMA='{SCHEMA}' "
        "AND TABLE_NAME IN (" + ",".join(f"'{t}'" for t in TABLES) + ") "
        "ORDER BY TABLE_NAME, ORDINAL_POSITION"
    ):
        key = key.strip().upper()
        cols[table].append({
            "name": name,
            "type": ctype.upper(),
            "pk": key == "PRI",
            "uq": key == "UNI",
            "nullable": nullable.upper() == "YES",
            "auto": "auto_increment" in extra.lower(),
            "fk": False,
        })

    fks = []
    for table, col, ref_table, ref_col, name in query(
        "SELECT TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, "
        "REFERENCED_COLUMN_NAME, CONSTRAINT_NAME FROM information_schema.KEY_COLUMN_USAGE "
        f"WHERE TABLE_SCHEMA='{SCHEMA}' AND REFERENCED_TABLE_NAME IS NOT NULL "
        "ORDER BY TABLE_NAME"
    ):
        fks.append({"table": table, "col": col, "ref_table": ref_table,
                    "ref_col": ref_col, "name": name})
        for c in cols[table]:
            if c["name"] == col:
                c["fk"] = True

    return cols, fks


# ---- layout ----------------------------------------------------------------
W, H = 2320, 1990
BOX_W = 470
HEAD_H = 52
ROW_H = 36
OFFSET_Y = 110

POS = {
    "department": (900, 60),
    "student": (80, 560),
    "instructor": (900, 560),
    "course": (1690, 560),
    "enrollment": (820, 1030),
    "grade": (880, 1470),
}


def box(cols, table):
    x, y = POS[table]
    y += OFFSET_Y
    return x, y, x + BOX_W, y + HEAD_H + len(cols[table]) * ROW_H


def row_center_y(cols, table, column):
    x, y, _, _ = box(cols, table)
    for i, c in enumerate(cols[table]):
        if c["name"] == column:
            return y + HEAD_H + i * ROW_H + ROW_H // 2
    raise KeyError(f"{table}.{column}")


def draw_table(draw, cols, table):
    x0, y0, x1, y1 = box(cols, table)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=ROW_A, outline=BORDER, width=2)
    # header
    draw.rounded_rectangle([x0, y0, x1, y0 + HEAD_H], radius=14, fill=NAVY)
    draw.rectangle([x0, y0 + HEAD_H - 14, x1, y0 + HEAD_H], fill=NAVY)
    label = table.upper()
    draw.text((x0 + 18, y0 + 13), label, font=F_HEAD, fill=(255, 255, 255))
    count = f"{len(cols[table])} cols"
    draw.text((x1 - 18 - draw.textlength(count, font=F_LINK), y0 + 18),
              count, font=F_LINK, fill=(178, 198, 232))

    for i, c in enumerate(cols[table]):
        ry = y0 + HEAD_H + i * ROW_H
        if i % 2:
            draw.rectangle([x0 + 2, ry, x1 - 2, ry + ROW_H], fill=ROW_B)
        if c.get("fk"):
            draw.line([(x0 + 2, ry + ROW_H), (x1 - 2, ry + ROW_H)], fill=(226, 232, 242))
        name = c["name"] + ("" if c["nullable"] else "")
        draw.text((x0 + 18, ry + 7), name, font=F_COL,
                  fill=INK if not c["nullable"] else (78, 84, 96))
        if c["pk"]:
            draw.text((x0 + 9, ry + 9), "*", font=F_BADGE, fill=PK_GOLD)

        tx = x1 - 18
        type_txt = c["type"].replace("VARCHAR", "VARCHAR").replace("SMALLINT", "SMALLINT")
        draw.text((tx - draw.textlength(type_txt, font=F_TYPE), ry + 10), type_txt,
                  font=F_TYPE, fill=MUTED)

        badges = []
        if c["pk"]:
            badges.append(("PK", PK_GOLD))
        if c["fk"]:
            badges.append(("FK", FK_BLUE))
        if c["uq"]:
            badges.append(("UQ", UQ_GREEN))
        bx = tx - draw.textlength(type_txt, font=F_TYPE) - 16
        for text, color in reversed(badges):
            tw = draw.textlength(text, font=F_BADGE)
            bx -= tw + 10
            draw.rounded_rectangle([bx, ry + 9, bx + tw + 10, ry + 26], radius=5,
                                   fill=color)
            draw.text((bx + 5, ry + 10), text, font=F_BADGE, fill=(255, 255, 255))
            bx -= 6

    # bottom edge shade
    draw.line([(x0 + 12, y1), (x1 - 12, y1)], fill=BORDER, width=2)


def crow_foot(draw, x, y, direction, scale=9):
    """Three prongs that mark the 'many' end of a relationship."""
    spread = 8
    if direction == "right":   # line arrives from the left
        for dy in (-spread, 0, spread):
            draw.line([(x, y), (x + scale, y + dy)], fill=LINE, width=3)
    elif direction == "left":
        for dy in (-spread, 0, spread):
            draw.line([(x, y), (x - scale, y + dy)], fill=LINE, width=3)
    elif direction == "down":
        for dx in (-spread, 0, spread):
            draw.line([(x, y), (x + dx, y + scale)], fill=LINE, width=3)
    else:
        for dx in (-spread, 0, spread):
            draw.line([(x, y), (x + dx, y - scale)], fill=LINE, width=3)


def one_tick(draw, x, y, horizontal):
    if horizontal:
        draw.line([(x, y - 9), (x, y + 9)], fill=LINE, width=3)
    else:
        draw.line([(x - 9, y), (x + 9, y)], fill=LINE, width=3)


def polyline(draw, points, cardinality="many", one_end=True):
    """Draw the connector. cardinality: 'many' at the end, 'one' at both ends,
    or 'none' for a plain line."""
    draw.line(points, fill=LINE, width=3, joint="curve")
    sx, sy = points[0]
    ex, ey = points[-1]

    if cardinality == "none":
        return

    qx, qy = points[-2]
    if cardinality == "many":
            if abs(qy - ey) < 2:
                crow_foot(draw, ex, ey, "left" if qx > ex else "right")
            else:
                crow_foot(draw, ex, ey, "up" if qy > ey else "down")

    # 'one' side marker
    if one_end:
        ox, oy = (sx, sy)
        nx, ny = points[1]
        one_tick(draw, ox + (8 if nx > ox else -8), oy,
                 horizontal=abs(ny - oy) < 2)
    if cardinality == "one":
        qx, qy = points[-2]
        one_tick(draw, ex + (-8 if qx > ex else 8), ey,
                 horizontal=abs(qy - ey) < 2)


def draw_relations(draw, cols):
    d_x0, d_y0, d_x1, d_y1 = box(cols, "department")
    dept_pk_y = row_center_y(cols, "department", "DeptID")
    st_x0, _, st_x1, st_y1 = box(cols, "student")
    in_x0, _, in_x1, _ = box(cols, "instructor")
    co_x0, _, co_x1, co_y1 = box(cols, "course")
    en_x0, _, en_x1, en_y1 = box(cols, "enrollment")
    gr_x0, gr_y0, _, _ = box(cols, "grade")

    # department -> student (bus on the left, enters the student table from its right edge)
    y = row_center_y(cols, "student", "DeptID")
    polyline(draw, [(d_x0, dept_pk_y), (610, dept_pk_y), (610, y), (st_x1, y)])

    # department -> instructor
    y = row_center_y(cols, "instructor", "DeptID")
    polyline(draw, [(d_x0 + 140, d_y1), (d_x0 + 140, 470 + 110), (860, 470 + 110),
                    (860, y), (in_x0, y)])

    # department -> course (bus on the right)
    y = row_center_y(cols, "course", "DeptID")
    polyline(draw, [(d_x1, dept_pk_y), (1640, dept_pk_y), (1640, y), (co_x0, y)])

    # student -> enrollment
    y = row_center_y(cols, "enrollment", "StudentID")
    polyline(draw, [(st_x0 + 220, st_y1), (st_x0 + 220, y), (en_x0, y)])

    # course -> enrollment
    y = row_center_y(cols, "enrollment", "CourseID")
    polyline(draw, [(co_x0 + 235, co_y1), (co_x0 + 235, y), (en_x1, y)])

    # enrollment -> grade (one-to-one)
    y = row_center_y(cols, "grade", "EnrollID")
    polyline(draw, [(en_x0 + 25, en_y1), (en_x0 + 25, y), (gr_x0, y)],
             cardinality="one")

    # cardinality labels
    draw.text((d_x0 - 34, dept_pk_y - 32), "1", font=F_LINK, fill=FK_BLUE)
    draw.text((st_x1 + 10, row_center_y(cols, "student", "DeptID") - 26), "N",
              font=F_LINK, fill=FK_BLUE)
    for table in ("instructor", "course"):
        ry = row_center_y(cols, table, "DeptID")
        draw.text((box(cols, table)[0] - 34, ry - 26), "N", font=F_LINK, fill=FK_BLUE)
    for col in ("StudentID", "CourseID"):
        ry = row_center_y(cols, "enrollment", col)
        draw.text((en_x0 - 34, ry - 26), "N", font=F_LINK, fill=FK_BLUE)
    ry = row_center_y(cols, "grade", "EnrollID")
    draw.text((gr_x0 - 34, ry - 26), "1", font=F_LINK, fill=FK_BLUE)


def draw_header(draw, fks):
    draw.text((48, 22), "Moraa University — Enhanced Entity-Relationship (EER) Diagram",
              font=F_TITLE, fill=NAVY)
    draw.text((50, 66),
              f"Schema: {SCHEMA}   |   MySQL Server 26.10   |   127.0.0.1:3307   |   "
              f"6 tables, {len(fks)} foreign keys   |   {date.today().isoformat()}",
              font=F_SUB, fill=MUTED)

    # legend
    lx, ly = 48, H - 74
    draw.rounded_rectangle([lx, ly, lx + 1280, ly + 52], radius=10,
                           fill=(255, 255, 255), outline=BORDER, width=2)
    x = lx + 18
    for text, color in (("PK", PK_GOLD), ("FK", FK_BLUE), ("UQ", UQ_GREEN)):
        tw = draw.textlength(text, font=F_BADGE)
        draw.rounded_rectangle([x, ly + 16, x + tw + 10, ly + 33], radius=5, fill=color)
        draw.text((x + 5, ly + 17), text, font=F_BADGE, fill=(255, 255, 255))
        x += tw + 18
    draw.text((x, ly + 15), "= primary key / foreign key / unique key",
              font=F_LEGEND, fill=INK)
    x += 360
    draw.line([(x, ly + 26), (x + 60, ly + 26)], fill=LINE, width=3)
    crow_foot(draw, x + 60, ly + 26, "left")
    one_tick(draw, x + 6, ly + 26, horizontal=True)
    draw.text((x + 74, ly + 15), "one-to-many   |   1 = one, N = many",
              font=F_LEGEND, fill=INK)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join("diagrams", "Moraa_University_ERD.png")
    cols, fks = load_schema()

    img = Image.new("RGB", (W, H), CANVAS_BG)
    draw = ImageDraw.Draw(img)
    draw_header(draw, fks)
    draw_relations(draw, cols)
    for table in TABLES:
        draw_table(draw, cols, table)

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out, "PNG")
    print(f"wrote {out} ({os.path.getsize(out):,} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
