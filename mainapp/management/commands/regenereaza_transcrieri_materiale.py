from django.core.management.base import BaseCommand
from mainapp.models import Material
from mainapp.views import extrage_text_material


class Command(BaseCommand):
    help = "Regenereaza transcrierile materialelor din fisierele incarcate."

    def add_arguments(self, parser):
        parser.add_argument(
            "--only-empty",
            action="store_true",
            help="Proceseaza doar materialele care nu au transcriere_text.",
        )
        parser.add_argument(
            "--curs-id",
            type=int,
            default=None,
            help="Optional: proceseaza doar materialele dintr-un curs.",
        )

    def handle(self, *args, **options):
        qs = Material.objects.filter(tip_fisier__in=["pdf", "docx", "xlsx", "pptx"]).exclude(fisier="")

        if options.get("only_empty"):
            qs = qs.filter(transcriere_text__exact="")

        curs_id = options.get("curs_id")
        if curs_id:
            qs = qs.filter(lectie__curs_id=curs_id)

        total = qs.count()
        actualizate = 0
        fara_text = 0
        erori = 0

        for material in qs.iterator():
            try:
                if not material.fisier or not material.fisier.path:
                    fara_text += 1
                    continue

                text = extrage_text_material(material.fisier.path, material.tip_fisier)
                if text.strip():
                    material.transcriere_text = text
                    material.este_accesibilizat = True
                    material.save(update_fields=["transcriere_text", "este_accesibilizat"])
                    actualizate += 1
                    self.stdout.write(f"OK: {material.id} - {material.titlu}")
                else:
                    fara_text += 1
                    self.stdout.write(self.style.WARNING(f"FARA TEXT: {material.id} - {material.titlu}"))
            except Exception as e:
                erori += 1
                self.stdout.write(self.style.ERROR(f"EROARE: {material.id} - {material.titlu}: {e}"))

        self.stdout.write(
            self.style.SUCCESS(
                f"Gata. Verificate: {total}. Actualizate: {actualizate}. Fara text: {fara_text}. Erori: {erori}."
            )
        )
