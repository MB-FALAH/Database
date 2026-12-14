"""Make the Dari (Afghan Persian) Word report for the Moraa University project.

Run:  python scripts/generate_report.py
Out:  docs/Moraa_University_Project_Report.docx   (right-to-left, Dari)

All body text is Dari. Technical names (MySQL, Express, EER, CRUD) stay in
Latin letters on purpose.
"""

import os
import struct

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "docs", "Moraa_University_Project_Report.docx")
IMAGE = os.path.join(BASE, "diagrams", "Moraa_University_ERD.png")

FONT_CANDIDATES = ("Vazirmatn", "Vazirmatn RD", "Vazir", "Tahoma")
ACCENT = RGBColor(0x1F, 0x3B, 0x57)

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa(text):
    """Write numbers with Dari digits."""
    return str(text).translate(FA_DIGITS)


def pick_font():
    fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    try:
        names = [n.lower() for n in os.listdir(fonts)]
    except OSError:
        return "Tahoma"
    for candidate in FONT_CANDIDATES:
        key = candidate.lower().replace(" ", "")
        if any(key in n.replace(" ", "") for n in names):
            return candidate
    return "Tahoma"


FONT = pick_font()


# --------------------------------------------------------------------------- #
# low level helpers
# --------------------------------------------------------------------------- #
def run_font(run, size=None, bold=None, color=None, font=None):
    name = font or FONT
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), name)
    if size:
        run.font.size = Pt(size)
        szcs = rpr.find(qn("w:szCs"))
        if szcs is None:
            szcs = OxmlElement("w:szCs")
            rpr.append(szcs)
        szcs.set(qn("w:val"), str(int(size * 2)))
    if bold is not None:
        run.font.bold = bold
        bcs = rpr.find(qn("w:bCs"))
        if bcs is None:
            bcs = OxmlElement("w:bCs")
            rpr.append(bcs)
        bcs.set(qn("w:val"), "1" if bold else "0")
    if color is not None:
        run.font.color.rgb = color


def rtl(paragraph, align=WD_ALIGN_PARAGRAPH.RIGHT):
    """Right alignment plus the Word right-to-left flag."""
    paragraph.alignment = align
    ppr = paragraph._p.get_or_add_pPr()
    for tag in ("w:bidi",):
        el = ppr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            ppr.append(el)
        el.set(qn("w:val"), "1")
    # keep the bidi flag last in pPr so Word keeps the order it expects
    return paragraph


def rtl_run(run):
    rpr = run._element.get_or_add_rPr()
    if rpr.find(qn("w:rtl")) is None:
        el = OxmlElement("w:rtl")
        el.set(qn("w:val"), "1")
        rpr.append(el)


def para(doc, text, size=12, bold=False, align=WD_ALIGN_PARAGRAPH.RIGHT,
         space_after=6, space_before=0, color=None, style=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    rtl(p, align)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.line_spacing = 1.35
    if text:
        run = p.add_run(text)
        run_font(run, size, bold, color)
        rtl_run(run)
    return p


def ltr_para(doc, text, size=10, align=WD_ALIGN_PARAGRAPH.LEFT, mono=True):
    """Latin code, paths and folder trees keep left-to-right direction."""
    p = doc.add_paragraph()
    p.alignment = align
    ppr = p._p.get_or_add_pPr()
    bidi = ppr.find(qn("w:bidi"))
    if bidi is not None:
        bidi.set(qn("w:val"), "0")
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.1
    run = p.add_run(text)
    run_font(run, size, font="Consolas" if mono else FONT)
    return p


def heading(doc, text, level=1):
    style = "Heading 1" if level == 1 else "Heading 2"
    p = doc.add_paragraph(style=style)
    rtl(p)
    p.paragraph_format.space_before = Pt(16 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(text)
    size = 16 if level == 1 else 13
    run_font(run, size, True, ACCENT)
    rtl_run(run)
    return p


def bullets(doc, items, size=12):
    for item in items:
        p = para(doc, "•  " + item, size=size, space_after=3)
        p.paragraph_format.right_indent = Pt(0)
        p.paragraph_format.left_indent = Pt(18)


def steps(doc, items, size=12):
    for number, (lead, body) in enumerate(items, 1):
        p = doc.add_paragraph()
        rtl(p)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.35
        r1 = p.add_run(fa(number) + ". ")
        run_font(r1, size, True)
        rtl_run(r1)
        r2 = p.add_run(lead + " — ")
        run_font(r2, size, True)
        rtl_run(r2)
        r3 = p.add_run(body)
        run_font(r3, size)
        rtl_run(r3)


def rtl_table(table):
    tblpr = table._tbl.tblPr
    if tblpr.find(qn("w:bidiVisual")) is None:
        el = OxmlElement("w:bidiVisual")
        tblpr.append(el)


def fixed_layout(table, widths):
    """Keep the column widths we ask for, and repeat the head row on a
    new page when a long table continues."""
    tblpr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblpr.append(layout)
    total = OxmlElement("w:tblW")
    total.set(qn("w:w"), str(int(sum(widths) * 1440)))
    total.set(qn("w:type"), "dxa")
    tblpr.append(total)
    grid = table._tbl.tblGrid
    for col, width in zip(grid.findall(qn("w:gridCol")), widths):
        col.set(qn("w:w"), str(int(width * 1440)))
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = Inches(width)
    head = table.rows[0]
    trpr = head._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    trpr.append(header)


def keep_next(*paragraphs):
    for p in paragraphs:
        p.paragraph_format.keep_with_next = True


def table(doc, headers, rows, widths=None, size=10.5, head_size=10.5):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    rtl_table(t)
    for cell, header in zip(t.rows[0].cells, headers):
        cell.text = ""
        p = cell.paragraphs[0]
        rtl(p, WD_ALIGN_PARAGRAPH.CENTER)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.space_before = Pt(2)
        run = p.add_run(header)
        run_font(run, head_size, True)
        rtl_run(run)
    for row in rows:
        cells = t.add_row().cells
        for index, value in enumerate(row):
            cell = cells[index]
            cell.text = ""
            p = cell.paragraphs[0]
            rtl(p)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            latin = isinstance(value, str) and value.isascii() and any(
                ch.isalnum() for ch in value)
            run = p.add_run(value if isinstance(value, str) else str(value))
            run_font(run, size, font="Consolas" if latin and index else FONT)
            if not latin:
                rtl_run(run)
    if widths:
        fixed_layout(t, widths)
    return t


def caption(doc, text):
    p = para(doc, text, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER,
             space_before=4, space_after=10)
    return p


# --------------------------------------------------------------------------- #
# document
# --------------------------------------------------------------------------- #
def build():
    doc = Document()

    # page and default style
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)
    section.top_margin = Inches(0.9)
    section.bottom_margin = Inches(0.9)
    sectpr = section._sectPr
    sect_bidi = OxmlElement("w:bidi")
    sect_bidi.set(qn("w:val"), "1")
    sectpr.append(sect_bidi)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(12)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)
    szcs = rpr.find(qn("w:szCs"))
    if szcs is None:
        szcs = OxmlElement("w:szCs")
        rpr.append(szcs)
    szcs.set(qn("w:val"), "24")

    # ---------------- cover page ----------------
    for _ in range(3):
        para(doc, "", space_after=0)

    para(doc, "پوهنتون مورا", size=15, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    para(doc, "پروژه سیستم‌های دیتابیس", size=13,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=26, color=ACCENT)

    para(doc, "گزارش پروژه سیستم دیتابیس پوهنتون مورا", size=26, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10, color=ACCENT)
    para(doc, "طراحی و پیاده‌سازی پایگاه داده دانشگاهی", size=15,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=40)

    for label, value in (("نویسنده", "مهداد فلاح"),
                         ("تاریخ", "۱۴ دسمبر ۲۰۲۶"),
                         ("کورس", "سیستم‌های دیتابیس")):
        p = doc.add_paragraph()
        rtl(p, WD_ALIGN_PARAGRAPH.CENTER)
        p.paragraph_format.space_after = Pt(6)
        r1 = p.add_run(label + ": ")
        run_font(r1, 13, True)
        rtl_run(r1)
        r2 = p.add_run(value)
        run_font(r2, 13)
        rtl_run(r2)

    for _ in range(4):
        para(doc, "", space_after=0)
    para(doc, "معلومات تماس: https://github.com/MB-FALAH/Database",
         size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, color=ACCENT)

    doc.add_page_break()

    # ---------------- 1. introduction ----------------
    heading(doc, "۱. مقدمه")
    para(doc, "این گزارش، روند کامل پروژه سیستم دیتابیس پوهنتون مورا را بیان "
              "می‌کند. سیستم برای مدیریت معلومات دانشجویان، استادان، مضامین، "
              "ثبت‌نام‌ها و نمرات ساخته می‌شود. هدف پروژه این است که تمام "
              "عملیات ثبت، جستجو، بروزرسانی و حذف معلومات از یک ساختار منظم و "
              "قابل تصدیق انجام گردد و از تکرار غیرضروری معلومات جلوگیری شود.")
    para(doc, "دیتابیس پروژه شامل ۶ جدول اصلی است: department، student، "
              "instructor، course، enrollment و grade. این جدول‌ها در مجموع ۳۶ "
              "ستون دارند و با ۶ کلید خارجی به هم وصل می‌شوند. به علاوه، ۳ "
              "منظر (view)، ۱ پروسیجر ذخیره‌شده برای محاسبه معدل (sp_StudentGPA) "
              "و ۲ تریگر روی جدول نمرات ساخته شده است.")
    para(doc, "تکنولوژی‌های استفاده‌شده در پروژه قرار ذیل‌اند:")
    bullets(doc, [
        "MySQL Server 26.10.0 — نگهداری داده‌ها روی پورت ۳۳۰۷",
        "Node.js و Express — ساخت API از نوع REST روی پورت ۳۰۰۰",
        "ماژول mysql2 — ارتباط امن با دیتابیس و کوئری‌های پارامتری",
        "HTML، CSS و JavaScript — رابط کاربری برای نمایش و ثبت معلومات",
    ])
    para(doc, "بنابراین سیستم به شکل یک پروژه کامل از دیتابیس تا صفحه وب "
              "پیاده‌سازی شده و برای کار در لابراتوار آماده است.", space_before=6)

    # ---------------- 2. architecture ----------------
    heading(doc, "۲. معماری پروژه")
    para(doc, "معماری پروژه به شکل سه لایه (three-tier) ساخته شده است. هر لایه "
              "وظیفه مشخص دارد و تغییر در یک لایه، لایه‌های دیگر را کمتر "
              "متأثر می‌سازد.")
    heading(doc, "لایه اول — دیتابیس", 2)
    para(doc, "MySQL Server 26.10.0 روی پورت ۳۳۰۷ اجرا می‌شود. این دیتابیس جدول‌ها، "
              "منظرها، پروسیجر ذخیره‌شده و تریگرها را نگه می‌دارد. تمام کارهای "
              "ذخیره و بازیابی داده در این لایه انجام می‌گیرد.")
    heading(doc, "لایه دوم — سرور برنامه (Backend)", 2)
    para(doc, "Node.js با چارچوب Express یک API از نوع REST را روی پورت ۳۰۰۰ "
              "ارائه می‌کند. این لایه درخواست‌ها را دریافت می‌کند، معلومات را "
              "تصدیق (validate) می‌نماید، کوئری را به دیتابیس می‌فرستد و پاسخ "
              "را به شکل JSON برمی‌گرداند. فایل‌های این لایه به شکل کنترلر، "
              "روت و میان‌افزار (middleware) تقسیم شده‌اند.")
    heading(doc, "لایه سوم — رابط کاربری (Frontend)", 2)
    para(doc, "صفحات HTML با CSS و JavaScript ساده در مرورگر اجرا می‌شوند. این "
              "صفحات معلومات را از API می‌گیرند و در جدول‌ها و گزارش‌ها نشان "
              "می‌دهند. هیچ کتابخانه سنگین وب استفاده نشده، تا اجرای پروژه آسان "
              "باقی بماند.")
    heading(doc, "ساختار پوشه‌ها", 2)
    ltr_para(doc, "Moraa_University_DB_System/")
    ltr_para(doc, "├── backend/           Express API")
    ltr_para(doc, "│   ├── app.js         middleware, routes, static files")
    ltr_para(doc, "│   ├── server.js      starts the server")
    ltr_para(doc, "│   ├── db.js          mysql2 connection pool")
    ltr_para(doc, "│   ├── controllers/   one file for each entity and report")
    ltr_para(doc, "│   ├── routes/        one router for each entity")
    ltr_para(doc, "│   ├── middleware/    request log, 404, error handler")
    ltr_para(doc, "│   ├── utils/         validation helpers")
    ltr_para(doc, "│   └── tests/         unit tests (node --test)")
    ltr_para(doc, "├── database/          schema.sql, constraints.sql, sample_data.sql")
    ltr_para(doc, "├── frontend/          index.html, dashboard.html, css/, js/")
    ltr_para(doc, "├── docs/              API.md, NORMALIZATION.md, TESTING.md, MAINTENANCE.md")
    ltr_para(doc, "├── diagrams/          EER diagram PNG and Workbench .mwb model")
    ltr_para(doc, "├── scripts/           backup.sh, restore.sh, report generator")
    ltr_para(doc, "└── docker-compose.yml Docker setup")
    para(doc, "با توجه به این ساختار، هر بخش پروژه جای مشخص دارد و پیدا کردن "
              "فایل‌ها برای تغییر یا اصلاح آسان است.", space_before=6)

    # ---------------- 3. installation ----------------
    heading(doc, "۳. نصب و راه‌اندازی")
    para(doc, "برای اجرای پروژه روی یک کمپیوتر نو، مراحل ذیل به ترتیب انجام "
              "می‌شود:")
    steps(doc, [
        ("نصب MySQL Server 26.10.0",
         "سرور را روی پورت ۳۳۰۷ نصب کنید. این پورت انتخاب شده تا با MySQL یا "
         "MariaDB موجود در سیستم تضاد نداشته باشد. سپس کاربر root و رمز ۱۲۳۴ "
         "را تنظیم نمایید."),
        ("نصب Node.js و npm",
         "نسخه ۱۸ یا بالاتر Node.js را نصب کنید. با اجرای npm -v درست بودن "
         "نصب تصدیق می‌شود."),
        ("اجرای npm install",
         "در پوشه اصلی پروژه دستور npm run install:backend را اجرا کنید تا "
         "بسته‌های Express، cors، dotenv و mysql2 نصب شوند."),
        ("تنظیم فایل .env",
         "در پوشه backend فایل .env را بسازید و مقادیر DB_HOST=127.0.0.1، "
         "DB_PORT=3307، DB_USER=root و DB_PASSWORD=1234 را وارد کنید."),
        ("ساخت دیتابیس",
         "با اجرای npm run db:init جدول‌ها، منظرها، پروسیجر و داده‌های نمونه "
         "ساخته می‌شوند. برای تصدیق ارتباط، npm run db:check را اجرا کنید."),
        ("استارت سرور",
         "با اجرای npm start سرور روی پورت ۳۰۰۰ بالا می‌آید و پیام شروع در "
         "کنسول نمایش داده می‌شود."),
        ("باز کردن مرورگر",
         "آدرس http://localhost:3000 را در مرورگر باز کنید. صفحه اصلی و "
         "داشبورد باید بدون خطا نمایش داده شوند."),
    ])
    para(doc, "در صورت بروز خطای ارتباط، ابتدا اجرا بودن سرور MySQL روی پورت "
              "۳۳۰۷ و درست بودن رمز در فایل .env بررسی می‌شود. همچنان می‌توان "
              "پیام‌های فایل لاگ سرور را برای یافتن سبب خطا مطالعه کرد.",
         space_before=6)

    # ---------------- 4. database design ----------------
    heading(doc, "۴. طراحی دیتابیس")
    para(doc, "دیتابیس moraa_university به شکل نورمال‌شده (تا مرحله سوم) طراحی "
              "شده است. هر جدول یک موجودیت مستقل را نشان می‌دهد و معلومات تکراری "
              "به جدول دیگر منتقل شده است. ستون‌های created_at و updated_at در "
              "تمام جدول‌ها برای پیگیری تاریخ ثبت و تغییر نگهداری می‌شوند.")

    heading(doc, "جدول‌ها و ستون‌ها", 2)
    col_rows = [
        ("department", "DeptID", "INT", "کلید اصلی، AUTO_INCREMENT"),
        ("department", "DeptName", "VARCHAR(100)", "یکتا، NOT NULL"),
        ("department", "created_at", "TIMESTAMP", "پیش‌فرض زمان فعلی"),
        ("department", "updated_at", "TIMESTAMP", "بروزرسانی خودکار"),
        ("student", "StudentID", "INT", "کلید اصلی، AUTO_INCREMENT"),
        ("student", "FirstName", "VARCHAR(50)", "NOT NULL"),
        ("student", "LastName", "VARCHAR(50)", "NOT NULL"),
        ("student", "Email", "VARCHAR(100)", "یکتا، بررسی شکل ایمیل"),
        ("student", "Phone", "VARCHAR(20)", "اختیاری"),
        ("student", "DeptID", "INT", "کلید خارجی به department"),
        ("student", "created_at", "TIMESTAMP", "پیش‌فرض زمان فعلی"),
        ("student", "updated_at", "TIMESTAMP", "بروزرسانی خودکار"),
        ("instructor", "InstructorID", "INT", "کلید اصلی، AUTO_INCREMENT"),
        ("instructor", "Name", "VARCHAR(100)", "NOT NULL"),
        ("instructor", "Email", "VARCHAR(100)", "یکتا، بررسی شکل ایمیل"),
        ("instructor", "DeptID", "INT", "کلید خارجی به department"),
        ("instructor", "created_at", "TIMESTAMP", "پیش‌فرض زمان فعلی"),
        ("instructor", "updated_at", "TIMESTAMP", "بروزرسانی خودکار"),
        ("course", "CourseID", "INT", "کلید اصلی، AUTO_INCREMENT"),
        ("course", "CourseName", "VARCHAR(100)", "NOT NULL"),
        ("course", "CreditHours", "INT", "باید بزرگ‌تر از صفر باشد"),
        ("course", "DeptID", "INT", "کلید خارجی به department"),
        ("course", "created_at", "TIMESTAMP", "پیش‌فرض زمان فعلی"),
        ("course", "updated_at", "TIMESTAMP", "بروزرسانی خودکار"),
        ("enrollment", "EnrollID", "INT", "کلید اصلی، AUTO_INCREMENT"),
        ("enrollment", "StudentID", "INT", "کلید خارجی به student"),
        ("enrollment", "CourseID", "INT", "کلید خارجی به course"),
        ("enrollment", "Semester", "VARCHAR(20)", "مثلاً Fall یا Spring"),
        ("enrollment", "Year", "SMALLINT", "بین ۲۰۰۰ و ۲۱۰۰"),
        ("enrollment", "created_at", "TIMESTAMP", "پیش‌فرض زمان فعلی"),
        ("enrollment", "updated_at", "TIMESTAMP", "بروزرسانی خودکار"),
        ("grade", "GradeID", "INT", "کلید اصلی، AUTO_INCREMENT"),
        ("grade", "EnrollID", "INT", "کلید خارجی و یکتا به enrollment"),
        ("grade", "GradeValue", "VARCHAR(2)", "از A تا F"),
        ("grade", "created_at", "TIMESTAMP", "پیش‌فرض زمان فعلی"),
        ("grade", "updated_at", "TIMESTAMP", "بروزرسانی خودکار"),
    ]
    table(doc, ["جدول", "ستون", "نوع", "توضیح"], col_rows,
          widths=[1.1, 1.4, 1.3, 2.9])
    caption(doc, "جدول ۱: فهرست جدول‌ها و ستون‌های دیتابیس (۳۶ ستون)")

    heading(doc, "کلیدهای خارجی", 2)
    fk_rows = [
        ("fk_student_department", "student.DeptID", "department.DeptID"),
        ("fk_instructor_department", "instructor.DeptID", "department.DeptID"),
        ("fk_course_department", "course.DeptID", "department.DeptID"),
        ("fk_enrollment_student", "enrollment.StudentID", "student.StudentID"),
        ("fk_enrollment_course", "enrollment.CourseID", "course.CourseID"),
        ("fk_grade_enrollment", "grade.EnrollID", "enrollment.EnrollID"),
    ]
    table(doc, ["نام کلید خارجی", "ستون مبدأ", "جدول و ستون مقصد"], fk_rows,
          widths=[2.4, 2.2, 2.1])
    caption(doc, "جدول ۲: کلیدهای خارجی و رابطه بین جدول‌ها")

    heading(doc, "منظرها (Views)", 2)
    view_rows = [
        ("vw_StudentPerformance",
         "مضامین، ساعات درسی نمره‌گرفته و معدل وزنی هر دانشجو"),
        ("vw_CourseEnrollment",
         "فهرست ثبت‌نام‌ها همراه با نام دانشجو و نمره هر مضمون"),
        ("vw_DepartmentSummary",
         "تعداد دانشجو، استاد و مضمون در هر دپارتمان"),
    ]
    table(doc, ["نام منظر", "محتوا"], view_rows, widths=[2.2, 4.5])
    caption(doc, "جدول ۳: منظرهای گزارشی دیتابیس")

    heading(doc, "پروسیجر ذخیره‌شده", 2)
    para(doc, "پروسیجر sp_StudentGPA شناسه یک دانشجو را می‌گیرد و از منظر "
              "vw_StudentPerformance ردیف همان دانشجو را با معدل محاسبه‌شده "
              "برمی‌گرداند. این پروسیجر در صفحه داشبورد برای نمایش معدل یک "
              "دانشجو استفاده می‌شود، بنابراین محاسبه معدل در یک جای واحد انجام "
              "می‌گیرد و در برنامه تکرار نمی‌شود.")

    heading(doc, "تریگرها", 2)
    para(doc, "دو تریگر trg_grade_before_insert و trg_grade_before_update روی جدول "
              "grade قبل از ثبت و قبل از بروزرسانی اجرا می‌شوند. وظیفه آن‌ها پاک "
              "کردن فاصله‌های اضافی و تبدیل حروف کوچک به بزرگ است، چنانچه 'b+ ' "
              "به 'B+' تبدیل می‌شود. بعد از آن، قید CHECK مقدار نمره را فقط از "
              "مجموعه مجاز (A، A-، B+، B، B-، C+، C، C-، D، F) قبول می‌کند. "
              "در نتیجه معلومات نادرست در دیتابیس ذخیره نمی‌شود.")

    # ---------------- 5. EER diagram ----------------
    heading(doc, "۵. دیاگرام EER")
    intro5 = para(doc, "دیاگرام EER زیر رابطه بین جدول‌ها را نشان می‌دهد. این تصویر از "
              "فایل مدل MySQL Workbench ساخته شده است و شامل ۶ جدول، ۳۶ ستون و "
              "۶ کلید خارجی می‌باشد. جدول‌ها در سه ستون صفحه قرار گرفته‌اند تا "
              "هیچ دو جدول روی هم نیفتد و خطوط ارتباطی قابل خواندن باشند.")
    pic = doc.add_paragraph()
    rtl(pic, WD_ALIGN_PARAGRAPH.CENTER)
    pic.paragraph_format.space_before = Pt(6)
    pic.paragraph_format.space_after = Pt(2)
    pic.add_run().add_picture(IMAGE, width=Inches(6.5))
    keep_next(intro5, pic)
    caption(doc, "شکل ۱: دیاگرام EER دیتابیس پوهنتون مورا — شامل ۶ جدول، ۳۶ ستون، "
                "و ۶ کلید خارجی")
    para(doc, "فایل قابل ویرایش در MySQL Workbench 8.0 CE: "
              "diagrams/Moraa_University_Model.mwb", size=10.5,
         align=WD_ALIGN_PARAGRAPH.CENTER, color=ACCENT)
    para(doc, "این فایل مدل با موتور Reverse Engineer خود MySQL Workbench ساخته "
              "شده است. بنابراین می‌توان آن را در Workbench باز کرد، جای جدول‌ها "
              "را تغییر داد، رنگ‌ها را تنظیم نمود و دوباره ذخیره کرد.")

    # ---------------- 6. API ----------------
    heading(doc, "۶. API (REST Endpoints)")
    para(doc, "سرور Express برای هر موجودیت یک گروه مسیر (route) ارائه می‌کند. "
              "همه مسیرها زیر /api قرار دارند و پاسخ‌ها به شکل JSON برگردانده "
              "می‌شوند. در صورت خطا، کد مناسب HTTP با پیام توضیحی فرستاده "
              "می‌شود.")
    api_rows = []
    groups = [
        ("students", "دانشجویان", "دانشجو"),
        ("departments", "دپارتمان‌ها", "دپارتمان"),
        ("instructors", "استادان", "استاد"),
        ("courses", "مضامین", "مضمون"),
        ("enrollments", "ثبت‌نام‌ها", "ثبت‌نام"),
        ("grades", "نمرات", "نمره"),
    ]
    for path, plural, singular in groups:
        api_rows.extend([
            (f"GET /api/{path}", f"لیست {plural}"),
            (f"POST /api/{path}", f"ثبت {singular} جدید"),
            (f"GET /api/{path}/:id", f"جزئیات یک {singular}"),
            (f"PUT /api/{path}/:id", f"بروزرسانی {singular}"),
            (f"DELETE /api/{path}/:id", f"حذف {singular}"),
        ])
    api_rows.extend([
        ("GET /api/reports/student-performance/:studentId", "گزارش معدل یک دانشجو"),
        ("GET /api/reports/course-enrollment/:courseId", "گزارش ثبت‌نام یک مضمون"),
        ("GET /api/reports/department-summary", "گزارش خلاصه دپارتمان‌ها"),
        ("GET /api/health", "وضعیت سرور"),
    ])
    table(doc, ["مسیر درخواست", "توضیح"], api_rows, widths=[3.6, 3.0], size=9.5,
          head_size=10)
    caption(doc, "جدول ۴: مسیرهای REST API پروژه")

    # ---------------- 7. sample data ----------------
    heading(doc, "۷. داده‌های نمونه")
    para(doc, "دیتابیس با داده‌های نمونه افغانی پر شده است تا گزارش‌ها و "
              "داشبورد با معلومات واقعی نمایش داده شوند. سه دپارتمان، ۸ "
              "دانشجو، ۳ استاد، ۴ مضمون، ۱۰ ثبت‌نام و ۱۰ نمره ثبت شده است. "
              "معدل هر دانشجو از ساعات درسی و نمرات به دست آمده و در جدول زیر "
              "نشان داده شده است.")
    # credit-weighted GPA, same grade points as the view in constraints.sql
    points = {"A": 4.00, "A-": 3.75, "B+": 3.50, "B": 3.00, "B-": 2.75,
              "C+": 2.50, "C": 2.00, "C-": 1.75, "D": 1.00, "F": 0.0}
    credits = {1: 3, 2: 3, 3: 4, 4: 4}
    students = [
        ("احمد محمودی", "علوم کامپیوتر", [(1, "A"), (3, "B+")]),
        ("علی رضایی", "علوم کامپیوتر", [(1, "A-"), (3, "C")]),
        ("فاطمه نوری", "مدیریت تجارت", [(2, "B")]),
        ("عمر احمدی", "مدیریت تجارت", [(2, "C+")]),
        ("زهرا کریمی", "انجنیری ساختمانی", [(4, "A")]),
        ("حسن محمدی", "انجنیری ساختمانی", [(4, "B-")]),
        ("مریم رحیمی", "علوم کامپیوتر", [(1, "A")]),
        ("نجیب‌الله انوری", "مدیریت تجارت", [(2, "B+")]),
    ]
    student_rows = []
    for number, (name, dept, grades) in enumerate(students, 1):
        total = sum(credits[c] for c, _ in grades)
        weighted = sum(points[g] * credits[c] for c, g in grades)
        gpa = weighted / total
        student_rows.append((fa(number), name, dept, fa(len(grades)),
                             f"{gpa:.2f}".translate(FA_DIGITS)))
    table(doc, ["#", "نام دانشجو", "دپارتمان", "تعداد مضامین", "معدل"], student_rows,
          widths=[0.5, 2.0, 2.0, 1.2, 0.9])
    caption(doc, "جدول ۵: دانشجویان نمونه با دپارتمان و معدل")

    # ---------------- 8. testing ----------------
    heading(doc, "۸. تست‌ها")
    para(doc, "برای تصدیق درست کار کردن منطق برنامه، ۱۳ تست واحد نوشته شده است. "
              "این تست‌ها با تست‌رانر خود Node.js اجرا می‌شوند و نیازی به نصب "
              "کتابخانه اضافی ندارند. دستور اجرا npm test است و در نتیجه آن، "
              "۱۳ تست موفق (pass) گزارش می‌شود.")
    para(doc, "تست‌ها با یک pool ساختگی (fake pool) کار می‌کنند، بنابراین اجرای "
              "آن‌ها به دیتابیس واقعی وصل نمی‌شود و سرعت زیاد دارد. بخش‌های "
              "پوشش‌داده‌شده قرار ذیل است:")
    bullets(doc, [
        "تصدیق (validation) فیلدهای ضروری و شکل ایمیل",
        "تصدیق مقدار نمره و رد کردن نمره نامعتبر",
        "تصدیق سال و سماستر در ثبت‌نام",
        "رفتار کنترلرها در حالت موفق و در حالت خطای دیتابیس",
        "برگرداندن کد مناسب HTTP و شکل درست پاسخ JSON",
    ])

    # ---------------- 9. documentation ----------------
    heading(doc, "۹. مستندات")
    para(doc, "در پوشه docs چهار سند فنی نگهداری می‌شود. این اسناد برای ادامه "
              "کار، بررسی و ارائه پروژه به کار می‌روند.")
    doc_rows = [
        ("API.md", "شرح تمام مسیرها، پارامترها، نمونه پاسخ و کدهای خطا"),
        ("NORMALIZATION.md", "مراحل نورمال‌سازی تا شکل سوم و دلیل هر تغییر"),
        ("TESTING.md", "نحوه اجرای تست‌ها و فهرست حالات آزمایش‌شده"),
        ("MAINTENANCE.md", "کارهای روزمره مانند بکاپ، بازیابی و نگهداری"),
    ]
    table(doc, ["فایل", "محتوا"], doc_rows, widths=[1.8, 4.9])
    caption(doc, "جدول ۶: اسناد فنی پروژه")
    para(doc, "همچنان برای اجرای پروژه در محیط مشخص از Docker استفاده می‌شود. "
              "فایل docker-compose.yml سرویس دیتابیس و سرویس برنامه را با "
              "تنظیمات پورت و رمز آماده می‌کند. برای حفظ معلومات، سکریپت‌های "
              "scripts/backup.sh و scripts/restore.sh موجود است. با دستور "
              "npm run backup یک نسخه از دیتابیس ساخته می‌شود و با دستور "
              "npm run restore نسخه ذخیره‌شده برگردانده می‌شود.")

    # ---------------- 10. conclusion ----------------
    heading(doc, "۱۰. نتیجه‌گیری")
    para(doc, "پروژه سیستم دیتابیس پوهنتون مورا به شکل کامل پیاده‌سازی شد. "
              "دیتابیس نورمال‌شده با ۶ جدول و ۳۶ ستون ساخته شد و تمام رابطه‌ها "
              "با ۶ کلید خارجی رعایت گردید. قیدهای CHECK، تریگرها و پروسیجر "
              "ذخیره‌شده از درست بودن معلومات محافظت می‌کنند.")
    para(doc, "در لایه برنامه، API از نوع REST برای تمام موجودیت‌ها ساخته شد و "
              "عملیات CRUD (ایجاد، خواندن، بروزرسانی، حذف) کار می‌کند. رابط "
              "کاربری وب با داشبورد، معلومات را از API می‌گیرد و به شکل جدول و "
              "گزارش نشان می‌دهد. دیاگرام EER به شکل فایل قابل ویرایش در "
              "MySQL Workbench و نیز تصویر PNG آماده شد.")
    para(doc, "در نتیجه، پروژه در مجموع شامل بخش‌های ذیل است:")
    bullets(doc, [
        "سیستم کامل CRUD برای ۶ موجودیت",
        "دیتابیس نورمال‌شده تا مرحله سوم (3NF) با قیدها و تریگرها",
        "API از نوع REST با تصدیق معلومات و پیام‌های خطای واضح",
        "داشبورد وب برای نمایش و ثبت معلومات",
        "دیاگرام EER و فایل مدل قابل ویرایش",
        "۱۳ تست واحد موفق و چهار سند فنی",
        "Docker و سکریپت‌های بکاپ و بازیابی",
    ])
    para(doc, "با توجه به تجربه این پروژه، گام‌های بعدی می‌تواند شامل احراز هویت "
              "کاربران، صفحه‌بندی فهرست‌های طولانی و گزارش‌های چاپی باشد. کود "
              "پروژه در مخزن GitHub قرار دارد و برای هر تغییر جدید قابل بررسی "
              "است.", space_before=6)

    # ---------------- 11. links ----------------
    heading(doc, "۱۱. لینک‌ها")
    links = [
        ("مخزن GitHub", "https://github.com/MB-FALAH/Database"),
        ("برنامه محلی", "http://localhost:3000"),
    ]
    for label, url in links:
        p = doc.add_paragraph()
        rtl(p)
        p.paragraph_format.space_after = Pt(6)
        r1 = p.add_run(label + ": ")
        run_font(r1, 12, True)
        rtl_run(r1)
        r2 = p.add_run(url)
        run_font(r2, 12, font="Consolas")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    return OUT


def image_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    width, height = struct.unpack(">II", head[16:24])
    return width, height


if __name__ == "__main__":
    out = build()
    w, h = image_size(IMAGE)
    print("font:", FONT)
    print("saved:", out)
    print("size: %d bytes" % os.path.getsize(out))
    print("image: %s (%d x %d px, %.0f KB)" % (
        os.path.relpath(IMAGE, BASE), w, h, os.path.getsize(IMAGE) / 1024.0))
