from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from django.utils.text import slugify
from django.utils import timezone
from io import BytesIO
from datetime import timedelta
import os

from mainapp.models import Universitate, Curs, Lectie, Material, Assignment


DEMO_UNI_EMAIL = "office@meridian.ro"


COURSE_PROFILES = {
    "INFO101": {
        "discipline": "Introducere în Programare",
        "field": "programare procedurală și gândire algoritmică",
        "video": "https://www.youtube.com/watch?v=8mAITcNt710",
        "terms": [
            ("Algoritm", "succesiune finită de pași pentru rezolvarea unei probleme"),
            ("Variabilă", "zonă de memorie identificată prin nume, care păstrează o valoare"),
            ("Instrucțiune", "operație elementară executată de calculator"),
            ("Funcție", "bloc de cod reutilizabil, cu intrări și rezultat clar definite"),
        ],
    },
    "INFO120": {
        "discipline": "Baze de Date",
        "field": "modelare relațională, SQL și integritatea datelor",
        "video": "https://www.youtube.com/watch?v=HXV3zeQKqGY",
        "terms": [
            ("Relație", "tabelă formată din atribute și tupluri"),
            ("Cheie primară", "atribut sau grup de atribute care identifică unic o înregistrare"),
            ("Cheie străină", "atribut care referă cheia primară din altă tabelă"),
            ("Normalizare", "proces de organizare a datelor pentru reducerea redundanței"),
        ],
    },
    "INFO140": {
        "discipline": "Programare Web",
        "field": "HTML semantic, CSS, formulare și arhitectură web",
        "video": "https://www.youtube.com/watch?v=kUMe1FH4CHE",
        "terms": [
            ("HTML semantic", "folosirea elementelor care exprimă rolul conținutului"),
            ("CSS", "limbaj de stilizare a interfețelor web"),
            ("Formular", "mecanism de colectare a datelor de la utilizator"),
            ("Template", "șablon folosit pentru generarea dinamică a paginilor"),
        ],
    },
    "INFO160": {
        "discipline": "Etică în Tehnologie",
        "field": "protecția datelor, responsabilitate algoritmică și incluziune digitală",
        "video": "https://www.youtube.com/watch?v=GfR3B3Yd6xU",
        "terms": [
            ("Date personale", "informații care pot identifica direct sau indirect o persoană"),
            ("Consimțământ", "acord informat, liber exprimat și specific pentru prelucrarea datelor"),
            ("Bias algoritmic", "eroare sistematică produsă de date sau ipoteze dezechilibrate"),
            ("Incluziune digitală", "proiectarea tehnologiei astfel încât să fie utilizabilă de cât mai mulți oameni"),
        ],
    },
    "INFO180": {
        "discipline": "Interacțiune Om-Calculator",
        "field": "principii UX, testare cu utilizatori și accesibilitate digitală",
        "video": "https://www.youtube.com/watch?v=Ovj4hFxko7c",
        "terms": [
            ("Utilizabilitate", "măsura în care interfața permite îndeplinirea eficientă a sarcinilor"),
            ("Feedback", "răspuns vizibil al sistemului la acțiunea utilizatorului"),
            ("Consistență", "păstrarea acelorași reguli vizuale și funcționale în interfață"),
            ("Accesibilitate", "capacitatea interfeței de a fi utilizată de persoane cu nevoi diverse"),
        ],
    },
}


def _find_font():
    candidates = [
        r"C:\\Windows\\Fonts\\arial.ttf",
        r"C:\\Windows\\Fonts\\calibri.ttf",
        r"C:\\Windows\\Fonts\\segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def _make_sections(curs, lectie, profile):
    terms = profile["terms"]
    lesson_clean = lectie.titlu.replace("Lecția", "Lecția").strip()
    title = f"{lesson_clean} - Suport de curs"
    discipline = profile["discipline"]
    field = profile["field"]

    objectives = [
        f"să explice rolul temei '{lesson_clean}' în cadrul disciplinei {discipline};",
        "să identifice noțiunile teoretice de bază și relația dintre acestea;",
        "să aplice conceptele în contexte practice specifice activității de laborator;",
        "să formuleze observații, întrebări și concluzii într-un mod argumentat.",
    ]

    paragraphs = [
        f"Această lecție face parte din disciplina {discipline} și urmărește formarea unei înțelegeri riguroase asupra domeniului de {field}. Materialul este conceput pentru anul I și combină explicații teoretice, exemple aplicative și sarcini de lucru care pot fi parcurse individual sau în cadrul seminarului.",
        f"Tema '{lesson_clean}' trebuie privită ca o etapă în procesul de construire a competențelor digitale. Studentul nu este evaluat doar pentru memorarea definițiilor, ci mai ales pentru capacitatea de a interpreta situații concrete, de a justifica decizii și de a utiliza corect terminologia de specialitate.",
        "Într-un context universitar, învățarea eficientă presupune parcurgerea materialului înaintea întâlnirii de seminar, formularea întrebărilor și verificarea înțelegerii prin exerciții. Platforma LearnUp sprijină acest proces prin transcrieri, citire vocală, mărire text, contrast ridicat, linie de focus și notițe asociate materialului.",
        "Din punct de vedere practic, lecția este organizată astfel încât studentul să poată reveni rapid la conceptele importante. Fiecare secțiune conține definiții, explicații și un exemplu de aplicare. La final sunt propuse întrebări de autoevaluare, utile înainte de test sau înainte de predarea unei teme.",
    ]

    case_study = [
        f"Studiu de caz: o echipă de studenți trebuie să proiecteze o componentă simplă într-o aplicație educațională. Pentru a rezolva sarcina, echipa identifică datele de intrare, pașii necesari, posibilele erori și modul în care utilizatorul primește feedback. Această analiză ilustrează aplicarea conceptelor discutate în lecția '{lesson_clean}'.",
        "În timpul laboratorului, studentul va lucra cu exemple ghidate și va completa o fișă de observații. Accentul nu cade pe rapiditate, ci pe claritatea raționamentului și pe justificarea deciziilor luate.",
    ]

    questions = [
        f"Care este ideea centrală a lecției '{lesson_clean}'?",
        "Ce termeni trebuie reținuți și cum se leagă între ei?",
        "Ce exemplu practic poate demonstra aplicarea noțiunilor?",
        "Ce dificultăți pot apărea și cum pot fi documentate în notițe?",
        "Cum poate fi adaptat materialul pentru un student care utilizează funcții de accesibilitate?",
    ]

    return {
        "title": title,
        "discipline": discipline,
        "objectives": objectives,
        "paragraphs": paragraphs,
        "terms": terms,
        "case_study": case_study,
        "questions": questions,
    }


def _make_transcript(sections):
    parts = [sections["title"], "Obiective operaționale:"]
    parts += [f"- {x}" for x in sections["objectives"]]
    parts += ["Conținut teoretic:"] + sections["paragraphs"]
    parts += ["Concepte-cheie:"] + [f"{a}: {b}" for a, b in sections["terms"]]
    parts += ["Studiu de caz:"] + sections["case_study"]
    parts += ["Întrebări de autoevaluare:"] + sections["questions"]
    return "\n".join(parts)


def make_pdf_bytes(sections):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except Exception as exc:
        raise RuntimeError("Lipsește pachetul reportlab. Rulează: pip install reportlab") from exc

    font_path = _find_font()
    font_name = "Helvetica"
    if font_path:
        try:
            pdfmetrics.registerFont(TTFont("LearnUpFont", font_path))
            font_name = "LearnUpFont"
        except Exception:
            font_name = "Helvetica"

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=1.8*cm, bottomMargin=1.8*cm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="LU_Title", fontName=font_name, fontSize=20, leading=26, alignment=TA_CENTER, spaceAfter=18, textColor=colors.HexColor("#0F172A")))
    styles.add(ParagraphStyle(name="LU_H1", fontName=font_name, fontSize=15, leading=20, spaceBefore=12, spaceAfter=8, textColor=colors.HexColor("#0F172A")))
    styles.add(ParagraphStyle(name="LU_Body", fontName=font_name, fontSize=10.5, leading=16, spaceAfter=8, textColor=colors.HexColor("#111827")))
    styles.add(ParagraphStyle(name="LU_Small", fontName=font_name, fontSize=9, leading=13, textColor=colors.HexColor("#374151")))

    story = []
    story.append(Paragraph(sections["title"], styles["LU_Title"]))
    story.append(Paragraph(f"Disciplina: {sections['discipline']}", styles["LU_Body"]))
    story.append(Paragraph("Material universitar pentru activități de curs, seminar și studiu individual.", styles["LU_Small"]))
    story.append(Spacer(1, 14))

    story.append(Paragraph("1. Obiective operaționale", styles["LU_H1"]))
    for obj in sections["objectives"]:
        story.append(Paragraph(f"• {obj}", styles["LU_Body"]))

    story.append(Paragraph("2. Conținut teoretic", styles["LU_H1"]))
    for p in sections["paragraphs"]:
        story.append(Paragraph(p, styles["LU_Body"]))

    story.append(Paragraph("3. Concepte-cheie", styles["LU_H1"]))
    data = [[Paragraph("Concept", styles["LU_Small"]), Paragraph("Explicație", styles["LU_Small"] )]]
    for concept, expl in sections["terms"]:
        data.append([Paragraph(concept, styles["LU_Body"]), Paragraph(expl, styles["LU_Body"])])
    table = Table(data, colWidths=[4.3*cm, 11.2*cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#FFF7ED")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(table)

    story.append(PageBreak())
    story.append(Paragraph("4. Studiu de caz și aplicare", styles["LU_H1"]))
    for p in sections["case_study"]:
        story.append(Paragraph(p, styles["LU_Body"]))

    story.append(Paragraph("5. Activitate de laborator / seminar", styles["LU_H1"]))
    lab_steps = [
        "Citește materialul și extrage trei concepte pe care le consideri esențiale.",
        "Deschide transcrierea materialului în platformă și compară structura textului cu suportul PDF.",
        "Adaugă două notițe: una liberă și una asociată unui fragment evidențiat.",
        "Formulează o întrebare pentru profesor, plecând de la o neclaritate reală.",
        "Pregătește un răspuns scurt pentru întrebările de autoevaluare.",
    ]
    for step in lab_steps:
        story.append(Paragraph(f"• {step}", styles["LU_Body"]))

    story.append(Paragraph("6. Accesibilitate și studiu individual", styles["LU_H1"]))
    story.append(Paragraph("Materialul este compatibil cu facilitățile de accesibilitate ale platformei LearnUp. Studentul poate utiliza mărirea textului, contrastul ridicat, fontul pentru dislexie, linia de focus, citirea vocală și transcrierea. Aceste adaptări nu modifică cerințele academice, ci doar modul de acces la conținut.", styles["LU_Body"]))

    story.append(Paragraph("7. Întrebări de autoevaluare", styles["LU_H1"]))
    for i, q in enumerate(sections["questions"], start=1):
        story.append(Paragraph(f"{i}. {q}", styles["LU_Body"]))

    doc.build(story)
    return buf.getvalue()


def make_docx_bytes(sections):
    try:
        from docx import Document
        from docx.shared import Pt
        from docx.enum.text import WD_ALIGN_PARAGRAPH
    except Exception as exc:
        raise RuntimeError("Lipsește pachetul python-docx. Rulează: pip install python-docx") from exc

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    title = doc.add_heading(sections["title"].replace("Suport de curs", "Fișă de seminar"), level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph("Disciplina: ")
    p.add_run(sections["discipline"]).bold = True
    doc.add_paragraph("Fișă destinată lucrului individual și activităților de seminar/laborator.")

    doc.add_heading("A. Obiective urmărite", level=1)
    for obj in sections["objectives"]:
        doc.add_paragraph(obj, style="List Bullet")

    doc.add_heading("B. Sarcină de lucru", level=1)
    doc.add_paragraph("Pornind de la suportul de curs, realizați o analiză scurtă a conceptelor principale și completați cerințele de mai jos. Răspunsurile trebuie să fie formulate clar, folosind terminologia disciplinei.")
    tasks = [
        "Definiți două concepte-cheie și explicați legătura dintre ele.",
        "Descrieți un exemplu practic în care aceste concepte pot fi aplicate.",
        "Identificați o posibilă eroare sau dificultate de înțelegere și propuneți o clarificare.",
        "Formulați o întrebare pentru discuția de seminar.",
    ]
    for t in tasks:
        doc.add_paragraph(t, style="List Number")

    doc.add_heading("C. Tabel de lucru", level=1)
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Concept"
    hdr[1].text = "Explicație proprie"
    hdr[2].text = "Exemplu practic"
    for concept, expl in sections["terms"][:3]:
        cells = table.add_row().cells
        cells[0].text = concept
        cells[1].text = expl
        cells[2].text = "Completați cu un exemplu discutat la seminar."

    doc.add_heading("D. Criterii de evaluare", level=1)
    criteria = [
        "corectitudinea explicațiilor teoretice;",
        "claritatea exemplelor și a argumentării;",
        "respectarea structurii cerute;",
        "utilizarea limbajului academic și a termenilor de specialitate.",
    ]
    for c in criteria:
        doc.add_paragraph(c, style="List Bullet")

    out = BytesIO()
    doc.save(out)
    return out.getvalue()


def make_vtt_text(title):
    return f"""WEBVTT

00:00:00.000 --> 00:00:06.000
Introducere în materialul video: {title}.

00:00:06.000 --> 00:00:16.000
Sunt prezentate conceptele principale, exemplele de aplicare și recomandările pentru studiu individual.

00:00:16.000 --> 00:00:26.000
Pentru accesibilitate, studentul poate folosi transcrierea, subtitrările, citirea vocală și notițele asociate materialului.
"""


class Command(BaseCommand):
    help = "Înlocuiește materialele demo scurte cu materiale academice mai realiste pentru Universitatea Tehnologică Meridian."

    def handle(self, *args, **kwargs):
        uni = Universitate.objects.filter(email_office=DEMO_UNI_EMAIL).first()
        if not uni:
            self.stdout.write(self.style.ERROR("Nu am găsit Universitatea Tehnologică Meridian. Rulează mai întâi pregateste_demo_prezentare."))
            return

        courses = Curs.objects.filter(universitate=uni).order_by("cod_curs")
        if not courses.exists():
            self.stdout.write(self.style.ERROR("Nu există cursuri Meridian de actualizat."))
            return

        self.stdout.write("Șterg materialele demo scurte și creez materiale academice...")
        Material.objects.filter(lectie__curs__universitate=uni).delete()

        created = 0
        updated_lessons = 0
        for curs in courses:
            profile = COURSE_PROFILES.get(curs.cod_curs) or {
                "discipline": curs.titlu,
                "field": "concepte universitare aplicate",
                "video": "https://www.youtube.com/watch?v=8mAITcNt710",
                "terms": [("Concept", "noțiune de bază"), ("Aplicare", "utilizarea conceptului în practică"), ("Evaluare", "verificarea rezultatelor")],
            }
            for lectie in curs.lectii.all().order_by("ordine"):
                sections = _make_sections(curs, lectie, profile)
                transcript = _make_transcript(sections)
                lectie.continut = " ".join(sections["paragraphs"][:2])
                lectie.save(update_fields=["continut"])
                updated_lessons += 1

                slug = slugify(f"{curs.cod_curs}-{lectie.ordine}-{lectie.titlu}")[:80]
                pdf_bytes = make_pdf_bytes(sections)
                mat_pdf = Material.objects.create(
                    lectie=lectie,
                    titlu=f"Suport de curs - {lectie.titlu}",
                    descriere="Suport academic extins, cu obiective, concepte-cheie, studiu de caz și întrebări de autoevaluare.",
                    tip_fisier="pdf",
                    ordine=1,
                    incarcat_de=curs.profesor,
                    marime=len(pdf_bytes),
                    transcriere_text=transcript,
                    este_accesibilizat=True,
                )
                mat_pdf.fisier.save(f"{slug}_suport_curs.pdf", ContentFile(pdf_bytes), save=True)
                created += 1

                docx_bytes = make_docx_bytes(sections)
                mat_docx = Material.objects.create(
                    lectie=lectie,
                    titlu=f"Fișă seminar - {lectie.titlu}",
                    descriere="Fișă de lucru pentru seminar/laborator, cu sarcini, tabel de lucru și criterii de evaluare.",
                    tip_fisier="docx",
                    ordine=2,
                    incarcat_de=curs.profesor,
                    marime=len(docx_bytes),
                    transcriere_text=transcript,
                    este_accesibilizat=True,
                )
                mat_docx.fisier.save(f"{slug}_fisa_seminar.docx", ContentFile(docx_bytes), save=True)
                created += 1

            # un material video pe ultimul capitol al fiecărui curs
            last_lesson = curs.lectii.all().order_by("ordine").last()
            if last_lesson:
                video = Material.objects.create(
                    lectie=last_lesson,
                    titlu=f"Video recapitulativ - {curs.titlu}",
                    descriere="Material video extern, folosit împreună cu transcriere și subtitrare VTT pentru accesibilitate.",
                    tip_fisier="youtube",
                    ordine=3,
                    incarcat_de=curs.profesor,
                    marime=0,
                    url_youtube=profile["video"],
                    transcriere_text=(
                        f"Video recapitulativ pentru disciplina {curs.titlu}. "
                        "Materialul reia conceptele principale, oferă exemple și recomandă pași de studiu individual. "
                        "Transcrierea este disponibilă pentru studenții care preferă conținut textual sau folosesc citire vocală."
                    ),
                    este_accesibilizat=True,
                )
                video.fisier_subtitrare.save(f"subtitrare_{slugify(curs.cod_curs)}.vtt", ContentFile(make_vtt_text(curs.titlu).encode("utf-8")), save=True)
                created += 1

        # Actualizează fișierele de cerințe pentru teme, ca să fie mai academice.
        assignment_count = 0
        for assignment in Assignment.objects.filter(curs__universitate=uni).select_related("curs"):
            profile = COURSE_PROFILES.get(assignment.curs.cod_curs, {"discipline": assignment.curs.titlu, "field": "studiu aplicat", "terms": []})
            title = assignment.titlu
            sections = {
                "title": f"Cerință temă - {title}",
                "discipline": assignment.curs.titlu,
                "objectives": [
                    "să demonstreze înțelegerea conceptelor predate la curs;",
                    "să aplice noțiunile într-un scenariu practic;",
                    "să argumenteze pașii de rezolvare folosind limbaj academic;",
                    "să respecte structura și criteriile de evaluare ale lucrării.",
                ],
                "paragraphs": [
                    f"Tema aparține disciplinei {assignment.curs.titlu} și urmărește aplicarea conceptelor discutate în cadrul cursului. Studentul trebuie să realizeze o lucrare structurată, cu introducere, rezolvare și concluzii.",
                    "Lucrarea trebuie să includă explicații proprii, exemple relevante și, unde este cazul, capturi sau fragmente de cod/documentație. Nu se evaluează doar rezultatul final, ci și modul în care studentul justifică soluția.",
                    "Pentru studenții care folosesc adaptări de accesibilitate, cerința poate fi parcursă în viewerul LearnUp folosind mărire text, contrast ridicat, citire vocală și linie de focus.",
                ],
                "terms": profile.get("terms", [])[:4] or [("Cerință", "activitate evaluabilă"), ("Rezolvare", "explicație structurată")],
                "case_study": [
                    "Studiu de caz: analizați o situație realistă din domeniul disciplinei și propuneți o soluție argumentată. Evidențiați ipotezele, pașii realizați și limitările soluției.",
                    "Răspunsul se predă în format PDF sau DOCX, cu denumirea fișierului: Nume_Prenume_Tema."],
                "questions": [
                    "Care este problema analizată?",
                    "Ce concepte din curs sunt folosite?",
                    "Care sunt pașii de rezolvare?",
                    "Ce concluzii rezultă din lucrare?",
                ],
            }
            pdf_bytes = make_pdf_bytes(sections)
            assignment.descriere = "Cerință academică extinsă, cu obiective, studiu de caz, structură recomandată și criterii de evaluare. Consultați fișierul atașat înainte de predare."
            assignment.fisier.save(f"cerinta_academica_{slugify(assignment.curs.cod_curs)}_{assignment.id}.pdf", ContentFile(pdf_bytes), save=False)
            assignment.save()
            assignment_count += 1

        self.stdout.write(self.style.SUCCESS("Materialele demo au fost actualizate."))
        self.stdout.write(f"Lecții actualizate: {updated_lessons}")
        self.stdout.write(f"Materiale create: {created}")
        self.stdout.write(f"Cerințe assignment actualizate: {assignment_count}")
        self.stdout.write("Dacă PDF-urile nu se generează, instalează: pip install reportlab python-docx")
