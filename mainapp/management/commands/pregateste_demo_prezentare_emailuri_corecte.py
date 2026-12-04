from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from django.core.files.base import ContentFile
from django.utils import timezone
from datetime import timedelta, date
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED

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
DEMO_PASSWORD_STUDENT = "student1234"
DEMO_PASSWORD_PROF = "profesor1234"
DEMO_PASSWORD_ADMIN = "admin1234"


def _esc_pdf(txt):
    return str(txt).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf_bytes(title, paragraphs):
    """PDF minim, suficient pentru previzualizare/demo."""
    lines = [title, ""] + paragraphs
    y = 780
    stream_parts = ["BT", "/F1 18 Tf", f"72 {y} Td", f"({_esc_pdf(title)}) Tj"]
    y_step = 24
    first = True
    for p in paragraphs:
        if first:
            stream_parts.append("/F1 11 Tf")
            first = False
        # sparge liniile lungi simplu
        words = str(p).split()
        cur = ""
        out_lines = []
        for w in words:
            if len(cur) + len(w) + 1 > 88:
                out_lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        if cur:
            out_lines.append(cur)
        if not out_lines:
            out_lines = [""]
        for line in out_lines:
            stream_parts.append(f"0 -{y_step} Td")
            stream_parts.append(f"({_esc_pdf(line)}) Tj")
    stream_parts.append("ET")
    content = "\n".join(stream_parts).encode("latin-1", "replace")

    objects = []
    objects.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
    objects.append(b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n")
    objects.append(b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n")
    objects.append(b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")
    objects.append(b"5 0 obj << /Length " + str(len(content)).encode() + b" >> stream\n" + content + b"\nendstream endobj\n")

    pdf = BytesIO()
    pdf.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(pdf.tell())
        pdf.write(obj)
    xref = pdf.tell()
    pdf.write(f"xref\n0 {len(objects)+1}\n".encode())
    pdf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.write(f"{off:010d} 00000 n \n".encode())
    pdf.write(f"trailer << /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return pdf.getvalue()


def _xml_escape(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def make_docx_bytes(title, paragraphs):
    body = [
        f"<w:p><w:r><w:rPr><w:b/><w:sz w:val='32'/></w:rPr><w:t>{_xml_escape(title)}</w:t></w:r></w:p>"
    ]
    for p in paragraphs:
        body.append(f"<w:p><w:r><w:t>{_xml_escape(p)}</w:t></w:r></w:p>")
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


def make_vtt(title):
    return f"WEBVTT\n\n00:00:00.000 --> 00:00:06.000\n{title}\n\n00:00:06.000 --> 00:00:14.000\nMaterial video demonstrativ cu transcriere și subtitrare pentru accesibilitate.\n".encode("utf-8")


class Command(BaseCommand):
    help = "Pregătește o bază de date demo completă pentru prezentarea LearnUp."

    def handle(self, *args, **kwargs):
        self.stdout.write("Pregătesc demo-ul final pentru prezentare...")

        # Curățăm doar demo-ul Meridian, nu toată baza.
        demo_emails = [
            f"admin@{DEMO_DOMAIN}", f"prof.ai1@{DEMO_DOMAIN}", f"prof.ep1@{DEMO_DOMAIN}",
            f"ed1@{DEMO_DOMAIN}", f"dd1@{DEMO_DOMAIN}",
            f"aa1@{DEMO_DOMAIN}", f"vv1@{DEMO_DOMAIN}",
            f"mm1@{DEMO_DOMAIN}", f"dd2@{DEMO_DOMAIN}",
            f"mm2@{DEMO_DOMAIN}", f"mi1@{DEMO_DOMAIN}",
            f"as1@{DEMO_DOMAIN}", f"rd1@{DEMO_DOMAIN}",
        ]
        # Ștergem și vechile emailuri demo folosite în versiunea anterioară a comenzii,
        # ca să nu rămână conturi duplicate dacă scriptul a fost rulat deja.
        demo_emails += [
            f"prof.alexandru@{DEMO_DOMAIN}", f"prof.elena@{DEMO_DOMAIN}",
            f"student.prezentare@{DEMO_DOMAIN}", f"student.dislexie@{DEMO_DOMAIN}",
            f"student.adhd@{DEMO_DOMAIN}", f"student.vizual@{DEMO_DOMAIN}",
            f"student.motion@{DEMO_DOMAIN}", f"student.daltonism@{DEMO_DOMAIN}",
            f"student.mixt@{DEMO_DOMAIN}", f"student.maria@{DEMO_DOMAIN}",
            f"student.ana@{DEMO_DOMAIN}", f"student.radu@{DEMO_DOMAIN}",
        ]

        CustomUser.objects.filter(email__in=demo_emails).delete()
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
            numar_studenti_max=30000,
        )

        fac = Facultate.objects.create(
            universitate=uni,
            nume="Facultatea de Informatică și Tehnologii Digitale",
            acronim="FITD",
            email_secretariat="secretariat@meridian.ro",
            telefon_secretariat="0215550102",
            adresa="Corp A, etaj 2, Bd. Inovației nr. 10",
            sef_facultate="Prof. dr. Andreea Marin",
            site_web="https://fitd.meridian.example.ro",
            descriere="Facultate demonstrativă pentru scenariul final LearnUp.",
            activa=True,
        )
        spec = Specializare.objects.create(
            facultate=fac,
            nume="Informatică",
            acronim="INFO",
            durata_ani=3,
            tip="licenta",
            forma="zi",
            descriere="Program de licență folosit pentru prezentarea platformei LearnUp.",
            activa=True,
        )
        grupa = Grupa.objects.create(
            specializare=spec,
            nume="INF1A",
            an_studiu=1,
            an_universitar="2025-2026",
            capacitate_max=40,
            activa=True,
        )

        def user(email, first, last, role, password, **extra):
            u = CustomUser.objects.create(
                username=email,
                email=email,
                password=make_password(password),
                first_name=first,
                last_name=last,
                role=role,
                universitate=uni,
                grupa=extra.pop("grupa", None),
                is_active=True,
                activ=True,
                **extra,
            )
            return u

        admin = user(f"admin@{DEMO_DOMAIN}", "Admin", "Meridian", "university_admin", DEMO_PASSWORD_ADMIN, is_staff=True)
        prof = user(f"prof.ai1@{DEMO_DOMAIN}", "Alexandru", "Ionescu", "professor", DEMO_PASSWORD_PROF)
        prof2 = user(f"prof.ep1@{DEMO_DOMAIN}", "Elena", "Popa", "professor", DEMO_PASSWORD_PROF)

        student_main = user(
            f"ed1@{DEMO_DOMAIN}", "Elena", "Dan", "student", DEMO_PASSWORD_STUDENT,
            grupa=grupa, initiala_tatalui="M", telefon="0721000001", an_inmatriculare=2025, forma_finantare="buget"
        )
        student_maria = user(f"mi1@{DEMO_DOMAIN}", "Maria", "Ionescu", "student", DEMO_PASSWORD_STUDENT, grupa=grupa)
        student_ana = user(f"as1@{DEMO_DOMAIN}", "Ana", "Stan", "student", DEMO_PASSWORD_STUDENT, grupa=grupa)
        student_radu = user(f"rd1@{DEMO_DOMAIN}", "Radu", "Dumitru", "student", DEMO_PASSWORD_STUDENT, grupa=grupa)

        # Conturi demo pentru accesibilitate
        acc_students = [
            user(f"dd1@{DEMO_DOMAIN}", "Daria", "Dislexie", "student", DEMO_PASSWORD_STUDENT, grupa=grupa,
                 profil_accesibilitate=["dislexie"], font_opendyslexic=True, note_accesibilitate="Preferă font adaptat și spațiere mai mare."),
            user(f"aa1@{DEMO_DOMAIN}", "Andrei", "ADHD", "student", DEMO_PASSWORD_STUDENT, grupa=grupa,
                 profil_accesibilitate=["adhd"], note_accesibilitate="Preferă o singură întrebare pe rând și progres vizibil."),
            user(f"vv1@{DEMO_DOMAIN}", "Vlad", "Vizual", "student", DEMO_PASSWORD_STUDENT, grupa=grupa,
                 profil_accesibilitate=["deficiente_vizuale"], font_mare=True, contrast_ridicat=True, note_accesibilitate="Are nevoie de contrast ridicat și text mai mare."),
            user(f"mm1@{DEMO_DOMAIN}", "Mara", "Motion", "student", DEMO_PASSWORD_STUDENT, grupa=grupa,
                 profil_accesibilitate=["reduce_motion"], reduce_motion=True, note_accesibilitate="Preferă reducerea animațiilor și tranzițiilor."),
            user(f"dd2@{DEMO_DOMAIN}", "Doru", "Daltonism", "student", DEMO_PASSWORD_STUDENT, grupa=grupa,
                 profil_accesibilitate=["daltonism"], mod_daltonism="deuteranopie", note_accesibilitate="Preferă paletă adaptată pentru deuteranopie."),
            user(f"mm2@{DEMO_DOMAIN}", "Mihai", "Mixt", "student", DEMO_PASSWORD_STUDENT, grupa=grupa,
                 profil_accesibilitate=["dislexie", "adhd", "deficiente_vizuale", "reduce_motion"],
                 font_opendyslexic=True, font_mare=True, contrast_ridicat=True, reduce_motion=True,
                 note_accesibilitate="Profil mixt pentru demonstrarea adaptărilor combinate."),
        ]
        all_students = [student_main, student_maria, student_ana, student_radu] + acc_students

        CitatMotivational.objects.get_or_create(
            text="Cunoașterea capătă valoare doar atunci când o împărtășești.",
            autor="Anonim",
            activ=True,
        )

        course_specs = [
            {
                "cod": "INFO101", "titlu": "Introducere în Programare", "prof": prof, "credite": 6,
                "descriere": "Curs de introducere în programare pentru anul I, cu exemple Python și exerciții de bază.",
                "lectii": [
                    ("Ce este programarea?", "Concepte fundamentale: algoritm, instrucțiune, limbaj de programare și program."),
                    ("Variabile și tipuri de date", "Numere, texte, valori logice și conversii de bază."),
                    ("Structuri de control", "Instrucțiuni if, for și while, cu exemple simple."),
                    ("Funcții și modularizare", "Organizarea codului în funcții reutilizabile."),
                ]
            },
            {
                "cod": "INFO120", "titlu": "Baze de Date", "prof": prof2, "credite": 5,
                "descriere": "Model relațional, SQL, chei primare/străine și normalizare.",
                "lectii": [
                    ("Modelul relațional", "Tabele, atribute, înregistrări și relații între entități."),
                    ("Interogări SQL", "SELECT, WHERE, ORDER BY, JOIN și agregări."),
                    ("Normalizarea datelor", "Forme normale și reducerea redundanței."),
                ]
            },
            {
                "cod": "INFO140", "titlu": "Programare Web", "prof": prof, "credite": 5,
                "descriere": "HTML semantic, CSS, formulare accesibile și introducere în Django.",
                "lectii": [
                    ("HTML semantic", "Structură document, heading-uri, landmark-uri și accesibilitate."),
                    ("Formulare accesibile", "Label-uri, mesaje de eroare, focus vizibil și validare."),
                    ("Django: views și templates", "Fluxul request-response și generarea paginilor dinamice."),
                ]
            },
            {
                "cod": "INFO160", "titlu": "Etică în Tehnologie", "prof": prof2, "credite": 4,
                "descriere": "Principii de etică digitală, confidențialitate, GDPR și responsabilitate algoritmică.",
                "lectii": [
                    ("Confidențialitate și GDPR", "Date personale, consimțământ și responsabilitatea platformelor."),
                    ("Bias algoritmic", "Cum apar erorile sistematice în modele și cum pot fi reduse."),
                    ("Incluziune digitală", "Tehnologii proiectate pentru diversitatea utilizatorilor."),
                ]
            },
            {
                "cod": "INFO180", "titlu": "Interacțiune Om-Calculator", "prof": prof, "credite": 5,
                "descriere": "Principii UX, testare cu utilizatori, accesibilitate și prototipare.",
                "lectii": [
                    ("Principii UX", "Claritate, consistență, feedback și eficiență."),
                    ("WCAG și testare cu tastatura", "Criterii de accesibilitate și verificare practică."),
                    ("Prototipare accesibilă", "Wireframe-uri și fluxuri adaptate utilizatorilor."),
                ]
            },
        ]

        courses = []
        now = timezone.now()
        for ci, spec_c in enumerate(course_specs, start=1):
            curs = Curs.objects.create(
                titlu=spec_c["titlu"], descriere=spec_c["descriere"], universitate=uni, facultate=fac,
                profesor=spec_c["prof"], cod_curs=spec_c["cod"], an_studiu=1, semestru=1,
                credite=spec_c["credite"], activ=True,
            )
            CursGrupa.objects.create(curs=curs, grupa=grupa)
            courses.append(curs)
            CursFavorit.objects.get_or_create(student=student_main, curs=curs)

            Anunt.objects.create(
                curs=curs, profesor=spec_c["prof"], titlu=f"Recapitulare înainte de test - {curs.titlu}",
                text="Vă recomand să recitiți materialele din lecțiile publicate și să verificați transcrierile disponibile."
            )
            Anunt.objects.create(
                curs=curs, profesor=spec_c["prof"], titlu="Modificare orar seminar",
                text="Seminarul de săptămâna aceasta se mută în laboratorul A2. Toate materialele rămân disponibile online."
            )

            for li, (ltitlu, continut) in enumerate(spec_c["lectii"], start=1):
                lectie = Lectie.objects.create(
                    titlu=f"Lecția {li} — {ltitlu}", continut=continut, curs=curs, ordine=li, durata_minute=35 + li * 5
                )
                paragraphs = [
                    continut,
                    "Acest material a fost pregătit pentru demonstrarea vizualizării integrate în LearnUp.",
                    "Studentul poate folosi zoom, transcriere, citire vocală, contrast ridicat și linie de focus.",
                    "Exemplu practic: identifică ideea principală, apoi notează două concepte importante în panoul de notițe.",
                ]
                m_pdf = Material.objects.create(
                    lectie=lectie, titlu=f"Suport PDF - {ltitlu}", descriere="Material PDF accesibilizat.",
                    tip_fisier="pdf", ordine=1, incarcat_de=spec_c["prof"], marime=180000,
                    transcriere_text="\n".join([ltitlu, continut] + paragraphs), este_accesibilizat=True,
                )
                m_pdf.fisier.save(f"{spec_c['cod']}_lectia_{li}.pdf", ContentFile(make_pdf_bytes(ltitlu, paragraphs)), save=True)

                if li % 2 == 0:
                    m_docx = Material.objects.create(
                        lectie=lectie, titlu=f"Fișă de lucru Word - {ltitlu}", descriere="Fișă DOCX pentru exerciții.",
                        tip_fisier="docx", ordine=2, incarcat_de=spec_c["prof"], marime=45000,
                        transcriere_text="\n".join(["Fișă de lucru", continut, "Completează exercițiile și salvează observațiile."]),
                        este_accesibilizat=True,
                    )
                    m_docx.fisier.save(f"fisa_{spec_c['cod']}_lectia_{li}.docx", ContentFile(make_docx_bytes(f"Fișă - {ltitlu}", paragraphs)), save=True)
                if li == len(spec_c["lectii"]):
                    m_y = Material.objects.create(
                        lectie=lectie, titlu=f"Video recapitulativ - {ltitlu}", descriere="Video YouTube demonstrativ cu transcriere.",
                        tip_fisier="youtube", ordine=3, incarcat_de=spec_c["prof"], marime=0,
                        url_youtube="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                        transcriere_text=f"Video recapitulativ despre {ltitlu}. Sunt explicate conceptele principale și pașii de rezolvare.",
                        este_accesibilizat=True,
                    )
                    m_y.fisier_subtitrare.save(f"subtitrare_{spec_c['cod']}_{li}.vtt", ContentFile(make_vtt(ltitlu)), save=True)

                # progres pentru studenți
                for s in all_students:
                    completat = False
                    if s == student_main:
                        completat = (ci <= 2 and li <= 2) or (ci == 4) or (ci == 5 and li == 1)
                    elif s in [student_maria, student_ana, student_radu]:
                        completat = li == 1
                    else:
                        completat = ci == 1 and li == 1
                    Progres.objects.create(
                        student=s, lectie=lectie, completat=completat,
                        completat_la=now - timedelta(days=ci) if completat else None,
                        ultima_accesare=now - timedelta(hours=li * 3),
                    )

            # assignments
            a1 = Assignment.objects.create(
                curs=curs, profesor=spec_c["prof"], titlu=f"Tema 1 - {spec_c['titlu']}",
                descriere="Rezolvați cerințele din fișier și încărcați răspunsul în format PDF sau DOCX.",
                deadline=now + timedelta(days=7 + ci),
            )
            a1.fisier.save(f"cerinta_tema1_{spec_c['cod']}.pdf", ContentFile(make_pdf_bytes(a1.titlu, [a1.descriere, "Cerința 1: explicați conceptul principal.", "Cerința 2: rezolvați exercițiul practic."])), save=True)
            a2 = Assignment.objects.create(
                curs=curs, profesor=spec_c["prof"], titlu=f"Tema 2 - studiu de caz {spec_c['titlu']}",
                descriere="Studiu de caz aplicat. Includeți observații și concluzii personale.",
                deadline=now + timedelta(days=14 + ci),
            )
            a2.fisier.save(f"cerinta_tema2_{spec_c['cod']}.docx", ContentFile(make_docx_bytes(a2.titlu, [a2.descriere, "Structură recomandată: introducere, rezolvare, concluzii."])), save=True)

            # Submisii: unele notate, unele de evaluat, ca profesorul să aibă ce arăta.
            sub = Submisie.objects.create(assignment=a1, student=student_main, comentariu="Am încărcat tema și am inclus explicațiile cerute.", nota=9.5 if ci == 1 else None, feedback="Foarte bine structurat. Atenție la justificarea ultimului pas." if ci == 1 else "")
            sub.fisier.save(f"submisie_{spec_c['cod']}_elena_dan.pdf", ContentFile(make_pdf_bytes(f"Submisie {student_main.get_full_name()}", ["Rezolvare demonstrativă pentru tema de prezentare.", "Am inclus pașii principali și concluziile."])), save=True)
            sub2 = Submisie.objects.create(assignment=a1, student=student_maria, comentariu="Tema este trimisă pentru verificare.")
            sub2.fisier.save(f"submisie_{spec_c['cod']}_maria.docx", ContentFile(make_docx_bytes("Submisie Maria", ["Rezolvare scurtă pentru testarea fluxului profesorului."])), save=True)

            # Teste
            test = Test.objects.create(
                curs=curs, profesor=spec_c["prof"], titlu=f"Test recapitulativ - {spec_c['titlu']}",
                descriere="Test cu întrebări grilă, multiple choice și adevărat/fals.",
                deadline=now + timedelta(days=10 + ci), arata_raspunsuri=True, disponibil_din=now - timedelta(days=1)
            )
            qs = [
                ("Ce reprezintă conceptul principal al lecției?", "grila", [
                    ("O idee de bază folosită în rezolvarea problemelor.", True),
                    ("O parolă de autentificare.", False), ("Un fișier audio.", False), ("Un tip de monitor.", False)]),
                ("Care variante descriu corect o bună practică?", "multiple", [
                    ("Formulare clare și etichete vizibile.", True), ("Feedback după acțiuni importante.", True),
                    ("Text mic și contrast slab.", False), ("Navigare doar cu mouse-ul.", False)]),
                ("O interfață accesibilă trebuie să poată fi folosită și din tastatură.", "adevarat_fals", [("Adevărat", True), ("Fals", False)]),
                ("Ce ajută la înțelegerea conținutului?", "grila", [("Structură logică și exemple clare.", True), ("Ascunderea instrucțiunilor.", False), ("Animații obligatorii.", False), ("Lipsa titlurilor.", False)]),
                ("De ce sunt utile transcrierile?", "grila", [("Permit accesarea conținutului și fără audio/video.", True), ("Blochează materialele.", False), ("Șterg notițele.", False), ("Înlocuiesc complet cursul.", False)]),
            ]
            intrebari_obj = []
            for qi, (qtext, qtip, variante) in enumerate(qs, start=1):
                iq = IntrebareTest.objects.create(test=test, text=qtext, tip=qtip, ordine=qi)
                intrebari_obj.append(iq)
                for vi, (vtext, corecta) in enumerate(variante, start=1):
                    VariantaRaspuns.objects.create(intrebare=iq, text=vtext, este_corecta=corecta, ordine=vi)

            if ci in (2, 3):
                rez = RezultatTestQuiz.objects.create(student=student_main, test=test, nota=8.75 if ci == 2 else None, feedback="Răspunsuri bune, mai exersează partea de aplicații." if ci == 2 else "", notat_la=now if ci == 2 else None)
                for iq in intrebari_obj:
                    rs = RaspunsStudent.objects.create(student=student_main, test=test, intrebare=iq)
                    first_var = iq.variante.first()
                    if first_var:
                        rs.variante_alese.set([first_var])

            # Notificări curs pentru studentul principal
            for s in [student_main] + acc_students:
                Notificare.objects.create(utilizator=s, tip="curs_nou", titlu=f"Ai fost înscris la {curs.titlu}", mesaj="Cursul este disponibil în lista ta de cursuri.", link=f"/curs/{curs.id}/", citita=(s != student_main))
                Notificare.objects.create(utilizator=s, tip="assignment_nou", titlu=f"Temă nouă la {curs.titlu}", mesaj=a1.titlu, link=f"/curs/{curs.id}/#assignments", citita=(ci > 2))
                Notificare.objects.create(utilizator=s, tip="test_nou", titlu=f"Test nou la {curs.titlu}", mesaj=test.titlu, link=f"/test/{test.id}/sustine/", citita=(ci > 2))

        # Test special pentru profiluri, lăsat nesusținut.
        intro = courses[0]
        test_acc = Test.objects.create(
            curs=intro, profesor=prof, titlu="Test demo accesibilitate - profiluri",
            descriere="Test folosit pentru verificarea adaptărilor de accesibilitate: dislexie, ADHD, deficiențe vizuale, reducere animații și profil mixt.",
            deadline=now + timedelta(days=7), arata_raspunsuri=True, disponibil_din=now - timedelta(hours=2)
        )
        demo_questions = [
            ("Ce este programarea?", "grila", [("Procesul de creare a instrucțiunilor pe care un calculator le poate executa.", True), ("Procesul de instalare a unui sistem de operare.", False), ("Procesul de ștergere a fișierelor temporare.", False), ("Procesul de desenare a unei imagini.", False)]),
            ("Ce este un algoritm?", "grila", [("O succesiune finită de pași bine definiți pentru rezolvarea unei probleme.", True), ("Un tip de monitor.", False), ("Un fișier audio.", False), ("O parolă de autentificare.", False)]),
            ("Care dintre următoarele sunt limbaje de programare?", "multiple", [("Python", True), ("Java", True), ("C++", True), ("Microsoft Word", False)]),
            ("O variabilă poate stoca o valoare folosită ulterior în program.", "adevarat_fals", [("Adevărat", True), ("Fals", False)]),
            ("Ce rol are instrucțiunea if?", "grila", [("Execută instrucțiuni doar când o condiție este adevărată.", True), ("Șterge automat baza de date.", False), ("Creează o imagine.", False), ("Trimite emailuri fără cod.", False)]),
        ]
        for qi, (qtext, qtip, variante) in enumerate(demo_questions, start=1):
            iq = IntrebareTest.objects.create(test=test_acc, text=qtext, tip=qtip, ordine=qi)
            for vi, (vtext, corecta) in enumerate(variante, start=1):
                VariantaRaspuns.objects.create(intrebare=iq, text=vtext, este_corecta=corecta, ordine=vi)
        for s in acc_students + [student_main]:
            Notificare.objects.create(utilizator=s, tip="test_nou", titlu="Test demo pentru accesibilitate", mesaj="Folosește acest test pentru a verifica adaptările profilului tău.", link=f"/test/{test_acc.id}/sustine/", citita=False)

        # Forum + întrebări + mesagerie pentru cursul principal
        topic = TopicForum.objects.create(curs=intro, autor=student_maria, titlu="Cum alegem numele variabilelor?", text="Există reguli clare pentru denumirea variabilelor în Python?", vizualizari=12)
        RaspunsForum.objects.create(topic=topic, autor=prof, text="Da. Recomand nume descriptive, scrise cu litere mici și underscore pentru separarea cuvintelor.", raspuns_oficial=True)
        RaspunsForum.objects.create(topic=topic, autor=student_main, text="Am folosit și eu varianta cu underscore, pare mai clară.")

        prima_lectie = intro.lectii.first()
        q = Intrebare.objects.create(student=student_main, lectie=prima_lectie, text="Care este diferența dintre algoritm și program?", rezolvata=True)
        RaspunsIntrebare.objects.create(intrebare=q, profesor=prof, text="Algoritmul este descrierea pașilor, iar programul este implementarea lor într-un limbaj concret.")
        h = Highlight.objects.create(student=student_main, lectie=prima_lectie, text_selectat="Programarea este procesul de creare a instrucțiunilor", culoare="galben", sursa="lectie")
        Notita.objects.create(student=student_main, lectie=prima_lectie, highlight=h, text="Reține: algoritmul vine înaintea codului efectiv.")

        conv = Conversatie.objects.create(initiator=prof, destinatar=student_main)
        MesajPrivat.objects.create(conversatie=conv, expeditor=prof, text="Bună, Ion! Am verificat tema. Continuă cu aceeași structură la următoarea predare.", citit=False)
        MesajPrivat.objects.create(conversatie=conv, expeditor=student_main, text="Mulțumesc! Voi reveni cu întrebări dacă mă blochez.", citit=True)
        Notificare.objects.create(utilizator=student_main, tip="mesaj_privat", titlu="Mesaj nou", mesaj="Ai un mesaj de la prof. Alexandru Ionescu", link="/mesagerie/", citita=False)
        Notificare.objects.create(utilizator=student_main, tip="raspuns_intrebare", titlu="Ai primit un răspuns", mesaj="Profesorul a răspuns la întrebarea ta.", link=f"/curs/{intro.id}/#intrebari", citita=False)

        self.stdout.write(self.style.SUCCESS("Demo complet pregătit."))
        self.stdout.write("\n=== CONTURI PREZENTARE ===")
        self.stdout.write(f"Admin universitate: admin@{DEMO_DOMAIN} / {DEMO_PASSWORD_ADMIN}")
        self.stdout.write(f"Profesor principal: prof.ai1@{DEMO_DOMAIN} / {DEMO_PASSWORD_PROF}  (Alexandru Ionescu)")
        self.stdout.write(f"Profesor secundar: prof.ep1@{DEMO_DOMAIN} / {DEMO_PASSWORD_PROF}  (Elena Popa)")
        self.stdout.write(f"Student principal: ed1@{DEMO_DOMAIN} / {DEMO_PASSWORD_STUDENT}  (Elena Dan)")
        self.stdout.write("\nProfiluri accesibilitate:")
        for email in ["dd1", "aa1", "vv1", "mm1", "dd2", "mm2"]:
            self.stdout.write(f"{email}@{DEMO_DOMAIN} / {DEMO_PASSWORD_STUDENT}")
        self.stdout.write("\nCursuri complete create: " + str(Curs.objects.filter(universitate=uni).count()))
        self.stdout.write("Teste create: " + str(Test.objects.filter(curs__universitate=uni).count()))
        self.stdout.write("Assignment-uri create: " + str(Assignment.objects.filter(curs__universitate=uni).count()))
        self.stdout.write("Materiale create: " + str(Material.objects.filter(lectie__curs__universitate=uni).count()))
