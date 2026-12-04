from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand

from mainapp.models import Lectie, Material


PPTX_CURSURI = [
    {
        "curs_cauta": "Introducere",
        "titlu": "Algoritmi și structuri de control",
        "fisier": "algoritmi_structuri_control.pptx",
        "slideuri": [
            ("Algoritmi și structuri de control", [
                "Un algoritm reprezintă o succesiune finită de pași pentru rezolvarea unei probleme.",
                "Structurile de control stabilesc ordinea în care instrucțiunile sunt executate.",
                "Cele mai utilizate structuri sunt secvența, decizia și repetiția.",
            ]),
            ("Structura secvențială", [
                "Instrucțiunile sunt executate în ordinea în care apar în program.",
                "Este cea mai simplă formă de organizare a unui algoritm.",
                "Exemple: citirea datelor, calculul unei valori și afișarea rezultatului.",
            ]),
            ("Structuri repetitive", [
                "Permit executarea repetată a unui bloc de instrucțiuni.",
                "Se folosesc atunci când o operație trebuie repetată de mai multe ori.",
                "Exemple: for, while și do-while.",
            ]),
        ],
    },
    {
        "curs_cauta": "Baze de Date",
        "titlu": "Modelul relațional și normalizarea datelor",
        "fisier": "model_relational_normalizare.pptx",
        "slideuri": [
            ("Modelul relațional", [
                "Datele sunt organizate în tabele formate din rânduri și coloane.",
                "Fiecare tabel descrie o entitate importantă a sistemului.",
                "Legăturile dintre tabele sunt realizate prin chei primare și chei externe.",
            ]),
            ("Chei primare și chei externe", [
                "Cheia primară identifică unic o înregistrare dintr-un tabel.",
                "Cheia externă creează legătura dintre două tabele.",
                "Aceste constrângeri ajută la păstrarea integrității datelor.",
            ]),
            ("Normalizarea datelor", [
                "Normalizarea reduce redundanța și anomaliile de actualizare.",
                "Prima formă normală elimină valorile multiple din aceeași celulă.",
                "A doua și a treia formă normală organizează dependențele dintre atribute.",
            ]),
        ],
    },
    {
        "curs_cauta": "Programare Web",
        "titlu": "HTML, CSS și JavaScript în aplicații web",
        "fisier": "html_css_javascript_web.pptx",
        "slideuri": [
            ("Tehnologii web de bază", [
                "HTML definește structura paginii web.",
                "CSS controlează aspectul vizual al interfeței.",
                "JavaScript adaugă comportament interactiv în browser.",
            ]),
            ("Rolul HTML", [
                "Elementele HTML descriu conținutul: titluri, paragrafe, liste, formulare și tabele.",
                "O structură semantică ajută atât utilizatorii, cât și tehnologiile asistive.",
                "Atributele precum alt, aria-label și lang contribuie la accesibilitate.",
            ]),
            ("Rolul CSS și JavaScript", [
                "CSS asigură layout-ul, culorile, spațierea și adaptarea la ecrane diferite.",
                "JavaScript permite validarea formularelor și actualizarea dinamică a paginii.",
                "Interactivitatea trebuie implementată fără a bloca navigarea cu tastatura.",
            ]),
        ],
    },
    {
        "curs_cauta": "Etic",
        "titlu": "Etică digitală și responsabilitate tehnologică",
        "fisier": "etica_digitala_responsabilitate.pptx",
        "slideuri": [
            ("Etică digitală", [
                "Etica digitală analizează impactul tehnologiei asupra oamenilor și societății.",
                "Dezvoltatorii trebuie să țină cont de confidențialitate, echitate și accesibilitate.",
                "O aplicație corect proiectată nu exclude utilizatorii vulnerabili.",
            ]),
            ("Responsabilitatea dezvoltatorului", [
                "Datele utilizatorilor trebuie protejate prin măsuri tehnice și organizatorice.",
                "Interfața trebuie să fie clară și să nu inducă utilizatorul în eroare.",
                "Funcțiile critice trebuie testate înainte de utilizarea reală.",
            ]),
            ("Incluziune în tehnologie", [
                "Accesibilitatea digitală este o componentă a responsabilității sociale.",
                "Platformele educaționale trebuie să poată fi folosite de studenți cu nevoi diferite.",
                "Designul incluziv ajută toți utilizatorii, nu doar persoanele cu dizabilități.",
            ]),
        ],
    },
    {
        "curs_cauta": "Interac",
        "titlu": "Principii de interacțiune om-calculator",
        "fisier": "principii_interactiune_om_calculator.pptx",
        "slideuri": [
            ("Interacțiune om-calculator", [
                "Interacțiunea om-calculator studiază modul în care utilizatorii folosesc sistemele informatice.",
                "Scopul este realizarea unor interfețe eficiente, clare și ușor de învățat.",
                "Experiența utilizatorului depinde de design, feedback și accesibilitate.",
            ]),
            ("Principii de proiectare", [
                "Interfața trebuie să fie consecventă de la o pagină la alta.",
                "Utilizatorul trebuie să primească feedback după fiecare acțiune importantă.",
                "Erorile trebuie explicate clar și trebuie oferite soluții de corectare.",
            ]),
            ("Accesibilitate și utilizabilitate", [
                "Un sistem accesibil poate fi folosit și de persoane cu limitări vizuale, motorii sau cognitive.",
                "Navigarea cu tastatura și focusul vizibil sunt esențiale.",
                "Contrastul, dimensiunea textului și structura semantică influențează lizibilitatea.",
            ]),
        ],
    },
]


class Command(BaseCommand):
    help = "Adaugă prezentări PowerPoint realiste în cursurile studentului, fără să șteargă materiale reale."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Afișează ce s-ar adăuga, fără să modifice baza de date.",
        )
        parser.add_argument(
            "--curata-demo-vechi",
            action="store_true",
            help="Șterge doar materialele generate anterior cu titlul care începe cu [Demo PPTX].",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        curata_demo_vechi = options["curata_demo_vechi"]

        if curata_demo_vechi:
            demo_vechi = Material.objects.filter(titlu__startswith="[Demo PPTX]")
            self.stdout.write(self.style.WARNING(f"Materiale demo vechi găsite: {demo_vechi.count()}"))

            if not dry_run:
                for material in demo_vechi:
                    self.stdout.write(f"Șterg demo vechi: {material.titlu}")
                    material.delete()

        base_dir = Path(settings.MEDIA_ROOT) / "materiale_pptx_cursuri"
        if not dry_run:
            base_dir.mkdir(parents=True, exist_ok=True)

        create_count = 0
        skip_count = 0
        missing_count = 0

        for demo in PPTX_CURSURI:
            lectie = self._gaseste_lectie(demo["curs_cauta"])

            if not lectie:
                missing_count += 1
                self.stdout.write(
                    self.style.ERROR(f"Nu am găsit curs pentru: {demo['curs_cauta']}")
                )
                continue

            exista = Material.objects.filter(
                lectie=lectie,
                titlu=demo["titlu"],
                tip_fisier="pptx",
            ).exists()

            if exista:
                skip_count += 1
                self.stdout.write(
                    self.style.WARNING(
                        f"Există deja: {demo['titlu']} → {lectie.curs.titlu} / {lectie.titlu}"
                    )
                )
                continue

            transcriere = self._transcriere_slideuri(demo["slideuri"])

            if dry_run:
                self.stdout.write(
                    f"S-ar adăuga: {demo['titlu']} → {lectie.curs.titlu} / {lectie.titlu}"
                )
                continue

            pptx_path = base_dir / demo["fisier"]
            self._creeaza_pptx(pptx_path, demo["slideuri"])

            material = Material.objects.create(
                lectie=lectie,
                titlu=demo["titlu"],
                descriere="Prezentare PowerPoint încărcată ca material educațional al lecției.",
                tip_fisier="pptx",
                ordine=lectie.materiale.count() + 1,
                incarcat_de=lectie.curs.profesor,
                transcriere_text=transcriere[:50000],
                este_accesibilizat=True,
            )

            with open(pptx_path, "rb") as f:
                material.fisier.save(demo["fisier"], File(f), save=True)

            create_count += 1
            self.stdout.write(
                self.style.SUCCESS(
                    f"Adăugat: {demo['titlu']} → {lectie.curs.titlu} / {lectie.titlu}"
                )
            )

        if dry_run:
            self.stdout.write(self.style.SUCCESS("Dry-run finalizat. Nu s-a modificat baza de date."))
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Finalizat. PPTX adăugate: {create_count}. Existente: {skip_count}. Cursuri negăsite: {missing_count}."
                )
            )

    def _gaseste_lectie(self, curs_cauta):
        return (
            Lectie.objects
            .filter(curs__titlu__icontains=curs_cauta, curs__activ=True)
            .select_related("curs", "curs__profesor")
            .order_by("ordine", "id")
            .first()
        )

    def _transcriere_slideuri(self, slideuri):
        parti = []

        for index, (titlu, puncte) in enumerate(slideuri, start=1):
            parti.append(f"Slide {index}")
            parti.append(titlu)

            for punct in puncte:
                parti.append(f"- {punct}")

            parti.append("")

        return "\n".join(parti).strip()

    def _creeaza_pptx(self, path, slideuri):
        try:
            from pptx import Presentation
        except ModuleNotFoundError:
            raise ModuleNotFoundError(
                "Lipsește biblioteca python-pptx. Instalează cu: pip install python-pptx"
            )

        prs = Presentation()

        for titlu, puncte in slideuri:
            layout = prs.slide_layouts[1]
            slide = prs.slides.add_slide(layout)

            slide.shapes.title.text = titlu

            body = slide.placeholders[1].text_frame
            body.clear()

            for i, punct in enumerate(puncte):
                if i == 0:
                    p = body.paragraphs[0]
                else:
                    p = body.add_paragraph()

                p.text = punct
                p.level = 0

        prs.save(path)