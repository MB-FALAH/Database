"""
Reverse engineer the moraa_university schema with MySQL Workbench 8.0 CE and
save a native Workbench model file (.mwb).

Run it inside Workbench, because it uses Workbench's own Python and GRT
(Workbench runtime object) API:

    "C:\\Program Files\\MySQL\\MySQL Workbench 8.0 CE\\MySQLWorkbench.exe" ^
        --run-script "D:\\Moraa_University_DB_System\\scripts\\reverse_engineer_mwb.py" ^
        --quit-when-done

The script writes a log to scripts\\_reverse_engineer.log and the model to
diagrams\\Moraa_University_Model.mwb.
"""

import datetime
import os
import traceback

import grt

BASE = r"D:\Moraa_University_DB_System"
LOG = os.path.join(BASE, "scripts", "_reverse_engineer.log")
OUT = os.path.join(BASE, "diagrams", "Moraa_University_Model.mwb")

HOST = "127.0.0.1"
PORT = 3307
USER = "root"
PASSWORD = "1234"
SCHEMA = "moraa_university"

# diagram layout in Workbench units: one column per table group
POS = {
    "department": (400, 40),
    "student": (40, 280),
    "instructor": (400, 280),
    "course": (760, 280),
    "enrollment": (400, 580),
    "grade": (400, 820),
}
TABLE_W = 240
HEAD_H = 30
ROW_H = 20

_fh = open(LOG, "w")


def log(label, value=""):
    _fh.write("%s: %s\n" % (label, value))
    _fh.flush()


def step(label, fn):
    try:
        result = fn()
        log(label, result)
        return result
    except Exception as exc:
        log(label + " ERROR", "%s: %s" % (type(exc).__name__, exc))
        log("  traceback", traceback.format_exc().replace("\n", " | "))
        return None


def make_connection():
    driver = None
    for rdbms in grt.root.wb.rdbmsMgmt.rdbms:
        for cand in rdbms.drivers:
            if cand.name == "MysqlNative":
                driver = cand
    if driver is None:
        raise RuntimeError("native MySQL driver not found")
    conn = grt.classes.db_mgmt_Connection()
    conn.driver = driver
    conn.name = "Moraa MySQL 26.10"
    conn.hostIdentifier = "mysql://%s@%s:%s" % (USER, HOST, PORT)
    params = conn.parameterValues
    params["hostName"] = HOST
    params["port"] = PORT
    params["userName"] = USER
    params["password"] = PASSWORD
    params["schema"] = SCHEMA
    return conn


def rebind_references(schema, figures):
    """Point every link at the object that is really in the model tree.

    Workbench can leave a foreign key pointing at a temporary table object,
    which is not saved with the document. Re-binding by name keeps every
    reference inside the file.
    """
    tables = {t.name: t for t in schema.tables}
    fixed = 0
    for table in schema.tables:
        for fk in table.foreignKeys:
            ref_name = fk.referencedTable.name if fk.referencedTable else None
            target = tables.get(ref_name)
            if target is not None and target is not fk.referencedTable:
                fk.referencedTable = target
                fixed += 1
        for idx in table.indices:
            if idx.owner is not table:
                idx.owner = table
        for col in table.columns:
            if col.owner is not table:
                col.owner = table
    for table in schema.tables:
        for fk in table.foreignKeys:
            target = tables[fk.referencedTable.name]
            for pos, col in enumerate(fk.referencedColumns):
                match = [c for c in target.columns if c.name == col.name]
                if match and match[0] is not col:
                    fk.referencedColumns[pos] = match[0]
                    fixed += 1
    return fixed


def save_model(doc):
    """Workbench exposes the save API as GRT functions; try the known ones."""
    if os.path.exists(OUT):
        os.remove(OUT)
    attempts = [
        ("Workbench.saveModelAs(path)", lambda: grt.modules.Workbench.saveModelAs(OUT)),
        ("Workbench.saveModelAs(doc, path)", lambda: grt.modules.Workbench.saveModelAs(doc, OUT)),
        ("Workbench.saveModel(path)", lambda: grt.modules.Workbench.saveModel(OUT)),
        ("Workbench.saveModel(doc, path)", lambda: grt.modules.Workbench.saveModel(doc, OUT)),
    ]
    for label, fn in attempts:
        try:
            fn()
        except Exception as exc:
            log("save try " + label, "%s: %s" % (type(exc).__name__, exc))
            continue
        if os.path.exists(OUT) and os.path.getsize(OUT) > 0:
            log("saved via", label)
            return os.path.getsize(OUT)
        log("save try " + label, "no file written")
    return None


def main():
    # 1. connection --------------------------------------------------------
    conn = step("create connection", make_connection)
    if conn is None:
        raise SystemExit("no connection")
    step("connect", lambda: grt.modules.DbMySQLRE.connect(conn, PASSWORD))

    # 2. reverse engineer the schema ---------------------------------------
    context = {
        "reverseEngineerTables": True,
        "reverseEngineerViews": False,
        "reverseEngineerRoutines": False,
        "reverseEngineerTriggers": False,
    }
    catalog = step(
        "reverseEngineer",
        lambda: grt.modules.DbMySQLRE.reverseEngineer(
            conn, "moraa_university", [SCHEMA], context),
    )
    if catalog is None:
        raise SystemExit("reverse engineering failed")

    schema = catalog.schemata[0]
    log("schema", schema.name)
    log("tables", [(t.name, len(t.columns), len(t.foreignKeys)) for t in schema.tables])

    # 3. new document, made by Workbench itself -----------------------------
    doc = step("newDocument", lambda: grt.modules.Workbench.newDocument())
    if doc is None:
        doc = grt.root.wb.doc
    if doc is None:
        raise SystemExit("no document")
    log("document", str(doc)[:200])

    doc = grt.root.wb.doc
    models = doc.physicalModels
    log("physicalModels", len(models))
    if len(models) == 0:
        model = grt.classes.workbench_physical_Model()
        model.name = SCHEMA
        doc.physicalModels.append(model)
    else:
        model = models[0]
    model.name = SCHEMA
    step("set catalog", lambda: setattr(model, "catalog", catalog) or "ok")
    step("catalog owner", lambda: setattr(catalog, "owner", model) or "ok")

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    if doc.info is None:
        doc.info = grt.classes.app_DocumentInfo()
    info = doc.info
    info.caption = "Moraa University EER Model"
    info.project = "Moraa University Database System"
    info.author = "Moraa University DB project"
    info.version = "1.0"
    info.dateCreated = now
    info.dateChanged = now
    info.description = "Six tables of the moraa_university schema with foreign keys."
    info.name = "Properties"

    step("rebind references", lambda: rebind_references(schema, {}))

    # 4. diagram with figures ---------------------------------------------
    if len(model.diagrams) == 0:
        model.diagrams.append(grt.classes.workbench_physical_Diagram())
    diagram = model.diagrams[0]
    diagram.name = "EER Diagram"
    diagram.zoom = 1.0
    log("diagram", diagram.name)

    figures = {}

    def make_figures():
        for table in schema.tables:
            fig = grt.classes.workbench_physical_TableFigure()
            fig.name = table.name
            fig.table = table
            fig.owner = diagram
            x, y = POS.get(table.name, (40, 40))
            fig.left = float(x)
            fig.top = float(y)
            fig.width = float(TABLE_W)
            fig.height = float(HEAD_H + ROW_H * len(table.columns) + 8)
            fig.color = "#98BFDA"
            fig.visible = 1
            diagram.figures.append(fig)
            figures[table.name] = fig
        return len(diagram.figures)

    step("make figures", make_figures)

    def make_connections():
        count = 0
        for table in schema.tables:
            for fk in table.foreignKeys:
                line = grt.classes.workbench_physical_Connection()
                line.caption = fk.name
                line.foreignKey = fk
                line.owner = diagram
                line.startFigure = figures[fk.referencedTable.name]
                line.endFigure = figures[table.name]
                line.visible = 1
                diagram.connections.append(line)
                count += 1
        return count

    step("make connections", make_connections)

    def make_layer():
        layer = grt.classes.workbench_physical_Layer()
        layer.name = "Tables"
        layer.owner = diagram
        for table in schema.tables:
            layer.figures.append(figures[table.name])
        diagram.layers.append(layer)
        return len(diagram.layers)

    step("make layer", make_layer)

    top = max(POS[t.name][1] + HEAD_H + ROW_H * len(t.columns) + 8
              for t in schema.tables for _ in [0]) if schema.tables else 0
    right = max(POS[t.name][0] + TABLE_W for t in schema.tables) if schema.tables else 0
    diagram.width = float(right + 200)
    diagram.height = float(top + 200)

    # 5. save --------------------------------------------------------------
    size = step("save", lambda: save_model(doc))
    if size is None:
        raise SystemExit("save failed")

    # 6. read the file back as Workbench wrote it --------------------------
    def verify(path):
        import re
        import zipfile
        text = zipfile.ZipFile(path).read("document.mwb.xml").decode("utf-8", "replace")
        ids = {m.strip("{}").upper() for m in re.findall(r'id="([^"]+)"', text)}
        links = re.findall(r"<link[^>]*>([^<]*)</link>", text)
        bad = [l for l in links
               if re.match(r"^\{?[0-9A-Fa-f-]{36}\}?$", l)
               and l.strip("{}").upper() not in ids]
        return {
            "tables": text.count('struct-name="db.mysql.Table"'),
            "figures": text.count('struct-name="workbench.physical.TableFigure"'),
            "connections": text.count('struct-name="workbench.physical.Connection"'),
            "dangling": len(bad),
            "sample": bad[:3],
        }

    log("verify", step("verify", lambda: verify(OUT)))
    log("result", "%s bytes" % size)


try:
    main()
except Exception:
    log("FATAL", traceback.format_exc().replace("\n", " | "))
finally:
    _fh.close()
