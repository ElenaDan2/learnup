from django.core.management.base import BaseCommand
from django.core.files import File
from django.utils.text import slugify
from pathlib import Path
from mainapp.models import Universitate, Material
from mainapp.views import extrage_text_material
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from docx import Document
from docx.shared import Pt, Inches
import openpyxl

class Command(BaseCommand):
    help = "Recreeaza materiale academice coerente pentru demo-ul Meridian, aliniate cu fiecare lectie."

    def handle(self, *args, **kwargs):
        uni = Universitate.objects.get(nume="Universitatea Tehnologică Meridian")
        base = Path("media/materiale_demo_final_aliniate")
        base.mkdir(parents=True, exist_ok=True)
        # Fonturi PDF stabile pe Windows/Linux.
        # Folosim fonturile standard ReportLab ca să evităm eroarea:
        # Can't map determine family/bold/italic for dejavu-bold.
        font_regular = 'Helvetica'
        font_bold = 'Helvetica-Bold'

        Material.objects.filter(lectie__curs__universitate=uni).delete()

        def topic(lectie):
            s = (lectie.titlu + ' ' + lectie.curs.titlu).lower()
            if 'baze' in s or 'sql' in s or 'date' in s:
                return 'Modelare de date, tabele relationale si interogari SQL', ['entitate','atribut','cheie primara','JOIN','normalizare']
            if 'web' in s or 'html' in s or 'css' in s:
                return 'Interfete web accesibile, formulare si validare', ['HTML','CSS','label','ARIA','validare']
            if 'ux' in s or 'interac' in s or 'om-calculator' in s:
                return 'Principii UX, feedback si evaluare euristica', ['claritate','consistenta','feedback','euristica','WCAG']
            if 'etic' in s or 'gdpr' in s:
                return 'Etica digitala, date personale si responsabilitate', ['GDPR','bias','transparenta','consimtamant','responsabilitate']
            return 'Algoritmi, variabile, structuri de control si testare', ['algoritm','variabila','decizie','bucla','testare']

        def create_pdf(path, title, keys):
            styles = getSampleStyleSheet()
            styles.add(ParagraphStyle(name='T', parent=styles['Title'], fontName=font_bold, fontSize=18, leading=23))
            styles.add(ParagraphStyle(name='H', parent=styles['Heading2'], fontName=font_bold, fontSize=12, leading=16, spaceBefore=12))
            styles.add(ParagraphStyle(name='B', parent=styles['BodyText'], fontName=font_regular, fontSize=10, leading=15, spaceAfter=6))
            doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=44, rightMargin=44, topMargin=50, bottomMargin=40)
            story = [Paragraph(title, styles['T']), Paragraph('Suport de curs universitar - material demonstrativ LearnUp', styles['B'])]
            for h, txt in [
                ('Obiective', 'Studentul va identifica notiunile de baza, va explica relatiile dintre concepte si va aplica metoda intr-un caz practic.'),
                ('Context teoretic', f'Tema include concepte precum {", ".join(keys)}. Continutul este organizat pentru studiu individual si activitate de seminar.'),
                ('Aplicatie practica', 'Se porneste de la un scenariu educational real si se documenteaza pasii de analiza, implementare si verificare.'),
                ('Accesibilitate', 'Materialul poate fi parcurs cu zoom, contrast ridicat, citire vocala, transcriere si navigare cu tastatura.'),
                ('Intrebari de autoevaluare', '1. Care sunt conceptele principale? 2. Ce exemplu demonstreaza tema? 3. Cum poate fi verificata solutia?')]:
                story += [Paragraph(h, styles['H']), Paragraph(txt, styles['B'])]
            cell = ParagraphStyle(name='Cell', parent=styles['B'], fontName=font_regular, fontSize=8.2, leading=10, spaceAfter=0)
            cell_b = ParagraphStyle(name='CellB', parent=cell, fontName=font_bold)
            data = [[Paragraph('Concept', cell_b), Paragraph('Explicatie', cell_b), Paragraph('Aplicare', cell_b)]]
            for k in keys:
                data.append([Paragraph(k.capitalize(), cell), Paragraph(f'Concept important pentru {title.lower()}.', cell), Paragraph('Se utilizeaza in exercitiul de laborator.', cell)])
            table = Table(data, colWidths=[95, 225, 170], repeatRows=1)
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#FEF3C7')),('GRID',(0,0),(-1,-1),0.5,colors.HexColor('#CBD5E1')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
            story.append(table)
            doc.build(story)

        def create_docx(path, title, keys):
            doc = Document(); doc.sections[0].left_margin = Inches(0.8); doc.sections[0].right_margin = Inches(0.8)
            doc.styles['Normal'].font.name = 'Calibri'; doc.styles['Normal'].font.size = Pt(11)
            doc.add_heading('Fisa de seminar - ' + title, 0)
            doc.add_paragraph('Scop: aplicarea conceptelor discutate in suportul de curs si pregatirea unei predari argumentate.')
            doc.add_heading('Concepte urmarite', level=1)
            for k in keys: doc.add_paragraph(k.capitalize(), style='List Bullet')
            doc.add_heading('Sarcini', level=1)
            for s in ['Cititi suportul de curs.', 'Completati setul XLSX asociat.', 'Formulati concluzii si observatii.', 'Predati documentul completat in platforma.']:
                doc.add_paragraph(s, style='List Number')
            doc.add_heading('Criterii de evaluare', level=1)
            for c in ['corectitudine', 'claritate', 'argumentare', 'respectarea cerintelor', 'utilizarea conceptelor din curs']:
                doc.add_paragraph(c, style='List Bullet')
            doc.save(path)

        def create_xlsx(path, title, keys):
            wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Date laborator'
            ws.append(['element','categorie','valoare','observatie'])
            for i,k in enumerate(keys,1): ws.append([k, title[:30], i*2, 'date relevante pentru lectie'])
            ws2 = wb.create_sheet('Cerinte')
            ws2.append(['cerinta','descriere']); ws2.append(['1','Analizati datele din prima foaie.']); ws2.append(['2','Completati observatiile si formulati o concluzie.'])
            wb.save(path)

        total = 0
        for lectie in uni.cursuri.filter(activ=True).prefetch_related('lectii'):
            for l in lectie.lectii.all():
                title, keys = topic(l)
                prefix = f"{slugify(l.curs.titlu)[:18]}_{slugify(l.titlu)[:22]}"
                pdf_path = base / f"{prefix}_suport.pdf"; docx_path = base / f"{prefix}_seminar.docx"; xlsx_path = base / f"{prefix}_date_laborator.xlsx"
                create_pdf(pdf_path, title, keys); create_docx(docx_path, title, keys); create_xlsx(xlsx_path, title, keys)
                for tip, path, nume, desc in [
                    ('pdf', pdf_path, 'Suport curs PDF - ' + l.titlu, 'Suport teoretic structurat, cu obiective, concepte si autoevaluare.'),
                    ('docx', docx_path, 'Fisa seminar DOCX - ' + l.titlu, 'Fisa de lucru pentru seminar/laborator.'),
                    ('xlsx', xlsx_path, 'Set date XLSX - ' + l.titlu, 'Set de date aliniat cu tema lectiei si cerinte de laborator.')]:
                    with open(path, 'rb') as f:
                        m = Material.objects.create(
                            lectie=l,
                            titlu=nume,
                            descriere=desc,
                            tip_fisier=tip,
                            incarcat_de=l.curs.profesor,
                        )
                        m.fisier.save(path.name, File(f), save=True)

                        text_extras = extrage_text_material(m.fisier.path, tip)
                        if text_extras.strip():
                            m.transcriere_text = text_extras
                            m.este_accesibilizat = True
                            m.save(update_fields=["transcriere_text", "este_accesibilizat"])

                        total += 1
        self.stdout.write(self.style.SUCCESS(f"Materiale recreate si aliniate: {total}"))
