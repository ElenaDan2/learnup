from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from mainapp.models import CustomUser, Universitate, Facultate, Specializare, Grupa, Curs, CursGrupa, Lectie, Material, Progres

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("LearnUp", {
            "fields": (
                "role",
                "universitate",
                "grupa",
                "telefon",
                "data_nasterii",
                "activ",
                "font_mare",
                "contrast_ridicat",
                "reduce_motion",
            )
        }),
    )

@admin.register(Universitate)
class UniversitateAdmin(admin.ModelAdmin):
    list_display = ["nume", "email_office", "cod", "abonament_activ", "tip_abonament"]

@admin.register(Facultate)
class FacultateAdmin(admin.ModelAdmin):
    list_display = ["nume", "acronim", "universitate", "activa"]

@admin.register(Specializare)
class SpecializareAdmin(admin.ModelAdmin):
    list_display = ["nume", "acronim", "facultate", "tip", "forma"]

@admin.register(Grupa)
class GrupaAdmin(admin.ModelAdmin):
    list_display = ["nume", "specializare", "an_studiu", "an_universitar"]

@admin.register(Curs)
class CursAdmin(admin.ModelAdmin):
    list_display = ["titlu", "facultate", "profesor", "an_studiu", "semestru"]

@admin.register(CursGrupa)
class CursGrupaAdmin(admin.ModelAdmin):
    list_display = ["curs", "grupa"]

@admin.register(Lectie)
class LectieAdmin(admin.ModelAdmin):
    list_display = ["titlu", "curs", "ordine"]

@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ["titlu", "lectie", "tip_fisier", "este_accesibilizat"]

@admin.register(Progres)
class ProgresAdmin(admin.ModelAdmin):
    list_display = ["student", "lectie", "completat"]

from mainapp.models import MesajContact

@admin.register(MesajContact)
class MesajContactAdmin(admin.ModelAdmin):
    list_display = ('nume', 'email', 'universitate', 'trimis_la', 'citit')
    list_filter = ('citit',)
    ordering = ('-trimis_la',)