from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from mainapp.models import (
    Universitate, Facultate, Specializare, Grupa,
    CustomUser, Curs, CursGrupa, Lectie, Progres
)
from django.utils import timezone
import random


class Command(BaseCommand):
    help = 'Populează baza de date cu date de test realiste'

    def handle(self, *args, **kwargs):
        self.stdout.write('Șterg datele vechi...')
        Progres.objects.all().delete()
        CursGrupa.objects.all().delete()
        Lectie.objects.all().delete()
        Curs.objects.all().delete()
        CustomUser.objects.all().delete()
        Grupa.objects.all().delete()
        Specializare.objects.all().delete()
        Facultate.objects.all().delete()
        Universitate.objects.all().delete()

        # UNIVERSITATE
        self.stdout.write('Creez universitatea...')
        uni = Universitate.objects.create(
            nume="Universitatea Apollonia din Iași",
            email_office="office@apollonia.ro",
            cui="RO12345678",
            sediu_social="Str. Muzicii nr. 2, Iași, județul Iași",
            telefon="0232123456",
            site_web="https://www.apollonia.ro",
            cod="APOL2025",
            abonament_activ=True,
            tip_abonament="pro",
            numar_studenti_max=5000,
        )

        # SUPERUSER ADMIN PLATFORMĂ
        CustomUser.objects.create(
            username="admin",
            email="admin@learnup.ro",
            password=make_password("admin1234"),
            first_name="Admin",
            last_name="LearnUp",
            role="university_admin",
            is_staff=True,
            is_superuser=True,
            is_active=True,
            activ=True,
        )

        # ADMIN UNIVERSITATE
        admin_uni = CustomUser.objects.create(
            username="admin@apollonia.ro",
            email="admin@apollonia.ro",
            password=make_password("admin1234"),
            first_name="Mihai",
            last_name="Georgescu",
            role="university_admin",
            universitate=uni,
            is_staff=True,
            is_active=True,
            activ=True,
        )

        # FACULTĂȚI
        self.stdout.write('Creez facultățile...')
        fi = Facultate.objects.create(
            universitate=uni,
            nume="Facultatea de Informatică",
            acronim="FI",
            email_secretariat="secretariat.fi@apollonia.ro",
            telefon_secretariat="0232123457",
            adresa="Str. Muzicii nr. 2, Corp A, Iași",
            sef_facultate="Prof. dr. Alexandru Ionescu",
            site_web="https://fi.apollonia.ro",
            descriere="Facultatea de Informatică oferă programe de studiu în domeniul informaticii și tehnologiei informației.",
            activa=True,
        )

        fea = Facultate.objects.create(
            universitate=uni,
            nume="Facultatea de Economie și Administrarea Afacerilor",
            acronim="FEAA",
            email_secretariat="secretariat.feaa@apollonia.ro",
            telefon_secretariat="0232123458",
            adresa="Str. Muzicii nr. 4, Corp B, Iași",
            sef_facultate="Prof. dr. Maria Constantin",
            site_web="https://feaa.apollonia.ro",
            descriere="Facultatea de Economie pregătește specialiști în economie, contabilitate și administrarea afacerilor.",
            activa=True,
        )

        # SPECIALIZĂRI
        self.stdout.write('Creez specializările...')
        inf = Specializare.objects.create(
            facultate=fi,
            nume="Informatică",
            acronim="INF",
            durata_ani=3,
            tip="licenta",
            forma="zi",
            descriere="Program de licență în informatică, acoperind algoritmi, baze de date, rețele și dezvoltare software.",
            activa=True,
        )

        ctc = Specializare.objects.create(
            facultate=fi,
            nume="Calculatoare și Tehnologia Informației",
            acronim="CTI",
            durata_ani=4,
            tip="licenta",
            forma="zi",
            descriere="Program de licență axat pe hardware, sisteme embedded și rețele de calculatoare.",
            activa=True,
        )

        cnt = Specializare.objects.create(
            facultate=fea,
            nume="Contabilitate și Informatică de Gestiune",
            acronim="CIG",
            durata_ani=3,
            tip="licenta",
            forma="zi",
            descriere="Program de licență care combină contabilitatea cu informatica aplicată în gestiunea afacerilor.",
            activa=True,
        )

        # GRUPE
        self.stdout.write('Creez grupele...')
        grupe_inf = []
        for i in range(1, 3):
            for an in range(1, 4):
                g = Grupa.objects.create(
                    specializare=inf,
                    nume=f"INF{an}{'AB'[i-1]}",
                    an_studiu=an,
                    an_universitar="2025-2026",
                    capacitate_max=30,
                    activa=True,
                )
                grupe_inf.append(g)

        grupe_cti = []
        for i in range(1, 3):
            for an in range(1, 3):
                g = Grupa.objects.create(
                    specializare=ctc,
                    nume=f"CTI{an}{'AB'[i-1]}",
                    an_studiu=an,
                    an_universitar="2025-2026",
                    capacitate_max=30,
                    activa=True,
                )
                grupe_cti.append(g)

        grupe_cig = []
        for i in range(1, 3):
            for an in range(1, 3):
                g = Grupa.objects.create(
                    specializare=cnt,
                    nume=f"CIG{an}{'AB'[i-1]}",
                    an_studiu=an,
                    an_universitar="2025-2026",
                    capacitate_max=30,
                    activa=True,
                )
                grupe_cig.append(g)

        toate_grupele = grupe_inf + grupe_cti + grupe_cig

        # PROFESORI
        self.stdout.write('Creez profesorii...')
        prof1 = CustomUser.objects.create(
            username="prof.ionescu@apollonia.ro",
            email="prof.ionescu@apollonia.ro",
            password=make_password("profesor1234"),
            first_name="Alexandru",
            last_name="Ionescu",
            role="professor",
            universitate=uni,
            is_active=True,
            activ=True,
        )

        prof2 = CustomUser.objects.create(
            username="prof.popescu@apollonia.ro",
            email="prof.popescu@apollonia.ro",
            password=make_password("profesor1234"),
            first_name="Elena",
            last_name="Popescu",
            role="professor",
            universitate=uni,
            is_active=True,
            activ=True,
        )

        prof3 = CustomUser.objects.create(
            username="prof.dumitrescu@apollonia.ro",
            email="prof.dumitrescu@apollonia.ro",
            password=make_password("profesor1234"),
            first_name="Bogdan",
            last_name="Dumitrescu",
            role="professor",
            universitate=uni,
            is_active=True,
            activ=True,
        )

        # CURSURI
        self.stdout.write('Creez cursurile...')
        cursuri_data = [
            {
                "titlu": "Introducere în Programare",
                "descriere": "Concepte fundamentale de programare: variabile, structuri de control, funcții și algoritmi de bază.",
                "facultate": fi,
                "profesor": prof1,
                "cod_curs": "INF101",
                "an_studiu": 1,
                "semestru": 1,
                "credite": 6,
                "grupe": [g for g in grupe_inf if g.an_studiu == 1] + [g for g in grupe_cti if g.an_studiu == 1],
                "lectii": [
                    ("Lecția 1 — Ce este programarea?", "Programarea este procesul de creare a instrucțiunilor pe care un calculator le poate executa. În această lecție vom explora conceptele de bază: ce este un algoritm, ce este un limbaj de programare și cum gândim ca programatori."),
                    ("Lecția 2 — Variabile și tipuri de date", "O variabilă este un spațiu de memorie cu un nume. În Python avem tipuri precum int, float, str și bool. Vom învăța cum să declarăm variabile și să efectuăm operații cu ele."),
                    ("Lecția 3 — Structuri de control", "Structurile de control determină ordinea în care se execută instrucțiunile: if/else pentru decizii, for și while pentru repetare. Vom scrie primele noastre programe cu logică."),
                    ("Lecția 4 — Funcții", "Funcțiile ne permit să grupăm cod reutilizabil. Vom vedea cum să definim funcții, să le transmitem parametri și să returnăm valori. Conceptul de funcție stă la baza programării moderne."),
                ],
            },
            {
                "titlu": "Baze de Date",
                "descriere": "Proiectarea și utilizarea bazelor de date relaționale. SQL, normalizare, tranzacții și optimizare.",
                "facultate": fi,
                "profesor": prof1,
                "cod_curs": "INF201",
                "an_studiu": 2,
                "semestru": 1,
                "credite": 5,
                "grupe": [g for g in grupe_inf if g.an_studiu == 2] + [g for g in grupe_cti if g.an_studiu == 2],
                "lectii": [
                    ("Lecția 1 — Modelul relațional", "Bazele de date relaționale organizează datele în tabele cu rânduri și coloane. Vom explora conceptele de entitate, atribut, cheie primară și cheie externă."),
                    ("Lecția 2 — SQL: SELECT și filtrare", "SQL este limbajul standard pentru interogarea bazelor de date. Vom învăța SELECT, WHERE, ORDER BY și GROUP BY pentru a extrage și filtra date."),
                    ("Lecția 3 — JOIN-uri", "JOIN-urile ne permit să combinăm date din mai multe tabele. Vom studia INNER JOIN, LEFT JOIN și RIGHT JOIN cu exemple practice."),
                    ("Lecția 4 — Normalizare", "Normalizarea este procesul de organizare a datelor pentru a reduce redundanța. Vom parcurge formele normale 1NF, 2NF și 3NF."),
                    ("Lecția 5 — Tranzacții și indexare", "Tranzacțiile garantează integritatea datelor prin proprietățile ACID. Indexarea îmbunătățește performanța interogărilor pe tabele mari."),
                ],
            },
            {
                "titlu": "Rețele de Calculatoare",
                "descriere": "Arhitectura rețelelor, protocoale TCP/IP, securitate și administrare de rețea.",
                "facultate": fi,
                "profesor": prof2,
                "cod_curs": "CTI201",
                "an_studiu": 2,
                "semestru": 2,
                "credite": 5,
                "grupe": [g for g in grupe_cti if g.an_studiu == 2],
                "lectii": [
                    ("Lecția 1 — Modelul OSI", "Modelul OSI descrie comunicarea în rețea prin 7 straturi: fizic, legătură de date, rețea, transport, sesiune, prezentare și aplicație."),
                    ("Lecția 2 — Protocolul TCP/IP", "TCP/IP este fundamentul internetului modern. Vom explora adresarea IP, rutarea pachetelor și diferența dintre TCP și UDP."),
                    ("Lecția 3 — DNS și HTTP", "DNS traduce numele de domenii în adrese IP. HTTP este protocolul de transfer al paginilor web. Vom vedea cum funcționează o cerere web de la browser la server."),
                    ("Lecția 4 — Securitate în rețele", "Vom studia principalele amenințări: atacuri DDoS, man-in-the-middle, phishing. Soluții: firewall, VPN, HTTPS și certificate SSL."),
                ],
            },
            {
                "titlu": "Contabilitate Financiară",
                "descriere": "Principii de contabilitate, bilanț contabil, cont de profit și pierdere, analiza situațiilor financiare.",
                "facultate": fea,
                "profesor": prof3,
                "cod_curs": "CIG101",
                "an_studiu": 1,
                "semestru": 1,
                "credite": 6,
                "grupe": [g for g in grupe_cig if g.an_studiu == 1],
                "lectii": [
                    ("Lecția 1 — Introducere în contabilitate", "Contabilitatea este știința înregistrării, clasificării și interpretării tranzacțiilor economice. Vom explora principiile de bază și importanța contabilității în afaceri."),
                    ("Lecția 2 — Bilanțul contabil", "Bilanțul reprezintă situația patrimoniului la un moment dat: activ (ce deții), pasiv (cum ai finanțat). Ecuația fundamentală: Activ = Pasiv."),
                    ("Lecția 3 — Contul de profit și pierdere", "Contul de profit și pierdere arată performanța financiară pe o perioadă: venituri minus cheltuieli = profit/pierdere."),
                    ("Lecția 4 — Planul de conturi", "Planul de conturi este lista tuturor conturilor folosite de o entitate. Vom studia structura și clasificarea conturilor conform reglementărilor românești."),
                ],
            },
            {
                "titlu": "Sisteme de Operare",
                "descriere": "Arhitectura sistemelor de operare, gestionarea proceselor, memoria, sistemul de fișiere și securitate.",
                "facultate": fi,
                "profesor": prof2,
                "cod_curs": "INF202",
                "an_studiu": 2,
                "semestru": 2,
                "credite": 5,
                "grupe": [g for g in grupe_inf if g.an_studiu == 2],
                "lectii": [
                    ("Lecția 1 — Ce este un sistem de operare?", "Sistemul de operare este interfața dintre hardware și software. Gestionează resursele calculatorului: procesor, memorie, stocare și dispozitive I/O."),
                    ("Lecția 2 — Procese și fire de execuție", "Un proces este un program în execuție. Firele de execuție permit paralelism în cadrul aceluiași proces. Vom studia crearea, planificarea și sincronizarea proceselor."),
                    ("Lecția 3 — Gestionarea memoriei", "Memoria virtuală permite programelor să folosească mai multă memorie decât cea fizică disponibilă. Vom studia paginarea, segmentarea și algoritmii de înlocuire a paginilor."),
                    ("Lecția 4 — Sistemul de fișiere", "Sistemele de fișiere organizează datele pe disc: FAT32, NTFS, ext4. Vom explora structura directoarelor, permisiunile și operațiile de bază."),
                ],
            },
        ]

        cursuri_create = []
        for cd in cursuri_data:
            curs = Curs.objects.create(
                titlu=cd["titlu"],
                descriere=cd["descriere"],
                universitate=uni,
                facultate=cd["facultate"],
                profesor=cd["profesor"],
                cod_curs=cd["cod_curs"],
                an_studiu=cd["an_studiu"],
                semestru=cd["semestru"],
                credite=cd["credite"],
                activ=True,
            )
            for grupa in cd["grupe"]:
                CursGrupa.objects.create(curs=curs, grupa=grupa)
            for i, (titlu, continut) in enumerate(cd["lectii"], 1):
                Lectie.objects.create(
                    titlu=titlu,
                    continut=continut,
                    curs=curs,
                    ordine=i,
                    durata_minute=45,
                )
            cursuri_create.append(curs)

        # STUDENȚI
        self.stdout.write('Creez studenții...')
        prenume = ["Ana", "Andrei", "Maria", "Ion", "Elena", "Mihai", "Ioana", "Alexandru", "Cristina", "Bogdan",
                   "Laura", "Radu", "Gabriela", "Vlad", "Daniela", "Cosmin", "Alina", "Florin", "Roxana", "Marius"]
        nume_fam = ["Popescu", "Ionescu", "Constantin", "Gheorghe", "Dumitrescu", "Popa", "Stancu", "Marin",
                    "Stoica", "Rusu", "Dinu", "Nistor", "Toma", "Ciobanu", "Dragomir", "Matei", "Luca", "Stan"]

        studenti_creati = []
        contor = 1
        for grupa in toate_grupele:
            nr_studenti = random.randint(8, 12)
            for _ in range(nr_studenti):
                p = prenume[contor % len(prenume)]
                n = nume_fam[contor % len(nume_fam)]
                email = f"student{contor}@apollonia.ro"
                student = CustomUser.objects.create(
                    username=email,
                    email=email,
                    password=make_password("student1234"),
                    first_name=p,
                    last_name=n,
                    role="student",
                    universitate=uni,
                    grupa=grupa,
                    is_active=True,
                    activ=True,
                )
                studenti_creati.append(student)
                contor += 1

        # PROGRES
        self.stdout.write('Creez progresul studenților...')
        for student in studenti_creati:
            grupa = student.grupa
            cursuri_grupei = Curs.objects.filter(grupe__grupa=grupa)
            for curs in cursuri_grupei:
                lectii = list(curs.lectii.all())
                nr_completate = random.randint(0, len(lectii))
                for i, lectie in enumerate(lectii):
                    if i < nr_completate:
                        Progres.objects.create(
                            student=student,
                            lectie=lectie,
                            completat=True,
                            completat_la=timezone.now(),
                            ultima_accesare=timezone.now(),
                        )
                    else:
                        break

        # USERUL DE TEST
        self.stdout.write('Creez userul de test Ion Popescu...')
        grupa_test = Grupa.objects.filter(specializare=inf, an_studiu=1).first()
        CustomUser.objects.create(
            username="ion.popescu@apollonia.ro",
            email="ion.popescu@apollonia.ro",
            password=make_password("student1234"),
            first_name="Ion",
            last_name="Popescu",
            role="student",
            universitate=uni,
            grupa=grupa_test,
            is_active=True,
            activ=True,
        )

        self.stdout.write(self.style.SUCCESS('Baza de date populata cu succes!'))
        self.stdout.write(f'  Studenți creați: {contor - 1}')
        self.stdout.write(f'  Cursuri: {len(cursuri_create)}')
        self.stdout.write(f'  Grupe: {toate_grupele.__len__()}')
