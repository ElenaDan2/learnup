from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from datetime import timedelta

from mainapp.models import (
    Universitate, Grupa, CustomUser, Curs,
    Test, IntrebareTest, VariantaRaspuns,
    RaspunsStudent, RezultatTestQuiz,
)


class Command(BaseCommand):
    help = "Creează/verifică utilizatori demo pentru accesibilitate și un test curat pentru verificarea adaptărilor."

    PAROLA_DEMO = "student1234"

    def handle(self, *args, **kwargs):
        uni = Universitate.objects.filter(cod="APOL2025").first() or Universitate.objects.first()
        if not uni:
            self.stderr.write(self.style.ERROR("Nu există nicio universitate în baza de date. Rulează mai întâi populeaza_db."))
            return

        grupa = (
            Grupa.objects.filter(specializare__facultate__universitate=uni, an_studiu=1, activa=True)
            .order_by("id")
            .first()
        )
        if not grupa:
            self.stderr.write(self.style.ERROR("Nu există nicio grupă activă pentru universitatea găsită."))
            return

        curs = (
            Curs.objects.filter(universitate=uni, grupe__grupa=grupa, activ=True)
            .order_by("id")
            .first()
        )
        if not curs:
            self.stderr.write(self.style.ERROR(f"Grupa {grupa.nume} nu are niciun curs activ asociat."))
            return

        demo_students = [
            {
                "email": "student.dislexie@apollonia.ro",
                "first_name": "Daria",
                "last_name": "Dislexie",
                "profil": ["dislexie"],
                "font_mare": False,
                "contrast": False,
                "reduce_motion": False,
                "opendyslexic": False,
                "daltonism": "",
                "note": "Profil demo: dislexie. În test se observă font adaptat, spațiere mai mare și lizibilitate crescută.",
            },
            {
                "email": "student.adhd@apollonia.ro",
                "first_name": "Andrei",
                "last_name": "ADHD",
                "profil": ["adhd"],
                "font_mare": False,
                "contrast": False,
                "reduce_motion": False,
                "opendyslexic": False,
                "daltonism": "",
                "note": "Profil demo: ADHD. În test se observă afișarea unei singure întrebări pe rând și bara de progres.",
            },
            {
                "email": "student.vizual@apollonia.ro",
                "first_name": "Vlad",
                "last_name": "Vizual",
                "profil": ["deficiente_vizuale"],
                "font_mare": True,
                "contrast": True,
                "reduce_motion": False,
                "opendyslexic": False,
                "daltonism": "",
                "note": "Profil demo: deficiențe vizuale. În test se observă text mărit și contrast ridicat.",
            },
            {
                "email": "student.motion@apollonia.ro",
                "first_name": "Mara",
                "last_name": "Motion",
                "profil": ["reduce_motion"],
                "font_mare": False,
                "contrast": False,
                "reduce_motion": True,
                "opendyslexic": False,
                "daltonism": "",
                "note": "Profil demo: sensibilitate la mișcare. Animațiile și scroll-ul fluid sunt reduse.",
            },
            {
                "email": "student.daltonism@apollonia.ro",
                "first_name": "Doru",
                "last_name": "Daltonism",
                "profil": ["deficiente_vizuale"],
                "font_mare": False,
                "contrast": False,
                "reduce_motion": False,
                "opendyslexic": False,
                "daltonism": "deuteranopie",
                "note": "Profil demo: daltonism/deuteranopie. Se verifică filtrul de culoare din Preferințe și interfața studentului.",
            },
            {
                "email": "student.mixt@apollonia.ro",
                "first_name": "Mihai",
                "last_name": "Mixt",
                "profil": ["dislexie", "adhd", "deficiente_vizuale", "reduce_motion"],
                "font_mare": True,
                "contrast": True,
                "reduce_motion": True,
                "opendyslexic": True,
                "daltonism": "",
                "note": "Profil demo: combinație de nevoi. Folosit pentru testarea tuturor adaptărilor activate simultan.",
            },
        ]

        studenti_demo = []
        for item in demo_students:
            user, created = CustomUser.objects.update_or_create(
                email=item["email"],
                defaults={
                    "username": item["email"],
                    "password": make_password(self.PAROLA_DEMO),
                    "first_name": item["first_name"],
                    "last_name": item["last_name"],
                    "role": "student",
                    "universitate": uni,
                    "grupa": grupa,
                    "is_active": True,
                    "activ": True,
                    "profil_accesibilitate": item["profil"],
                    "note_accesibilitate": item["note"],
                    "font_mare": item["font_mare"],
                    "contrast_ridicat": item["contrast"],
                    "reduce_motion": item["reduce_motion"],
                    "font_opendyslexic": item["opendyslexic"],
                    "mod_daltonism": item["daltonism"],
                },
            )
            studenti_demo.append(user)
            actiune = "creat" if created else "actualizat"
            self.stdout.write(self.style.SUCCESS(f"Student demo {actiune}: {user.email}"))

        test, _ = Test.objects.update_or_create(
            curs=curs,
            titlu="Test demo accesibilitate - profiluri",
            defaults={
                "profesor": curs.profesor,
                "descriere": (
                    "Test folosit pentru verificarea adaptărilor de accesibilitate: dislexie, ADHD, "
                    "deficiențe vizuale, reducere animații și profil mixt."
                ),
                "deadline": timezone.now() + timedelta(days=7),
                "disponibil_din": None,
                "arata_raspunsuri": True,
            },
        )

        # Testul rămâne curat pentru conturile demo, chiar dacă a fost susținut înainte.
        RaspunsStudent.objects.filter(student__in=studenti_demo, test=test).delete()
        RezultatTestQuiz.objects.filter(student__in=studenti_demo, test=test).delete()
        test.intrebari.all().delete()

        intrebari = [
            ("grila", "Ce este programarea?", [
                ("Procesul de creare a instrucțiunilor pe care un calculator le poate executa.", True),
                ("Procesul de instalare a unui sistem de operare.", False),
                ("Procesul de ștergere a fișierelor temporare.", False),
                ("Procesul de desenare a unei imagini.", False),
            ]),
            ("grila", "Ce este un algoritm?", [
                ("O succesiune finită de pași bine definiți pentru rezolvarea unei probleme.", True),
                ("Un tip de monitor.", False),
                ("Un fișier audio.", False),
                ("O parolă de autentificare.", False),
            ]),
            ("adevarat_fals", "O variabilă poate memora o valoare care este folosită ulterior în program.", [
                ("Adevărat", True),
                ("Fals", False),
            ]),
            ("multiple", "Care dintre următoarele sunt limbaje de programare?", [
                ("Python", True),
                ("Java", True),
                ("C++", True),
                ("Microsoft Word", False),
            ]),
            ("grila", "Ce rol are instrucțiunea if?", [
                ("Execută anumite instrucțiuni doar dacă o condiție este adevărată.", True),
                ("Șterge automat baza de date.", False),
                ("Transformă codul în imagine.", False),
                ("Oprește calculatorul.", False),
            ]),
        ]

        for ordine, (tip, text, variante) in enumerate(intrebari, start=1):
            intrebare = IntrebareTest.objects.create(test=test, text=text, tip=tip, ordine=ordine)
            for pozitie, (varianta_text, corecta) in enumerate(variante, start=1):
                VariantaRaspuns.objects.create(
                    intrebare=intrebare,
                    text=varianta_text,
                    este_corecta=corecta,
                    ordine=pozitie,
                )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Demo accesibilitate pregătit."))
        self.stdout.write(f"Universitate: {uni.nume} ({uni.cod})")
        self.stdout.write(f"Grupă demo: {grupa.nume}")
        self.stdout.write(f"Curs demo: {curs.titlu}")
        self.stdout.write(f"Test demo: {test.titlu}")
        self.stdout.write("")
        self.stdout.write("Conturi de test, toate cu parola: student1234")
        for user in studenti_demo:
            self.stdout.write(f"- {user.email} | profil={user.profil_accesibilitate} | font_mare={user.font_mare} | contrast={user.contrast_ridicat} | motion={user.reduce_motion} | daltonism={user.mod_daltonism or '-'}")

        self.stdout.write("")
        self.stdout.write("Checklist rapid:")
        self.stdout.write("1. Loghează-te pe fiecare cont demo.")
        self.stdout.write("2. Intră la Cursurile mele -> cursul demo -> Teste.")
        self.stdout.write("3. Deschide testul 'Test demo accesibilitate - profiluri'.")
        self.stdout.write("4. Compară afișarea între dislexie / ADHD / vizual / motion / daltonism / mixt.")
