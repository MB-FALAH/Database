"""Check a MySQL Workbench model file (.mwb) against the live database."""

import sys
import zipfile
import xml.etree.ElementTree as ET


def norm(guid):
    """Workbench writes object ids and links as {GUID}; drop the braces."""
    if guid is None:
        return ""
    return guid.strip().strip("{}").upper()


def child(el, key):
    for c in el:
        if c.get("key") == key:
            return c
    return None


def text_of(el, key, default=""):
    c = child(el, key)
    return default if c is None or c.text is None else c.text


def main(path):
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        root = ET.fromstring(zf.read("document.mwb.xml"))

    print("zip entries:", names)
    print("format:", root.get("grt_format"), root.get("document_type"),
          "version:", root.get("version"))

    by_id = {norm(e.get("id")): e for e in root.iter("value") if e.get("id")}
    schema = next(e for e in root.iter("value")
                  if e.get("struct-name") == "db.mysql.Schema")
    tables = {}
    for tbl in child(schema, "tables"):
        if tbl.get("struct-name") != "db.mysql.Table":
            continue
        name = text_of(tbl, "name")
        cols = [text_of(c, "name") for c in child(tbl, "columns")]
        fks = []
        for fk in child(tbl, "foreignKeys"):
            ref = text_of(by_id[norm(text_of(fk, "referencedTable"))], "name") \
                if child(fk, "referencedTable") is not None else "?"
            local = [text_of(by_id[norm(c.text)], "name")
                     for c in child(fk, "columns")]
            refcols = [text_of(by_id[norm(c.text)], "name")
                       for c in child(fk, "referencedColumns")]
            fks.append((text_of(fk, "name"), ref, local, refcols))
        pks = [text_of(idx, "name") for idx in child(tbl, "indices")
               if text_of(idx, "isPrimary") == "1"]
        tables[name] = (cols, fks, pks)
        print(f"\n{name}: {len(cols)} columns, PK index {pks}")
        print("  columns:", ", ".join(cols))
        for fk in fks:
            print(f"  FK {fk[0]}: {fk[2]} -> {fk[1]}{fk[3]}")

    figures = [f for f in root.iter("value")
               if f.get("struct-name") == "workbench.physical.TableFigure"]
    conns = [c for c in root.iter("value")
             if c.get("struct-name") == "workbench.physical.Connection"]
    print(f"\nfigures: {len(figures)}, connections: {len(conns)}")

    rects = []
    for f in figures:
        left = float(text_of(f, "left"))
        top = float(text_of(f, "top"))
        w = float(text_of(f, "width"))
        h = float(text_of(f, "height"))
        rects.append((text_of(f, "name"), left, top, w, h))
        print(f"  {text_of(f, 'name'):12s} x={left:6.0f} y={top:6.0f} "
              f"w={w:5.0f} h={h:5.0f}")
    overlap = False
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            if (a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
                    and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]):
                overlap = True
                print("  OVERLAP:", a[0], b[0])
    print("no overlaps" if not overlap else "OVERLAPS FOUND")

    uuids = set(by_id)
    broken = [e.text for e in root.iter("link")
              if e.text and norm(e.text).count("-") == 4 and norm(e.text) not in uuids]
    print("broken links:", broken or "none")


if __name__ == "__main__":
    main(sys.argv[1])
