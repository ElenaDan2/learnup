from django.contrib.auth.models import AbstractUser
from django.db import models
import random
import string


def genereaza_cod():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))


class Universitate(models.Model):
    TIP_ABONAMENT = [
        ("basic", "Basic"),
        ("pro", "Pro"),
        ("enterprise", "Enterprise"),
    ]

    nume = models.CharField(max_length=200)
    email_office = models.EmailField(unique=True)
    cui = models.CharField(max_length=20, blank=True, default="")
    sediu_social = models.TextField(blank=True, default="")
    telefon = models.CharField(max_length=20, blank=True, default="")
    site_web = models.URLField(blank=True, default="")
    logo_url = models.CharField(max_length=500, blank=True, default="")
    cod = models.CharField(max_length=8, unique=True, default=genereaza_cod)
    abonament_activ = models.BooleanField(default=False)
    tip_abonament = models.CharField(max_length=20, choices=TIP_ABONAMENT, default="basic")
    data_expirare = models.DateField(null=True, blank=True)
    numar_studenti_max = models.IntegerField(default=0)
    creat_la = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nume


class Facultate(models.Model):
    universitate = models.ForeignKey(
        Universitate, on_delete=models.CASCADE, related_name="facultati"
    )
    nume = models.CharField(max_length=200)
    acronim = models.CharField(max_length=20, blank=True, default="")
    email_secretariat = models.EmailField(blank=True, default="")
    telefon_secretariat = models.CharField(max_length=20, blank=True, default="")
    adresa = models.TextField(blank=True, default="")
    sef_facultate = models.CharField(max_length=200, blank=True, default="")
    site_web = models.URLField(blank=True, default="")
    descriere = models.TextField(blank=True, default="")
    activa = models.BooleanField(default=True)
    creat_la = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.acronim} — {self.universitate.nume}"


class Specializare(models.Model):
    TIP = [
        ("licenta", "Licență"),
        ("master", "Master"),
        ("doctorat", "Doctorat"),
    ]
    FORMA = [
        ("zi", "Zi"),
        ("fr", "Frecvență Redusă"),
        ("id", "Învățământ la Distanță"),
    ]

    facultate = models.ForeignKey(
        Facultate, on_delete=models.CASCADE, related_name="specializari"
    )
    nume = models.CharField(max_length=200)
    acronim = models.CharField(max_length=20, blank=True, default="")
    durata_ani = models.IntegerField(default=3)
    tip = models.CharField(max_length=20, choices=TIP, default="licenta")
    forma = models.CharField(max_length=5, choices=FORMA, default="zi")
    descriere = models.TextField(blank=True, default="")
    activa = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.acronim} — {self.facultate.acronim}"


class Grupa(models.Model):
    specializare = models.ForeignKey(
        Specializare, on_delete=models.CASCADE, related_name="grupe"
    )
    nume = models.CharField(max_length=50)
    an_studiu = models.IntegerField(default=1)
    an_universitar = models.CharField(max_length=9, default="2025-2026")
    capacitate_max = models.IntegerField(default=30)
    activa = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.nume} — An {self.an_studiu}"


class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ("student", "Student"),
        ("professor", "Profesor"),
        ("university_admin", "Administrator universitate"),
    ]

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default="student")
    universitate = models.ForeignKey(
        Universitate, on_delete=models.SET_NULL, null=True, blank=True
    )
    grupa = models.ForeignKey(
        Grupa, on_delete=models.SET_NULL, null=True, blank=True, related_name="studenti"
    )
    activ = models.BooleanField(default=False)
    font_mare = models.BooleanField(default=False)
    contrast_ridicat = models.BooleanField(default=False)
    reduce_motion = models.BooleanField(default=False)
    profil_accesibilitate = models.JSONField(default=list, blank=True)
    note_accesibilitate = models.TextField(blank=True, default="")
    mod_daltonism = models.CharField(max_length=20, blank=True, default="")
    font_opendyslexic = models.BooleanField(default=False)
    
    # Date personale extinse
    initiala_tatalui = models.CharField(max_length=5, blank=True, default='')
    data_nasterii = models.DateField(null=True, blank=True)
    telefon = models.CharField(max_length=20, blank=True, default='')
    adresa = models.TextField(blank=True, default='')
    an_inmatriculare = models.IntegerField(null=True, blank=True)
    forma_finantare = models.CharField(
        max_length=10,
        choices=[('buget', 'Buget'), ('taxa', 'Taxă')],
        blank=True,
        default=''
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def __str__(self):
        return self.email


class Curs(models.Model):
    titlu = models.CharField(max_length=200)
    descriere = models.TextField(blank=True, default="")
    universitate = models.ForeignKey(
        Universitate, on_delete=models.CASCADE, related_name="cursuri"
    )
    facultate = models.ForeignKey(
        Facultate, on_delete=models.SET_NULL, null=True, blank=True, related_name="cursuri"
    )
    profesor = models.ForeignKey(
        CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name="cursuri_predate"
    )
    cod_curs = models.CharField(max_length=20, blank=True, default="")
    an_studiu = models.IntegerField(null=True, blank=True)
    semestru = models.IntegerField(null=True, blank=True)
    credite = models.IntegerField(default=0)
    activ = models.BooleanField(default=True)
    creat_la = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.titlu


class CursGrupa(models.Model):
    curs = models.ForeignKey(Curs, on_delete=models.CASCADE, related_name="grupe")
    grupa = models.ForeignKey(Grupa, on_delete=models.CASCADE, related_name="cursuri")

    class Meta:
        unique_together = ["curs", "grupa"]

    def __str__(self):
        return f"{self.curs.titlu} → {self.grupa.nume}"


class Lectie(models.Model):
    titlu = models.CharField(max_length=200)
    continut = models.TextField(blank=True, default="")
    curs = models.ForeignKey(Curs, on_delete=models.CASCADE, related_name="lectii")
    ordine = models.PositiveIntegerField(default=0)
    durata_minute = models.IntegerField(null=True, blank=True)
    creat_la = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["ordine"]

    def __str__(self):
        return f"{self.curs.titlu} — {self.titlu}"


class Material(models.Model):
    TIP_FISIER = [
    ("pdf", "PDF"),
    ("docx", "Word"),
    ("xlsx", "Excel"),
    ("pptx", "PowerPoint"),
    ("video", "Video"),
    ("youtube", "Video YouTube"),
    ("alt", "Alt format"),
]

    lectie = models.ForeignKey(Lectie, on_delete=models.CASCADE, related_name="materiale")
    titlu = models.CharField(max_length=200)
    descriere = models.TextField(blank=True, default="")
    tip_fisier = models.CharField(max_length=10, choices=TIP_FISIER, default="pdf")
    fisier = models.FileField(upload_to="materiale/", null=True, blank=True)
    ordine = models.IntegerField(default=0)
    marime = models.IntegerField(null=True, blank=True)
    data_upload = models.DateTimeField(auto_now_add=True)
    incarcat_de = models.ForeignKey(
        CustomUser, on_delete=models.SET_NULL, null=True, blank=True
    )
    transcriere_text = models.TextField(blank=True, default="")
    versiune_audio = models.FileField(upload_to="audio/", null=True, blank=True)
    este_accesibilizat = models.BooleanField(default=False)
    url_youtube = models.URLField(blank=True, default="")
    fisier_subtitrare = models.FileField(upload_to="subtitrari/", null=True, blank=True)
    def __str__(self):
        return f"{self.titlu} ({self.tip_fisier})"


class Progres(models.Model):
    student = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="progres"
    )
    lectie = models.ForeignKey(Lectie, on_delete=models.CASCADE, related_name="progres")
    completat = models.BooleanField(default=False)
    completat_la = models.DateTimeField(null=True, blank=True)
    ultima_accesare = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ["student", "lectie"]

    def __str__(self):
        return f"{self.student.email} — {self.lectie.titlu}"


class Highlight(models.Model):
    CULORI = [
        ("galben", "Galben"),
        ("verde", "Verde"),
        ("roz", "Roz"),
        ("albastru", "Albastru"),
        ("ancora", "Ancoră"),
    ]
    sursa = models.CharField(max_length=30, default='lectie')
    student = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="highlights"
    )
    lectie = models.ForeignKey(
        Lectie, on_delete=models.CASCADE, related_name="highlights"
    )
    text_selectat = models.TextField()
    context_inainte = models.CharField(max_length=60, blank=True, default="")
    context_dupa = models.CharField(max_length=60, blank=True, default="")
    culoare = models.CharField(max_length=10, choices=CULORI, default="galben")
    creat_la = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.email} — {self.text_selectat[:40]}"


class Notita(models.Model):
    student = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="notite"
    )
    lectie = models.ForeignKey(
        Lectie, on_delete=models.CASCADE, related_name="notite"
    )
    highlight = models.ForeignKey(
        Highlight, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="notite"
    )
    text = models.TextField()
    creat_la = models.DateTimeField(auto_now_add=True)
    modificat_la = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.student.email} — {self.text[:40]}"
    
class CitatMotivational(models.Model):
    text = models.TextField()
    autor = models.CharField(max_length=200, blank=True, default="")
    activ = models.BooleanField(default=True)

    def __str__(self):
        return self.text[:60]


class Anunt(models.Model):
    curs = models.ForeignKey(Curs, on_delete=models.CASCADE, related_name="anunturi")
    profesor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="anunturi")
    titlu = models.CharField(max_length=200)
    text = models.TextField()
    creat_la = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creat_la"]

    def __str__(self):
        return f"{self.titlu} — {self.curs.titlu}"


class AnuntCitit(models.Model):
    anunt = models.ForeignKey(Anunt, on_delete=models.CASCADE, related_name="citiri")
    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="anunturi_citite")
    citit_la = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["anunt", "student"]

    def __str__(self):
        return f"{self.student.email} — {self.anunt.titlu}"


class Intrebare(models.Model):
    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="intrebari")
    lectie = models.ForeignKey(Lectie, on_delete=models.CASCADE, related_name="intrebari")
    material = models.ForeignKey('Material', on_delete=models.SET_NULL, null=True, blank=True, related_name="intrebari")
    text = models.TextField()
    creat_la = models.DateTimeField(auto_now_add=True)
    rezolvata = models.BooleanField(default=False)

    class Meta:
        ordering = ["-creat_la"]

    def __str__(self):
        return f"{self.student.email} — {self.text[:40]}"


class RaspunsIntrebare(models.Model):
    intrebare = models.ForeignKey(Intrebare, on_delete=models.CASCADE, related_name="raspunsuri")
    profesor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="raspunsuri")
    text = models.TextField()
    creat_la = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["creat_la"]

    def __str__(self):
        return f"Răspuns la: {self.intrebare.text[:40]}"


class Assignment(models.Model):
    curs = models.ForeignKey(Curs, on_delete=models.CASCADE, related_name="assignments")
    profesor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="assignments")
    titlu = models.CharField(max_length=200)
    descriere = models.TextField(blank=True, default="")
    fisier = models.FileField(upload_to="assignments/", null=True, blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    creat_la = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creat_la"]

    def __str__(self):
        return f"{self.titlu} — {self.curs.titlu}"


class Submisie(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submisii")
    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="submisii")
    fisier = models.FileField(upload_to="submisii/")
    comentariu = models.TextField(blank=True, default="")
    trimis_la = models.DateTimeField(auto_now_add=True)
    nota = models.FloatField(null=True, blank=True)
    feedback = models.TextField(blank=True, default="")

    class Meta:
        unique_together = ["assignment", "student"]

    def __str__(self):
        return f"{self.student.email} — {self.assignment.titlu}"
    
class Notificare(models.Model):
    TIP_CHOICES = [
        ("curs_nou", "Curs nou"),
        ("material_nou", "Material nou"),
        ("anunt_nou", "Anunț nou"),
        ("intrebare_noua", "Întrebare nouă"),
        ("raspuns_intrebare", "Răspuns la întrebare"),
        ("assignment_nou", "Assignment nou"),
        ("assignment_predat", "Assignment predat"),
        ("assignment_notat", "Assignment notat"),
        ("test_nou", "Test nou"),
        ("test_sustinut", "Test susținut"),
        ("test_notat", "Test notat"),
        ("mesaj_privat", "Mesaj privat"),
        ("topic_forum", "Topic nou pe forum"),
        ("raspuns_forum", "Răspuns pe forum"),
    ]
    

    utilizator = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="notificari")
    tip = models.CharField(max_length=30, choices=TIP_CHOICES, default="anunt_nou")
    titlu = models.CharField(max_length=200)
    mesaj = models.TextField(blank=True, default="")
    citita = models.BooleanField(default=False)
    link = models.CharField(max_length=500, blank=True, default="")
    creat_la = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creat_la"]

    def __str__(self):
        return f"{self.utilizator.email} — {self.titlu}"

class TestProfesor(models.Model):
    curs = models.ForeignKey('Curs', on_delete=models.CASCADE, related_name='teste_profesor')
    profesor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='teste_create')
    titlu = models.CharField(max_length=200)
    descriere = models.TextField(blank=True, default='')
    fisier = models.FileField(upload_to='teste/')
    creat_la = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.titlu} — {self.curs.titlu}"

class RezultatTest(models.Model):
    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='rezultate_teste')
    curs = models.ForeignKey(Curs, on_delete=models.CASCADE, related_name='rezultate_teste')
    scor = models.IntegerField()
    total_intrebari = models.IntegerField()
    corecte = models.IntegerField()
    dificultate = models.CharField(max_length=20, default='mediu')
    creat_la = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creat_la']

    def __str__(self):
        return f"{self.student} — {self.curs} — {self.scor}%"
    
class CursFavorit(models.Model):
    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='cursuri_favorite')
    curs = models.ForeignKey(Curs, on_delete=models.CASCADE, related_name='favorit_de')
    adaugat_la = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'curs')

    def __str__(self):
        return f"{self.student} — {self.curs}" 
    
class Conversatie(models.Model):
    initiator = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="conversatii_initiate"
    )
    destinatar = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="conversatii_primite"
    )
    creata_la = models.DateTimeField(auto_now_add=True)
    actualizata_la = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-actualizata_la"]
        unique_together = [["initiator", "destinatar"]]

    def __str__(self):
        return f"{self.initiator.email} <-> {self.destinatar.email}"

    def get_other_user(self, user):
        return self.destinatar if self.initiator == user else self.initiator


class MesajPrivat(models.Model):
    conversatie = models.ForeignKey(
        Conversatie, on_delete=models.CASCADE, related_name="mesaje"
    )
    expeditor = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="mesaje_trimise"
    )
    text = models.TextField(blank=True, default="")
    fisier = models.FileField(upload_to="mesaje/", null=True, blank=True)
    tip_fisier = models.CharField(max_length=10, blank=True, default="")
    trimis_la = models.DateTimeField(auto_now_add=True)
    citit = models.BooleanField(default=False)

    class Meta:
        ordering = ["trimis_la"]

    def __str__(self):
        return f"{self.expeditor.email}: {self.text[:50]}"


class TopicForum(models.Model):
    curs = models.ForeignKey(
        Curs, on_delete=models.CASCADE, related_name="topicuri_forum"
    )
    autor = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="topicuri_create"
    )
    titlu = models.CharField(max_length=200)
    text = models.TextField()
    creata_la = models.DateTimeField(auto_now_add=True)
    rezolvat = models.BooleanField(default=False)
    vizualizari = models.IntegerField(default=0)

    class Meta:
        ordering = ["-creata_la"]

    def __str__(self):
        return f"{self.titlu} — {self.curs.titlu}"


class RaspunsForum(models.Model):
    topic = models.ForeignKey(
        TopicForum, on_delete=models.CASCADE, related_name="raspunsuri"
    )
    autor = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="raspunsuri_forum"
    )
    text = models.TextField()
    creata_la = models.DateTimeField(auto_now_add=True)
    raspuns_oficial = models.BooleanField(default=False)

    class Meta:
        ordering = ["creata_la"]

    def __str__(self):
        return f"Răspuns de {self.autor.email} la {self.topic.titlu}"    
    
class MesajContact(models.Model):
    nume = models.CharField(max_length=200)
    email = models.EmailField()
    universitate = models.CharField(max_length=200, blank=True, default='')
    mesaj = models.TextField()
    trimis_la = models.DateTimeField(auto_now_add=True)
    citit = models.BooleanField(default=False)

    class Meta:
        ordering = ['-trimis_la']

    def __str__(self):
        return f"{self.nume} ({self.email}) — {self.trimis_la.strftime('%d.%m.%Y')}"  
    
class Test(models.Model):
    curs = models.ForeignKey('Curs', on_delete=models.CASCADE, related_name='teste_quiz')
    profesor = models.ForeignKey('CustomUser', on_delete=models.CASCADE, related_name='teste_quiz_create')
    titlu = models.CharField(max_length=200)
    descriere = models.TextField(blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    arata_raspunsuri = models.BooleanField(default=False)
    disponibil_din = models.DateTimeField(null=True, blank=True)
    creat_la = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.titlu

class IntrebareTest(models.Model):
    TIP_CHOICES = [
        ('grila', 'Grilă'),
        ('multiple', 'Multiple choice'),
        ('adevarat_fals', 'Adevărat/Fals'),
    ]
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='intrebari')
    text = models.TextField()
    tip = models.CharField(max_length=20, choices=TIP_CHOICES, default='grila')
    ordine = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['ordine']

class VariantaRaspuns(models.Model):
    intrebare = models.ForeignKey(IntrebareTest, on_delete=models.CASCADE, related_name='variante')
    text = models.CharField(max_length=500)
    este_corecta = models.BooleanField(default=False)
    ordine = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['ordine']

class RaspunsStudent(models.Model):
    student = models.ForeignKey('CustomUser', on_delete=models.CASCADE, related_name='raspunsuri_teste_quiz')
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='raspunsuri')
    intrebare = models.ForeignKey(IntrebareTest, on_delete=models.CASCADE, related_name='raspunsuri_studenti')
    variante_alese = models.ManyToManyField(VariantaRaspuns, blank=True)
    trimis_la = models.DateTimeField(auto_now_add=True)

class RezultatTestQuiz(models.Model):
    student = models.ForeignKey('CustomUser', on_delete=models.CASCADE, related_name='rezultate_quiz')
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='rezultate')
    nota = models.FloatField(null=True, blank=True)
    feedback = models.TextField(blank=True)
    completat_la = models.DateTimeField(auto_now_add=True)
    notat_la = models.DateTimeField(null=True, blank=True)