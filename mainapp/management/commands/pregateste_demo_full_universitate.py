from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from django.core.files.base import ContentFile
from django.utils import timezone
from datetime import timedelta, date
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import random
import re
import os

from mainapp.models import (
    Universitate, Facultate, Specializare, Grupa,
    CustomUser, Curs, CursGrupa, Lectie, Material, Progres,
    Highlight, Notita, CitatMotivational, Anunt, Intrebare, RaspunsIntrebare,
    Assignment, Submisie, Notificare, Test, IntrebareTest, VariantaRaspuns,
    RaspunsStudent, RezultatTestQuiz, CursFavorit, Conversatie, MesajPrivat,
    TopicForum, RaspunsForum
)

DEMO_DOMAIN = "meridian.ro"
DEMO_UNI_EMAIL = "office@meridian.ro"
DEMO_STUDENT_PASSWORD = "student1234"
DEMO_PROF_PASSWORD = "profesor1234"
DEMO_ADMIN_PASSWORD = "admin1234"

random.seed(42)

# ------------------------------------------------------------
# Helpers fișiere demo
# ------------------------------------------------------------

def strip_diacritics(text):
    repl = str.maketrans({
        "ă": "a", "â": "a", "î": "i", "ș": "s", "ş": "s", "ț": "t", "ţ": "t",
        "Ă": "A", "Â": "A", "Î": "I", "Ș": "S", "Ş": "S", "Ț": "T", "Ţ": "T",
    })
    return str(text).translate(repl)


def _xml_escape(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def make_docx_bytes(title, sections):
    """DOCX minimal, valid, cu structură academică."""
    body = [
        "<w:p><w:r><w:rPr><w:b/><w:sz w:val='34'/></w:rPr>"
        f"<w:t>{_xml_escape(title)}</w:t></w:r></w:p>"
    ]
    for heading, paragraphs in sections:
        body.append(
            "<w:p><w:r><w:rPr><w:b/><w:sz w:val='26'/></w:rPr>"
            f"<w:t>{_xml_escape(heading)}</w:t></w:r></w:p>"
        )
        for p in paragraphs:
            body.append(
                "<w:p><w:r><w:rPr><w:sz w:val='22'/></w:rPr>"
                f"<w:t>{_xml_escape(p)}</w:t></w:r></w:p>"
            )

    document_xml = """<?xml version='1.0' encoding='UTF-8' standalone='yes'?>
<w:document xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'>
  <w:body>
    %s
    <w:sectPr><w:pgSz w:w='11906' w:h='16838'/><w:pgMar w:top='1440' w:right='1440' w:bottom='1440' w:left='1440'/></w:sectPr>
  </w:body>
</w:document>""" % "\n".join(body)
    buf = BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", """<?xml version='1.0' encoding='UTF-8' standalone='yes'?>
<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>
  <Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>
  <Default Extension='xml' ContentType='application/xml'/>
  <Override PartName='/word/document.xml' ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'/>
</Types>""")
        z.writestr("_rels/.rels", """<?xml version='1.0' encoding='UTF-8' standalone='yes'?>
<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>
  <Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' Target='word/document.xml'/>
</Relationships>""")
        z.writestr("word/document.xml", document_xml)
    return buf.getvalue()


def _col_name(n):
    out = ""
    while n:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def make_xlsx_bytes(title, headers, rows):
    """XLSX minimal cu valori inlineStr, fără dependențe externe."""
    def cell_xml(r, c, value):
        ref = f"{_col_name(c)}{r}"
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return f"<c r='{ref}'><v>{value}</v></c>"
        return f"<c r='{ref}' t='inlineStr'><is><t>{_xml_escape(value)}</t></is></c>"

    sheet_rows = []
    title_cells = [cell_xml(1, 1, title)]
    sheet_rows.append(f"<row r='1'>{''.join(title_cells)}</row>")
    header_cells = [cell_xml(3, i + 1, h) for i, h in enumerate(headers)]
    sheet_rows.append(f"<row r='3'>{''.join(header_cells)}</row>")
    for ri, row in enumerate(rows, start=4):
        cells = [cell_xml(ri, ci + 1, value) for ci, value in enumerate(row)]
        sheet_rows.append(f"<row r='{ri}'>{''.join(cells)}</row>")

    sheet_xml = """<?xml version='1.0' encoding='UTF-8' standalone='yes'?>
<worksheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main' xmlns:r='http://schemas.openxmlformats.org/officeDocument/2006/relationships'>
  <sheetData>%s</sheetData>
</worksheet>""" % "".join(sheet_rows)

    buf = BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", """<?xml version='1.0' encoding='UTF-8' standalone='yes'?>
<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>
  <Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>
  <Default Extension='xml' ContentType='application/xml'/>
  <Override PartName='/xl/workbook.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml'/>
  <Override PartName='/xl/worksheets/sheet1.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'/>
</Types>""")
        z.writestr("_rels/.rels", """<?xml version='1.0' encoding='UTF-8' standalone='yes'?>
<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>
  <Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' Target='xl/workbook.xml'/>
</Relationships>""")
        z.writestr("xl/workbook.xml", """<?xml version='1.0' encoding='UTF-8' standalone='yes'?>
<workbook xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main' xmlns:r='http://schemas.openxmlformats.org/officeDocument/2006/relationships'>
  <sheets><sheet name='Date seminar' sheetId='1' r:id='rId1'/></sheets>
</workbook>""")
        z.writestr("xl/_rels/workbook.xml.rels", """<?xml version='1.0' encoding='UTF-8' standalone='yes'?>
<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>
  <Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet' Target='worksheets/sheet1.xml'/>
</Relationships>""")
        z.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


def _find_font_file():
    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def make_pdf_bytes(title, sections):
    """PDF academic. Folosește ReportLab dacă există; fallback simplu fără diacritice."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        font_name = "Helvetica"
        font_file = _find_font_file()
        if font_file:
            pdfmetrics.registerFont(TTFont("DemoSans", font_file))
            font_name = "DemoSans"

        buf = BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48)
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name="DemoTitle", parent=styles["Title"], fontName=font_name, fontSize=20, leading=26, spaceAfter=18))
        styles.add(ParagraphStyle(name="DemoHeading", parent=styles["Heading2"], fontName=font_name, fontSize=14, leading=18, spaceBefore=12, spaceAfter=8))
        styles.add(ParagraphStyle(name="DemoBody", parent=styles["BodyText"], fontName=font_name, fontSize=10.5, leading=15, spaceAfter=7))
        styles.add(ParagraphStyle(name="DemoSmall", parent=styles["BodyText"], fontName=font_name, fontSize=9, leading=12, textColor=colors.HexColor("#374151")))

        story = [Paragraph(title, styles["DemoTitle"])]
        story.append(Paragraph("Material suport de curs – variantă demonstrativă pentru platforma LearnUp", styles["DemoSmall"]))
        story.append(Spacer(1, 12))
        for heading, paragraphs in sections:
            story.append(Paragraph(heading, styles["DemoHeading"]))
            for p in paragraphs:
                story.append(Paragraph(str(p), styles["DemoBody"]))
        story.append(Spacer(1, 10))
        data = [["Criteriu", "Ce se urmărește"], ["Claritate", "definirea conceptelor-cheie"], ["Aplicare", "exemple și exerciții"], ["Accesibilitate", "transcrieri, structură și navigare logică"]]
        table = Table(data, colWidths=[120, 330])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#FDECC8")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(table)
        doc.build(story)
        return buf.getvalue()
    except Exception:
        # fallback: PDF simplu, dar fără caractere stricate
        title_ascii = strip_diacritics(title)
        lines = [title_ascii, ""]
        for heading, paragraphs in sections:
            lines.append(strip_diacritics(heading))
            for p in paragraphs:
                lines.extend([strip_diacritics(p)[i:i+88] for i in range(0, len(strip_diacritics(p)), 88)])
            lines.append("")
        y = 780
        stream = ["BT", "/F1 18 Tf", f"72 {y} Td", f"({title_ascii}) Tj", "/F1 10 Tf"]
        for line in lines[2:]:
            safe = str(line).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            stream.append("0 -16 Td")
            stream.append(f"({safe}) Tj")
        stream.append("ET")
        content = "\n".join(stream).encode("latin-1", "replace")
        objects = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n",
            b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
            b"5 0 obj << /Length " + str(len(content)).encode() + b" >> stream\n" + content + b"\nendstream endobj\n",
        ]
        pdf = BytesIO(); pdf.write(b"%PDF-1.4\n"); offsets = [0]
        for obj in objects:
            offsets.append(pdf.tell()); pdf.write(obj)
        xref = pdf.tell(); pdf.write(f"xref\n0 {len(objects)+1}\n".encode()); pdf.write(b"0000000000 65535 f \n")
        for off in offsets[1:]: pdf.write(f"{off:010d} 00000 n \n".encode())
        pdf.write(f"trailer << /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
        return pdf.getvalue()


def make_vtt(title):
    return f"""WEBVTT

00:00:00.000 --> 00:00:06.000
{title}

00:00:06.000 --> 00:00:16.000
În acest material sunt prezentate conceptele principale ale lecției și exemple de aplicare.

00:00:16.000 --> 00:00:28.000
Transcrierea și subtitrarea permit accesarea conținutului și de către studenți cu nevoi diferite de învățare.
""".encode("utf-8")


def academic_sections(course_title, lesson_title):
    return [
        ("1. Obiective operaționale", [
            f"La finalul lecției «{lesson_title}», studentul trebuie să poată explica principalele noțiuni specifice disciplinei {course_title} și să le aplice în contexte academice simple.",
            "Studentul va identifica termenii-cheie, va formula exemple proprii și va utiliza materialele auxiliare puse la dispoziție în platformă.",
        ]),
        ("2. Conținut teoretic", [
            "Conținutul lecției este organizat gradual: definirea conceptelor, exemplificare, analiză critică și aplicare practică. Accentul este pus pe claritate, consistență și legătura dintre teorie și activitățile de laborator sau seminar.",
            "Pentru învățare eficientă, fiecare concept este introdus printr-o descriere scurtă, urmată de un exemplu și de o întrebare de verificare. Structura este compatibilă cu învățarea individuală și cu recapitularea înaintea evaluărilor.",
            "Materialul poate fi parcurs atât în format vizual, cât și prin transcriere sau citire vocală, astfel încât accesul la informație să nu depindă de un singur canal de prezentare.",
        ]),
        ("3. Concepte-cheie", [
            "Noțiunile esențiale trebuie extrase în notițe scurte: definiții, reguli de aplicare, exemple, excepții și legături cu lecțiile anterioare.",
            "Pentru consolidare, studentul poate marca fragmente importante și poate atașa observații personale direct în panoul de notițe al lecției.",
        ]),
        ("4. Studiu de caz", [
            "Se analizează un scenariu aplicativ în care studentul trebuie să compare două soluții posibile, să argumenteze alegerea și să indice riscurile sau limitările abordării.",
            "Răspunsul recomandat trebuie să includă pași clari, justificări și o concluzie scurtă. În cazul activităților de laborator, se recomandă testarea soluției cu date diferite.",
        ]),
        ("5. Activitate de seminar/laborator", [
            "Activitatea practică presupune rezolvarea unui set de cerințe progresive. Primele cerințe verifică înțelegerea conceptelor, iar ultimele urmăresc aplicarea autonomă.",
            "Rezultatele se pot încărca în platformă sub formă de fișier PDF, DOCX sau XLSX, în funcție de specificul disciplinei.",
        ]),
        ("6. Întrebări de autoevaluare", [
            "1. Care este ideea principală a lecției? 2. Ce exemplu practic poate demonstra conceptul? 3. Ce dificultăți pot apărea la aplicare? 4. Cum poate fi verificat rezultatul?",
            "Pentru pregătirea testului, studentul trebuie să recapituleze definițiile, exemplele și observațiile din materialele suport.",
        ]),
    ]

# ------------------------------------------------------------
# Command
# ------------------------------------------------------------

class Command(BaseCommand):
    help = "Pregătește un demo FULL pentru prezentare: 7 facultăți, multe grupe, studenți, cursuri, materiale, teme și teste."

    def handle(self, *args, **kwargs):
        self.stdout.write("Resetez și reconstruiesc demo-ul FULL Meridian...")

        # Curățare strict pe domeniul/universitatea demo.
        CustomUser.objects.filter(email__endswith="@" + DEMO_DOMAIN).delete()
        Universitate.objects.filter(email_office=DEMO_UNI_EMAIL).delete()

        uni = Universitate.objects.create(
            nume="Universitatea Tehnologică Meridian",
            email_office=DEMO_UNI_EMAIL,
            cui="RO98765432",
            sediu_social="Bd. Inovației nr. 10, București",
            telefon="0215550101",
            site_web="https://meridian.example.ro",
            cod="MERIDIAN",
            abonament_activ=True,
            tip_abonament="enterprise",
            data_expirare=date(2027, 6, 30),
            numar_studenti_max=15000,
        )

        # Profesori demo
        professor_specs = [
            ("prof.ai1", "Alexandru", "Ionescu"), ("prof.ep1", "Elena", "Popa"),
            ("prof.cm1", "Cristian", "Marin"), ("prof.io1", "Irina", "Oprea"),
            ("prof.vs1", "Victor", "Stan"), ("prof.ad1", "Andreea", "Dobre"),
            ("prof.mp1", "Mihai", "Petrescu"), ("prof.ln1", "Laura", "Neagu"),
            ("prof.db1", "Daniel", "Badea"), ("prof.rr1", "Raluca", "Radu"),
            ("prof.sg1", "Sorin", "Georgescu"), ("prof.am1", "Ana", "Munteanu"),
            ("prof.ot1", "Octavian", "Toma"), ("prof.ec1", "Elena", "Ciobanu"),
        ]
        def create_user(email, first, last, role, password, **extra):
            return CustomUser.objects.create(
                username=email, email=email, password=make_password(password),
                first_name=first, last_name=last, role=role, universitate=uni,
                is_active=True, activ=True, **extra
            )

        admin = create_user(f"admin@{DEMO_DOMAIN}", "Admin", "Meridian", "university_admin", DEMO_ADMIN_PASSWORD, is_staff=True)
        professors = []
        for local, first, last in professor_specs:
            professors.append(create_user(f"{local}@{DEMO_DOMAIN}", first, last, "professor", DEMO_PROF_PASSWORD))

        faculty_defs = [
            ("Facultatea de Informatică și Inginerie Software", "FIIS", [
                ("Informatică", "INF"), ("Inginerie Software", "IS")]),
            ("Facultatea de Automatică și Calculatoare", "FAC", [
                ("Automatică", "AUTO"), ("Calculatoare", "CALC")]),
            ("Facultatea de Electronică și Telecomunicații", "FET", [
                ("Electronică Aplicată", "EA"), ("Rețele și Telecomunicații", "RT")]),
            ("Facultatea de Științe Economice Digitale", "FSED", [
                ("Informatică Economică", "IE"), ("Management Digital", "MD")]),
            ("Facultatea de Design și Multimedia", "FDM", [
                ("Design Digital", "DD"), ("Tehnologii Multimedia", "TM")]),
            ("Facultatea de Psihologie și Științe Cognitive", "FPS", [
                ("Psihologie", "PSI"), ("Științe Cognitive", "SC")]),
            ("Facultatea de Administrație și Drept Digital", "FADD", [
                ("Administrație Publică Digitală", "APD"), ("Drept și Tehnologie", "DT")]),
        ]

        # Nume pentru studenți generați
        first_names = ["Maria", "Ana", "Radu", "Ioana", "Mihai", "Daria", "Vlad", "Mara", "Andrei", "Doru", "Teodora", "Cătălin", "Bianca", "George", "Larisa", "Rareș", "Sofia", "David", "Alexia", "Tudor", "Denisa", "Paul", "Irina", "Matei", "Oana", "Robert", "Elena", "Ștefan", "Claudia", "Nicu"]
        last_names = ["Ionescu", "Popescu", "Stan", "Dumitru", "Marin", "Radu", "Georgescu", "Toma", "Munteanu", "Dobre", "Petrescu", "Neagu", "Badea", "Ciobanu", "Vasilescu", "Ilie", "Stoica", "Mocanu", "Dragomir", "Lupu", "Enache", "Florea", "Preda", "Matei", "Dinu", "Barbu", "Sava", "Voicu", "Nistor", "Pavel"]
        email_counts = {}
        reserved = {f"ed1@{DEMO_DOMAIN}", f"dd1@{DEMO_DOMAIN}", f"aa1@{DEMO_DOMAIN}", f"vv1@{DEMO_DOMAIN}", f"mm1@{DEMO_DOMAIN}", f"dd2@{DEMO_DOMAIN}", f"mm2@{DEMO_DOMAIN}"}
        created_students = []

        def initials(first, last):
            base = (strip_diacritics(first[:1]) + strip_diacritics(last[:1])).lower()
            return re.sub(r"[^a-z]", "", base) or "st"

        def next_student_email(first, last):
            base = initials(first, last)
            n = email_counts.get(base, 0) + 1
            while True:
                email = f"{base}{n}@{DEMO_DOMAIN}"
                if email not in reserved and not CustomUser.objects.filter(email=email).exists():
                    email_counts[base] = n
                    return email
                n += 1

        faculties = []
        specs = []
        groups = []
        main_group = None

        prof_idx = 0
        for fi, (fname, fac_acr, spec_list) in enumerate(faculty_defs, start=1):
            fac = Facultate.objects.create(
                universitate=uni, nume=fname, acronim=fac_acr,
                email_secretariat=f"secretariat.{fac_acr.lower()}@{DEMO_DOMAIN}",
                telefon_secretariat=f"021555{fi:04d}",
                adresa=f"Corp {chr(64+fi)}, etaj {fi}, Campus Meridian",
                sef_facultate=f"Prof. dr. {professors[(fi-1) % len(professors)].get_full_name()}",
                site_web=f"https://{fac_acr.lower()}.meridian.example.ro",
                descriere=f"Structură academică demo pentru {fname}.", activa=True,
            )
            faculties.append(fac)
            for spec_name, acr in spec_list:
                spec = Specializare.objects.create(
                    facultate=fac, nume=spec_name, acronim=acr,
                    durata_ani=3, tip="licenta", forma="zi",
                    descriere=f"Program de licență - {spec_name}.", activa=True,
                )
                specs.append(spec)
                for suffix in ["A", "B"]:
                    gname = f"{acr}1{suffix}"
                    if acr == "INF" and suffix == "A":
                        gname = "INF1A"
                    grupa = Grupa.objects.create(
                        specializare=spec, nume=gname, an_studiu=1,
                        an_universitar="2025-2026", capacitate_max=30, activa=True,
                    )
                    groups.append(grupa)
                    if gname == "INF1A":
                        main_group = grupa

        # Studenți principali și profiluri accesibilitate în INF1A
        student_main = create_user(f"ed1@{DEMO_DOMAIN}", "Elena", "Dan", "student", DEMO_STUDENT_PASSWORD,
                                   grupa=main_group, initiala_tatalui="M", telefon="0721000001", an_inmatriculare=2025, forma_finantare="buget")
        acc_students = [
            create_user(f"dd1@{DEMO_DOMAIN}", "Daria", "Dislexie", "student", DEMO_STUDENT_PASSWORD, grupa=main_group,
                        profil_accesibilitate=["dislexie"], font_opendyslexic=True, note_accesibilitate="Preferă font adaptat și spațiere mai mare."),
            create_user(f"aa1@{DEMO_DOMAIN}", "Andrei", "ADHD", "student", DEMO_STUDENT_PASSWORD, grupa=main_group,
                        profil_accesibilitate=["adhd"], note_accesibilitate="Preferă o întrebare pe rând, progres vizibil și timp suplimentar."),
            create_user(f"vv1@{DEMO_DOMAIN}", "Vlad", "Vizual", "student", DEMO_STUDENT_PASSWORD, grupa=main_group,
                        profil_accesibilitate=["deficiente_vizuale"], font_mare=True, contrast_ridicat=True, note_accesibilitate="Are nevoie de contrast ridicat și text mărit."),
            create_user(f"mm1@{DEMO_DOMAIN}", "Mara", "Motion", "student", DEMO_STUDENT_PASSWORD, grupa=main_group,
                        profil_accesibilitate=["reduce_motion"], reduce_motion=True, note_accesibilitate="Preferă reducerea animațiilor."),
            create_user(f"dd2@{DEMO_DOMAIN}", "Doru", "Daltonism", "student", DEMO_STUDENT_PASSWORD, grupa=main_group,
                        profil_accesibilitate=["daltonism"], mod_daltonism="deuteranopie", note_accesibilitate="Adaptare cromatică pentru deuteranopie."),
            create_user(f"mm2@{DEMO_DOMAIN}", "Mihai", "Mixt", "student", DEMO_STUDENT_PASSWORD, grupa=main_group,
                        profil_accesibilitate=["dislexie", "adhd", "deficiente_vizuale", "reduce_motion"],
                        font_opendyslexic=True, font_mare=True, contrast_ridicat=True, reduce_motion=True,
                        note_accesibilitate="Profil mixt pentru demonstrarea adaptărilor combinate."),
        ]
        created_students.extend([student_main] + acc_students)

        # Completează fiecare grupă la 20 de studenți.
        for grupa in groups:
            existing = CustomUser.objects.filter(role="student", grupa=grupa, universitate=uni).count()
            to_create = max(0, 20 - existing)
            for i in range(to_create):
                fn = first_names[(i + len(created_students)) % len(first_names)]
                ln = last_names[(i * 3 + len(created_students)) % len(last_names)]
                email = next_student_email(fn, ln)
                st = create_user(email, fn, ln, "student", DEMO_STUDENT_PASSWORD, grupa=grupa,
                                 initiala_tatalui=random.choice(["A", "M", "D", "I", "C"]),
                                 telefon=f"07{random.randint(21000000, 99999999)}",
                                 an_inmatriculare=2025,
                                 forma_finantare=random.choice(["buget", "taxa"]))
                created_students.append(st)

        CitatMotivational.objects.get_or_create(
            text="Cunoașterea capătă valoare doar atunci când o împărtășești.", autor="Anonim", activ=True
        )

        # Cursuri principale pentru prezentare + cursuri pentru celelalte facultăți.
        course_templates = [
            ("INFO101", "Introducere în Programare", "INF", professors[0], 6),
            ("INFO120", "Baze de Date", "INF", professors[1], 5),
            ("INFO140", "Programare Web", "INF", professors[0], 5),
            ("INFO160", "Etică în Tehnologie", "INF", professors[1], 4),
            ("INFO180", "Interacțiune Om-Calculator", "INF", professors[0], 5),
            ("IS110", "Ingineria Cerințelor Software", "IS", professors[2], 5),
            ("IS130", "Testarea Aplicațiilor Software", "IS", professors[3], 5),
            ("AUTO101", "Sisteme de Control Automat", "AUTO", professors[4], 5),
            ("AUTO120", "Modelare și Simulare", "AUTO", professors[5], 4),
            ("CALC101", "Arhitectura Calculatoarelor", "CALC", professors[4], 5),
            ("CALC140", "Sisteme de Operare", "CALC", professors[5], 5),
            ("EA101", "Electronică Digitală", "EA", professors[6], 5),
            ("RT101", "Rețele de Comunicații", "RT", professors[7], 5),
            ("IE101", "Analiza Datelor Economice", "IE", professors[8], 5),
            ("MD101", "Managementul Proiectelor Digitale", "MD", professors[9], 4),
            ("DD101", "Design de Interfață", "DD", professors[10], 5),
            ("TM101", "Producție Multimedia", "TM", professors[11], 4),
            ("PSI101", "Psihologie Cognitivă", "PSI", professors[12], 5),
            ("SC101", "Neuroștiințe Computaționale", "SC", professors[13], 5),
            ("APD101", "Servicii Publice Digitale", "APD", professors[8], 4),
            ("DT101", "Dreptul Tehnologiei", "DT", professors[9], 4),
        ]

        now = timezone.now()
        courses = []
        group_by_acr = {}
        for g in groups:
            group_by_acr.setdefault(g.specializare.acronim, []).append(g)

        def lesson_titles_for(course_title):
            if "Programare" in course_title:
                return ["Concepte fundamentale", "Variabile și tipuri de date", "Structuri de control", "Funcții și modularizare"]
            if "Baze de Date" in course_title:
                return ["Modelul relațional", "Interogări SQL", "Normalizare", "Tranzacții și integritate"]
            if "Web" in course_title:
                return ["HTML semantic", "CSS și layout responsiv", "Formulare accesibile", "Views și template-uri Django"]
            if "Interacțiune" in course_title or "Design" in course_title:
                return ["Principii UX", "Accesibilitate WCAG", "Prototipare", "Testare cu utilizatori"]
            return ["Fundamente teoretice", "Metode și instrumente", "Studiu de caz", "Aplicații practice"]

        for idx, (cod, title, acr, prof, credits) in enumerate(course_templates, start=1):
            spec_groups = group_by_acr.get(acr, [])
            faculty = spec_groups[0].specializare.facultate if spec_groups else faculties[0]
            curs = Curs.objects.create(
                titlu=title,
                descriere=f"Curs universitar pentru anul I: {title}. Include suporturi de curs, materiale de laborator, seturi de date, teme, teste și activități interactive.",
                universitate=uni, facultate=faculty, profesor=prof,
                cod_curs=cod, an_studiu=1, semestru=1, credite=credits, activ=True,
            )
            courses.append(curs)
            for g in spec_groups:
                CursGrupa.objects.create(curs=curs, grupa=g)
            # Pentru studentul principal, asigurăm 5 cursuri vizibile/complete.
            if acr == "INF":
                CursFavorit.objects.get_or_create(student=student_main, curs=curs)

            # Anunțuri realiste
            anunturi = [
                ("Recapitulare înainte de seminar", "Vă rog să parcurgeți suportul PDF și fișa de laborator înainte de întâlnirea de seminar."),
                ("Materiale suplimentare încărcate", "Au fost publicate un set de date și o fișă de lucru pentru activitatea practică."),
                ("Program consultații", "Consultațiile au loc joi, între 16:00 și 18:00, în format online sau la cabinetul profesorului."),
            ]
            for titlu, text in anunturi:
                a = Anunt.objects.create(curs=curs, profesor=prof, titlu=titlu, text=text)

            # Lecții + materiale
            lesson_objs = []
            for li, lesson_title in enumerate(lesson_titles_for(title), start=1):
                continut = (
                    f"Lecția prezintă tema «{lesson_title}» din cadrul disciplinei {title}. "
                    "Conținutul este structurat pentru învățare progresivă și include exemple, aplicații și întrebări de autoevaluare."
                )
                lectie = Lectie.objects.create(titlu=f"Lecția {li} — {lesson_title}", continut=continut, curs=curs, ordine=li, durata_minute=40 + li * 5)
                lesson_objs.append(lectie)
                sections = academic_sections(title, lesson_title)
                transcription = "\n\n".join([lesson_title] + [h + "\n" + "\n".join(ps) for h, ps in sections])

                m_pdf = Material.objects.create(
                    lectie=lectie, titlu=f"Suport curs PDF — {lesson_title}", descriere="Suport teoretic structurat academic, cu obiective, concepte-cheie și autoevaluare.",
                    tip_fisier="pdf", ordine=1, incarcat_de=prof, marime=260000,
                    transcriere_text=transcription, este_accesibilizat=True,
                )
                m_pdf.fisier.save(f"{cod}_L{li}_suport_curs.pdf", ContentFile(make_pdf_bytes(f"{title} — {lesson_title}", sections)), save=True)

                m_docx = Material.objects.create(
                    lectie=lectie, titlu=f"Fișă seminar DOCX — {lesson_title}", descriere="Fișă de seminar/laborator cu cerințe și spațiu pentru răspunsuri.",
                    tip_fisier="docx", ordine=2, incarcat_de=prof, marime=85000,
                    transcriere_text=transcription, este_accesibilizat=True,
                )
                docx_sections = sections + [("7. Sarcini de lucru", [
                    "Completați răspunsurile în spațiile indicate și încărcați documentul final în platformă.",
                    "Pentru fiecare răspuns, justificați alegerea și precizați sursa conceptului utilizat.",
                ])]
                m_docx.fisier.save(f"{cod}_L{li}_fisa_seminar.docx", ContentFile(make_docx_bytes(f"Fișă seminar — {lesson_title}", docx_sections)), save=True)

                # XLSX la lecțiile 2 și 3 pentru diversitate.
                if li in (2, 3):
                    headers = ["Student", "Punctaj seminar", "Punctaj laborator", "Observații"]
                    rows = [[f"Student {r}", random.randint(5, 10), random.randint(5, 10), "date demo"] for r in range(1, 16)]
                    m_xlsx = Material.objects.create(
                        lectie=lectie, titlu=f"Set date XLSX — {lesson_title}", descriere="Fișier Excel pentru exerciții de laborator și analiză de date.",
                        tip_fisier="xlsx", ordine=3, incarcat_de=prof, marime=32000,
                        transcriere_text="Set de date tabelar folosit pentru exerciții de analiză și raportare.", este_accesibilizat=True,
                    )
                    m_xlsx.fisier.save(f"{cod}_L{li}_set_date.xlsx", ContentFile(make_xlsx_bytes(f"Date laborator — {lesson_title}", headers, rows)), save=True)

                if li == len(lesson_titles_for(title)):
                    m_y = Material.objects.create(
                        lectie=lectie, titlu=f"Video recapitulativ — {title}", descriere="Material video recapitulativ cu transcriere și subtitrare VTT.",
                        tip_fisier="youtube", ordine=4, incarcat_de=prof, marime=0,
                        url_youtube="https://www.youtube.com/watch?v=ysz5S6PUM-U",
                        transcriere_text=f"Video recapitulativ pentru disciplina {title}. Sunt reluate conceptele din lecții și sunt prezentate exemple de rezolvare.",
                        este_accesibilizat=True,
                    )
                    m_y.fisier_subtitrare.save(f"{cod}_subtitrare.vtt", ContentFile(make_vtt(title)), save=True)

            # Progres pentru studenții din grupele asociate
            course_students = list(CustomUser.objects.filter(role="student", grupa__in=spec_groups, universitate=uni))
            for s in course_students:
                for li, lectie in enumerate(lesson_objs, start=1):
                    if s == student_main and curs.cod_curs in ["INFO101", "INFO120", "INFO140", "INFO160", "INFO180"]:
                        completat = li <= (2 if curs.cod_curs != "INFO160" else 4)
                    else:
                        completat = random.random() < 0.42
                    Progres.objects.create(student=s, lectie=lectie, completat=completat,
                                           completat_la=now - timedelta(days=random.randint(1, 20)) if completat else None,
                                           ultima_accesare=now - timedelta(hours=random.randint(1, 90)))

            # Assignments per curs
            assignments = []
            for ai in range(1, 4):
                ass = Assignment.objects.create(
                    curs=curs, profesor=prof,
                    titlu=f"Tema {ai} — {title}",
                    descriere=(
                        "Rezolvați cerințele din fișier. Răspunsul trebuie să includă introducere, metodologie, rezolvare, concluzii și bibliografie minimală."
                    ),
                    deadline=now + timedelta(days=5 + idx + ai * 3),
                )
                ass_sections = [
                    ("Context", [f"Tema urmărește aplicarea conceptelor din disciplina {title}."]),
                    ("Cerințe", ["1. Explicați noțiunile teoretice relevante.", "2. Rezolvați studiul de caz propus.", "3. Formulați concluzii personale și recomandări."]),
                    ("Criterii de evaluare", ["Corectitudine 40%, argumentare 30%, claritate 20%, formatare 10%." ]),
                ]
                if ai % 2:
                    ass.fisier.save(f"{cod}_tema_{ai}_cerinta.pdf", ContentFile(make_pdf_bytes(ass.titlu, ass_sections)), save=True)
                else:
                    ass.fisier.save(f"{cod}_tema_{ai}_cerinta.docx", ContentFile(make_docx_bytes(ass.titlu, ass_sections)), save=True)
                assignments.append(ass)

            # Submisii pe prima temă pentru câțiva studenți, ca profesorul să vadă fluxul.
            if spec_groups:
                for si, s in enumerate(course_students[:8]):
                    try:
                        sub = Submisie.objects.create(
                            assignment=assignments[0], student=s,
                            comentariu="Am încărcat rezolvarea pentru evaluare.",
                            nota=round(random.uniform(7.0, 10.0), 2) if si % 3 == 0 else None,
                            feedback="Rezolvare clară, argumentare bună. Revizuiește partea de concluzii." if si % 3 == 0 else "",
                        )
                        sub.fisier.save(f"submisie_{cod}_{s.email.split('@')[0]}.pdf", ContentFile(make_pdf_bytes(f"Submisie — {s.get_full_name()}", [("Rezolvare", ["Răspuns demonstrativ pentru popularea bazei de date.", "Sunt incluse observații, pași de rezolvare și concluzii."])])), save=True)
                    except Exception:
                        pass

            # Teste per curs: unul activ, unul viitor.
            for ti in range(1, 3):
                test = Test.objects.create(
                    curs=curs, profesor=prof,
                    titlu=f"Test {ti} — {title}",
                    descriere="Test de verificare cu întrebări grilă, multiple choice și adevărat/fals.",
                    deadline=now + timedelta(days=7 + ti * 5), arata_raspunsuri=True,
                    disponibil_din=now - timedelta(days=1) if ti == 1 else now + timedelta(days=3),
                )
                q_defs = [
                    ("Care este ideea centrală a lecției?", "grila", [("Înțelegerea conceptelor și aplicarea lor în contexte practice.", True), ("Memorarea fără aplicare.", False), ("Evitarea exemplelor.", False), ("Lipsa feedbackului.", False)]),
                    ("Care practici susțin învățarea accesibilă?", "multiple", [("Structură clară.", True), ("Transcrieri disponibile.", True), ("Text foarte mic.", False), ("Navigare doar cu mouse-ul.", False)]),
                    ("Materialele digitale trebuie să fie navigabile și din tastatură.", "adevarat_fals", [("Adevărat", True), ("Fals", False)]),
                    ("Ce ajută la evaluarea corectă?", "grila", [("Criterii clare și feedback specific.", True), ("Cerințe ambigue.", False), ("Lipsa termenului limită.", False), ("Fără exemple.", False)]),
                    ("De ce sunt utile fișierele XLSX în laborator?", "grila", [("Permit exerciții pe date tabelare.", True), ("Înlocuiesc profesorul.", False), ("Nu pot fi analizate.", False), ("Nu se pot descărca.", False)]),
                ]
                intrebari = []
                for qi, (qtext, qtip, vars_) in enumerate(q_defs, start=1):
                    iq = IntrebareTest.objects.create(test=test, text=qtext, tip=qtip, ordine=qi)
                    intrebari.append(iq)
                    for vi, (vtext, ok) in enumerate(vars_, start=1):
                        VariantaRaspuns.objects.create(intrebare=iq, text=vtext, este_corecta=ok, ordine=vi)

                # Rezultate pentru câțiva studenți la testul activ.
                if ti == 1:
                    for si, s in enumerate(course_students[:6]):
                        rez = RezultatTestQuiz.objects.create(student=s, test=test,
                                                              nota=round(random.uniform(6.5, 9.8), 2) if si % 2 == 0 else None,
                                                              feedback="Rezultat bun. Recomand recapitularea întrebărilor de autoevaluare." if si % 2 == 0 else "",
                                                              notat_la=now if si % 2 == 0 else None)
                        for iq in intrebari:
                            rs = RaspunsStudent.objects.create(student=s, test=test, intrebare=iq)
                            good = iq.variante.filter(este_corecta=True).first() or iq.variante.first()
                            if good:
                                rs.variante_alese.set([good])

            # Forum + întrebări
            topic = TopicForum.objects.create(curs=curs, autor=course_students[0] if course_students else student_main,
                                             titlu=f"Întrebare seminar — {title}",
                                             text="Cum se aplică noțiunile din această lecție într-un exemplu practic?", vizualizari=random.randint(5, 80))
            RaspunsForum.objects.create(topic=topic, autor=prof, text="Recomand să începeți cu definiția conceptului, apoi să construiți un exemplu gradual.", raspuns_oficial=True)
            if course_students:
                RaspunsForum.objects.create(topic=topic, autor=course_students[-1], text="Am folosit aceeași metodă la fișa de laborator și m-a ajutat.")

            # Notificări pentru studenții cursului
            for s in course_students[:25]:
                Notificare.objects.create(utilizator=s, tip="curs_nou", titlu=f"Ai fost înscris la {title}", mesaj="Cursul este disponibil în lista ta de cursuri.", link=f"/curs/{curs.id}/", citita=random.random() < 0.65)
                Notificare.objects.create(utilizator=s, tip="material_nou", titlu=f"Material nou la {title}", mesaj=f"A fost publicat suportul pentru lecția 1.", link=f"/curs/{curs.id}/lectie/{lesson_objs[0].id}/", citita=random.random() < 0.65)
                Notificare.objects.create(utilizator=s, tip="assignment_nou", titlu=f"Temă nouă la {title}", mesaj=assignments[0].titlu, link=f"/curs/{curs.id}/#assignments", citita=random.random() < 0.65)

        # Test special de accesibilitate pentru INF1A
        intro = Curs.objects.get(cod_curs="INFO101", universitate=uni)
        test_acc = Test.objects.create(
            curs=intro, profesor=professors[0], titlu="Test demo accesibilitate - profiluri",
            descriere="Test folosit pentru verificarea adaptărilor de accesibilitate: dislexie, ADHD, deficiențe vizuale, reducere animații, daltonism și profil mixt.",
            deadline=now + timedelta(days=7), arata_raspunsuri=True, disponibil_din=now - timedelta(hours=2)
        )
        demo_questions = [
            ("Ce este programarea?", "grila", [("Procesul de creare a instrucțiunilor pe care un calculator le poate executa.", True), ("Procesul de instalare a unui sistem de operare.", False), ("Procesul de ștergere a fișierelor temporare.", False), ("Procesul de desenare a unei imagini.", False)]),
            ("Ce este un algoritm?", "grila", [("O succesiune finită de pași bine definiți pentru rezolvarea unei probleme.", True), ("Un tip de monitor.", False), ("Un fișier audio.", False), ("O parolă de autentificare.", False)]),
            ("Care dintre următoarele sunt limbaje de programare?", "multiple", [("Python", True), ("Java", True), ("C++", True), ("Microsoft Word", False)]),
            ("O variabilă poate stoca o valoare folosită ulterior în program.", "adevarat_fals", [("Adevărat", True), ("Fals", False)]),
            ("Ce rol are instrucțiunea if?", "grila", [("Execută instrucțiuni doar când o condiție este adevărată.", True), ("Șterge automat baza de date.", False), ("Creează o imagine.", False), ("Trimite emailuri fără cod.", False)]),
        ]
        for qi, (qtext, qtip, vars_) in enumerate(demo_questions, start=1):
            iq = IntrebareTest.objects.create(test=test_acc, text=qtext, tip=qtip, ordine=qi)
            for vi, (vtext, ok) in enumerate(vars_, start=1):
                VariantaRaspuns.objects.create(intrebare=iq, text=vtext, este_corecta=ok, ordine=vi)
        for s in [student_main] + acc_students:
            Notificare.objects.create(utilizator=s, tip="test_nou", titlu="Test demo pentru accesibilitate", mesaj="Folosește acest test pentru a verifica adaptările profilului tău.", link=f"/test/{test_acc.id}/sustine/", citita=False)

        # Întrebare, notiță, highlight, mesaje pentru studentul principal.
        prima_lectie = intro.lectii.first()
        q = Intrebare.objects.create(student=student_main, lectie=prima_lectie, text="Care este diferența dintre algoritm și program?", rezolvata=True)
        RaspunsIntrebare.objects.create(intrebare=q, profesor=professors[0], text="Algoritmul descrie pașii de rezolvare, iar programul reprezintă implementarea algoritmului într-un limbaj de programare.")
        h = Highlight.objects.create(student=student_main, lectie=prima_lectie, text_selectat="Conținutul este structurat pentru învățare progresivă", culoare="galben", sursa="lectie")
        Notita.objects.create(student=student_main, lectie=prima_lectie, highlight=h, text="De menționat la recapitulare: structură progresivă + exemple + autoevaluare.")
        conv = Conversatie.objects.create(initiator=professors[0], destinatar=student_main)
        MesajPrivat.objects.create(conversatie=conv, expeditor=professors[0], text="Bună, Elena! Am verificat tema încărcată. Structura este bună, continuă cu exemple mai detaliate la următoarea predare.", citit=False)
        MesajPrivat.objects.create(conversatie=conv, expeditor=student_main, text="Mulțumesc! Voi relua materialul PDF și fișa de seminar.", citit=True)
        Notificare.objects.create(utilizator=student_main, tip="mesaj_privat", titlu="Mesaj nou", mesaj="Ai un mesaj de la prof. Alexandru Ionescu", link="/mesagerie/", citita=False)
        Notificare.objects.create(utilizator=student_main, tip="raspuns_intrebare", titlu="Ai primit un răspuns", mesaj="Profesorul a răspuns la întrebarea ta.", link=f"/curs/{intro.id}/#intrebari", citita=False)

        self.stdout.write(self.style.SUCCESS("Demo FULL universitate pregătit cu succes."))
        self.stdout.write("\n=== CONTURI PRINCIPALE ===")
        self.stdout.write(f"Admin: admin@{DEMO_DOMAIN} / {DEMO_ADMIN_PASSWORD}")
        self.stdout.write(f"Profesor principal: prof.ai1@{DEMO_DOMAIN} / {DEMO_PROF_PASSWORD}")
        self.stdout.write(f"Profesor secundar: prof.ep1@{DEMO_DOMAIN} / {DEMO_PROF_PASSWORD}")
        self.stdout.write(f"Student principal: ed1@{DEMO_DOMAIN} / {DEMO_STUDENT_PASSWORD}")
        self.stdout.write("\nProfiluri accesibilitate: dd1, aa1, vv1, mm1, dd2, mm2 @meridian.ro / student1234")
        self.stdout.write("\n=== DATE CREATE ===")
        self.stdout.write(f"Facultăți: {Facultate.objects.filter(universitate=uni).count()}")
        self.stdout.write(f"Specializări: {Specializare.objects.filter(facultate__universitate=uni).count()}")
        self.stdout.write(f"Grupe: {Grupa.objects.filter(specializare__facultate__universitate=uni).count()}")
        self.stdout.write(f"Studenți: {CustomUser.objects.filter(universitate=uni, role='student').count()}")
        self.stdout.write(f"Profesori: {CustomUser.objects.filter(universitate=uni, role='professor').count()}")
        self.stdout.write(f"Cursuri: {Curs.objects.filter(universitate=uni).count()}")
        self.stdout.write(f"Lecții: {Lectie.objects.filter(curs__universitate=uni).count()}")
        self.stdout.write(f"Materiale: {Material.objects.filter(lectie__curs__universitate=uni).count()}")
        self.stdout.write(f"Assignment-uri: {Assignment.objects.filter(curs__universitate=uni).count()}")
        self.stdout.write(f"Teste: {Test.objects.filter(curs__universitate=uni).count()}")
        self.stdout.write(f"Notificări: {Notificare.objects.filter(utilizator__universitate=uni).count()}")
