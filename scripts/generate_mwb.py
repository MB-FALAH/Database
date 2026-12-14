"""
Generate an editable MySQL Workbench model file (.mwb) for the
moraa_university schema on MySQL Server 26.10 (port 3307).

The file holds a full physical model: schema, six tables with every column,
primary keys, unique keys, foreign keys, a diagram with one figure for each
table and one connection line for each foreign key.

Usage:
    python scripts/generate_mwb.py [output.mwb]
"""

import datetime
import os
import re
import subprocess
import sys
import uuid
import zipfile

MYSQL = r"C:\Program Files\MySQL\MySQL Server 26.10\bin\mysql.exe"
HOST, PORT, USER, PASSWORD = "127.0.0.1", "3307", "root", "1234"
SCHEMA = "moraa_university"

TABLES = ["department", "student", "instructor", "course", "enrollment", "grade"]

# Grid layout in Workbench diagram units. One column of tables per x value,
# one row per y value. No two boxes touch.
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

# Struct checksums of the MySQL Workbench 1.4.4 model format. They come from
# the model sample that ships with Workbench and are the same for every object
# of a struct type.
CS = {
    "workbench.Document": "0x7131bf99",
    "workbench.logical.Model": "0xf4220370",
    "workbench.physical.Model": "0x5f896d18",
    "db.mysql.Catalog": "0x82ad3466",
    "db.mysql.Schema": "0x20b94c22",
    "db.mysql.Table": "0x4564421a",
    "db.mysql.Column": "0xba88e21c",
    "db.mysql.Index": "0xdb1989cd",
    "db.mysql.IndexColumn": "0x62630b3c",
    "db.mysql.ForeignKey": "0x70a8fc40",
    "workbench.physical.Diagram": "0x232c2434",
    "workbench.physical.Layer": "0x1d14ca4b",
    "workbench.physical.TableFigure": "0x3b14eccb",
    "workbench.physical.Connection": "0x9baebc92",
    "app.DocumentInfo": "0xbba780b8",
    "app.PageSettings": "0x7dc77977",
}

# information_schema DATA_TYPE -> Workbench simple datatype link and parameters
TYPE_MAP = {
    "int": ("int", None, None),
    "bigint": ("bigint", None, None),
    "smallint": ("smallint", None, None),
    "tinyint": ("tinyint", None, None),
    "mediumint": ("mediumint", None, None),
    "varchar": ("varchar", "length", None),
    "char": ("char", "length", None),
    "text": ("text", None, None),
    "longtext": ("longtext", None, None),
    "date": ("date", None, None),
    "datetime": ("datetime", None, None),
    "timestamp": ("timestamp", None, None),
    "time": ("time", None, None),
    "decimal": ("decimal", "precision", "scale"),
    "double": ("double", None, None),
    "float": ("float", None, None),
    "boolean": ("boolean", None, None),
    "json": ("json", None, None),
    "enum": ("enum", None, None),
}


def new_id():
    return str(uuid.uuid4()).upper()


def esc(text):
    text = str(text)
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


class Node:
    """Tiny helper that writes GRT XML with the right indentation."""

    def __init__(self, name, attrs=None):
        self.name = name
        self.attrs = attrs or {}
        self.children = []
        self.text = None

    def add(self, child):
        self.children.append(child)
        return child

    def render(self, depth=0):
        pad = "  " * depth
        attrs = "".join(f' {k}="{esc(v)}"' for k, v in self.attrs.items())
        if self.text is not None and not self.children:
            return f"{pad}<{self.name}{attrs}>{esc(self.text)}</{self.name}>"
        if not self.children:
            return f"{pad}<{self.name}{attrs}/>"
        inner = "\n".join(c.render(depth + 1) for c in self.children)
        return f"{pad}<{self.name}{attrs}>\n{inner}\n{pad}</{self.name}>"


def val(kind, key=None, value=None):
    attrs = {"type": kind}
    if key:
        attrs["key"] = key
    n = Node("value", attrs)
    if value is not None:
        n.text = value
    return n


def obj(struct, oid=None, key=None):
    attrs = {"type": "object", "struct-name": struct}
    if oid:
        attrs["id"] = oid
        attrs["struct-checksum"] = CS[struct]
    if key:
        attrs["key"] = key
    return Node("value", attrs)


def obj_list(struct, key):
    n = Node("value", {"type": "list", "content-type": "object",
                       "content-struct-name": struct, "key": key})
    return n


def str_list(key):
    return Node("value", {"type": "list", "content-type": "string", "key": key})


def dict_val(key):
    return Node("value", {"type": "dict", "key": key})


def link(struct, key, target):
    n = Node("link", {"type": "object", "struct-name": struct, "key": key})
    n.text = target
    return n


# ---------------------------------------------------------------------------
# live schema
# ---------------------------------------------------------------------------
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


def parse_type(column_type):
    """'varchar(100)' -> ('varchar', '100'), 'decimal(4,2)' -> ('decimal','4,2')"""
    m = re.match(r"([a-z]+)(?:\(([^)]*)\))?", column_type.lower())
    base = m.group(1) if m else column_type.lower()
    args = m.group(2) if m and m.group(2) else ""
    return base, args


def load_schema():
    tables = {t: {"name": t, "columns": [], "indices": [], "fks": []} for t in TABLES}

    for (table, name, ctype, nullable, default, extra, comment) in query(
        "SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, "
        "EXTRA, COLUMN_COMMENT FROM information_schema.COLUMNS "
        f"WHERE TABLE_SCHEMA='{SCHEMA}' AND TABLE_NAME IN ("
        + ",".join(f"'{t}'" for t in TABLES) + ") ORDER BY TABLE_NAME, ORDINAL_POSITION"
    ):
        base, args = parse_type(ctype)
        length = precision = scale = -1
        if base in ("varchar", "char") and args:
            length = int(args)
        elif base == "decimal" and args:
            parts = args.split(",")
            precision = int(parts[0])
            scale = int(parts[1]) if len(parts) > 1 else 0
        tables[table]["columns"].append({
            "name": name,
            "base": base,
            "length": length,
            "precision": precision,
            "scale": scale,
            "notnull": nullable.upper() == "NO",
            "default": "" if default is None or default == "NULL" else default,
            "default_null": default is None,
            "auto": "auto_increment" in extra.lower(),
            "comment": "" if comment == "NULL" else comment,
        })

    # indices, in constraint order
    idx_rows = query(
        "SELECT TABLE_NAME, INDEX_NAME, NON_UNIQUE, SEQ_IN_INDEX, COLUMN_NAME, INDEX_TYPE "
        "FROM information_schema.STATISTICS "
        f"WHERE TABLE_SCHEMA='{SCHEMA}' AND TABLE_NAME IN ("
        + ",".join(f"'{t}'" for t in TABLES) + ") ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX"
    )
    index_map = {}
    for table, iname, non_unique, _seq, col, itype in idx_rows:
        key = (table, iname)
        if key not in index_map:
            index_map[key] = {"name": iname, "unique": non_unique == "0",
                              "primary": iname == "PRIMARY", "type": itype,
                              "columns": []}
            tables[table]["indices"].append(index_map[key])
        index_map[key]["columns"].append(col)

    for table, cname, col, ref_table, ref_col, delete_rule, update_rule in query(
        "SELECT k.TABLE_NAME, k.CONSTRAINT_NAME, k.COLUMN_NAME, "
        "k.REFERENCED_TABLE_NAME, k.REFERENCED_COLUMN_NAME, "
        "r.DELETE_RULE, r.UPDATE_RULE FROM information_schema.KEY_COLUMN_USAGE k "
        "JOIN information_schema.REFERENTIAL_CONSTRAINTS r "
        "ON r.CONSTRAINT_SCHEMA=k.CONSTRAINT_SCHEMA "
        "AND r.CONSTRAINT_NAME=k.CONSTRAINT_NAME "
        f"WHERE k.TABLE_SCHEMA='{SCHEMA}' AND k.REFERENCED_TABLE_NAME IS NOT NULL "
        "ORDER BY k.TABLE_NAME, k.CONSTRAINT_NAME, k.ORDINAL_POSITION"
    ):
        fks = tables[table]["fks"]
        if fks and fks[-1]["name"] == cname:
            fks[-1]["columns"].append(col)
            fks[-1]["ref_columns"].append(ref_col)
        else:
            fks.append({"name": cname, "columns": [col], "ref_table": ref_table,
                        "ref_columns": [ref_col], "delete_rule": delete_rule,
                        "update_rule": update_rule})

    return tables


# ---------------------------------------------------------------------------
# model builders
# ---------------------------------------------------------------------------
def column_node(col, table_id, cid):
    o = obj("db.mysql.Column", cid)
    o.add(val("int", "autoIncrement", 1 if col["auto"] else 0))
    o.add(val("string", "expression", ""))
    o.add(val("int", "generated", 0))
    o.add(val("string", "generatedStorage", ""))
    o.add(val("string", "characterSetName", ""))
    o.add(obj_list("db.CheckConstraint", "checks"))
    o.add(val("string", "collationName", ""))
    o.add(val("string", "datatypeExplicitParams", ""))
    o.add(val("string", "defaultValue", col["default"]))
    o.add(val("int", "defaultValueIsNull", 1 if col["default_null"] else 0))
    o.add(str_list("flags"))
    o.add(val("int", "isNotNull", 1 if col["notnull"] else 0))
    o.add(val("int", "length", col["length"]))
    o.add(val("int", "precision", col["precision"]))
    o.add(val("int", "scale", col["scale"]))
    base = col["base"] if col["base"] in TYPE_MAP else "varchar"
    o.add(link("db.SimpleDatatype", "simpleType",
               "com.mysql.rdbms.mysql.datatype." + TYPE_MAP[base][0]))
    o.add(val("string", "comment", col["comment"]))
    o.add(val("string", "name", col["name"]))
    o.add(val("string", "oldName", col["name"]))
    o.add(link("GrtObject", "owner", table_id))
    return o, cid


def index_node(index, col_ids, table_id):
    iid = new_id()
    o = obj("db.mysql.Index", iid)
    o.add(val("string", "algorithm", ""))
    cols = o.add(obj_list("db.mysql.IndexColumn", "columns"))
    for cname in index["columns"]:
        ic = obj("db.mysql.IndexColumn", new_id())
        ic.add(val("int", "columnLength", 0))
        ic.add(val("string", "comment", ""))
        ic.add(val("int", "descend", 0))
        ic.add(val("string", "expression", ""))
        ic.add(link("db.Column", "referencedColumn", col_ids[cname]))
        ic.add(val("string", "name", ""))
        ic.add(link("GrtObject", "owner", iid))
        cols.add(ic)
    o.add(val("string", "indexKind", ""))
    o.add(val("int", "keyBlockSize", 0))
    o.add(val("string", "lockOption", ""))
    o.add(val("int", "visible", 1))
    o.add(val("string", "withParser", ""))
    o.add(val("string", "comment", ""))
    o.add(val("int", "deferability", 0))
    # Workbench stores the SQL type of the index. PRIMARY is reported as
    # PRIMARY, a normal or unique key as BTREE.
    o.add(val("string", "indexType", "PRIMARY" if index["primary"] else "BTREE"))
    o.add(val("int", "isPrimary", 1 if index["primary"] else 0))
    o.add(val("string", "name", index["name"]))
    o.add(val("int", "unique", 1 if (index["unique"] and not index["primary"]) else 0))
    o.add(val("int", "commentedOut", 0))
    o.add(val("string", "createDate", ""))
    o.add(dict_val("customData"))
    o.add(val("string", "lastChangeDate", ""))
    o.add(val("int", "modelOnly", 0))
    o.add(link("GrtNamedObject", "owner", table_id))
    o.add(val("string", "temp_sql", ""))
    o.add(val("string", "oldName", index["name"]))
    return o, iid


def foreign_key_node(fk, col_ids, ref_table_id, ref_col_ids, index_id, table_id):
    fid = new_id()
    o = obj("db.mysql.ForeignKey", fid)
    o.add(link("db.mysql.Table", "referencedTable", ref_table_id))
    cols = o.add(obj_list("db.Column", "columns"))
    for cname in fk["columns"]:
        n = Node("link", {"type": "object"})
        n.text = col_ids[cname]
        cols.add(n)
    o.add(dict_val("customData"))
    o.add(val("int", "deferability", 0))
    o.add(val("string", "deleteRule", fk["delete_rule"]))
    o.add(link("db.Index", "index", index_id))
    first = col_ids[fk["columns"][0]]
    del first
    o.add(val("int", "mandatory", 0))
    o.add(val("int", "many", 1))
    o.add(val("int", "modelOnly", 0))
    o.add(link("db.Table", "owner", table_id))
    refs = o.add(obj_list("db.Column", "referencedColumns"))
    for cname in fk["ref_columns"]:
        n = Node("link", {"type": "object"})
        n.text = ref_col_ids[cname]
        refs.add(n)
    o.add(val("int", "referencedMandatory", 0))
    o.add(val("string", "updateRule", fk["update_rule"]))
    o.add(val("string", "comment", ""))
    o.add(val("string", "name", fk["name"]))
    o.add(val("string", "oldName", fk["name"]))
    return o, fid


def build_model(tables):
    doc_id = new_id()
    logical_id = new_id()
    physical_id = new_id()
    catalog_id = new_id()
    schema_id = new_id()
    diagram_id = new_id()
    root_layer_id = new_id()
    layer_id = new_id()

    doc = obj("workbench.Document", doc_id)

    logical = obj("workbench.logical.Model", logical_id, key="logicalModel")
    logical.add(obj_list("workbench.logical.Diagram", "diagrams"))
    logical.add(dict_val("customData"))
    logical.add(obj_list("model.Marker", "markers"))
    logical.add(dict_val("options"))
    logical.add(val("string", "name", ""))
    logical.add(link("GrtObject", "owner", doc_id))
    doc.add(logical)

    doc.add(obj_list("workbench.OverviewPanel", "overviewPanels"))

    physicals = doc.add(obj_list("workbench.physical.Model", "physicalModels"))
    physical = obj("workbench.physical.Model", physical_id)

    catalog = obj("db.mysql.Catalog", catalog_id, key="catalog")
    catalog.add(obj_list("db.mysql.LogFileGroup", "logFileGroups"))
    schemata = catalog.add(obj_list("db.mysql.Schema", "schemata"))
    schema = obj("db.mysql.Schema", schema_id)
    schema.add(obj_list("db.mysql.RoutineGroup", "routineGroups"))
    schema.add(obj_list("db.mysql.Routine", "routines"))
    schema.add(obj_list("db.mysql.Sequence", "sequences"))
    schema.add(obj_list("db.mysql.StructuredDatatype", "structuredTypes"))
    schema.add(obj_list("db.mysql.Synonym", "synonyms"))
    tables_list = schema.add(obj_list("db.mysql.Table", "tables"))

    table_ids = {t: new_id() for t in TABLES}
    col_ids = {t: {} for t in TABLES}
    ref_col_ids = {t: {} for t in TABLES}

    # First pass: ids for every column, so foreign keys can point at columns of
    # tables that come later in the list.
    for t in TABLES:
        for c in tables[t]["columns"]:
            col_ids[t][c["name"]] = new_id()
        ref_col_ids[t] = dict(col_ids[t])

    table_nodes = {}
    index_ids = {t: {} for t in TABLES}

    for t in TABLES:
        info = tables[t]
        tbl = obj("db.mysql.Table", table_ids[t])
        tbl.add(val("string", "avgRowLength", ""))
        tbl.add(val("int", "checksum", 0))

        cols = tbl.add(obj_list("db.mysql.Column", "columns"))
        for c in info["columns"]:
            node, _cid = column_node(c, table_ids[t], col_ids[t][c["name"]])
            cols.add(node)

        tbl.add(val("string", "comment", ""))
        tbl.add(val("string", "connectionString", ""))
        tbl.add(dict_val("customData"))
        tbl.add(val("string", "defaultCharacterSetName", "utf8mb4"))
        tbl.add(val("string", "defaultCollationName", "utf8mb4_unicode_ci"))
        tbl.add(val("string", "delayKeyWrite", ""))

        fks_node = tbl.add(obj_list("db.mysql.ForeignKey", "foreignKeys"))
        fk_nodes = []
        fk_ids = []
        for fk in info["fks"]:
            # the index that backs the FK: reuse the matching index when the
            # database has one, otherwise make a non-unique BTREE index
            backing = None
            for idx in info["indices"]:
                if idx["columns"] == fk["columns"]:
                    backing = idx
                    break
            if backing is None:
                backing = {"name": fk["name"] + "_idx", "unique": False,
                           "primary": False, "type": "BTREE",
                           "columns": list(fk["columns"])}
                info["indices"].append(backing)
            fk_nodes.append((fk, backing))

        indices = tbl.add(obj_list("db.mysql.Index", "indices"))
        for idx in info["indices"]:
            node, iid = index_node(idx, col_ids[t], table_ids[t])
            indices.add(node)
            index_ids[t][idx["name"]] = iid

        for fk, backing in fk_nodes:
            node, fid = foreign_key_node(
                fk, col_ids[t], table_ids[fk["ref_table"]],
                ref_col_ids[fk["ref_table"]], index_ids[t][backing["name"]],
                table_ids[t])
            fks_node.add(node)
            fk_ids.append((fk, fid))

        tbl.add(val("int", "isStub", 0))
        tbl.add(val("int", "isSystem", 0))
        tbl.add(val("int", "isTemporary", 0))
        tbl.add(val("int", "modelOnly", 0))
        tbl.add(val("string", "nextAutoInc", ""))
        tbl.add(dict_val("options"))
        tbl.add(obj_list("db.mysql.PartitionDefinition", "partitionDefinitions"))
        tbl.add(val("int", "partitionCount", 0))
        tbl.add(val("string", "partitionExpression", ""))
        tbl.add(val("string", "partitionKeyAlgorithm", ""))
        tbl.add(val("string", "partitionType", ""))
        tbl.add(val("string", "password", ""))
        tbl.add(link("db.Index", "primaryKey", index_ids[t].get("PRIMARY", "")))
        tbl.add(val("string", "raidChunkSize", ""))
        tbl.add(val("string", "raidChunks", ""))
        tbl.add(val("string", "raidType", ""))
        tbl.add(val("string", "rowFormat", ""))
        tbl.add(val("int", "statsAutoRecalc", -1))
        tbl.add(val("int", "statsPersistent", -1))
        tbl.add(val("int", "statsSamplePages", -1))
        tbl.add(val("int", "subpartitionCount", 0))
        tbl.add(val("string", "subpartitionExpression", ""))
        tbl.add(val("string", "subpartitionKeyAlgorithm", ""))
        tbl.add(val("string", "subpartitionType", ""))
        tbl.add(val("string", "tableDataDir", ""))
        tbl.add(val("string", "tableEngine", "InnoDB"))
        tbl.add(val("string", "tableIndexDir", ""))
        tbl.add(val("string", "tableSpace", ""))
        tbl.add(obj_list("db.mysql.Trigger", "triggers"))
        tbl.add(val("string", "name", t))
        tbl.add(val("string", "oldName", t))
        tbl.add(link("GrtObject", "owner", schema_id))

        table_nodes[t] = tbl
        table_nodes[t]._fk_ids = fk_ids

    for t in TABLES:
        tables_list.add(table_nodes[t])

    schema.add(obj_list("db.mysql.View", "views"))
    schema.add(val("string", "comment", ""))
    schema.add(val("string", "defaultCharacterSetName", "utf8mb4"))
    schema.add(val("string", "defaultCollationName", "utf8mb4_unicode_ci"))
    schema.add(val("string", "name", SCHEMA))
    schema.add(val("string", "oldName", SCHEMA))
    schema.add(link("GrtObject", "owner", catalog_id))
    schemata.add(schema)

    catalog.add(val("string", "name", ""))
    catalog.add(link("GrtObject", "owner", physical_id))
    physical.add(catalog)

    # ---- diagram ----
    diagrams = physical.add(obj_list("workbench.physical.Diagram", "diagrams"))
    diagram = obj("workbench.physical.Diagram", diagram_id)
    diagram.add(val("int", "closed", 0))

    figure_ids = {t: new_id() for t in TABLES}

    connections = diagram.add(obj_list("model.Connection", "connections"))
    for t in TABLES:
        for fk, fid in table_nodes[t]._fk_ids:
            conn = obj("workbench.physical.Connection", new_id())
            conn.add(val("string", "caption", fk["name"]))
            conn.add(val("real", "captionXOffs", 0))
            conn.add(val("real", "captionYOffs", 0))
            conn.add(val("string", "comment", ""))
            conn.add(val("real", "endCaptionXOffs", 0))
            conn.add(val("real", "endCaptionYOffs", 0))
            conn.add(val("string", "extraCaption", ""))
            conn.add(val("real", "extraCaptionXOffs", 0))
            conn.add(val("real", "extraCaptionYOffs", 0))
            conn.add(link("db.ForeignKey", "foreignKey", fid))
            conn.add(val("real", "middleSegmentOffset", 0))
            conn.add(val("real", "startCaptionXOffs", 0))
            conn.add(val("real", "startCaptionYOffs", 0))
            conn.add(val("int", "drawSplit", 0))
            # the start of a line sits on the "one" table, the crow's foot on
            # the "many" table
            conn.add(link("model.Figure", "endFigure", figure_ids[t]))
            conn.add(link("model.Figure", "startFigure", figure_ids[fk["ref_table"]]))
            conn.add(link("model.Diagram", "owner", diagram_id))
            conn.add(val("int", "visible", 1))
            conn.add(val("string", "name", ""))
            connections.add(conn)

    figures = diagram.add(obj_list("model.Figure", "figures"))
    max_bottom = 0
    max_right = 0
    for t in TABLES:
        x, y = POS[t]
        ncols = len(tables[t]["columns"])
        height = HEAD_H + ROW_H * ncols + 8
        fig = obj("workbench.physical.TableFigure", figure_ids[t])
        fig.add(val("int", "columnsExpanded", 1))
        fig.add(val("int", "foreignKeysExpanded", 0))
        fig.add(val("int", "indicesExpanded", 0))
        fig.add(val("int", "summarizeDisplay", -1))
        fig.add(link("db.Table", "table", table_ids[t]))
        fig.add(val("int", "triggersExpanded", 0))
        fig.add(val("string", "color", "#98BFDA"))
        fig.add(val("int", "expanded", 1))
        fig.add(val("real", "height", height))
        fig.add(link("model.Layer", "layer", layer_id))
        fig.add(val("real", "left", x))
        fig.add(val("int", "locked", 0))
        fig.add(val("int", "manualSizing", 0))
        fig.add(val("real", "top", y))
        fig.add(val("real", "width", TABLE_W))
        fig.add(link("model.Diagram", "owner", diagram_id))
        fig.add(val("int", "visible", 1))
        fig.add(val("string", "name", t))
        figures.add(fig)
        max_bottom = max(max_bottom, y + height)
        max_right = max(max_right, x + TABLE_W)

    diagram.add(val("real", "height", max_bottom + 200))

    layers = diagram.add(obj_list("model.Layer", "layers"))
    main_layer = obj("workbench.physical.Layer", layer_id)
    main_layer.add(val("string", "color", "#d5fefc"))
    main_layer.add(val("string", "description", ""))
    layer_figures = main_layer.add(obj_list("model.Figure", "figures"))
    for t in TABLES:
        n = Node("link", {"type": "object"})
        n.text = figure_ids[t]
        layer_figures.add(n)
    main_layer.add(obj_list("model.Group", "groups"))
    main_layer.add(val("real", "height", max_bottom))
    main_layer.add(val("real", "left", 0))
    main_layer.add(obj_list("model.Layer", "subLayers"))
    main_layer.add(val("real", "top", 0))
    main_layer.add(val("real", "width", max_right))
    main_layer.add(link("model.Diagram", "owner", diagram_id))
    main_layer.add(val("int", "visible", 1))
    main_layer.add(val("string", "name", "Tables"))
    layers.add(main_layer)

    diagram.add(val("string", "name", "EER Diagram"))
    options = diagram.add(dict_val("options"))
    options.add(val("int", "ShowGrid", 1))
    diagram.add(link("model.Model", "owner", physical_id))

    root_layer = obj("workbench.physical.Layer", root_layer_id, key="rootLayer")
    root_layer.add(val("string", "color", ""))
    root_layer.add(val("string", "description", ""))
    root_layer.add(obj_list("model.Figure", "figures"))
    root_layer.add(obj_list("model.Group", "groups"))
    root_layer.add(val("real", "height", max_bottom + 200))
    root_layer.add(val("real", "left", 0))
    root_layer.add(obj_list("model.Layer", "subLayers"))
    root_layer.add(val("real", "top", 0))
    root_layer.add(val("real", "width", max_right))
    root_layer.add(link("model.Diagram", "owner", diagram_id))
    root_layer.add(val("int", "visible", 1))
    root_layer.add(val("string", "name", "root"))
    diagram.add(root_layer)

    diagram.add(val("real", "width", max_right + 200))
    diagram.add(val("real", "x", 0))
    diagram.add(val("real", "y", 0))
    diagram.add(val("real", "zoom", 1))
    diagrams.add(diagram)

    physical.add(val("string", "name", "moraa_university"))
    physical.add(link("GrtObject", "owner", doc_id))
    physicals.add(physical)

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    info = obj("app.DocumentInfo", new_id(), key="info")
    info.add(val("string", "author", "Moraa University DB project"))
    info.add(val("string", "caption", "Moraa University EER Model"))
    info.add(val("string", "dateChanged", now))
    info.add(val("string", "dateCreated", now))
    info.add(val("string", "description",
                 "Six tables of the moraa_university schema with foreign keys."))
    info.add(val("string", "project", "Moraa University Database System"))
    info.add(val("string", "version", "1.0"))
    info.add(val("string", "name", "Properties"))
    info.add(link("GrtObject", "owner", doc_id))
    doc.add(info)

    page = obj("app.PageSettings", new_id(), key="pageSettings")
    page.add(val("real", "marginBottom", 14.46))
    page.add(val("real", "marginLeft", 6.35))
    page.add(val("real", "marginRight", 6.35))
    page.add(val("real", "marginTop", 6.35))
    page.add(val("string", "orientation", "landscape"))
    page.add(link("app.PaperType", "paperType", "com.mysql.wb.papertype.a3"))
    page.add(val("real", "scale", 5))
    page.add(val("string", "name", ""))
    page.add(link("GrtObject", "owner", doc_id))
    doc.add(page)

    doc.add(val("string", "name", ""))

    root = Node("data", {"grt_format": "2.0",
                         "document_type": "MySQL Workbench Model",
                         "version": "1.4.4"})
    root.add(doc)
    return root


# ---------------------------------------------------------------------------
# checks
# ---------------------------------------------------------------------------
def check(xml_text, tables):
    import xml.etree.ElementTree as ET

    problems = []
    try:
        tree = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise SystemExit(f"XML does not parse: {exc}")

    ids = {e.get("id") for e in tree.iter("value") if e.get("id")}
    uuid_re = re.compile(r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-")
    for e in tree.iter("link"):
        target = (e.text or "").strip()
        # links that start with a UUID point at another model object; anything
        # else (com.mysql.rdbms...) is a built-in Workbench object name
        if target and uuid_re.match(target) and target not in ids:
            problems.append(f"link to missing object: {target}")
    if len(ids) < 10:
        problems.append("too few objects")

    # figure rectangles must not overlap
    rects = []
    for fig in tree.iter("value"):
        if fig.get("struct-name") != "workbench.physical.TableFigure":
            continue
        get = {}
        for v in fig:
            if v.get("key") in ("left", "top", "width", "height"):
                get[v.get("key")] = float(v.text)
        rects.append((get["left"], get["top"],
                      get["left"] + get["width"], get["top"] + get["height"]))
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                problems.append(f"figures overlap: {a} and {b}")

    return problems


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        "diagrams", "Moraa_University_Model.mwb")
    tables = load_schema()
    root = build_model(tables)
    xml_text = '<?xml version="1.0"?>\n' + root.render() + "\n"

    problems = check(xml_text, tables)
    if problems:
        for p in problems:
            print("PROBLEM:", p)
        raise SystemExit(1)

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("document.mwb.xml", xml_text)
        z.writestr("lock", "")

    ncols = sum(len(tables[t]["columns"]) for t in TABLES)
    nfks = sum(len(tables[t]["fks"]) for t in TABLES)
    print(f"wrote {out} ({os.path.getsize(out):,} bytes)")
    print(f"{len(TABLES)} tables, {ncols} columns, {nfks} foreign keys")


if __name__ == "__main__":
    main()
