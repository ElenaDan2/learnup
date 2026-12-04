import json
from django.http import JsonResponse, Http404
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.db import models

from mainapp.models import CitatMotivational, Material, RezultatTest, TestProfesor, Universitate, CustomUser, Curs, Lectie, Progres, CursGrupa, Anunt, Assignment, Submisie, Intrebare, RaspunsIntrebare, Notificare, Facultate, Specializare, Grupa, Conversatie, MesajPrivat, TopicForum, RaspunsForum

# ===== HELPERE NOTIFICARI =====
def _studenti_activi_la_curs(curs):
    """Returneaza studentii activi inscrisi la curs prin grupele asociate."""
    return CustomUser.objects.filter(
        role="student",
        activ=True,
        universitate=curs.universitate,
        grupa__cursuri__curs=curs,
    ).distinct()


def _creeaza_notificare(utilizator, tip, titlu, mesaj="", link=""):
    """Creeaza o notificare doar daca utilizatorul exista."""
    if utilizator:
        Notificare.objects.create(
            utilizator=utilizator,
            tip=tip,
            titlu=titlu,
            mesaj=mesaj or "",
            link=link or "",
        )


def _notifica_studenti_curs(curs, tip, titlu, mesaj="", link="", exclude_user=None):
    """Trimite notificarea tuturor studentilor activi de la un curs."""
    studenti = _studenti_activi_la_curs(curs)
    if exclude_user is not None:
        studenti = studenti.exclude(id=exclude_user.id)

    for student in studenti:
        _creeaza_notificare(
            utilizator=student,
            tip=tip,
            titlu=titlu,
            mesaj=mesaj,
            link=link or f"/curs/{curs.id}/",
        )

def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "home.html", {"page_name": "home"})


def termeni(request):
    return render(request, "termeni.html", {"page_name": "termeni"})

from django.views.decorators.http import require_POST as _require_post

@require_POST
def contact_trimite(request):
    import json
    try:
        data = json.loads(request.body)
        nume = data.get('nume', '').strip()
        email = data.get('email', '').strip()
        universitate = data.get('universitate', '').strip()
        mesaj = data.get('mesaj', '').strip()
        if not nume or not email or not mesaj:
            return JsonResponse({'ok': False, 'eroare': 'Câmpuri obligatorii lipsă.'}, status=400)
        from mainapp.models import MesajContact
        MesajContact.objects.create(
            nume=nume,
            email=email,
            universitate=universitate,
            mesaj=mesaj,
        )
        return JsonResponse({'ok': True})
    except Exception as e:
        return JsonResponse({'ok': False, 'eroare': str(e)}, status=500)

def accesibilitate(request):
    return render(request, "accesibilitate.html")

def setup_admin(request, cod):
    uni = get_object_or_404(Universitate, cod=cod, abonament_activ=True)

    admin_existent = CustomUser.objects.filter(universitate=uni, role="university_admin").first()
    if admin_existent:
        messages.info(request, "Această universitate are deja un administrator configurat. Te poți autentifica.")
        return redirect("login")

    if request.method == "POST":
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        password1 = request.POST.get("password1", "")
        password2 = request.POST.get("password2", "")

        if not first_name or not last_name or not email or not password1 or not password2:
            messages.error(request, "Completeaza toate câmpurile marcate ca obligatorii.")
        elif password1 != password2:
            messages.error(request, "Parolele nu coincid.")
        elif len(password1) < 8:
            messages.error(request, "Parola trebuie să aibă cel puțin 8 caractere.")
        elif CustomUser.objects.filter(email=email).exists():
            messages.error(request, "Există deja un cont cu această adresă de e-mail.")
        else:
            user = CustomUser.objects.create_user(
                username=email, email=email, password=password1,
                first_name=first_name, last_name=last_name,
                role="university_admin", universitate=uni,
            )
            login(request, user)
            return redirect("dashboard")

    return render(request, "setup_admin.html", {"page_name": "setup_admin", "universitate": uni})


def abonament(request):
    if request.method == "POST":
        data = json.loads(request.body)
        nume = data.get("nume", "").strip()
        email = data.get("email", "").strip()
        studenti = data.get("studenti")
        website = data.get("website", "").strip()
        persoana_contact = data.get("persoana_contact", "").strip()
        profesori = data.get("profesori", 0)
        cui = data.get("cui", "").strip()
        adresa_facturare = data.get("adresa_facturare", "").strip()
        subdomeniu = data.get("subdomeniu", "").strip()
        perioada = "anual" 
        total = data.get("total", 0)

        if not nume or not email or not studenti:
            return JsonResponse({"error": "Date incomplete."}, status=400)

        # Formularul este public, deci nu are voie să modifice o universitate existentă.
        if Universitate.objects.filter(email_office__iexact=email).exists():
            return JsonResponse(
                {"error": "Există deja o universitate înregistrată cu acest email."},
                status=400,
            )

        uni = Universitate()

        uni.nume = nume
        uni.email_office = email
        uni.numar_studenti_max = studenti
        uni.site_web = website
        uni.cui = cui
        uni.sediu_social = adresa_facturare
        uni.telefon = ""
        uni.abonament_activ = True
        uni.tip_abonament = "institutional"

        from datetime import date, timedelta
        uni.data_expirare = date.today() + timedelta(days=365 if perioada == "anual" else 30)
        uni.save()

        return JsonResponse({
            "cod": uni.cod,
            "setup_url": reverse("setup_admin", args=[uni.cod]),
            "factura": {
                "nr": f"INV-{uni.cod}-{date.today().strftime('%Y%m%d')}",
                "data": date.today().strftime("%d.%m.%Y"),
                "universitate": nume,
                "email": email,
                "cui": cui,
                "adresa": adresa_facturare,
                "studenti": studenti,
                "profesori": profesori,
                "perioada": "Anual" if perioada == "anual" else "Lunar",
                "total": total,
                "data_expirare": uni.data_expirare.strftime("%d.%m.%Y"),
            }
        })

    return render(request, "abonament.html", {"page_name": "abonament"})


def login_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            if not request.POST.get("remember_me"):
                request.session.set_expiry(0)
            else:
                request.session.set_expiry(1209600)  # 14 zile
            return redirect("dashboard")
        else:
            messages.error(request, "Email sau parolă incorecte.")

    return render(request, "login.html", {"page_name": "login"})


def register_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        cod = request.POST.get("cod_universitate", "").strip()
        password1 = request.POST.get("password1", "")
        password2 = request.POST.get("password2", "")

        if not email or not cod or not password1 or not password2:
            messages.error(request, "Toate câmpurile sunt obligatorii.")
        elif password1 != password2:
            messages.error(request, "Parolele nu coincid.")
        elif len(password1) < 8:
            messages.error(request, "Parola trebuie să aibă cel puțin 8 caractere.")
        else:
            try:
                universitate = Universitate.objects.get(cod=cod, abonament_activ=True)
            except Universitate.DoesNotExist:
                messages.error(request, "Codul universității este invalid sau abonamentul a expirat.")
                return render(request, "register.html", {"page_name": "register"})

            try:
                user = CustomUser.objects.get(email=email, universitate=universitate, activ=False)
                user.set_password(password1)
                user.activ = True
                user.username = email
                user.save()
                login(request, user)
                return redirect("dashboard")
            except CustomUser.DoesNotExist:
                messages.error(request, "Emailul nu a fost găsit pentru această universitate sau contul este deja activat.")

    return render(request, "register.html", {"page_name": "register"})


def dashboard(request):
    if not request.user.is_authenticated:
        return redirect("login")

    if request.user.role == "professor":
        return redirect("profesor_home")
    if request.user.role == "university_admin":
        return redirect("admin_dashboard")
    
    profesori_count = 0
    studenti_count = 0
    studenti_max = 0
    studenti_procent = 0
    cursuri = []
    ultima_lectie = None
    progres_total = 0
    total_completate = 0
    total_lectii = 0
    activitate_recenta = []

    if request.user.role == "university_admin" and request.user.universitate:
        profesori_count = CustomUser.objects.filter(universitate=request.user.universitate, role="professor").count()
        studenti_count = CustomUser.objects.filter(universitate=request.user.universitate, role="student", activ=True).count()
        studenti_max = request.user.universitate.numar_studenti_max
        studenti_procent = int((studenti_count / studenti_max) * 100) if studenti_max > 0 else 0
    elif request.user.role == "student" and request.user.grupa:
        cursuri_qs = Curs.objects.filter(grupe__grupa=request.user.grupa, activ=True)
        for curs in cursuri_qs:
            total = curs.lectii.count()
            completate = Progres.objects.filter(student=request.user, lectie__curs=curs, completat=True).count()
            procent = int((completate / total) * 100) if total > 0 else 0
            curs.progres_student = completate
            curs.progres_total_lectii = total
            curs.progres_procent = procent
            cursuri.append(curs)
            ultima = Progres.objects.filter(
                student=request.user, lectie__curs=curs
            ).order_by('-ultima_accesare').values_list('ultima_accesare', flat=True).first()
            curs.ultima_accesare_curs = ultima
        total_lectii = Lectie.objects.filter(curs__grupe__grupa=request.user.grupa).count()
        total_completate = Progres.objects.filter(student=request.user, completat=True).count()
        progres_total = int((total_completate / total_lectii) * 100) if total_lectii > 0 else 0

        ultima = Progres.objects.filter(student=request.user, ultima_accesare__isnull=False).order_by("-ultima_accesare").first()
        ultima_lectie = ultima.lectie if ultima else None

        activitate_recenta = Progres.objects.filter(
            student=request.user, ultima_accesare__isnull=False
        ).select_related("lectie", "lectie__curs").order_by("-ultima_accesare")[:5]

    from mainapp.models import AnuntCitit
    anunturi_recente = []
    anunturi_noi_count = 0
    anunturi_citite_ids = set()

    if request.user.role == "student" and request.user.grupa:
        anunturi_recente = list(Anunt.objects.filter(
            curs__grupe__grupa=request.user.grupa
        ).order_by("-creat_la")[:5])

        anunturi_citite_ids = set(AnuntCitit.objects.filter(
            student=request.user
        ).values_list("anunt_id", flat=True))

        for anunt in anunturi_recente:
            anunt.este_nou = anunt.id not in anunturi_citite_ids

        anunturi_noi_count = sum(1 for a in anunturi_recente if a.este_nou)

    import random as rnd
    citate_list = list(CitatMotivational.objects.filter(activ=True))
    citat_zilei = rnd.choice(citate_list) if citate_list else None
    from datetime import datetime, timezone as tz
    cursuri_recente = sorted(
            cursuri,
            key=lambda c: c.ultima_accesare_curs or datetime(1970, 1, 1, tzinfo=tz.utc),
            reverse=True
        )[:3]
    return render(request, "dashboard.html", {
        "page_name": "dashboard",
        "profesori_count": profesori_count,
        "studenti_count": studenti_count,
        "studenti_max": studenti_max,
        "studenti_procent": studenti_procent,   
        "cursuri": cursuri,
        "ultima_lectie": ultima_lectie,
        "progres_total": progres_total,
        "total_completate": total_completate,
        "total_lectii": total_lectii,
        "activitate_recenta": activitate_recenta,
        "anunturi_recente": anunturi_recente,
        "anunturi_noi_count": anunturi_noi_count,
        "citat_zilei": citat_zilei,
        "cursuri_recente": cursuri_recente,
    })


def admin_dashboard(request):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    uni = request.user.universitate

    # Statistici utilizatori
    studenti_activi = CustomUser.objects.filter(universitate=uni, role="student", activ=True).count()
    studenti_total = CustomUser.objects.filter(universitate=uni, role="student").count()
    profesori_activi = CustomUser.objects.filter(universitate=uni, role="professor", activ=True).count()
    profesori_total = CustomUser.objects.filter(universitate=uni, role="professor").count()
    studenti_max = uni.numar_studenti_max
    studenti_procent = int((studenti_activi / studenti_max) * 100) if studenti_max > 0 else 0

    # Statistici conținut
    cursuri_active = Curs.objects.filter(universitate=uni, activ=True).count()
    cursuri_total = Curs.objects.filter(universitate=uni).count()
    lectii_total = Lectie.objects.filter(curs__universitate=uni).count()
    materiale_total = Material.objects.filter(lectie__curs__universitate=uni).count()
    facultati_total = uni.facultati.filter(activa=True).count()

    # Activitate recenta (ultimele completari de lectii)
    from django.utils import timezone
    activitate_recenta = Progres.objects.filter(
        lectie__curs__universitate=uni,
        completat=True,
        completat_la__isnull=False
    ).select_related("student", "lectie", "lectie__curs").order_by("-completat_la")[:10]

    # Studenti fara grupa (nealocat)
    studenti_fara_grupa = CustomUser.objects.filter(
        universitate=uni, role="student", grupa__isnull=True
    ).count()

    return render(request, "admin_dashboard.html", {
        "page_name": "admin_dashboard",
        "studenti_activi": studenti_activi,
        "studenti_total": studenti_total,
        "profesori_activi": profesori_activi,
        "profesori_total": profesori_total,
        "studenti_max": studenti_max,
        "studenti_procent": studenti_procent,
        "cursuri_active": cursuri_active,
        "cursuri_total": cursuri_total,
        "lectii_total": lectii_total,
        "materiale_total": materiale_total,
        "facultati_total": facultati_total,
        "activitate_recenta": activitate_recenta,
        "studenti_fara_grupa": studenti_fara_grupa,
    })


def admin_profesori(request):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    uni = request.user.universitate

    actiune = request.POST.get("actiune", "") if request.method == "POST" else ""
    if request.method == "POST":

        if actiune == "adauga_profesor":
            first_name = request.POST.get("first_name", "").strip()
            last_name  = request.POST.get("last_name", "").strip()
            titlu      = request.POST.get("titlu", "").strip()
            departament = request.POST.get("departament", "").strip()

            if not first_name or not last_name:
                messages.error(request, "Prenumele și numele sunt obligatorii.")
            else:
                # Email profesor: prof.ed1@domeniu
                email_office = uni.email_office or ''
                domeniu = email_office.split('@')[1] if '@' in email_office else 'universitate.ro'
                initiale = _extrage_initiale(first_name, last_name)
                if not initiale:
                    initiale = 'pr'
                numar = 1
                while True:
                    email_candidat = f"prof.{initiale}{numar}@{domeniu}"
                    if not CustomUser.objects.filter(email=email_candidat).exists():
                        break
                    numar += 1

                CustomUser.objects.create_user(
                    username=email_candidat,
                    email=email_candidat,
                    password=None,
                    first_name=first_name,
                    last_name=last_name,
                    role="professor",
                    universitate=uni,
                    activ=False,
                )
                messages.success(
                    request,
                    f"Profesorul {first_name} {last_name} a fost adăugat. Email: {email_candidat}"
                )
            return redirect("admin_profesori")

        elif actiune == "toggle_activ":
            profesor_id = request.POST.get("profesor_id")
            try:
                profesor = CustomUser.objects.get(
                    id=profesor_id, universitate=uni, role="professor"
                )
                profesor.activ = not profesor.activ
                profesor.save()
                stare = "activat" if profesor.activ else "dezactivat"
                messages.success(request, f"{profesor.first_name} {profesor.last_name} a fost {stare}.")
            except CustomUser.DoesNotExist:
                messages.error(request, "Profesorul nu a fost găsit.")
            return redirect("admin_profesori")

        elif actiune == "sterge_profesor":
            profesor_id = request.POST.get("profesor_id")
            try:
                profesor = CustomUser.objects.get(
                    id=profesor_id, universitate=uni, role="professor"
                )
                nume_complet = f"{profesor.first_name} {profesor.last_name}"
                profesor.delete()
                messages.success(request, f"Profesorul {nume_complet} a fost șters.")
            except CustomUser.DoesNotExist:
                messages.error(request, "Profesorul nu a fost găsit.")
            return redirect("admin_profesori")

    # Filtre GET
    status_filtru = request.GET.get("status", "")
    cautare       = request.GET.get("q", "").strip()

    profesori = CustomUser.objects.filter(
        universitate=uni, role="professor"
    ).prefetch_related("cursuri_predate")

    if status_filtru == "activ":
        profesori = profesori.filter(activ=True)
    elif status_filtru == "inactiv":
        profesori = profesori.filter(activ=False)

    if cautare:
        from django.db.models import Q, Value
        from django.db.models.functions import Concat
        profesori = profesori.annotate(
            nume_complet=Concat('first_name', Value(' '), 'last_name')
        ).filter(
            Q(first_name__icontains=cautare) |
            Q(last_name__icontains=cautare)  |
            Q(email__icontains=cautare)      |
            Q(nume_complet__icontains=cautare)
        )

    profesori = profesori.order_by("last_name", "first_name")

    from django.core.paginator import Paginator
    paginator = Paginator(profesori, 30)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    profesori_activi = CustomUser.objects.filter(
        universitate=uni, role="professor", activ=True
    ).count()
    profesori_total = CustomUser.objects.filter(
        universitate=uni, role="professor"
    ).count()

    email_office = uni.email_office or ''
    domeniu_preview = email_office.split('@')[1] if '@' in email_office else ''

    return render(request, "admin_profesori.html", {
        "page_name": "admin_profesori",
        "profesori": page_obj,
        "page_obj": page_obj,
        "profesori_activi": profesori_activi,
        "profesori_total": profesori_total,
        "filtru_status": status_filtru,
        "cautare": cautare,
        "domeniu_preview": domeniu_preview,
    })

def profesor_detalii_admin(request, profesor_id):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    uni = request.user.universitate
    profesor = get_object_or_404(CustomUser, id=profesor_id, universitate=uni, role="professor")

    if request.method == "POST":
        actiune = request.POST.get("actiune", "")

        if actiune == "toggle_activ":
            profesor.activ = not profesor.activ
            profesor.save()
            stare = "activat" if profesor.activ else "dezactivat"
            messages.success(request, f"Contul a fost {stare}.")
            return redirect("profesor_detalii_admin", profesor_id=profesor_id)

        elif actiune == "sterge_profesor":
            redirect_url = reverse("admin_profesori")
            profesor.delete()
            messages.success(request, "Profesorul a fost șters.")
            return redirect(redirect_url)

    cursuri_qs = Curs.objects.filter(
        profesor=profesor, universitate=uni
    ).prefetch_related('lectii', 'grupe__grupa__studenti').order_by('titlu')

    cursuri = []
    total_studenti = 0
    total_lectii = 0
    for curs in cursuri_qs:
            total = curs.lectii.count()
            curs.nr_lectii = total
            curs.nr_studenti = CustomUser.objects.filter(grupa__cursuri__curs=curs, role="student", activ=True).distinct().count()
            total_lectii += total
            completate = Progres.objects.filter(student=request.user, lectie__curs=curs, completat=True).count()
            procent = int((completate / total) * 100) if total > 0 else 0
            curs.progres_student = completate
            curs.progres_total_lectii = total
            curs.progres_procent = procent
            ultima = Progres.objects.filter(
                student=request.user, lectie__curs=curs
            ).order_by('-ultima_accesare').values_list('ultima_accesare', flat=True).first()
            curs.ultima_accesare_curs = ultima
            cursuri.append(curs)
    total_studenti = CustomUser.objects.filter(
        grupa__cursuri__curs__in=cursuri_qs, role="student", activ=True
    ).distinct().count()
    from mainapp.models import Test
    teste = Test.objects.filter(curs=curs).prefetch_related('intrebari').order_by('-creat_la')
    
    return render(request, "profesor_detalii_admin.html", {
        "page_name": "admin_profesori",
        "profesor": profesor,
        "cursuri": cursuri,
        "total_studenti": total_studenti,
        "total_lectii": total_lectii,
        "teste": teste,
    })

@require_POST
def salveaza_preferinte_ajax(request):
    if not request.user.is_authenticated:
        return JsonResponse({"ok": False}, status=403)

    data = json.loads(request.body)

    if "font_mare" in data:
        request.user.font_mare = bool(data.get("font_mare"))

    if "contrast_ridicat" in data:
        request.user.contrast_ridicat = bool(data.get("contrast_ridicat"))

    if "reduce_motion" in data:
        request.user.reduce_motion = bool(data.get("reduce_motion"))

    if "mod_daltonism" in data:
        request.user.mod_daltonism = data.get("mod_daltonism", "")

    if "font_opendyslexic" in data:
        request.user.font_opendyslexic = bool(data.get("font_opendyslexic"))

    if "profil_accesibilitate" in data:
        request.user.profil_accesibilitate = data.get("profil_accesibilitate", [])

    if "note_accesibilitate" in data:
        request.user.note_accesibilitate = data.get("note_accesibilitate", "")

    request.user.save()
    return JsonResponse({"ok": True})


def logout_page(request):
    if request.method == "POST":
        from django.contrib.messages import get_messages
        list(get_messages(request))  
        logout(request)
    return redirect("home")

import unicodedata
import re

def _extrage_initiale(prenume, nume):
    """Elena-Simona Dan → ed"""
    def prima_litera(text):
        text = text.strip().split('-')[0].split(' ')[0]
        text = unicodedata.normalize('NFD', text)
        text = ''.join(c for c in text if unicodedata.category(c) != 'Mn')
        text = re.sub(r'[^a-zA-Z]', '', text)
        return text[0].lower() if text else ''
    return prima_litera(prenume) + prima_litera(nume)

def _genereaza_email(prenume, nume, universitate):
    """Generează ed1@apollonia.ro, ed2@apollonia.ro etc."""
    # Extrage domeniul din email_office
    email_office = universitate.email_office or ''
    if '@' in email_office:
        domeniu = email_office.split('@')[1]
    else:
        domeniu = 'universitate.ro'
    
    initiale = _extrage_initiale(prenume, nume)
    if not initiale:
        initiale = 'st'
    
    # Găsește următorul număr disponibil
    numar = 1
    while True:
        email_candidat = f"{initiale}{numar}@{domeniu}"
        if not CustomUser.objects.filter(email=email_candidat).exists():
            return email_candidat
        numar += 1

def admin_studenti(request):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    uni = request.user.universitate

    if request.method == "POST":
        actiune = request.POST.get("actiune", "")

        if actiune == "adauga_student":
            first_name = request.POST.get("first_name", "").strip()
            last_name  = request.POST.get("last_name", "").strip()
            grupa_id   = request.POST.get("grupa_id", "").strip()

            if not first_name or not last_name:
                messages.error(request, "Prenumele și numele sunt obligatorii.")
            else:
                email_generat = _genereaza_email(first_name, last_name, uni)
                grupa_obj = None
                if grupa_id:
                    try:
                        grupa_obj = Grupa.objects.get(
                            id=grupa_id,
                            specializare__facultate__universitate=uni
                        )
                    except Grupa.DoesNotExist:
                        pass
                CustomUser.objects.create_user(
                    username=email_generat,
                    email=email_generat,
                    password=None,
                    first_name=first_name,
                    last_name=last_name,
                    role="student",
                    universitate=uni,
                    activ=False,
                    grupa=grupa_obj,
                )
                messages.success(
                    request,
                    f"Studentul {first_name} {last_name} a fost adăugat. Email: {email_generat}"
                )
            return redirect("admin_studenti")

        elif actiune == "import_csv":
            fisier = request.FILES.get("fisier_csv")
            if not fisier:
                messages.error(request, "Selectează un fișier CSV sau Excel.")
                return redirect("admin_studenti")

            import io
            nume_fisier = fisier.name.lower()

            # Citire fișier — CSV sau Excel
            try:
                if nume_fisier.endswith('.xlsx') or nume_fisier.endswith('.xls'):
                    try:
                        import openpyxl
                        wb = openpyxl.load_workbook(io.BytesIO(fisier.read()))
                        ws = wb.active
                        randuri = []
                        for row in ws.iter_rows(min_row=2, values_only=True):
                            randuri.append([str(c).strip() if c is not None else '' for c in row])
                    except Exception:
                        messages.error(request, "Eroare la citirea fișierului Excel. Asigură-te că este .xlsx valid.")
                        return redirect("admin_studenti")
                else:
                    import csv
                    continut = fisier.read().decode('utf-8-sig')
                    reader = csv.reader(io.StringIO(continut))
                    next(reader, None)  # sari header
                    randuri = [rand for rand in reader]
            except Exception:
                messages.error(request, "Eroare la citirea fișierului. Verifică formatul.")
                return redirect("admin_studenti")

            adaugati = 0
            sarite = []

            for i, rand in enumerate(randuri, start=2):
                if not rand or all(c == '' for c in rand):
                    continue

                # Coloane: prenume, nume, initiala_tatalui, data_nasterii,
                #           facultate, specializare, grupa, an_inmatriculare, forma_finantare
                prenume        = rand[0].strip() if len(rand) > 0 else ''
                nume           = rand[1].strip() if len(rand) > 1 else ''
                initiala       = rand[2].strip() if len(rand) > 2 else ''
                data_n_str     = rand[3].strip() if len(rand) > 3 else ''
                facultate_acr  = rand[4].strip() if len(rand) > 4 else ''
                spec_acr       = rand[5].strip() if len(rand) > 5 else ''
                grupa_nume     = rand[6].strip() if len(rand) > 6 else ''
                an_inm_str     = rand[7].strip() if len(rand) > 7 else ''
                forma_fin      = rand[8].strip().lower() if len(rand) > 8 else ''
                profil_acc_str = rand[9].strip().lower() if len(rand) > 9 else ''
                note_acc       = rand[10].strip() if len(rand) > 10 else ''
                if not prenume or not nume:
                    sarite.append(f"Randul {i}: prenume sau nume lipsa.")
                    continue

                # Data nasterii
                data_nasterii = None
                if data_n_str:
                    from datetime import datetime
                    for fmt in ('%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y'):
                        try:
                            data_nasterii = datetime.strptime(data_n_str, fmt).date()
                            break
                        except ValueError:
                            continue
                    if not data_nasterii:
                        sarite.append(
                            f"Randul {i} ({prenume} {nume}): data nasterii invalida '{data_n_str}' - adaugat fara data nasterii."
                        )

                # An inmatriculare
                an_inmatriculare = None
                if an_inm_str:
                    try:
                        an_inmatriculare = int(an_inm_str)
                    except ValueError:
                        pass

                # Forma finantare
                if forma_fin not in ('buget', 'taxa'):
                    forma_fin = ''

                # Grupa — cautare dupa facultate + specializare + nume grupa
                email_generat = _genereaza_email(prenume, nume, uni)
                grupa_obj = None
                if grupa_nume:
                    try:
                        # Incearca mai intai cu numele exact din CSV
                        filtru_grupa = Grupa.objects.filter(
                            specializare__facultate__universitate=uni,
                            activa=True
                        )
                        if facultate_acr:
                            filtru_grupa = filtru_grupa.filter(
                                specializare__facultate__acronim__iexact=facultate_acr
                            )
                        if spec_acr:
                            filtru_grupa = filtru_grupa.filter(
                                specializare__acronim__iexact=spec_acr
                            )

                        # Cauta cu numele exact
                        rezultat = filtru_grupa.filter(nume__iexact=grupa_nume)

                        # Daca nu gaseste, incearca spec_acr + grupa_nume (ex: CIG + 2A = CIG2A)
                        if not rezultat.exists() and spec_acr:
                            nume_construit = spec_acr.upper() + grupa_nume.upper()
                            rezultat = filtru_grupa.filter(nume__iexact=nume_construit)

                        # Daca tot nu gaseste, incearca orice grup care se termina cu grupa_nume
                        if not rezultat.exists():
                            rezultat = filtru_grupa.filter(nume__iendswith=grupa_nume)

                        if rezultat.count() == 1:
                            grupa_obj = rezultat.first()
                        elif rezultat.count() > 1:
                            sarite.append(
                                f"Randul {i} ({prenume} {nume}): grupa '{grupa_nume}' ambigua - specifica facultatea si specializarea."
                            )
                        else:
                            sarite.append(
                                f"Randul {i} ({prenume} {nume}): grupa '{grupa_nume}' nu exista - adaugat fara grupa."
                            )
                    except Exception:
                        sarite.append(
                            f"Randul {i} ({prenume} {nume}): eroare la cautarea grupei."
                        )

                try:
                    CustomUser.objects.create_user(
                        username=email_generat,
                        email=email_generat,
                        password=None,
                        first_name=prenume,
                        last_name=nume,
                        initiala_tatalui=initiala,
                        data_nasterii=data_nasterii,
                        an_inmatriculare=an_inmatriculare,
                        forma_finantare=forma_fin,
                        role="student",
                        universitate=uni,
                        activ=False,
                        grupa=grupa_obj,
                        profil_accesibilitate=[p.strip() for p in profil_acc_str.split(',') if p.strip()] if profil_acc_str else [],
                        note_accesibilitate=note_acc,
                    )
                    adaugati += 1
                except Exception:
                    sarite.append(f"Randul {i} ({prenume} {nume}): eroare la salvare.")
            if adaugati:
                messages.success(request, f"{adaugati} studenti importati cu succes.")
            for s in sarite:
                messages.warning(request, s)
            return redirect("admin_studenti")

        elif actiune == "toggle_activ":
            student_id = request.POST.get("student_id")
            try:
                student = CustomUser.objects.get(
                    id=student_id, universitate=uni, role="student"
                )
                student.activ = not student.activ
                student.save()
                stare = "activat" if student.activ else "dezactivat"
                messages.success(
                    request,
                    f"{student.first_name} {student.last_name} a fost {stare}."
                )
            except CustomUser.DoesNotExist:
                messages.error(request, "Studentul nu a fost găsit.")
            return redirect("admin_studenti")

        elif actiune == "aloca_grupa":
            student_id = request.POST.get("student_id")
            grupa_id   = request.POST.get("grupa_id", "").strip()
            try:
                student = CustomUser.objects.get(
                    id=student_id, universitate=uni, role="student"
                )
                if grupa_id:
                    grupa_obj = Grupa.objects.get(
                        id=grupa_id,
                        specializare__facultate__universitate=uni
                    )
                    student.grupa = grupa_obj
                else:
                    student.grupa = None
                student.save()
                messages.success(
                    request,
                    f"Grupa studentului {student.first_name} {student.last_name} a fost actualizată."
                )
            except (CustomUser.DoesNotExist, Grupa.DoesNotExist):
                messages.error(request, "Date invalide.")
            return redirect("admin_studenti")

        elif actiune == "sterge_student":
            student_id = request.POST.get("student_id")
            try:
                student = CustomUser.objects.get(
                    id=student_id, universitate=uni, role="student"
                )
                nume_complet = f"{student.first_name} {student.last_name}"
                student.delete()
                messages.success(request, f"Studentul {nume_complet} a fost șters.")
            except CustomUser.DoesNotExist:
                messages.error(request, "Studentul nu a fost găsit.")
            return redirect("admin_studenti")

    # Filtre GET
    facultate_id    = request.GET.get("facultate", "")
    specializare_id = request.GET.get("specializare", "")
    grupa_id        = request.GET.get("grupa", "")
    status_filtru   = request.GET.get("status", "")
    filtru_dizabilitate = request.GET.get("dizabilitate", "")
    cautare         = request.GET.get("q", "").strip()

    studenti = CustomUser.objects.filter(
        universitate=uni, role="student"
    ).select_related(
        "grupa", "grupa__specializare", "grupa__specializare__facultate"
    )

    if facultate_id:
        studenti = studenti.filter(
            grupa__specializare__facultate__id=facultate_id
        )
    if specializare_id:
        studenti = studenti.filter(grupa__specializare__id=specializare_id)
    if grupa_id:
        studenti = studenti.filter(grupa__id=grupa_id)
    if status_filtru == "activ":
        studenti = studenti.filter(activ=True)
    elif status_filtru == "inactiv":
        studenti = studenti.filter(activ=False)
    if filtru_dizabilitate:
        studenti = studenti.filter(profil_accesibilitate__contains=filtru_dizabilitate)
    if cautare:
        from django.db.models import Q, Value
        from django.db.models.functions import Concat
        studenti = studenti.annotate(
            nume_complet=Concat('first_name', Value(' '), 'last_name')
        ).filter(
            Q(first_name__icontains=cautare) |
            Q(last_name__icontains=cautare)  |
            Q(email__icontains=cautare)      |
            Q(nume_complet__icontains=cautare)
        )

    studenti = studenti.order_by("last_name", "first_name")

    # Paginare
    from django.core.paginator import Paginator
    paginator = Paginator(studenti, 30)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    facultati    = Facultate.objects.filter(universitate=uni, activa=True)
    specializari = Specializare.objects.filter(
        facultate__universitate=uni, activa=True
    )
    grupe        = Grupa.objects.filter(
        specializare__facultate__universitate=uni, activa=True
    ).select_related("specializare__facultate")

    studenti_activi     = CustomUser.objects.filter(
        universitate=uni, role="student", activ=True
    ).count()
    studenti_total      = CustomUser.objects.filter(
        universitate=uni, role="student"
    ).count()
    studenti_fara_grupa = CustomUser.objects.filter(
        universitate=uni, role="student", grupa__isnull=True
    ).count()

    # Generează preview email pentru modal
    email_preview_prefix = ''
    domeniu_preview = ''
    if '@' in (uni.email_office or ''):
        domeniu_preview = uni.email_office.split('@')[1]

    return render(request, "admin_studenti.html", {
        "page_name": "admin_studenti",
        "studenti": page_obj,          
        "page_obj": page_obj,          
        "facultati": facultati,
        "specializari": specializari,
        "grupe": grupe,
        "studenti_activi": studenti_activi,
        "studenti_total": studenti_total,
        "studenti_fara_grupa": studenti_fara_grupa,
        "filtru_facultate": facultate_id,
        "filtru_specializare": specializare_id,
        "filtru_grupa": grupa_id,
        "filtru_status": status_filtru,
        "cautare": cautare,
        "domeniu_preview": domeniu_preview,
        "filtru_dizabilitate": filtru_dizabilitate,
    })

def student_detalii(request, student_id):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    uni = request.user.universitate
    actiune = ""
    student = get_object_or_404(CustomUser, id=student_id, universitate=uni, role="student")

    actiune = request.POST.get("actiune", "") if request.method == "POST" else ""

    if request.method == "POST":

        if actiune == "toggle_activ":
            student.activ = not student.activ
            student.save()
            stare = "activat" if student.activ else "dezactivat"
            messages.success(request, f"Contul a fost {stare}.")
            return redirect("student_detalii", student_id=student_id)

        elif actiune == "aloca_grupa":
            grupa_id = request.POST.get("grupa_id", "").strip()
            if grupa_id:
                try:
                    grupa_obj = Grupa.objects.get(id=grupa_id, specializare__facultate__universitate=uni)
                    student.grupa = grupa_obj
                except Grupa.DoesNotExist:
                    messages.error(request, "Grupa nu a fost găsită.")
            else:
                student.grupa = None
            student.save()
            messages.success(request, "Grupa a fost actualizată.")
            return redirect("student_detalii", student_id=student_id)

        elif actiune == "sterge_student":
            redirect_url = reverse("admin_studenti")
            student.delete()
            messages.success(request, "Studentul a fost șters.")
            return redirect(redirect_url)

    grupe = Grupa.objects.filter(
        specializare__facultate__universitate=uni, activa=True
    ).select_related("specializare__facultate")

    progres = Progres.objects.filter(
        student=student, completat=True
    ).select_related("lectie", "lectie__curs").order_by("-completat_la")[:10]

    lectii_completate = Progres.objects.filter(student=student, completat=True).count()

    return render(request, "student_detalii.html", {
        "page_name": "admin_studenti",
        "student": student,
        "grupe": grupe,
        "progres": progres,
        "lectii_completate": lectii_completate,
    })
def bulk_actiuni_studenti(request):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    uni = request.user.universitate

    if request.method == "POST":
        fisier = request.FILES.get("fisier_bulk")
        if not fisier:
            messages.error(request, "Selectează un fișier.")
            return redirect("admin_studenti")

        import io, openpyxl, csv

        nume_fisier = fisier.name.lower()
        try:
            if nume_fisier.endswith('.xlsx') or nume_fisier.endswith('.xls'):
                wb = openpyxl.load_workbook(io.BytesIO(fisier.read()))
                ws = wb.active
                randuri = []
                for row in ws.iter_rows(min_row=2, values_only=True):
                    randuri.append([str(c).strip() if c is not None else '' for c in row])
            else:
                continut = fisier.read().decode('utf-8-sig')
                reader = csv.reader(io.StringIO(continut))
                next(reader, None)
                randuri = [rand for rand in reader]
        except Exception:
            messages.error(request, "Eroare la citirea fișierului.")
            return redirect("admin_studenti")

        procesate = 0
        sarite = []

        for i, rand in enumerate(randuri, start=2):
            if not rand or all(c == '' for c in rand):
                continue

            email   = rand[0].strip() if len(rand) > 0 else ''
            actiune = rand[1].strip().lower() if len(rand) > 1 else ''
            extra   = rand[2].strip() if len(rand) > 2 else ''

            if not email or not actiune:
                sarite.append(f"Randul {i}: email sau actiune lipsa.")
                continue

            try:
                student = CustomUser.objects.get(
                    email=email, universitate=uni, role="student"
                )
            except CustomUser.DoesNotExist:
                sarite.append(f"Randul {i}: emailul '{email}' nu a fost gasit.")
                continue

            if actiune == "dezactiveaza":
                student.activ = False
                student.save()
                procesate += 1

            elif actiune == "schimba_grupa":
                if not extra:
                    sarite.append(f"Randul {i} ({email}): lipseste numele grupei.")
                    continue
                try:
                    # Cauta grupa in universitate
                    filtru = Grupa.objects.filter(
                        specializare__facultate__universitate=uni,
                        activa=True
                    )
                    rezultat = filtru.filter(nume__iexact=extra)
                    if not rezultat.exists():
                        # Incearca suffix
                        rezultat = filtru.filter(nume__iendswith=extra)
                    if rezultat.count() == 1:
                        student.grupa = rezultat.first()
                        student.save()
                        procesate += 1
                    elif rezultat.count() > 1:
                        sarite.append(
                            f"Randul {i} ({email}): grupa '{extra}' ambigua."
                        )
                    else:
                        sarite.append(
                            f"Randul {i} ({email}): grupa '{extra}' nu exista."
                        )
                except Exception:
                    sarite.append(f"Randul {i} ({email}): eroare la schimbarea grupei.")
            else:
                sarite.append(
                    f"Randul {i}: actiunea '{actiune}' nu este recunoscuta. "
                    f"Foloseste: dezactiveaza, schimba_grupa."
                )

        if procesate:
            messages.success(request, f"{procesate} operatii efectuate cu succes.")
        for s in sarite:
            messages.warning(request, s)
        if not procesate and not sarite:
            messages.error(request, "Fisierul nu contine date valide.")

    return redirect("admin_studenti")

def export_studenti_excel(request):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from django.utils import timezone

    uni = request.user.universitate

    # Aplica aceleasi filtre ca in pagina
    facultate_id    = request.GET.get("facultate", "")
    specializare_id = request.GET.get("specializare", "")
    grupa_id        = request.GET.get("grupa", "")
    status_filtru   = request.GET.get("status", "")
    cautare         = request.GET.get("q", "").strip()

    studenti = CustomUser.objects.filter(
        universitate=uni, role="student"
    ).select_related(
        "grupa", "grupa__specializare", "grupa__specializare__facultate"
    )

    facultate_nume    = "Toate facultățile"
    specializare_nume = "Toate specializările"
    grupa_nume_str    = "Toate grupele"
    status_str        = "Toți studenții"

    if facultate_id:
        studenti = studenti.filter(grupa__specializare__facultate__id=facultate_id)
        try:
            f = Facultate.objects.get(id=facultate_id)
            facultate_nume = f"{f.acronim} — {f.nume}"
        except Facultate.DoesNotExist:
            pass

    if specializare_id:
        studenti = studenti.filter(grupa__specializare__id=specializare_id)
        try:
            from mainapp.models import Specializare
            s = Specializare.objects.get(id=specializare_id)
            specializare_nume = f"{s.acronim} — {s.nume}"
        except Exception:
            pass

    if grupa_id:
        studenti = studenti.filter(grupa__id=grupa_id)
        try:
            g = Grupa.objects.get(id=grupa_id)
            grupa_nume_str = g.nume
        except Grupa.DoesNotExist:
            pass

    if status_filtru == "activ":
        studenti = studenti.filter(activ=True)
        status_str = "Activi"
    elif status_filtru == "inactiv":
        studenti = studenti.filter(activ=False)
        status_str = "Inactivi"

    if cautare:
        from django.db.models import Q, Value
        from django.db.models.functions import Concat
        studenti = studenti.annotate(
            nume_complet=Concat('first_name', Value(' '), 'last_name')
        ).filter(
            Q(first_name__icontains=cautare) |
            Q(last_name__icontains=cautare)  |
            Q(email__icontains=cautare)      |
            Q(nume_complet__icontains=cautare)
        )

    studenti = studenti.order_by(
        "grupa__specializare__facultate__acronim",
        "grupa__nume",
        "last_name",
        "first_name"
    )

    # Creare workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Studenți"

    # Stiluri
    culoare_header    = "F59E0B"
    culoare_titlu     = "1E293B"
    culoare_meta_bg   = "F8FAFC"
    culoare_rand_par  = "FFFFFF"
    culoare_rand_impar = "F8FAFC"

    font_titlu     = Font(name="Calibri", size=14, bold=True, color=culoare_titlu)
    font_subtitlu  = Font(name="Calibri", size=10, color="64748B")
    font_meta_key  = Font(name="Calibri", size=10, bold=True, color="374151")
    font_meta_val  = Font(name="Calibri", size=10, color="374151")
    font_col_header = Font(name="Calibri", size=9, bold=True, color="FFFFFF")
    font_data      = Font(name="Calibri", size=9, color="1E293B")
    font_data_muted = Font(name="Calibri", size=9, color="94A3B8")

    fill_header    = PatternFill("solid", fgColor=culoare_header)
    fill_meta      = PatternFill("solid", fgColor=culoare_meta_bg)
    fill_titlu     = PatternFill("solid", fgColor="FFFFFF")
    fill_par       = PatternFill("solid", fgColor=culoare_rand_par)
    fill_impar     = PatternFill("solid", fgColor=culoare_rand_impar)

    border_subtire = Border(
        bottom=Side(style="thin", color="E2E8F0"),
        top=Side(style="thin", color="E2E8F0"),
    )
    border_meta = Border(
        left=Side(style="thin", color="E2E8F0"),
        right=Side(style="thin", color="E2E8F0"),
        top=Side(style="thin", color="E2E8F0"),
        bottom=Side(style="thin", color="E2E8F0"),
    )

    NUM_COLS = 14

    def merge_style(ws, row, fill=None, font=None, height=None):
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=NUM_COLS)
        cell = ws.cell(row=row, column=1)
        if fill: cell.fill = fill
        if font: cell.font = font
        if height: ws.row_dimensions[row].height = height
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        return cell

    # Rand 1 — Titlu universitate
    c = merge_style(ws, 1, fill=fill_titlu, font=font_titlu, height=28)
    c.value = uni.nume

    # Rand 2 — Subtitlu
    c = merge_style(ws, 2, fill=fill_titlu, font=font_subtitlu, height=16)
    c.value = "Listă studenți — export oficial"
    ws.row_dimensions[2].height = 16

    # Rand 3 — separator gol
    ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=NUM_COLS)
    ws.row_dimensions[3].height = 6

    # Randuri 4-9 — Metadata
    meta = [
        ("Facultate",         facultate_nume),
        ("Specializare",      specializare_nume),
        ("Grupă",             grupa_nume_str),
        ("Status",            status_str),
        ("Generat de",        f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username),
        ("Data generării",    timezone.localtime(timezone.now()).strftime("%d.%m.%Y, ora %H:%M")),
    ]

    for idx, (key, val) in enumerate(meta, start=4):
        ws.row_dimensions[idx].height = 16
        c_key = ws.cell(row=idx, column=1, value=key)
        c_key.font = font_meta_key
        c_key.fill = fill_meta
        c_key.alignment = Alignment(horizontal="left", vertical="center")
        c_key.border = border_meta

        ws.merge_cells(start_row=idx, start_column=2, end_row=idx, end_column=NUM_COLS)
        c_val = ws.cell(row=idx, column=2, value=val)
        c_val.font = font_meta_val
        c_val.fill = fill_meta
        c_val.alignment = Alignment(horizontal="left", vertical="center")
        c_val.border = border_meta

    # Rand 10 — separator
    ws.merge_cells(start_row=10, start_column=1, end_row=10, end_column=NUM_COLS)
    ws.row_dimensions[10].height = 8

    # Rand 11 — Total
    ws.row_dimensions[11].height = 16
    c_tot = ws.cell(row=11, column=1, value="Total studenți în export:")
    c_tot.font = font_meta_key
    c_tot.fill = fill_meta
    c_tot.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(start_row=11, start_column=2, end_row=11, end_column=NUM_COLS)
    c_tot_val = ws.cell(row=11, column=2, value=studenti.count())
    c_tot_val.font = Font(name="Calibri", size=10, bold=True, color=culoare_titlu)
    c_tot_val.fill = fill_meta
    c_tot_val.alignment = Alignment(horizontal="left", vertical="center")

    # Rand 12 — separator
    ws.merge_cells(start_row=12, start_column=1, end_row=12, end_column=NUM_COLS)
    ws.row_dimensions[12].height = 8

    # Rand 13 — Header tabel
    COLOANE = [
        "Nr.", "Nume", "Prenume", "Init. tat.",
        "Email institutional", "Facultate", "Specializare",
        "Grupă", "An", "An înmatr.", "Forma fin.", "Status",
        "Profil accesibilitate", "Note accesibilitate"
    ]
    ws.row_dimensions[13].height = 20
    for col_idx, col_name in enumerate(COLOANE, start=1):
        cell = ws.cell(row=13, column=col_idx, value=col_name)
        cell.font = font_col_header
        cell.fill = fill_header
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_subtire

    # Randuri date
    for i, student in enumerate(studenti, start=1):
        row = 13 + i
        ws.row_dimensions[row].height = 15
        fill_rand = fill_par if i % 2 == 0 else fill_impar

        grupa = student.grupa
        facultate_col    = grupa.specializare.facultate.acronim if grupa else ""
        specializare_col = grupa.specializare.acronim if grupa else ""
        grupa_col        = grupa.nume if grupa else ""
        an_col           = f"An {grupa.an_studiu}" if grupa else ""

        profil_acc = ", ".join(student.profil_accesibilitate) if student.profil_accesibilitate else ""
        valori = [
            i,
            student.last_name,
            student.first_name,
            student.initiala_tatalui or "",
            student.email,
            facultate_col,
            specializare_col,
            grupa_col,
            an_col,
            student.an_inmatriculare or "",
            student.get_forma_finantare_display() if student.forma_finantare else "",
            "Activ" if student.activ else "Inactiv",
            profil_acc,
            student.note_accesibilitate or "",
        ]

        for col_idx, val in enumerate(valori, start=1):
            cell = ws.cell(row=row, column=col_idx, value=val)
            cell.fill = fill_rand
            cell.border = border_subtire
            cell.alignment = Alignment(horizontal="left" if col_idx > 1 else "center", vertical="center")
            if col_idx == 12:
                cell.font = Font(
                    name="Calibri", size=9,
                    color="166534" if student.activ else "94A3B8",
                    bold=student.activ
                )
            elif col_idx in (1, 9):
                cell.font = Font(name="Calibri", size=9, color="64748B")
            else:
                cell.font = font_data

    # Latimi coloane
    latimi = [14, 16, 16, 8, 28, 10, 14, 10, 7, 10, 12, 9, 22, 28]
    for col_idx, latime in enumerate(latimi, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = latime

    # Freeze header
    ws.freeze_panes = "A14"

    # Raspuns HTTP
    from django.http import HttpResponse
    import io
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    from django.utils.timezone import now
    nume_fisier = f"studenti_{uni.cod}_{now().strftime('%Y%m%d_%H%M')}.xlsx"
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{nume_fisier}"'
    return response


def profil(request):
    if not request.user.is_authenticated:
        return redirect("login")

    user = request.user
    
    if request.method == "POST" and request.POST.get("actiune") == "schimba_parola":
        parola_noua = request.POST.get("parola_noua", "").strip()
        parola_confirm = request.POST.get("parola_confirm", "").strip()
        if not parola_noua or len(parola_noua) < 8:
            messages.error(request, "Parola trebuie să aibă cel puțin 8 caractere.")
        elif parola_noua != parola_confirm:
            messages.error(request, "Parolele nu coincid.")
        else:
            user.set_password(parola_noua)
            user.save()
            messages.success(request, "Parola a fost schimbată. Te rugăm să te autentifici din nou.")
            return redirect("login")

    lectii_completate = Progres.objects.filter(student=user, completat=True).count()
    cursuri_active = CursGrupa.objects.filter(
        grupa=user.grupa, curs__activ=True
    ).count() if user.grupa else 0

    progres_list = Progres.objects.filter(student=user)
    if progres_list.exists():
        total_lectii = sum(
            Lectie.objects.filter(curs__grupe__grupa=user.grupa).count()
            for _ in [1]
        ) if user.grupa else 0
        progres_procent = round((lectii_completate / total_lectii * 100)) if total_lectii > 0 else 0
    else:
        progres_procent = 0

    return render(request, "profil.html", {
        "page_name": "profil",
        "lectii_completate": lectii_completate,
        "cursuri_active": cursuri_active,
        "progres_procent": progres_procent,
    })

def preferinte(request):
    if not request.user.is_authenticated:
        return redirect("login")
    return render(request, "preferinte.html", {"page_name": "preferinte"})



# ===== ACCES CURS STUDENT / MULTI-TENANT =====
def get_curs_student_or_404(user, curs_id):
    if not user.is_authenticated or user.role != "student" or not user.grupa_id or not user.universitate_id:
        raise Http404("Curs indisponibil.")

    return get_object_or_404(
        Curs.objects.filter(
            id=curs_id,
            universitate_id=user.universitate_id,
            grupe__grupa_id=user.grupa_id,
            activ=True,
        ).distinct()
    )


def student_are_acces_la_curs(user, curs):
    if not user.is_authenticated or user.role != "student" or not user.grupa_id or not user.universitate_id:
        return False

    return CursGrupa.objects.filter(
        curs=curs,
        curs__universitate_id=user.universitate_id,
        grupa_id=user.grupa_id,
    ).exists()


def utilizator_are_acces_la_curs(user, curs):
    if not user.is_authenticated:
        return False
    if user.role == "student":
        return student_are_acces_la_curs(user, curs)
    if user.role == "professor":
        return curs.profesor_id == user.id
    if user.role == "university_admin":
        return curs.universitate_id == user.universitate_id
    return False

def lectie(request, curs_id, lectie_id):
    if not request.user.is_authenticated or request.user.role != "student":
        return redirect("login")

    from mainapp.models import Material

    curs = get_curs_student_or_404(request.user, curs_id)
    lectie_obj = get_object_or_404(Lectie, id=lectie_id, curs=curs)
    materiale = Material.objects.filter(lectie=lectie_obj).order_by("ordine")
    toate_lectiile = curs.lectii.all()

    total = toate_lectiile.count()
    completate = Progres.objects.filter(student=request.user, lectie__curs=curs, completat=True).count()
    progres_procent = int((completate / total) * 100) if total > 0 else 0

    lectii_completate_ids = Progres.objects.filter(
        student=request.user, lectie__curs=curs, completat=True
    ).values_list("lectie_id", flat=True)

    if request.method == "POST" and request.POST.get("actiune") == "completeaza":
        progres_obj, _ = Progres.objects.get_or_create(student=request.user, lectie=lectie_obj)
        progres_obj.completat = True
        progres_obj.completat_la = timezone.now()
        progres_obj.ultima_accesare = timezone.now()
        progres_obj.save()
        return redirect("lectie", curs_id=curs.id, lectie_id=lectie_obj.id)

    lectii_list = list(toate_lectiile)
    index_curent = next((i for i, l in enumerate(lectii_list) if l.id == lectie_obj.id), None)
    lectie_anterioara = lectii_list[index_curent - 1] if index_curent > 0 else None
    lectie_urmatoare = lectii_list[index_curent + 1] if index_curent < len(lectii_list) - 1 else None

    progres_obj, _ = Progres.objects.get_or_create(student=request.user, lectie=lectie_obj)
    progres_obj.ultima_accesare = timezone.now()
    progres_obj.save()

    return render(request, "lectie.html", {
        "page_name": "lectie",
        "curs": curs,
        "lectie": lectie_obj,
        "toate_lectiile": toate_lectiile,
        "progres_procent": progres_procent,
        "lectii_completate_ids": lectii_completate_ids,
        "lectie_anterioara": lectie_anterioara,
        "lectie_urmatoare": lectie_urmatoare,
        "materiale": materiale,
    })


def cursurile_mele(request):
    if not request.user.is_authenticated or request.user.role != "student":
        return redirect("login")

    from mainapp.models import CursFavorit
    grupa = request.user.grupa
    if not grupa:
        return render(request, "cursurile_mele.html", {"cursuri": [], "favorite_ids": set(), "page_name": "cursurile_mele"})

    cursuri_qs = Curs.objects.filter(grupe__grupa=grupa).distinct()
    favorite_ids = set(CursFavorit.objects.filter(student=request.user).values_list("curs_id", flat=True))

    cursuri = []
    for curs in cursuri_qs:
        total = curs.lectii.count()
        completate = Progres.objects.filter(student=request.user, lectie__curs=curs, completat=True).count()
        procent = int((completate / total) * 100) if total > 0 else 0
        ultima_accesare = Progres.objects.filter(
            student=request.user, lectie__curs=curs
        ).order_by("-ultima_accesare").values_list("ultima_accesare", flat=True).first()
        curs.progres_procent = procent
        curs.progres_student = completate
        curs.ultima_accesare = ultima_accesare
        curs.este_favorit = curs.id in favorite_ids
        cursuri.append(curs)

    return render(request, "cursurile_mele.html", {
        "page_name": "cursurile_mele",
        "cursuri": cursuri,
        "favorite_ids": favorite_ids,
    })

def curs_detail(request, curs_id):
    if not request.user.is_authenticated or request.user.role != "student":
        return redirect("login")

    curs = get_curs_student_or_404(request.user, curs_id)
    lectii = curs.lectii.prefetch_related("materiale").all()

    total = lectii.count()
    completate_ids = set(Progres.objects.filter(
        student=request.user, lectie__curs=curs, completat=True
    ).values_list("lectie_id", flat=True))
    progres_procent = int((len(completate_ids) / total) * 100) if total > 0 else 0

    anunturi = Anunt.objects.filter(curs=curs).order_by("-creat_la")
    intrebari_student = Intrebare.objects.filter(
        student=request.user, lectie__curs=curs
    ).prefetch_related("raspunsuri").order_by("-creat_la")

    from mainapp.models import AnuntCitit, CitatMotivational, RezultatTest
    import random

    anunturi_citite_ids = set(AnuntCitit.objects.filter(
        student=request.user, anunt__curs=curs
    ).values_list("anunt_id", flat=True))

    assignments_qs = Assignment.objects.filter(curs=curs).order_by("-creat_la")
    submisii_student = {s.assignment_id: s for s in Submisie.objects.filter(student=request.user, assignment__curs=curs)}
    assignments = []
    from django.utils import timezone
    now = timezone.now()
    for a in assignments_qs:
        a.submisie_mea = submisii_student.get(a.id)
        a.deadline_trecut = a.deadline and a.deadline.date() < now.date()
        assignments.append(a)

    for anunt in anunturi:
        anunt.este_nou = anunt.id not in anunturi_citite_ids

    anunturi_noi = sum(1 for a in anunturi if a.este_nou)

    from mainapp.models import Test, RezultatTestQuiz
    from django.utils import timezone
    teste_qs = Test.objects.filter(curs=curs).filter(
        models.Q(disponibil_din__isnull=True) | models.Q(disponibil_din__lte=timezone.now())
    ).prefetch_related('intrebari').order_by('-creat_la')
    rezultate_teste_quiz = {r.test_id: r for r in RezultatTestQuiz.objects.filter(student=request.user, test__curs=curs)}
    teste_profesor = []
    for t in teste_qs:
        t.rezultat_meu = rezultate_teste_quiz.get(t.id)
        teste_profesor.append(t)

    return render(request, "curs_detail.html", {
        "page_name": "cursurile_mele",
        "curs": curs,
        "lectii": lectii,
        "completate_ids": completate_ids,
        "progres_procent": progres_procent,
        "anunturi": anunturi,
        "anunturi_noi": anunturi_noi,
        "assignments": assignments,
        "intrebari_student": intrebari_student,
        "rezultate_teste": RezultatTest.objects.filter(student=request.user, curs=curs).order_by("-creat_la")[:5],
        "teste_profesor": teste_profesor,
        
    })

    

@login_required
def adauga_test_profesor(request):
    if request.user.role != 'professor':
        return redirect('dashboard')
    if request.method == 'POST':
        from .models import TestProfesor, Curs
        curs_id = request.POST.get('curs_id')
        titlu = request.POST.get('titlu', '').strip()
        descriere = request.POST.get('descriere', '').strip()
        fisier = request.FILES.get('fisier')
        if curs_id and titlu and fisier:
            curs = get_object_or_404(Curs, id=curs_id, profesor=request.user)
            TestProfesor.objects.create(
                curs=curs,
                profesor=request.user,
                titlu=titlu,
                descriere=descriere,
                fisier=fisier
            )
    return redirect('profesor_dashboard')


def admin_cursuri(request):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    uni = request.user.universitate

    if request.method == "POST":
        actiune = request.POST.get("actiune", "")

        if actiune == "creeaza_curs":
            titlu      = request.POST.get("titlu", "").strip()
            cod_curs   = request.POST.get("cod_curs", "").strip()
            credite    = request.POST.get("credite", "0").strip()
            an_studiu  = request.POST.get("an_studiu", "").strip()
            semestru   = request.POST.get("semestru", "").strip()
            facultate_id = request.POST.get("facultate_id", "").strip()
            profesor_id  = request.POST.get("profesor_id", "").strip()
            grupe_ids    = request.POST.getlist("grupe_ids")

            if not titlu:
                messages.error(request, "Titlul cursului este obligatoriu.")
                return redirect("admin_cursuri")

            facultate_obj = None
            if facultate_id:
                try:
                    facultate_obj = Facultate.objects.get(id=facultate_id, universitate=uni)
                except Facultate.DoesNotExist:
                    pass

            profesor_obj = None
            if profesor_id:
                try:
                    profesor_obj = CustomUser.objects.get(
                        id=profesor_id, universitate=uni, role="professor"
                    )
                except CustomUser.DoesNotExist:
                    pass

            curs = Curs.objects.create(
                titlu=titlu,
                cod_curs=cod_curs,
                credite=int(credite) if credite.isdigit() else 0,
                an_studiu=int(an_studiu) if an_studiu.isdigit() else None,
                semestru=int(semestru) if semestru.isdigit() else None,
                facultate=facultate_obj,
                profesor=profesor_obj,
                universitate=uni,
                activ=True,
            )

            grupe_adaugate = []
            for grupa_id in grupe_ids:
                try:
                    grupa_obj = Grupa.objects.get(
                        id=grupa_id, specializare__facultate__universitate=uni
                    )
                    _, creat = CursGrupa.objects.get_or_create(curs=curs, grupa=grupa_obj)
                    if creat:
                        grupe_adaugate.append(grupa_obj)
                except Grupa.DoesNotExist:
                    pass

            if grupe_adaugate:
                studenti_notificati = CustomUser.objects.filter(
                    universitate=uni,
                    role="student",
                    activ=True,
                    grupa__in=grupe_adaugate,
                ).distinct()
                for student in studenti_notificati:
                    _creeaza_notificare(
                        student,
                        "curs_nou",
                        f"Curs nou disponibil: {curs.titlu}",
                        f"Ai fost înscris la cursul {curs.titlu}.",
                        f"/curs/{curs.id}/",
                    )

            messages.success(request, f"Cursul '{titlu}' a fost creat.")
            return redirect("admin_curs_detalii", curs_id=curs.id)

        elif actiune == "toggle_activ":
            curs_id = request.POST.get("curs_id")
            try:
                curs = Curs.objects.get(id=curs_id, universitate=uni)
                curs.activ = not curs.activ
                curs.save()
                stare = "activat" if curs.activ else "dezactivat"
                messages.success(request, f"Cursul '{curs.titlu}' a fost {stare}.")
            except Curs.DoesNotExist:
                messages.error(request, "Cursul nu a fost găsit.")
            return redirect("admin_cursuri")

    # Filtre GET
    facultate_id  = request.GET.get("facultate", "")
    status_filtru = request.GET.get("status", "")
    cautare       = request.GET.get("q", "").strip()

    cursuri = Curs.objects.filter(universitate=uni).select_related(
        "profesor", "facultate"
    ).prefetch_related("grupe__grupa", "lectii")

    if facultate_id:
        cursuri = cursuri.filter(facultate__id=facultate_id)
    if status_filtru == "activ":
        cursuri = cursuri.filter(activ=True)
    elif status_filtru == "inactiv":
        cursuri = cursuri.filter(activ=False)
    if cautare:
        from django.db.models import Q
        cursuri = cursuri.filter(
            Q(titlu__icontains=cautare) |
            Q(cod_curs__icontains=cautare) |
            Q(profesor__first_name__icontains=cautare) |
            Q(profesor__last_name__icontains=cautare)
        )

    cursuri = cursuri.order_by("facultate__acronim", "titlu")

    cursuri_list = []
    for curs in cursuri:
        curs.nr_lectii   = curs.lectii.count()
        curs.nr_grupe    = curs.grupe.count()
        curs.nr_studenti = CustomUser.objects.filter(
            grupa__cursuri__curs=curs, role="student", activ=True
        ).distinct().count()
        cursuri_list.append(curs)

    from django.core.paginator import Paginator
    paginator   = Paginator(cursuri_list, 30)
    page_number = request.GET.get("page", 1)
    page_obj    = paginator.get_page(page_number)

    facultati      = Facultate.objects.filter(universitate=uni, activa=True)
    profesori      = CustomUser.objects.filter(universitate=uni, role="professor", activ=True).order_by("last_name")
    grupe          = Grupa.objects.filter(
        specializare__facultate__universitate=uni, activa=True
    ).select_related("specializare__facultate")
    cursuri_active = Curs.objects.filter(universitate=uni, activ=True).count()
    cursuri_total  = Curs.objects.filter(universitate=uni).count()

    return render(request, "admin_cursuri.html", {
        "page_name": "admin_cursuri",
        "cursuri": page_obj,
        "page_obj": page_obj,
        "facultati": facultati,
        "profesori": profesori,
        "grupe": grupe,
        "cursuri_active": cursuri_active,
        "cursuri_total": cursuri_total,
        "filtru_facultate": facultate_id,
        "filtru_status": status_filtru,
        "cautare": cautare,
    })

def admin_curs_detalii(request, curs_id):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    uni  = request.user.universitate
    curs = get_object_or_404(Curs, id=curs_id, universitate=uni)

    if request.method == "POST":
        actiune = request.POST.get("actiune", "")

        if actiune == "toggle_activ":
            curs.activ = not curs.activ
            curs.save()
            stare = "activat" if curs.activ else "dezactivat"
            messages.success(request, f"Cursul a fost {stare}.")
            return redirect("admin_curs_detalii", curs_id=curs_id)

        elif actiune == "schimba_profesor":
            profesor_id = request.POST.get("profesor_id", "").strip()
            if profesor_id:
                try:
                    profesor_obj = CustomUser.objects.get(
                        id=profesor_id, universitate=uni, role="professor"
                    )
                    curs.profesor = profesor_obj
                except CustomUser.DoesNotExist:
                    messages.error(request, "Profesorul nu a fost găsit.")
            else:
                curs.profesor = None
            curs.save()
            messages.success(request, "Profesorul a fost actualizat.")
            return redirect("admin_curs_detalii", curs_id=curs_id)

        elif actiune == "adauga_grupa":
            grupa_id = request.POST.get("grupa_id", "").strip()
            try:
                grupa_obj = Grupa.objects.get(
                    id=grupa_id, specializare__facultate__universitate=uni
                )
                _, creat = CursGrupa.objects.get_or_create(curs=curs, grupa=grupa_obj)
                if creat:
                    studenti_notificati = CustomUser.objects.filter(
                        universitate=uni,
                        role="student",
                        activ=True,
                        grupa=grupa_obj,
                    )
                    for student in studenti_notificati:
                        _creeaza_notificare(
                            student,
                            "curs_nou",
                            f"Curs nou disponibil: {curs.titlu}",
                            f"Grupa ta a fost asociată la cursul {curs.titlu}.",
                            f"/curs/{curs.id}/",
                        )
                    messages.success(request, f"Grupa {grupa_obj.nume} a fost asociată.")
                else:
                    messages.warning(request, f"Grupa {grupa_obj.nume} era deja asociată.")
            except Grupa.DoesNotExist:
                messages.error(request, "Grupa nu a fost găsită.")
            return redirect("admin_curs_detalii", curs_id=curs_id)

        elif actiune == "elimina_grupa":
            grupa_id = request.POST.get("grupa_id", "").strip()
            try:
                grupa_obj = Grupa.objects.get(id=grupa_id)
                CursGrupa.objects.filter(curs=curs, grupa=grupa_obj).delete()
                messages.success(request, f"Grupa {grupa_obj.nume} a fost eliminată.")
            except Grupa.DoesNotExist:
                messages.error(request, "Grupa nu a fost găsită.")
            return redirect("admin_curs_detalii", curs_id=curs_id)

        elif actiune == "sterge_curs":
            titlu = curs.titlu
            curs.delete()
            messages.success(request, f"Cursul '{titlu}' a fost șters.")
            return redirect("admin_cursuri")

    grupe_asociate = CursGrupa.objects.filter(curs=curs).select_related(
        "grupa__specializare__facultate"
    )
    grupe_ids_asociate = grupe_asociate.values_list("grupa__id", flat=True)
    grupe_disponibile  = Grupa.objects.filter(
        specializare__facultate__universitate=uni, activa=True
    ).exclude(id__in=grupe_ids_asociate).select_related("specializare__facultate")

    studenti = CustomUser.objects.filter(
        grupa__cursuri__curs=curs, role="student", activ=True
    ).distinct().select_related("grupa").order_by("last_name", "first_name")

    profesori = CustomUser.objects.filter(
        universitate=uni, role="professor", activ=True
    ).order_by("last_name")

    lectii = curs.lectii.all().order_by("id")

    return render(request, "admin_curs_detalii.html", {
        "page_name": "admin_cursuri",
        "curs": curs,
        "grupe_asociate": grupe_asociate,
        "grupe_disponibile": grupe_disponibile,
        "studenti": studenti,
        "profesori": profesori,
        "lectii": lectii,
    })
    
def admin_structura(request):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    uni = request.user.universitate
    actiune = request.POST.get("actiune", "") if request.method == "POST" else ""

    if request.method == "POST":

        if actiune == "adauga_facultate":
            nume    = request.POST.get("nume", "").strip()
            acronim = request.POST.get("acronim", "").strip()
            email   = request.POST.get("email_secretariat", "").strip()
            sef     = request.POST.get("sef_facultate", "").strip()
            if not nume or not acronim:
                messages.error(request, "Numele și acronimul sunt obligatorii.")
            else:
                Facultate.objects.create(
                    universitate=uni, nume=nume, acronim=acronim,
                    email_secretariat=email, sef_facultate=sef, activa=True
                )
                messages.success(request, f"Facultatea {acronim} a fost adăugată.")
            return redirect("admin_structura")

        elif actiune == "toggle_facultate":
            fac_id = request.POST.get("facultate_id")
            try:
                fac = Facultate.objects.get(id=fac_id, universitate=uni)
                fac.activa = not fac.activa
                fac.save()
                messages.success(request, f"Facultatea {fac.acronim} a fost {'activată' if fac.activa else 'dezactivată'}.")
            except Facultate.DoesNotExist:
                messages.error(request, "Facultatea nu a fost găsită.")
            return redirect("admin_structura")

        elif actiune == "adauga_specializare":
            fac_id   = request.POST.get("facultate_id", "").strip()
            nume     = request.POST.get("nume", "").strip()
            acronim  = request.POST.get("acronim", "").strip()
            durata   = request.POST.get("durata_ani", "3").strip()
            tip      = request.POST.get("tip", "licenta")
            forma    = request.POST.get("forma", "zi")
            if not nume or not acronim or not fac_id:
                messages.error(request, "Toate câmpurile sunt obligatorii.")
            else:
                try:
                    from mainapp.models import Specializare
                    fac = Facultate.objects.get(id=fac_id, universitate=uni)
                    Specializare.objects.create(
                        facultate=fac, nume=nume, acronim=acronim,
                        durata_ani=int(durata) if durata.isdigit() else 3,
                        tip=tip, forma=forma, activa=True
                    )
                    messages.success(request, f"Specializarea {acronim} a fost adăugată.")
                except Facultate.DoesNotExist:
                    messages.error(request, "Facultatea nu a fost găsită.")
            return redirect("admin_structura")

        elif actiune == "adauga_grupa":
            spec_id      = request.POST.get("specializare_id", "").strip()
            nume         = request.POST.get("nume", "").strip()
            an_studiu    = request.POST.get("an_studiu", "1").strip()
            an_univ      = request.POST.get("an_universitar", "2025-2026").strip()
            capacitate   = request.POST.get("capacitate_max", "30").strip()
            if not nume or not spec_id:
                messages.error(request, "Numele și specializarea sunt obligatorii.")
            else:
                try:
                    from mainapp.models import Specializare
                    spec = Specializare.objects.get(id=spec_id, facultate__universitate=uni)
                    Grupa.objects.create(
                        specializare=spec, nume=nume,
                        an_studiu=int(an_studiu) if an_studiu.isdigit() else 1,
                        an_universitar=an_univ,
                        capacitate_max=int(capacitate) if capacitate.isdigit() else 30,
                        activa=True
                    )
                    messages.success(request, f"Grupa {nume} a fost adăugată.")
                except Exception:
                    messages.error(request, "Specializarea nu a fost găsită.")
            return redirect("admin_structura")

        elif actiune == "import_structura":
            fisier = request.FILES.get("fisier_structura")
            if not fisier:
                messages.error(request, "Selectează un fișier.")
                return redirect("admin_structura")

            import io, openpyxl, csv
            from mainapp.models import Specializare

            nume_fisier = fisier.name.lower()
            try:
                if nume_fisier.endswith('.xlsx') or nume_fisier.endswith('.xls'):
                    wb = openpyxl.load_workbook(io.BytesIO(fisier.read()))
                    ws = wb.active
                    randuri = []
                    for row in ws.iter_rows(min_row=2, values_only=True):
                        randuri.append([str(c).strip() if c is not None else '' for c in row])
                else:
                    continut = fisier.read().decode('utf-8-sig')
                    reader = csv.reader(io.StringIO(continut))
                    next(reader, None)
                    randuri = [rand for rand in reader]
            except Exception:
                messages.error(request, "Eroare la citirea fișierului.")
                return redirect("admin_structura")

            facultati_create = 0
            specializari_create = 0
            grupe_create = 0
            sarite = []

            for i, rand in enumerate(randuri, start=2):
                if not rand or all(c == '' for c in rand):
                    continue

                fac_nume    = rand[0].strip() if len(rand) > 0 else ''
                fac_acronim = rand[1].strip() if len(rand) > 1 else ''
                spec_nume   = rand[2].strip() if len(rand) > 2 else ''
                spec_acronim = rand[3].strip() if len(rand) > 3 else ''
                tip         = rand[4].strip().lower() if len(rand) > 4 else 'licenta'
                durata      = rand[5].strip() if len(rand) > 5 else '3'
                forma       = rand[6].strip().lower() if len(rand) > 6 else 'zi'
                grupa_nume  = rand[7].strip() if len(rand) > 7 else ''
                an_studiu   = rand[8].strip() if len(rand) > 8 else '1'
                capacitate  = rand[9].strip() if len(rand) > 9 else '30'

                if not fac_nume or not fac_acronim:
                    sarite.append(f"Randul {i}: facultate_nume si facultate_acronim sunt obligatorii.")
                    continue

                # Facultate — creaza daca nu exista
                fac, fac_nou = Facultate.objects.get_or_create(
                    universitate=uni,
                    acronim__iexact=fac_acronim,
                    defaults={'nume': fac_nume, 'acronim': fac_acronim, 'activa': True}
                )
                if fac_nou:
                    facultati_create += 1

                if not spec_nume or not spec_acronim:
                    continue

                # Specializare — creaza daca nu exista
                if tip not in ('licenta', 'master', 'doctorat'):
                    tip = 'licenta'
                if forma not in ('zi', 'fr', 'id'):
                    forma = 'zi'

                spec, spec_nou = Specializare.objects.get_or_create(
                    facultate=fac,
                    acronim__iexact=spec_acronim,
                    defaults={
                        'nume': spec_nume,
                        'acronim': spec_acronim,
                        'durata_ani': int(durata) if durata.isdigit() else 3,
                        'tip': tip,
                        'forma': forma,
                        'activa': True
                    }
                )
                if spec_nou:
                    specializari_create += 1

                if not grupa_nume:
                    continue

                # Grupa — creaza daca nu exista
                grupa, grupa_nou = Grupa.objects.get_or_create(
                    specializare=spec,
                    nume__iexact=grupa_nume,
                    defaults={
                        'nume': grupa_nume,
                        'an_studiu': int(an_studiu) if an_studiu.isdigit() else 1,
                        'capacitate_max': int(capacitate) if capacitate.isdigit() else 30,
                        'activa': True
                    }
                )
                if grupa_nou:
                    grupe_create += 1

            if facultati_create or specializari_create or grupe_create:
                messages.success(
                    request,
                    f"Import reusit: {facultati_create} facultati, {specializari_create} specializari, {grupe_create} grupe create."
                )
            for s in sarite:
                messages.warning(request, s)
            if not facultati_create and not specializari_create and not grupe_create and not sarite:
                messages.warning(request, "Nicio intrare noua — toate existau deja.")

            return redirect("admin_structura")


    from mainapp.models import Specializare
    facultati = Facultate.objects.filter(
        universitate=uni
    ).prefetch_related(
        'specializari__grupe'
    ).order_by('acronim')

    specializari_toate = Specializare.objects.filter(
        facultate__universitate=uni, activa=True
    ).order_by('acronim')

    # Statistici
    total_facultati    = facultati.count()
    total_specializari = Specializare.objects.filter(facultate__universitate=uni).count()
    total_grupe        = Grupa.objects.filter(specializare__facultate__universitate=uni).count()

    return render(request, "admin_structura.html", {
        "page_name": "admin_structura",
        "facultati": facultati,
        "specializari_toate": specializari_toate,
        "total_facultati": total_facultati,
        "total_specializari": total_specializari,
        "total_grupe": total_grupe,
    })

def admin_rapoarte(request):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return redirect("login")

    uni = request.user.universitate

    # Filtre
    facultate_id = request.GET.get("facultate", "")
    grupa_id     = request.GET.get("grupa", "")

    # Progres per curs
    cursuri = Curs.objects.filter(universitate=uni, activ=True).select_related(
        "profesor", "facultate"
    ).prefetch_related("lectii", "grupe__grupa")

    if facultate_id:
        cursuri = cursuri.filter(facultate__id=facultate_id)

    raport_cursuri = []
    for curs in cursuri:
        total_lectii = curs.lectii.count()
        studenti = CustomUser.objects.filter(
            grupa__cursuri__curs=curs, role="student", activ=True
        ).distinct()
        if grupa_id:
            studenti = studenti.filter(grupa__id=grupa_id)
        nr_studenti = studenti.count()

        if total_lectii > 0 and nr_studenti > 0:
            completate = Progres.objects.filter(
                lectie__curs=curs, completat=True,
                student__in=studenti
            ).count()
            progres_mediu = int((completate / (total_lectii * nr_studenti)) * 100)
        else:
            progres_mediu = 0

        raport_cursuri.append({
            "curs": curs,
            "nr_studenti": nr_studenti,
            "total_lectii": total_lectii,
            "progres_mediu": progres_mediu,
        })

    raport_cursuri.sort(key=lambda x: x["progres_mediu"], reverse=True)

    # Activitate recenta
    from django.utils import timezone
    from datetime import timedelta
    acum = timezone.now()
    activi_7zile = Progres.objects.filter(
        lectie__curs__universitate=uni,
        completat=True,
        completat_la__gte=acum - timedelta(days=7)
    ).values("student").distinct().count()

    activi_30zile = Progres.objects.filter(
        lectie__curs__universitate=uni,
        completat=True,
        completat_la__gte=acum - timedelta(days=30)
    ).values("student").distinct().count()

    total_completari = Progres.objects.filter(
        lectie__curs__universitate=uni, completat=True
    ).count()

    studenti_activi = CustomUser.objects.filter(
        universitate=uni, role="student", activ=True
    ).count()

    facultati = Facultate.objects.filter(universitate=uni, activa=True)
    grupe     = Grupa.objects.filter(
        specializare__facultate__universitate=uni, activa=True
    ).select_related("specializare__facultate")

    return render(request, "admin_rapoarte.html", {
        "page_name": "admin_rapoarte",
        "raport_cursuri": raport_cursuri,
        "activi_7zile": activi_7zile,
        "activi_30zile": activi_30zile,
        "total_completari": total_completari,
        "studenti_activi": studenti_activi,
        "facultati": facultati,
        "grupe": grupe,
        "filtru_facultate": facultate_id,
        "filtru_grupa": grupa_id,
    })

@login_required
def sterge_test_profesor(request, test_id):
    if request.user.role != 'professor':
        return redirect('dashboard')
    from .models import TestProfesor
    test = get_object_or_404(TestProfesor, id=test_id, profesor=request.user)
    test.fisier.delete()
    test.delete()
    return redirect('profesor_dashboard')

def marcheaza_anunt_citit(request, curs_id, anunt_id):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    from mainapp.models import AnuntCitit
    curs = get_curs_student_or_404(request.user, curs_id)
    anunt = get_object_or_404(Anunt, id=anunt_id, curs=curs)
    AnuntCitit.objects.get_or_create(student=request.user, anunt=anunt)
    return JsonResponse({"ok": True})

@require_POST
def intrebare_adauga(request):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    data = json.loads(request.body)
    lectie_id = data.get("lectie_id")
    text = data.get("text", "").strip()
    if not text or not lectie_id:
        return JsonResponse({"error": "Date incomplete"}, status=400)
    lectie_obj = get_object_or_404(
        Lectie,
        id=lectie_id,
        curs__universitate_id=request.user.universitate_id,
        curs__grupe__grupa_id=request.user.grupa_id,
    )
    
    material_id = data.get("material_id")
    material_obj = None
    if material_id:
        from mainapp.models import Material
        try:
            material_obj = Material.objects.get(id=material_id, lectie=lectie_obj)
        except Material.DoesNotExist:
            pass

    intrebare = Intrebare.objects.create(
        student=request.user,
        lectie=lectie_obj,
        material=material_obj,
        text=text,
    )

    if intrebare.lectie.curs.profesor:
        _creeaza_notificare(
            intrebare.lectie.curs.profesor,
            "intrebare_noua",
            "Întrebare nouă de la student",
            f"{request.user.get_full_name() or request.user.email}: {text[:100]}",
            f"/profesor/curs/{intrebare.lectie.curs.id}/?tab=intrebari",
        )
    
    return JsonResponse({"ok": True, "id": intrebare.id})

def intrebari_curs(request, curs_id):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    curs = get_object_or_404(Curs, id=curs_id)
    intrebari = Intrebare.objects.filter(
        student=request.user, lectie__curs=curs
    ).prefetch_related("raspunsuri").order_by("-creat_la")
    data = []
    for i in intrebari:
        data.append({
            "id": i.id,
            "text": i.text,
            "lectie": i.lectie.titlu,
            "creat_la": i.creat_la.strftime("%d %b %Y, %H:%M"),
            "rezolvata": i.rezolvata,
            "raspunsuri": [{"text": r.text, "profesor": r.profesor.get_full_name(), "creat_la": r.creat_la.strftime("%d %b %Y, %H:%M")} for r in i.raspunsuri.all()],
        })
    return JsonResponse({"intrebari": data})

def intrebari_profesor(request):
    if not request.user.is_authenticated or request.user.role != "professor":
        return redirect("login")
    
    cursuri = Curs.objects.filter(profesor=request.user)
    intrebari = Intrebare.objects.filter(
        lectie__curs__in=cursuri
    ).select_related("student", "lectie", "lectie__curs", "material").prefetch_related("raspunsuri").order_by("-creat_la")
    
    return render(request, "profesor_dashboard.html", {
        "page_name": "profesor_dashboard",
        "cursuri": cursuri.prefetch_related("lectii", "lectii__materiale", "anunturi"),
        "intrebari": intrebari,
    })


@require_POST
def intrebare_raspunde(request, intrebare_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    data = json.loads(request.body)
    text = data.get("text", "").strip()
    if not text:
        return JsonResponse({"error": "Text gol"}, status=400)
    intrebare = get_object_or_404(Intrebare, id=intrebare_id)
    raspuns = RaspunsIntrebare.objects.create(
        intrebare=intrebare,
        profesor=request.user,
        text=text,
    )
    intrebare.rezolvata = True
    intrebare.save()
    Notificare.objects.create(
        utilizator=intrebare.student,
        tip="raspuns_intrebare",
        titlu="Răspuns la întrebarea ta",
        mesaj=f"Prof. {request.user.get_full_name()} a răspuns: {text[:100]}",
        link=f"/curs/{intrebare.lectie.curs.id}/"
    )
    return JsonResponse({"ok": True, "id": raspuns.id})

@require_POST
def notificare_citita(request, notificare_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Neautorizat"}, status=403)
    notif = get_object_or_404(Notificare, id=notificare_id, utilizator=request.user)
    notif.citita = True
    notif.save()
    return JsonResponse({"ok": True})


@require_POST
def notificari_toate_citite(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Neautorizat"}, status=403)
    Notificare.objects.filter(utilizator=request.user, citita=False).update(citita=True)
    return JsonResponse({"ok": True})

def profesor_home(request):
    if not request.user.is_authenticated or request.user.role != "professor":
        return redirect("login")
    from .models import TestProfesor
    from django.utils import timezone
    from datetime import timedelta

    cursuri_qs = Curs.objects.filter(profesor=request.user)
    cursuri = []
    total_studenti = 0
    total_progres = 0
    intrebari_noi_total = 0

    for curs in cursuri_qs:
        studenti = CustomUser.objects.filter(grupa__cursuri__curs=curs, role="student", activ=True).distinct()
        nr_studenti = studenti.count()
        total_studenti += nr_studenti
        total_lectii = curs.lectii.count()
        if total_lectii > 0 and nr_studenti > 0:
            completate_total = Progres.objects.filter(lectie__curs=curs, completat=True).count()
            progres_curs = int((completate_total / (total_lectii * nr_studenti)) * 100)
        else:
            progres_curs = 0
        total_progres += progres_curs
        intrebari_noi = Intrebare.objects.filter(lectie__curs=curs, rezolvata=False).count()
        intrebari_noi_total += intrebari_noi
        curs.nr_studenti = nr_studenti
        curs.progres_mediu = progres_curs
        curs.intrebari_noi_count = intrebari_noi
        cursuri.append(curs)

    progres_mediu_global = int(total_progres / len(cursuri)) if cursuri else 0

    intrebari_recente = Intrebare.objects.filter(
        lectie__curs__profesor=request.user, rezolvata=False
    ).select_related("student", "lectie", "lectie__curs").order_by("-creat_la")[:5]

    predari_recente = Submisie.objects.filter(
        assignment__curs__profesor=request.user,
        nota__isnull=True
    ).select_related("student", "assignment", "assignment__curs").order_by("-trimis_la")[:5]
    predari_count = Submisie.objects.filter(
        assignment__curs__profesor=request.user,
        nota__isnull=True
    ).count()

    return render(request, "profesor_home.html", {
        "page_name": "profesor_home",
        "cursuri": cursuri,
        "total_studenti": total_studenti,
        "progres_mediu_global": progres_mediu_global,
        "intrebari_noi_total": intrebari_noi_total,
        "predari_count": predari_count,
        "intrebari_recente": intrebari_recente,
        "predari_recente": predari_recente,
    })

def profesor_dashboard(request):
    if not request.user.is_authenticated or request.user.role != "professor":
        return redirect("login")
    from .models import TestProfesor
    from django.utils import timezone
    from datetime import timedelta

    cursuri_qs = Curs.objects.filter(profesor=request.user).prefetch_related("lectii", "lectii__materiale", "anunturi")
    
    cursuri = []
    total_studenti = 0
    total_progres = 0
    intrebari_noi_total = 0

    for curs in cursuri_qs:
        studenti = CustomUser.objects.filter(grupa__cursuri__curs=curs, role="student", activ=True).distinct()
        nr_studenti = studenti.count()
        total_studenti += nr_studenti

        total_lectii = curs.lectii.count()
        if total_lectii > 0 and nr_studenti > 0:
            completate_total = Progres.objects.filter(lectie__curs=curs, completat=True).count()
            progres_curs = int((completate_total / (total_lectii * nr_studenti)) * 100)
        else:
            progres_curs = 0
        total_progres += progres_curs

        intrebari_noi = Intrebare.objects.filter(lectie__curs=curs, rezolvata=False).count()
        intrebari_noi_total += intrebari_noi

        curs.nr_studenti = nr_studenti
        curs.progres_mediu = progres_curs
        curs.intrebari_noi_count = intrebari_noi
        cursuri.append(curs)

    progres_mediu_global = int(total_progres / len(cursuri)) if cursuri else 0

    intrebari_recente = Intrebare.objects.filter(
        lectie__curs__in=[c for c in cursuri], rezolvata=False
    ).select_related("student", "lectie", "lectie__curs", "material").order_by("-creat_la")[:5]

    predari_recente = Submisie.objects.filter(
        assignment__curs__in=[c for c in cursuri],
        nota__isnull=True
    ).select_related("student", "assignment", "assignment__curs").order_by("-trimis_la")[:5]
    predari_count = Submisie.objects.filter(
        assignment__curs__in=[c for c in cursuri],
        nota__isnull=True
    ).count()

    azi = timezone.now().date()
    activitate = []
    zile_ro = ["Lun", "Mar", "Mie", "Joi", "Vin", "Sâm", "Dum"]
    for i in range(6, -1, -1):
        zi = azi - timedelta(days=i)
        count = Progres.objects.filter(
            lectie__curs__in=[c for c in cursuri],
            ultima_accesare__date=zi
        ).count()
        activitate.append({"zi": zile_ro[zi.weekday()], "count": count})

    max_activitate = max((a["count"] for a in activitate), default=1) or 1

    return render(request, "profesor_dashboard.html", {
        "page_name": "profesor_dashboard",
        "cursuri": cursuri,
        "total_studenti": total_studenti,
        "progres_mediu_global": progres_mediu_global,
        "intrebari_noi_total": intrebari_noi_total,
        "predari_count": predari_count,
        "intrebari_recente": intrebari_recente,
        "predari_recente": predari_recente,
        "activitate": activitate,
        "max_activitate": max_activitate,
    })

def anunt_creeaza(request, curs_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return redirect("login")
    curs = get_object_or_404(Curs, id=curs_id, profesor=request.user)
    if request.method == "POST":
        titlu = request.POST.get("titlu", "").strip()
        text = request.POST.get("text", "").strip()
        if titlu and text:
            Anunt.objects.create(curs=curs, profesor=request.user, titlu=titlu, text=text)
            studenti = CustomUser.objects.filter(
                grupa__cursuri__curs=curs, role="student", activ=True
            )
            for student in studenti:
                Notificare.objects.create(
                    utilizator=student,
                    tip="anunt_nou",
                    titlu=f"Anunț nou: {titlu}",
                    mesaj=text[:100],
                    link=f"/curs/{curs.id}/"
                )
            messages.success(request, "Anunț publicat!")
        else:
            messages.error(request, "Completează titlul și textul.")
    from django.urls import reverse
    return redirect(reverse("profesor_curs_detail", args=[curs.id]) + "#anunturi")

def anunt_sterge(request, anunt_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return redirect("login")
    anunt = get_object_or_404(Anunt, id=anunt_id, profesor=request.user)
    anunt.delete()
    messages.success(request, "Anunț șters.")
    return redirect("profesor_dashboard")

def assignment_creeaza(request, curs_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return redirect("login")
    curs = get_object_or_404(Curs, id=curs_id, profesor=request.user)
    if request.method == "POST":
        titlu = request.POST.get("titlu", "").strip()
        descriere = request.POST.get("descriere", "").strip()
        deadline_str = request.POST.get("deadline", "").strip()
        fisier = request.FILES.get("fisier")
        if titlu:
            from datetime import datetime
            deadline = None
            if deadline_str:
                try:
                    deadline = datetime.strptime(deadline_str, "%Y-%m-%dT%H:%M")
                except ValueError:
                    pass
            assignment = Assignment.objects.create(
                curs=curs,
                profesor=request.user,
                titlu=titlu,
                descriere=descriere,
                deadline=deadline,
                fisier=fisier,
            )
            _notifica_studenti_curs(
                curs,
                "assignment_nou",
                f"Assignment nou: {titlu}",
                f"{curs.titlu} — {descriere[:80] if descriere else 'Ai o temă nouă de parcurs.'}",
                f"/curs/{curs.id}/#assignments",
            )
            messages.success(request, "Assignment publicat și notificări trimise studenților.")
        else:
            messages.error(request, "Titlul este obligatoriu.")

    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)

    return redirect("profesor_dashboard")


def assignment_sterge(request, assignment_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return redirect("login")
    assignment = get_object_or_404(Assignment, id=assignment_id, profesor=request.user)
    assignment.delete()
    messages.success(request, "Assignment șters.")
    return redirect("profesor_dashboard")

import threading

def format_vtt_time(ms):
    seconds = ms / 1000
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms_part = int(ms % 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms_part:03d}"

def genereaza_subtitrare_background(material_id, cale_fisier):
    try:
        import assemblyai as aai
        from django.conf import settings
        from mainapp.models import Material
        from django.core.files.base import ContentFile
        aai.settings.api_key = settings.ASSEMBLYAI_API_KEY
        config = aai.TranscriptionConfig(speech_models=["universal-2"])   
        transcriber = aai.Transcriber()
        transcript = transcriber.transcribe(cale_fisier, config=config)
        if transcript.error:
            return
        vtt_content = transcript.export_subtitles_vtt()
        material = Material.objects.get(id=material_id)
        if transcript.text:
            material.transcriere_text = transcript.text
        vtt_filename = f"subtitrare_{material_id}.vtt"
        material.fisier_subtitrare.save(
            vtt_filename,
            ContentFile(vtt_content.encode('utf-8')),
            save=False
        )
        material.este_accesibilizat = True
        material.save(update_fields=["transcriere_text", "fisier_subtitrare", "este_accesibilizat"])
    except Exception as e:
        print(f"[AssemblyAI ERROR] {e}")

def genereaza_subtitrare_youtube_background(material_id, youtube_url):
    try:
        import yt_dlp
        import tempfile
        import os
        import re
        from mainapp.models import Material
        from django.core.files.base import ContentFile

        with tempfile.TemporaryDirectory() as tmpdir:
            ydl_opts = {
                'writeautomaticsub': True,
                'writesubtitles': True,
                'subtitleslangs': ['ro', 'en'],
                'subtitlesformat': 'vtt',
                'skip_download': True,
                'outtmpl': os.path.join(tmpdir, 'sub'),
                'quiet': True,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([youtube_url])

            subtitle_text = None
            vtt_content = None

            for fname in os.listdir(tmpdir):
                if fname.endswith('.vtt'):
                    with open(os.path.join(tmpdir, fname), 'r', encoding='utf-8') as f:
                        vtt_content = f.read()
                    lines = []
                    vazute = set()
                    for line in vtt_content.split('\n'):
                        line = line.strip()
                        if line and 'WEBVTT' not in line and '-->' not in line and not line.isdigit():
                            line = re.sub(r'<[^>]+>', '', line)
                            if line and line not in vazute:
                                lines.append(line)
                                vazute.add(line)
                    subtitle_text = ' '.join(lines)
                    break

            if not subtitle_text:
                ydl_audio_opts = {
                    'format': 'bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio/best',
                    'outtmpl': os.path.join(tmpdir, 'audio.%(ext)s'),
                    'quiet': True,
                    'noplaylist': True,
                }
                with yt_dlp.YoutubeDL(ydl_audio_opts) as ydl:
                    ydl.download([youtube_url])
                for fname in os.listdir(tmpdir):
                    if fname.startswith('audio.'):
                        import assemblyai as aai
                        from django.conf import settings
                        aai.settings.api_key = settings.ASSEMBLYAI_API_KEY
                        config = aai.TranscriptionConfig(speech_models=["universal-2"])
                        transcriber = aai.Transcriber()
                        transcript = transcriber.transcribe(os.path.join(tmpdir, fname), config=config)
                        if not transcript.error and transcript.text:
                            subtitle_text = transcript.text
                            vtt_content = transcript.export_subtitles_vtt()
                        break

            if subtitle_text:
                material = Material.objects.get(id=material_id)
                material.transcriere_text = subtitle_text[:50000]
                material.este_accesibilizat = True
                if vtt_content:
                    vtt_filename = f"subtitrare_yt_{material_id}.vtt"
                    material.fisier_subtitrare.save(
                        vtt_filename,
                        ContentFile(vtt_content.encode('utf-8')),
                        save=False
                    )
                material.save()

    except Exception as e:
        print(f"[YouTube Subtitrare ERROR] {e}")

def _normalizeaza_text_extras(text):
    """Curăță textul extras fără să-l scurteze artificial."""
    import re

    if not text:
        return ""

    text = str(text).replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _format_cell_excel(value):
    if value is None:
        return ""
    if hasattr(value, "strftime"):
        try:
            return value.strftime("%d.%m.%Y %H:%M") if getattr(value, "hour", 0) or getattr(value, "minute", 0) else value.strftime("%d.%m.%Y")
        except Exception:
            return str(value)
    return str(value).strip()


def extrage_text_pdf(cale_fisier):
    """Extrage tot textul disponibil din PDF, pagină cu pagină."""
    import fitz

    pagini = []
    with fitz.open(cale_fisier) as doc:
        for index, pagina in enumerate(doc, start=1):
            text = pagina.get_text("text") or ""
            text = text.strip()
            if text:
                pagini.append(f"Pagina {index}\n{text}")
    return _normalizeaza_text_extras("\n\n".join(pagini))


def extrage_text_docx(cale_fisier):
    """Extrage textul din paragrafe și tabele Word."""
    from docx import Document as DocxDocument

    doc = DocxDocument(cale_fisier)
    bucati = []

    for p in doc.paragraphs:
        text = p.text.strip()
        if text:
            bucati.append(text)

    for table_index, table in enumerate(doc.tables, start=1):
        randuri = []
        for row in table.rows:
            valori = []
            for cell in row.cells:
                cell_text = _normalizeaza_text_extras(cell.text).replace("\n", " ")
                valori.append(cell_text)
            while valori and not valori[-1]:
                valori.pop()
            if any(valori):
                randuri.append(" | ".join(valori))
        if randuri:
            bucati.append(f"Tabel {table_index}\n" + "\n".join(randuri))

    return _normalizeaza_text_extras("\n\n".join(bucati))


def extrage_text_pptx(cale_fisier):
    """Extrage textul dintr-un fișier PowerPoint .pptx, slide cu slide."""
    import re
    import zipfile
    import xml.etree.ElementTree as ET

    def slide_key(name):
        match = re.search(r"slide(\d+)\.xml$", name)
        return int(match.group(1)) if match else 0

    texte_slideuri = []

    with zipfile.ZipFile(cale_fisier) as arhiva:
        slide_names = sorted(
            [
                n for n in arhiva.namelist()
                if n.startswith("ppt/slides/slide") and n.endswith(".xml")
            ],
            key=slide_key,
        )

        ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}

        for index, slide_name in enumerate(slide_names, start=1):
            try:
                root = ET.fromstring(arhiva.read(slide_name))
            except Exception:
                continue

            bucati = []
            for node in root.findall(".//a:t", ns):
                if node.text and node.text.strip():
                    bucati.append(node.text.strip())

            if bucati:
                texte_slideuri.append(f"Slide {index}\n" + "\n".join(bucati))

    return _normalizeaza_text_extras("\n\n".join(texte_slideuri))


def extrage_text_xlsx(cale_fisier):
    """Extrage conținutul text din toate foile Excel, fără să se oprească la primele rânduri."""
    import openpyxl

    wb = openpyxl.load_workbook(cale_fisier, read_only=True, data_only=True)
    bucati = []

    for ws in wb.worksheets:
        randuri = []
        for row in ws.iter_rows(values_only=True):
            valori = [_format_cell_excel(v) for v in row]
            while valori and not valori[-1]:
                valori.pop()
            if any(valori):
                randuri.append(" | ".join(valori))
        if randuri:
            bucati.append(f"Foaie: {ws.title}\n" + "\n".join(randuri))

    try:
        wb.close()
    except Exception:
        pass

    return _normalizeaza_text_extras("\n\n".join(bucati))


def extrage_text_material(cale_fisier, tip_fisier):
    """Extrage transcrierea completă pentru materialele încărcate în platformă."""
    tip = (tip_fisier or "").lower().strip()
    cale = str(cale_fisier)

    if tip == "pdf" or cale.lower().endswith(".pdf"):
        return extrage_text_pdf(cale)
    if tip == "docx" or cale.lower().endswith(".docx"):
        return extrage_text_docx(cale)
    if tip == "pptx" or cale.lower().endswith(".pptx"):
        return extrage_text_pptx(cale)
    if tip == "xlsx" or cale.lower().endswith(".xlsx"):
        return extrage_text_xlsx(cale)

    return ""

def upload_material(request, curs_id, lectie_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return redirect("login")

    from mainapp.models import Material

    curs = get_object_or_404(Curs, id=curs_id, profesor=request.user)
    lectie_obj = get_object_or_404(Lectie, id=lectie_id, curs=curs)

    if request.method == "POST":
        titlu = request.POST.get("titlu", "").strip()
        descriere = request.POST.get("descriere", "").strip()
        tip_fisier = request.POST.get("tip_fisier", "pdf")
        fisier = request.FILES.get("fisier")

        url_youtube = request.POST.get("url_youtube", "").strip()

        if tip_fisier == "youtube":
            if not titlu or not url_youtube:
                messages.error(request, "Titlul și link-ul YouTube sunt obligatorii.")
            else:
                material = Material.objects.create(
                    lectie=lectie_obj, titlu=titlu, descriere=descriere,
                    tip_fisier="youtube", url_youtube=url_youtube,
                    incarcat_de=request.user,
                )
                thread = threading.Thread(
                    target=genereaza_subtitrare_youtube_background,
                    args=(material.id, url_youtube),
                    daemon=True
                )
                thread.start()
                _notifica_studenti_curs(
                    curs,
                    "material_nou",
                    f"Material nou în {lectie_obj.titlu}",
                    f"Profesorul a adăugat videoclipul '{titlu}' la lecția '{lectie_obj.titlu}'.",
                    f"/curs/{curs.id}/lectie/{lectie_obj.id}/",
                )
                messages.success(request, "Material YouTube încărcat și notificări trimise studenților.")
        elif not titlu or not fisier:
            messages.error(request, "Titlul și fișierul sunt obligatorii.")
        else:
            material = Material.objects.create(
                lectie=lectie_obj, titlu=titlu, descriere=descriere,
                tip_fisier=tip_fisier, fisier=fisier, marime=fisier.size,
                incarcat_de=request.user,
            )
            try:
                cale_fisier = material.fisier.path
                text_extras = extrage_text_material(cale_fisier, tip_fisier)

                if text_extras.strip():
                    material.transcriere_text = text_extras
                    material.este_accesibilizat = True
                    material.save(update_fields=["transcriere_text", "este_accesibilizat"])
            except Exception as e:
                print(f"[TRANSCRIERE MATERIAL ERROR] {e}")
            if tip_fisier == "video":
                thread = threading.Thread(
                    target=genereaza_subtitrare_background,
                    args=(material.id, material.fisier.path),
                    daemon=True
                )
                thread.start()
            _notifica_studenti_curs(
                curs,
                "material_nou",
                f"Material nou în {lectie_obj.titlu}",
                f"Profesorul a adăugat materialul '{titlu}' la lecția '{lectie_obj.titlu}'.",
                f"/curs/{curs.id}/lectie/{lectie_obj.id}/",
            )
            messages.success(request, "Material încărcat și notificări trimise studenților.")

    materiale = lectie_obj.materiale.all().order_by("ordine")
    return render(request, "upload_material.html", {
        "page_name": "profesor_dashboard",
        "curs": curs,
        "lectie": lectie_obj,
        "materiale": materiale,
    })

# ===== HIGHLIGHT & NOTITE =====

from mainapp.models import Highlight, Notita
from mainapp.models import Material

@require_POST
def salveaza_highlight(request):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    data = json.loads(request.body)
    lectie_id = data.get("lectie_id")
    text = data.get("text_selectat", "").strip()
    culoare = data.get("culoare", "galben")
    context_inainte = data.get("context_inainte", "")[:60]
    context_dupa = data.get("context_dupa", "")[:60]
    sursa = data.get("sursa", "lectie")

    if not text or not lectie_id:
        return JsonResponse({"error": "Date incomplete"}, status=400)

    lectie_obj = get_object_or_404(
        Lectie,
        id=lectie_id,
        curs__universitate_id=request.user.universitate_id,
        curs__grupe__grupa_id=request.user.grupa_id,
    )
    h = Highlight.objects.create(
        student=request.user,
        lectie=lectie_obj,
        text_selectat=text,
        context_inainte=context_inainte,
        context_dupa=context_dupa,
        culoare=culoare,
        sursa=sursa,
    )
    return JsonResponse({"id": h.id, "culoare": h.culoare})


@require_POST
def sterge_highlight(request):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    data = json.loads(request.body)
    h_id = data.get("id")
    try:
        h = Highlight.objects.get(id=h_id, student=request.user)
        h.delete()
        return JsonResponse({"ok": True})
    except Highlight.DoesNotExist:
        return JsonResponse({"error": "Nu există"}, status=404)


def get_highlights(request, lectie_id):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    lectie_obj = get_object_or_404(
        Lectie,
        id=lectie_id,
        curs__universitate_id=request.user.universitate_id,
        curs__grupe__grupa_id=request.user.grupa_id,
    )
    highlights = Highlight.objects.filter(student=request.user, lectie=lectie_obj).order_by("creat_la")
    data = [{
        "id": h.id,
        "text_selectat": h.text_selectat,
        "context_inainte": h.context_inainte,
        "context_dupa": h.context_dupa,
        "culoare": h.culoare,
        "sursa": h.sursa,
        "notite": [{"id": n.id, "text": n.text} for n in h.notite.all()],
    } for h in highlights]
    notite_libere = Notita.objects.filter(
        student=request.user, lectie=lectie_obj, highlight__isnull=True
    ).order_by("creat_la")
    return JsonResponse({
        "highlights": data,
        "notite_libere": [{"id": n.id, "text": n.text} for n in notite_libere],
    })


@require_POST
def salveaza_notita(request):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    data = json.loads(request.body)
    lectie_id = data.get("lectie_id")
    text = data.get("text", "").strip()
    highlight_id = data.get("highlight_id")
    notita_id = data.get("notita_id")

    if not text or not lectie_id:
        return JsonResponse({"error": "Date incomplete"}, status=400)

    lectie_obj = get_object_or_404(
        Lectie,
        id=lectie_id,
        curs__universitate_id=request.user.universitate_id,
        curs__grupe__grupa_id=request.user.grupa_id,
    )

    if notita_id:
        try:
            n = Notita.objects.get(id=notita_id, student=request.user)
            n.text = text
            n.save()
            return JsonResponse({"id": n.id})
        except Notita.DoesNotExist:
            pass

    highlight_obj = None
    if highlight_id:
        try:
            highlight_obj = Highlight.objects.get(id=highlight_id, student=request.user)
        except Highlight.DoesNotExist:
            pass

    n = Notita.objects.create(
        student=request.user,
        lectie=lectie_obj,
        highlight=highlight_obj,
        text=text,
    )
    return JsonResponse({"id": n.id})


@require_POST
def sterge_notita(request):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    data = json.loads(request.body)
    n_id = data.get("id")
    try:
        n = Notita.objects.get(id=n_id, student=request.user)
        n.delete()
        return JsonResponse({"ok": True})
    except Notita.DoesNotExist:
        return JsonResponse({"error": "Nu există"}, status=404)
    
@require_POST
def submisie_preda(request, assignment_id):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    assignment = get_object_or_404(
        Assignment,
        id=assignment_id,
        curs__universitate_id=request.user.universitate_id,
        curs__grupe__grupa_id=request.user.grupa_id,
    )
    fisier = request.FILES.get("fisier")
    comentariu = request.POST.get("comentariu", "").strip()
    if not fisier:
        return JsonResponse({"error": "Fișierul lipsește."}, status=400)
    from django.utils import timezone
    if assignment.deadline and assignment.deadline < timezone.now():
        return JsonResponse({"error": "Deadline-ul a trecut."}, status=400)
    submisie_existenta = Submisie.objects.filter(assignment=assignment, student=request.user).first()
    if submisie_existenta and submisie_existenta.nota is not None:
        return JsonResponse({"error": "Ai fost deja evaluat."}, status=400)
    submisie, creat = Submisie.objects.update_or_create(
        assignment=assignment, student=request.user,
        defaults={"fisier": fisier, "comentariu": comentariu}
    )

    if assignment.profesor:
        _creeaza_notificare(
            assignment.profesor,
            "assignment_predat",
            f"{request.user.get_full_name() or request.user.email} a predat: {assignment.titlu}",
            f"Curs: {assignment.curs.titlu}. {'Predare nouă' if creat else 'Predare actualizată'}.",
            f"/profesor/assignment/{assignment.id}/",
        )

    return JsonResponse({"ok": True, "creat": creat})

def test_ai_config(request, curs_id):
    if not request.user.is_authenticated or request.user.role != "student":
        return redirect("login")
    curs = get_curs_student_or_404(request.user, curs_id)
    return redirect("curs_detail", curs_id=curs_id)


@require_POST
def test_ai_genereaza(request, curs_id):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)

    curs = get_curs_student_or_404(request.user, curs_id)
    data = json.loads(request.body)

    material_ids = data.get("material_ids", [])
    nr_intrebari = int(data.get("nr_intrebari", 10))
    dificultate = data.get("dificultate", "mediu")
    tipuri_selectate = data.get("tipuri_selectate", ["grila", "adevaratfals", "completare", "deschisa"])

    # Adună conținutul din materialele selectate
    materiale = Material.objects.filter(id__in=material_ids, lectie__curs=curs)
    continut = ""
    for m in materiale:
        if m.transcriere_text:
            continut += f"\n\n--- {m.titlu} ---\n{m.transcriere_text}"

    if not continut.strip():
        return JsonResponse({
            "error": "Materialele selectate nu au conținut text. Adaugă transcriere_text în admin."
        }, status=400)

    profil = request.user.profil_accesibilitate or []
    note = request.user.note_accesibilitate or ""

    from mainapp.test_ai import genereaza_test
    try:
        intrebari = genereaza_test(
            continut=continut,
            nr_intrebari=nr_intrebari,
            dificultate=dificultate,
            profil=profil,
            note=note,
            tipuri_selectate=tipuri_selectate,
        )
        return JsonResponse({"intrebari": intrebari})
    except Exception as e:
        return JsonResponse({"error": f"Eroare la generare: {str(e)}"}, status=500)

from mainapp.models import RezultatTest


@require_POST
def toggle_favorit(request):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    try:
        data = json.loads(request.body)
        curs = get_curs_student_or_404(request.user, data.get("curs_id"))
        from mainapp.models import CursFavorit
        fav, creat = CursFavorit.objects.get_or_create(student=request.user, curs=curs)
        if not creat:
            fav.delete()
            return JsonResponse({"favorit": False})
        return JsonResponse({"favorit": True})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@require_POST
def salveaza_rezultat_test(request):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"error": "Neautorizat"}, status=403)
    try:
        data = json.loads(request.body)
        curs_id = data.get("curs_id")
        curs = get_curs_student_or_404(request.user, curs_id)
        RezultatTest.objects.create(
            student=request.user,
            curs=curs,
            scor=int(data.get("scor", 0)),
            total_intrebari=int(data.get("total", 0)),
            corecte=int(data.get("corecte", 0)),
            dificultate=data.get("dificultate", "mediu"),
        )
        return JsonResponse({"ok": True})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@login_required
def profesor_curs_detail(request, curs_id):
    if request.user.role != 'professor':
        return redirect('dashboard')

    curs = get_object_or_404(Curs, id=curs_id, profesor=request.user)
    lectii = curs.lectii.prefetch_related('materiale').all()
    assignments = list(curs.assignments.prefetch_related('submisii').all())
    for assignment in assignments:
        submisii_assignment = list(assignment.submisii.all())
        assignment.nr_predari = len(submisii_assignment)
        assignment.nr_de_evaluat = len([s for s in submisii_assignment if s.nota is None])

    from mainapp.models import Test as TestQuiz, AnuntCitit

    teste = list(
        TestQuiz.objects.filter(curs=curs, profesor=request.user)
        .prefetch_related("intrebari")
        .order_by("-creat_la")
    )
    for test in teste:
        test.nr_raspunsuri = test.rezultate.count()
        test.nr_de_notat = test.rezultate.filter(nota__isnull=True).count()

    intrebari = Intrebare.objects.filter(
        lectie__curs=curs
    ).select_related('student', 'lectie').prefetch_related('raspunsuri').order_by('-creat_la')

    grupe_curs = CursGrupa.objects.filter(curs=curs).values_list('grupa', flat=True)
    studenti_curs = CustomUser.objects.filter(
        grupa__in=grupe_curs,
        role='student',
        activ=True
    ).distinct()

    nr_studenti = studenti_curs.count()

    studenti_curs_list = list(studenti_curs)
    anunturi = list(curs.anunturi.all())
    for anunt in anunturi:
        vazut_ids = set(AnuntCitit.objects.filter(anunt=anunt).values_list('student_id', flat=True))
        anunt.nr_vazut = len(vazut_ids)
        anunt.studenti_vazut = [s for s in studenti_curs_list if s.id in vazut_ids]
        anunt.studenti_nevazut = [s for s in studenti_curs_list if s.id not in vazut_ids]

    progres_per_lectie = []
    for lectie in lectii:
        completate = Progres.objects.filter(
            lectie=lectie,
            completat=True
        ).count()
        progres_per_lectie.append({
            'lectie': lectie,
            'completate': completate,
            'total': nr_studenti,
            'procent': int((completate / nr_studenti) * 100) if nr_studenti > 0 else 0
        })

    progres_mediu = int(
        sum(p['procent'] for p in progres_per_lectie) / len(progres_per_lectie)
    ) if progres_per_lectie else 0

    predari_de_revizuit = Submisie.objects.filter(
        assignment__curs=curs,
        nota__isnull=True
    ).count()
    intrebari_noi = intrebari.filter(rezolvata=False).count()

    activitate_recenta = Progres.objects.filter(
        lectie__curs=curs
    ).select_related('student', 'lectie').order_by('-ultima_accesare')[:20]

    topicuri_forum = TopicForum.objects.filter(curs=curs).select_related(
        "autor"
    ).annotate(
        nr_raspunsuri=models.Count("raspunsuri")
    ).order_by("-creata_la")[:5]

    topicuri_forum_total = TopicForum.objects.filter(curs=curs).count()

    return render(request, 'profesor_curs_detail.html', {
        'page_name': 'profesor_dashboard',
        'curs': curs,
        'lectii': lectii,
        'progres_per_lectie': progres_per_lectie,
        'progres_mediu': progres_mediu,
        'nr_studenti': nr_studenti,
        'studenti_curs': studenti_curs,
        'assignments': assignments,
        'teste': teste,
        'anunturi': anunturi,
        'intrebari': intrebari,
        'intrebari_noi': intrebari_noi,
        'predari_de_revizuit': predari_de_revizuit,
        'activitate_recenta': activitate_recenta,
        'topicuri_forum': topicuri_forum,
        'topicuri_forum_total': topicuri_forum_total,
    })


def mesagerie(request):
    if not request.user.is_authenticated:
        return redirect("login")

    from django.db.models import Q, Max, Count, Subquery, OuterRef

    # Toate conversatiile utilizatorului
    conversatii = Conversatie.objects.filter(
        Q(initiator=request.user) | Q(destinatar=request.user)
    ).prefetch_related("mesaje").order_by("-actualizata_la")

    # Adauga info extra per conversatie
    conversatii_list = []
    for conv in conversatii:
        other = conv.get_other_user(request.user)
        ultimul_mesaj = conv.mesaje.last()
        necitite = conv.mesaje.filter(citit=False).exclude(expeditor=request.user).count()
        conversatii_list.append({
            "conv": conv,
            "other": other,
            "ultimul_mesaj": ultimul_mesaj,
            "necitite": necitite,
        })

    # Cautare utilizatori
    cautare = request.GET.get("q", "").strip()
    rezultate_cautare = []
    if cautare and len(cautare) >= 2:
        from django.db.models import Q as QQ
        utilizatori = CustomUser.objects.filter(
            universitate=request.user.universitate,
            activ=True
        ).exclude(id=request.user.id).filter(
            QQ(first_name__icontains=cautare) |
            QQ(last_name__icontains=cautare) |
            QQ(email__icontains=cautare)
        ).exclude(role="university_admin")[:10]
        rezultate_cautare = utilizatori

    return render(request, "mesagerie.html", {
        "page_name": "mesagerie",
        "conversatii": conversatii_list,
        "cautare": cautare,
        "rezultate_cautare": rezultate_cautare,
    })


def conversatie_view(request, user_id):
    if not request.user.is_authenticated:
        return redirect("login")

    other_user = get_object_or_404(
        CustomUser,
        id=user_id,
        universitate=request.user.universitate,
        activ=True
    )

    if other_user == request.user:
        return redirect("mesagerie")

    # Gaseste sau creaza conversatia
    from django.db.models import Q
    conversatie = Conversatie.objects.filter(
        Q(initiator=request.user, destinatar=other_user) |
        Q(initiator=other_user, destinatar=request.user)
    ).first()

    if not conversatie:
        if request.method == "POST":
            conversatie = Conversatie.objects.create(
                initiator=request.user,
                destinatar=other_user
            )
        else:
            # Afiseaza pagina fara a crea conversatia
            conversatii = Conversatie.objects.filter(
                __import__('django.db.models', fromlist=['Q']).Q(initiator=request.user) |
                __import__('django.db.models', fromlist=['Q']).Q(destinatar=request.user)
            ).order_by("-actualizata_la")
            conversatii_list = []
            for conv in conversatii:
                other = conv.get_other_user(request.user)
                ultimul_mesaj = conv.mesaje.last()
                necitite = conv.mesaje.filter(citit=False).exclude(expeditor=request.user).count()
                conversatii_list.append({"conv": conv, "other": other, "ultimul_mesaj": ultimul_mesaj, "necitite": necitite})
            return render(request, "conversatie.html", {
                "page_name": "mesagerie",
                "other_user": other_user,
                "mesaje": [],
                "conversatie": None,
                "conversatii": conversatii_list,
            })

    if request.method == "POST":
        text   = request.POST.get("text", "").strip()
        fisier = request.FILES.get("fisier")

        if text or fisier:
            mesaj = MesajPrivat(
                conversatie=conversatie,
                expeditor=request.user,
                text=text,
            )
            if fisier:
                import os
                ext = os.path.splitext(fisier.name)[1].lower()
                tip = "imagine" if ext in ('.jpg','.jpeg','.png','.gif','.webp') else "fisier"
                mesaj.fisier = fisier
                mesaj.tip_fisier = tip
            mesaj.save()

            Notificare.objects.create(
                utilizator=other_user,
                tip="mesaj_privat",
                titlu=f"Mesaj nou de la {request.user.first_name} {request.user.last_name}",
                mesaj=text[:100] if text else f"A trimis un {'fișier' if fisier else 'mesaj'}",
                link=f"/mesagerie/{request.user.id}/",
            )
            conversatie.save()
        return redirect("conversatie", user_id=user_id)
    # Marcheaza ca citite
    MesajPrivat.objects.filter(
        conversatie=conversatie,
        citit=False
    ).exclude(expeditor=request.user).update(citit=True)

    mesaje = conversatie.mesaje.all()

    # Toate conversatiile pentru sidebar
    from django.db.models import Q as QQ
    conversatii = Conversatie.objects.filter(
        QQ(initiator=request.user) | QQ(destinatar=request.user)
    ).order_by("-actualizata_la")
    conversatii_list = []
    for conv in conversatii:
        other = conv.get_other_user(request.user)
        ultimul_mesaj = conv.mesaje.last()
        necitite = conv.mesaje.filter(citit=False).exclude(expeditor=request.user).count()
        conversatii_list.append({
            "conv": conv,
            "other": other,
            "ultimul_mesaj": ultimul_mesaj,
            "necitite": necitite,
        })

    return render(request, "conversatie.html", {
        "page_name": "mesagerie",
        "other_user": other_user,
        "mesaje": mesaje,
        "conversatie": conversatie,
        "conversatii": conversatii_list,
    })

def mesagerie_cautare_ajax(request):
    from django.http import JsonResponse
    from django.db.models import Q, Value
    from django.db.models.functions import Concat

    if not request.user.is_authenticated:
        return JsonResponse({"rezultate": []})
    
    q = request.GET.get("q", "").strip()
    if len(q) < 2:
        return JsonResponse({"rezultate": []})
    
    utilizatori = CustomUser.objects.filter(
        universitate=request.user.universitate,
        activ=True
    ).exclude(id=request.user.id).exclude(role="university_admin").annotate(
        nume_complet=Concat('first_name', Value(' '), 'last_name')
    ).filter(
        Q(first_name__icontains=q) |
        Q(last_name__icontains=q) |
        Q(email__icontains=q) |
        Q(nume_complet__icontains=q)
    ).distinct()[:8]
    
    rezultate = []
    for u in utilizatori:
        rezultate.append({
            "id": u.id,
            "nume": f"{u.last_name} {u.first_name}",
            "email": u.email,
            "rol": u.get_role_display(),
            "initiale": f"{u.first_name[:1]}{u.last_name[:1]}".upper(),
            "culoare": "profesor" if u.role == "professor" else "student",
        })
    
        import sys
        print(f"DEBUG cautare: q='{q}', utilizatori={utilizatori.count()}", file=sys.stderr)
        for u in utilizatori:
            print(f"  - {u.email} | {u.first_name} {u.last_name}", file=sys.stderr)

    return JsonResponse({"rezultate": rezultate})

def forum_curs(request, curs_id):
    if not request.user.is_authenticated:
        return redirect("login")

    curs = get_object_or_404(Curs, id=curs_id)

    if request.user.role == "student":
        are_acces = CursGrupa.objects.filter(
            curs=curs, grupa=request.user.grupa
        ).exists()
        if not are_acces:
            return redirect("cursurile_mele")
    elif request.user.role == "professor":
        if curs.profesor != request.user:
            return redirect("profesor_home")

    cautare = request.GET.get("q", "").strip()
    sortare = request.GET.get("sort", "recent")
    filtru  = request.GET.get("filtru", "")

    topicuri = TopicForum.objects.filter(curs=curs).select_related(
        "autor"
    ).annotate(
        nr_raspunsuri=models.Count("raspunsuri")
    )

    if cautare:
        from django.db.models import Q
        topicuri = topicuri.filter(
            Q(titlu__icontains=cautare) |
            Q(text__icontains=cautare)
        )

    if filtru == "rezolvat":
        topicuri = topicuri.filter(rezolvat=True)
    elif filtru == "nerezolvat":
        topicuri = topicuri.filter(rezolvat=False)

    if sortare == "raspunsuri":
        topicuri = topicuri.order_by("-nr_raspunsuri", "-creata_la")
    elif sortare == "vechi":
        topicuri = topicuri.order_by("creata_la")
    else:
        topicuri = topicuri.order_by("-creata_la")

    from django.core.paginator import Paginator
    paginator   = Paginator(topicuri, 20)
    page_number = request.GET.get("page", 1)
    page_obj    = paginator.get_page(page_number)

    total_topicuri    = TopicForum.objects.filter(curs=curs).count()
    total_rezolvate   = TopicForum.objects.filter(curs=curs, rezolvat=True).count()
    total_nerezolvate = total_topicuri - total_rezolvate

    return render(request, "forum_curs.html", {
        "page_name": "forum",
        "curs": curs,
        "topicuri": page_obj,
        "page_obj": page_obj,
        "cautare": cautare,
        "sortare": sortare,
        "filtru": filtru,
        "total_topicuri": total_topicuri,
        "total_rezolvate": total_rezolvate,
        "total_nerezolvate": total_nerezolvate,
    })

def forum_topic_nou(request, curs_id):
    if not request.user.is_authenticated:
        return redirect("login")

    curs = get_object_or_404(Curs, id=curs_id)
    if not utilizator_are_acces_la_curs(request.user, curs):
        if request.user.role == "student":
            return redirect("cursurile_mele")
        if request.user.role == "professor":
            return redirect("profesor_home")
        return redirect("dashboard")

    if request.method == "POST":
        titlu = request.POST.get("titlu", "").strip()
        text  = request.POST.get("text", "").strip()

        if not titlu or not text:
            messages.error(request, "Titlul și descrierea sunt obligatorii.")
            return redirect("forum_topic_nou", curs_id=curs_id)

        topic = TopicForum.objects.create(
            curs=curs,
            autor=request.user,
            titlu=titlu,
            text=text,
        )

        # Notifica profesorul daca autorul e student
        if request.user.role == "student" and curs.profesor:
            Notificare.objects.create(
                utilizator=curs.profesor,
                tip="topic_forum",
                titlu=f"Topic nou pe forum: {titlu}",
                mesaj=f"{request.user.first_name} {request.user.last_name} a postat pe forum în {curs.titlu}",
                link=f"/curs/{curs_id}/forum/{topic.id}/",
            )

        return redirect("forum_topic", curs_id=curs_id, topic_id=topic.id)

    return render(request, "forum_topic_nou.html", {
        "page_name": "forum",
        "curs": curs,
    })


def forum_topic(request, curs_id, topic_id):
    if not request.user.is_authenticated:
        return redirect("login")

    curs  = get_object_or_404(Curs, id=curs_id)
    if not utilizator_are_acces_la_curs(request.user, curs):
        if request.user.role == "student":
            return redirect("cursurile_mele")
        if request.user.role == "professor":
            return redirect("profesor_home")
        return redirect("dashboard")
    topic = get_object_or_404(TopicForum, id=topic_id, curs=curs)

    # Incrementeaza vizualizari
    TopicForum.objects.filter(id=topic_id).update(
        vizualizari=models.F("vizualizari") + 1
    )

    if request.method == "POST":
        actiune = request.POST.get("actiune", "")

        if actiune == "raspunde":
            text = request.POST.get("text", "").strip()
            if text:
                raspuns = RaspunsForum.objects.create(
                    topic=topic,
                    autor=request.user,
                    text=text,
                )
                # Notifica autorul topicului
                if topic.autor != request.user:
                    Notificare.objects.create(
                        utilizator=topic.autor,
                        tip="raspuns_forum",
                        titlu=f"Răspuns nou la: {topic.titlu}",
                        mesaj=f"{request.user.first_name} {request.user.last_name} a răspuns pe forum",
                        link=f"/curs/{curs_id}/forum/{topic_id}/",
                    )
            return redirect("forum_topic", curs_id=curs_id, topic_id=topic_id)

        elif actiune == "raspuns_oficial":
            raspuns_id = request.POST.get("raspuns_id")
            if curs.profesor == request.user:
                RaspunsForum.objects.filter(
                    id=raspuns_id, topic=topic
                ).update(raspuns_oficial=True)
            return redirect("forum_topic", curs_id=curs_id, topic_id=topic_id)

        elif actiune == "demarcheaza_oficial":
            raspuns_id = request.POST.get("raspuns_id")
            if curs.profesor == request.user:
                RaspunsForum.objects.filter(
                    id=raspuns_id, topic=topic
                ).update(raspuns_oficial=False)
            return redirect("forum_topic", curs_id=curs_id, topic_id=topic_id)

        elif actiune == "rezolva_topic":
            if topic.autor == request.user or curs.profesor == request.user:
                topic.rezolvat = not topic.rezolvat
                topic.save()
            return redirect("forum_topic", curs_id=curs_id, topic_id=topic_id)

        elif actiune == "sterge_raspuns":
            raspuns_id = request.POST.get("raspuns_id")
            try:
                raspuns = RaspunsForum.objects.get(id=raspuns_id, topic=topic)
                if raspuns.autor == request.user or curs.profesor == request.user:
                    raspuns.delete()
            except RaspunsForum.DoesNotExist:
                pass
            return redirect("forum_topic", curs_id=curs_id, topic_id=topic_id)

        elif actiune == "sterge_topic":
            if topic.autor == request.user or curs.profesor == request.user:
                topic.delete()
                return redirect("forum_curs", curs_id=curs_id)
            return redirect("forum_topic", curs_id=curs_id, topic_id=topic_id)

    raspunsuri = topic.raspunsuri.all().select_related("autor")

    return render(request, "forum_topic.html", {
        "page_name": "forum",
        "curs": curs,
        "topic": topic,
        "raspunsuri": raspunsuri,
        "este_profesor": curs.profesor == request.user,
    })


@login_required
def profesor_assignment_detail(request, assignment_id):
    if request.user.role != "professor":
        return redirect("dashboard")

    assignment = get_object_or_404(
        Assignment.objects.select_related("curs", "profesor"),
        id=assignment_id,
        profesor=request.user,
    )
    curs = assignment.curs

    grupe_curs = CursGrupa.objects.filter(curs=curs).values_list("grupa", flat=True)
    studenti = list(
        CustomUser.objects.filter(
            grupa__in=grupe_curs,
            role="student",
            activ=True,
        ).order_by("last_name", "first_name", "email").distinct()
    )

    submisii = list(
        Submisie.objects.filter(assignment=assignment)
        .select_related("student")
        .order_by("-trimis_la")
    )
    submisii_by_student = {sub.student_id: sub for sub in submisii}

    for student in studenti:
        submisie = submisii_by_student.get(student.id)
        student.submisie_assignment = submisie
        if submisie is None:
            student.status_assignment = "nepredat"
        elif submisie.nota is None:
            student.status_assignment = "de_evaluat"
        else:
            student.status_assignment = "evaluat"

    nr_predate = len(submisii)
    nr_nepredate = max(len(studenti) - nr_predate, 0)
    nr_de_evaluat = len([s for s in submisii if s.nota is None])
    nr_evaluate = len([s for s in submisii if s.nota is not None])

    return render(request, "profesor_assignment_detail.html", {
        "page_name": "profesor_dashboard",
        "curs": curs,
        "assignment": assignment,
        "studenti": studenti,
        "nr_studenti": len(studenti),
        "nr_predate": nr_predate,
        "nr_nepredate": nr_nepredate,
        "nr_de_evaluat": nr_de_evaluat,
        "nr_evaluate": nr_evaluate,
    })


@login_required
def profesor_test_detail(request, test_id):
    if request.user.role != "professor":
        return redirect("dashboard")

    from mainapp.models import Test as TestQuiz, RezultatTestQuiz, RaspunsStudent

    test = get_object_or_404(
        TestQuiz.objects.select_related("curs", "profesor"),
        id=test_id,
        profesor=request.user,
    )
    curs = test.curs

    grupe_curs = CursGrupa.objects.filter(curs=curs).values_list("grupa", flat=True)
    studenti = list(
        CustomUser.objects.filter(
            grupa__in=grupe_curs,
            role="student",
            activ=True,
        ).order_by("last_name", "first_name", "email").distinct()
    )

    rezultate = list(
        RezultatTestQuiz.objects.filter(test=test)
        .select_related("student")
        .order_by("-completat_la")
    )
    rezultate_by_student = {rez.student_id: rez for rez in rezultate}

    raspunsuri = (
        RaspunsStudent.objects.filter(test=test)
        .select_related("student", "intrebare")
        .prefetch_related("variante_alese", "intrebare__variante")
        .order_by("intrebare__ordine")
    )

    raspunsuri_by_student = {}
    for raspuns in raspunsuri:
        raspunsuri_by_student.setdefault(raspuns.student_id, []).append(raspuns)

    total_intrebari = test.intrebari.count()

    for rezultat in rezultate:
        raspunsuri_student = raspunsuri_by_student.get(rezultat.student_id, [])
        corecte = 0

        for raspuns in raspunsuri_student:
            variante_alese_ids = {varianta.id for varianta in raspuns.variante_alese.all()}
            variante_corecte_ids = {
                varianta.id
                for varianta in raspuns.intrebare.variante.all()
                if varianta.este_corecta
            }
            raspuns.este_corect = (
                variante_alese_ids == variante_corecte_ids
                and len(variante_corecte_ids) > 0
            )
            if raspuns.este_corect:
                corecte += 1

        rezultat.raspunsuri_afisare = raspunsuri_student
        rezultat.nr_corecte = corecte
        rezultat.nr_gresite = total_intrebari - corecte
        rezultat.nr_total = total_intrebari
        rezultat.nota_sugerata = round((corecte / total_intrebari) * 10, 2) if total_intrebari > 0 else 0

    for student in studenti:
        rezultat = rezultate_by_student.get(student.id)
        student.rezultat_test = rezultat
        if rezultat is None:
            student.status_test = "nesustinut"
        elif rezultat.nota is None:
            student.status_test = "nenotat"
        else:
            student.status_test = "notat"

    nr_sustinute = len(rezultate)
    nr_nesustinute = max(len(studenti) - nr_sustinute, 0)
    nr_nenotate = len([r for r in rezultate if r.nota is None])
    nr_notate = len([r for r in rezultate if r.nota is not None])

    return render(request, "profesor_test_detail.html", {
        "page_name": "profesor_dashboard",
        "curs": curs,
        "test": test,
        "studenti": studenti,
        "nr_studenti": len(studenti),
        "nr_sustinute": nr_sustinute,
        "nr_nesustinute": nr_nesustinute,
        "nr_nenotate": nr_nenotate,
        "nr_notate": nr_notate,
    })


@login_required
def profesor_assignment_export_note(request, assignment_id):
    if request.user.role != "professor":
        return redirect("dashboard")

    assignment = get_object_or_404(
        Assignment.objects.select_related("curs", "profesor"),
        id=assignment_id,
        profesor=request.user,
    )
    curs = assignment.curs

    grupe_curs = CursGrupa.objects.filter(curs=curs).values_list("grupa", flat=True)
    studenti = list(
        CustomUser.objects.filter(
            grupa__in=grupe_curs,
            role="student",
            activ=True,
        ).order_by("last_name", "first_name", "email").distinct()
    )

    submisii = Submisie.objects.filter(assignment=assignment).select_related("student")
    submisii_by_student = {sub.student_id: sub for sub in submisii}

    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from django.http import HttpResponse
    from django.utils.text import slugify

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Predari assignment"

    headers = [
        "Nr.", "Student", "Email", "Grupa", "Status", "Data predare",
        "Fisier predat", "Comentariu student", "Nota", "Feedback profesor"
    ]
    ws.append(headers)

    for idx, student in enumerate(studenti, start=1):
        sub = submisii_by_student.get(student.id)
        if sub is None:
            status = "Nu a predat"
            data_predare = ""
            fisier = ""
            comentariu = ""
            nota = ""
            feedback = ""
        elif sub.nota is None:
            status = "Predat - de evaluat"
            data_predare = sub.trimis_la.strftime("%d.%m.%Y %H:%M") if sub.trimis_la else ""
            fisier = sub.fisier.name if sub.fisier else ""
            comentariu = sub.comentariu or ""
            nota = ""
            feedback = sub.feedback or ""
        else:
            status = "Predat - evaluat"
            data_predare = sub.trimis_la.strftime("%d.%m.%Y %H:%M") if sub.trimis_la else ""
            fisier = sub.fisier.name if sub.fisier else ""
            comentariu = sub.comentariu or ""
            nota = sub.nota
            feedback = sub.feedback or ""

        ws.append([
            idx,
            student.get_full_name() or student.email,
            student.email,
            str(student.grupa) if student.grupa else "",
            status,
            data_predare,
            fisier,
            comentariu,
            nota,
            feedback,
        ])

    header_fill = PatternFill("solid", fgColor="F59E0B")
    header_font = Font(bold=True, color="FFFFFF")
    thin = Side(style="thin", color="E5E7EB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            max_len = max(max_len, len(str(cell.value)) if cell.value is not None else 0)
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, 12), 45)

    ws.freeze_panes = "A2"
    filename = f"note_assignment_{slugify(assignment.titlu) or assignment.id}.xlsx"
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


@login_required
def profesor_test_export_note(request, test_id):
    if request.user.role != "professor":
        return redirect("dashboard")

    from mainapp.models import Test as TestQuiz, RezultatTestQuiz, RaspunsStudent

    test = get_object_or_404(
        TestQuiz.objects.select_related("curs", "profesor"),
        id=test_id,
        profesor=request.user,
    )
    curs = test.curs

    grupe_curs = CursGrupa.objects.filter(curs=curs).values_list("grupa", flat=True)
    studenti = list(
        CustomUser.objects.filter(
            grupa__in=grupe_curs,
            role="student",
            activ=True,
        ).order_by("last_name", "first_name", "email").distinct()
    )

    rezultate = list(RezultatTestQuiz.objects.filter(test=test).select_related("student"))
    rezultate_by_student = {rez.student_id: rez for rez in rezultate}

    raspunsuri = (
        RaspunsStudent.objects.filter(test=test)
        .select_related("student", "intrebare")
        .prefetch_related("variante_alese", "intrebare__variante")
    )
    raspunsuri_by_student = {}
    for raspuns in raspunsuri:
        raspunsuri_by_student.setdefault(raspuns.student_id, []).append(raspuns)

    total_intrebari = test.intrebari.count()

    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from django.http import HttpResponse
    from django.utils.text import slugify

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rezultate test"

    headers = [
        "Nr.", "Student", "Email", "Grupa", "Status", "Data sustinere",
        "Corecte", "Gresite", "Total intrebari", "Nota sugerata", "Nota finala", "Feedback profesor"
    ]
    ws.append(headers)

    for idx, student in enumerate(studenti, start=1):
        rezultat = rezultate_by_student.get(student.id)
        if rezultat is None:
            ws.append([
                idx,
                student.get_full_name() or student.email,
                student.email,
                str(student.grupa) if student.grupa else "",
                "Nu a sustinut",
                "", "", "", total_intrebari, "", "", "",
            ])
            continue

        raspunsuri_student = raspunsuri_by_student.get(student.id, [])
        corecte = 0
        for raspuns in raspunsuri_student:
            variante_alese_ids = {varianta.id for varianta in raspuns.variante_alese.all()}
            variante_corecte_ids = {
                varianta.id
                for varianta in raspuns.intrebare.variante.all()
                if varianta.este_corecta
            }
            if variante_alese_ids == variante_corecte_ids and len(variante_corecte_ids) > 0:
                corecte += 1

        gresite = total_intrebari - corecte
        nota_sugerata = round((corecte / total_intrebari) * 10, 2) if total_intrebari > 0 else 0
        status = "Sustinut - notat" if rezultat.nota is not None else "Sustinut - de notat"

        ws.append([
            idx,
            student.get_full_name() or student.email,
            student.email,
            str(student.grupa) if student.grupa else "",
            status,
            rezultat.completat_la.strftime("%d.%m.%Y %H:%M") if rezultat.completat_la else "",
            corecte,
            gresite,
            total_intrebari,
            nota_sugerata,
            rezultat.nota if rezultat.nota is not None else "",
            rezultat.feedback or "",
        ])

    header_fill = PatternFill("solid", fgColor="F59E0B")
    header_font = Font(bold=True, color="FFFFFF")
    thin = Side(style="thin", color="E5E7EB")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            max_len = max(max_len, len(str(cell.value)) if cell.value is not None else 0)
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, 12), 45)

    ws.freeze_panes = "A2"
    filename = f"note_test_{slugify(test.titlu) or test.id}.xlsx"
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def evalueaza_submisie(request, submisie_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return JsonResponse({"ok": False}, status=403)
    from mainapp.models import Submisie
    submisie = get_object_or_404(Submisie, id=submisie_id, assignment__curs__profesor=request.user)
    if submisie.nota is not None:
        return JsonResponse({"ok": False, "error": "Această temă este deja notată și nu mai poate fi renotată."}, status=400)
    if request.method == "POST":
        import json
        data = json.loads(request.body)
        nota = data.get("nota")
        feedback = data.get("feedback", "").strip()
        nota_anterioara = submisie.nota
        if nota is not None:
            try:
                submisie.nota = float(nota)
            except (ValueError, TypeError):
                submisie.nota = None
        submisie.feedback = feedback
        submisie.save()

        if nota_anterioara is None and submisie.nota is not None:
            _creeaza_notificare(
                submisie.student,
                "assignment_notat",
                f"Ai primit nota {submisie.nota:g} la {submisie.assignment.titlu}",
                feedback[:150] if feedback else f"Profesorul a evaluat assignment-ul de la cursul {submisie.assignment.curs.titlu}.",
                f"/curs/{submisie.assignment.curs.id}/#assignments",
            )

        return JsonResponse({"ok": True})
    return JsonResponse({"ok": False})

def creeaza_test(request, curs_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return redirect("login")
    curs = get_object_or_404(Curs, id=curs_id, profesor=request.user)
    if request.method == "POST":
        import json
        data = json.loads(request.body)
        from mainapp.models import Test, IntrebareTest, VariantaRaspuns
        titlu = data.get("titlu", "").strip()
        descriere = data.get("descriere", "").strip()
        deadline = data.get("deadline") or None
        intrebari = data.get("intrebari", [])
        if not titlu or not intrebari:
            return JsonResponse({"ok": False, "error": "Titlu și întrebări obligatorii."})
        from django.utils.dateparse import parse_datetime
        deadline_parsed = parse_datetime(deadline) if deadline else None
        arata_raspunsuri = data.get("arata_raspunsuri", False)
        disponibil_din_raw = data.get("disponibil_din") or None
        disponibil_din_parsed = parse_datetime(disponibil_din_raw) if disponibil_din_raw else None
        test = Test.objects.create(
            curs=curs, profesor=request.user,
            titlu=titlu, descriere=descriere, deadline=deadline_parsed,
            arata_raspunsuri=bool(arata_raspunsuri),
            disponibil_din=disponibil_din_parsed
        )
        for i, q in enumerate(intrebari):
            intrebare = IntrebareTest.objects.create(
                test=test, text=q["text"], tip=q["tip"], ordine=i
            )
            for j, v in enumerate(q.get("variante", [])):
                VariantaRaspuns.objects.create(
                    intrebare=intrebare, text=v["text"],
                    este_corecta=v.get("corecta", False), ordine=j
                )
        from django.urls import reverse
        _notifica_studenti_curs(
            curs,
            "test_nou",
            f"Test nou: {titlu}",
            f"Profesorul a adăugat un test nou la cursul {curs.titlu}.",
            reverse("sustine_test", args=[test.id]),
        )
        return JsonResponse({"ok": True, "test_id": test.id})
    return render(request, "creeaza_test.html", {"curs": curs})


def sustine_test(request, test_id):
    if not request.user.is_authenticated or request.user.role != "student":
        return redirect("login")

    from mainapp.models import Test, RezultatTestQuiz
    from django.utils import timezone
    import json

    test = get_object_or_404(
        Test,
        id=test_id,
        curs__universitate=request.user.universitate,
        curs__grupe__grupa=request.user.grupa,
    )

    if test.disponibil_din and test.disponibil_din > timezone.now():
        return redirect("curs_detail", curs_id=test.curs.id)

    rezultat_existent = RezultatTestQuiz.objects.filter(
        student=request.user,
        test=test
    ).first()

    if rezultat_existent:
        return redirect("rezultat_test_quiz", test_id=test_id)

    profil = request.user.profil_accesibilitate or []

    deadline_afisat = test.deadline
    if "adhd" in profil and test.deadline:
        baza = test.disponibil_din or test.creat_la
        deadline_afisat = baza + (test.deadline - baza) * 1.25

    intrebari_cu_variante = []
    for intrebare in test.intrebari.prefetch_related("variante").all():
        intrebari_cu_variante.append({
            "id": intrebare.id,
            "text": intrebare.text,
            "tip": intrebare.tip,
            "variante": list(intrebare.variante.values("id", "text"))
        })

    return render(request, "sustine_test.html", {
        "test": test,
        "deadline_afisat": deadline_afisat,
        "intrebari_json": json.dumps(intrebari_cu_variante, ensure_ascii=False),
        "profil": profil,
        "are_dislexie": "dislexie" in profil,
        "are_adhd": "adhd" in profil,
        "are_vizual": "deficiente_vizuale" in profil,
        "are_motion": "reduce_motion" in profil,
        "are_cognitiv": "dificultati_cognitive" in profil,
    })


def trimite_test(request, test_id):
    if not request.user.is_authenticated or request.user.role != "student":
        return JsonResponse({"ok": False}, status=403)

    from mainapp.models import Test, RaspunsStudent, RezultatTestQuiz, VariantaRaspuns
    import json

    test = get_object_or_404(
        Test,
        id=test_id,
        curs__universitate=request.user.universitate,
        curs__grupe__grupa=request.user.grupa,
    )

    if RezultatTestQuiz.objects.filter(student=request.user, test=test).exists():
        return JsonResponse({"ok": False, "error": "Deja trimis."})

    data = json.loads(request.body)
    raspunsuri = data.get("raspunsuri", {})

    for intrebare_id, variante_ids in raspunsuri.items():
        variante_corecte_test = VariantaRaspuns.objects.filter(
            id__in=variante_ids,
            intrebare_id=int(intrebare_id),
            intrebare__test=test
        )

        rs, _ = RaspunsStudent.objects.get_or_create(
            student=request.user,
            test=test,
            intrebare_id=int(intrebare_id)
        )

        rs.variante_alese.set(variante_corecte_test)

    rezultat = RezultatTestQuiz.objects.create(student=request.user, test=test)

    if test.profesor:
        _creeaza_notificare(
            test.profesor,
            "test_sustinut",
            f"{request.user.get_full_name() or request.user.email} a susținut testul {test.titlu}",
            f"Curs: {test.curs.titlu}. Testul a fost trimis și așteaptă evaluarea.",
            f"/profesor/test/{test.id}/",
        )

    return JsonResponse({"ok": True})


def rezultat_test_quiz(request, test_id):
    if not request.user.is_authenticated:
        return redirect("login")

    from mainapp.models import Test, RezultatTestQuiz, RaspunsStudent

    if request.user.role == "student":
        test = get_object_or_404(
            Test,
            id=test_id,
            curs__universitate_id=request.user.universitate_id,
            curs__grupe__grupa_id=request.user.grupa_id,
        )
    else:
        test = get_object_or_404(Test, id=test_id)

    rezultat = get_object_or_404(
        RezultatTestQuiz,
        student=request.user,
        test=test
    )

    raspunsuri = RaspunsStudent.objects.filter(
        student=request.user,
        test=test
    ).prefetch_related("variante_alese", "intrebare__variante")

    return render(request, "rezultat_test_quiz.html", {
        "test": test,
        "rezultat": rezultat,
        "raspunsuri": raspunsuri,
        "arata_raspunsuri": test.arata_raspunsuri,
    })


def noteaza_test_quiz(request, rezultat_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return JsonResponse({"ok": False}, status=403)

    from mainapp.models import RezultatTestQuiz
    from django.utils import timezone
    import json

    rezultat = get_object_or_404(
        RezultatTestQuiz,
        id=rezultat_id,
        test__profesor=request.user
    )

    if rezultat.nota is not None:
        return JsonResponse({
            "ok": False,
            "error": "Acest test este deja notat și nu mai poate fi renotat."
        }, status=400)

    data = json.loads(request.body)

    try:
        rezultat.nota = float(data.get("nota"))
    except (TypeError, ValueError):
        return JsonResponse({"ok": False, "error": "Nota este invalidă."}, status=400)

    rezultat.feedback = data.get("feedback", "")
    rezultat.notat_la = timezone.now()
    rezultat.save()

    _creeaza_notificare(
        rezultat.student,
        "test_notat",
        f"Ai primit nota {rezultat.nota:g} la testul {rezultat.test.titlu}",
        rezultat.feedback[:150] if rezultat.feedback else f"Profesorul a evaluat testul de la cursul {rezultat.test.curs.titlu}.",
        f"/curs/{rezultat.test.curs.id}/#teste",
    )

    return JsonResponse({"ok": True})

def sterge_test_quiz(request, test_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return JsonResponse({"ok": False}, status=403)
    from mainapp.models import Test, RezultatTestQuiz
    test = get_object_or_404(Test, id=test_id, profesor=request.user)
    if RezultatTestQuiz.objects.filter(test=test).exists():
        return JsonResponse({"ok": False, "error": "Nu poți șterge un test care a fost deja susținut de studenți."})
    curs_id = test.curs.id
    test.delete()
    return JsonResponse({"ok": True, "curs_id": curs_id})

def sterge_material(request, material_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return JsonResponse({"ok": False}, status=403)
    from mainapp.models import Material
    material = get_object_or_404(Material, id=material_id, lectie__curs__profesor=request.user)
    if material.fisier:
        material.fisier.delete(save=False)
    if material.versiune_audio:
        material.versiune_audio.delete(save=False)
    if material.fisier_subtitrare:
        material.fisier_subtitrare.delete(save=False)
    material.delete()
    return JsonResponse({"ok": True})

def modifica_test(request, test_id):
    if not request.user.is_authenticated or request.user.role != "professor":
        return redirect("login")
    from mainapp.models import Test, RezultatTestQuiz, IntrebareTest, VariantaRaspuns
    import json
    from django.utils.dateparse import parse_datetime
    test = get_object_or_404(Test, id=test_id, profesor=request.user)
    if request.method == "POST":
        if RezultatTestQuiz.objects.filter(test=test).exists():
            return JsonResponse({"ok": False, "error": "Nu poți modifica un test care a fost deja susținut."})
        data = json.loads(request.body)
        test.titlu = data.get("titlu", test.titlu).strip()
        test.descriere = data.get("descriere", "").strip()
        deadline = data.get("deadline") or None
        test.deadline = parse_datetime(deadline) if deadline else None
        disponibil_din = data.get("disponibil_din") or None
        test.disponibil_din = parse_datetime(disponibil_din) if disponibil_din else None
        test.arata_raspunsuri = bool(data.get("arata_raspunsuri", False))
        test.save()
        test.intrebari.all().delete()
        for i, q in enumerate(data.get("intrebari", [])):
            intrebare = IntrebareTest.objects.create(
                test=test, text=q["text"], tip=q["tip"], ordine=i
            )
            for j, v in enumerate(q.get("variante", [])):
                VariantaRaspuns.objects.create(
                    intrebare=intrebare, text=v["text"],
                    este_corecta=v.get("corecta", False), ordine=j
                )
        return JsonResponse({"ok": True})
    intrebari = []
    for intrebare in test.intrebari.prefetch_related("variante").all():
        intrebari.append({
            "text": intrebare.text,
            "tip": intrebare.tip,
            "variante": list(intrebare.variante.values("id", "text", "este_corecta"))
        })
    return render(request, "creeaza_test.html", {
        "curs": test.curs,
        "test": test,
        "intrebari_json": json.dumps(intrebari, ensure_ascii=False)
    })

def admin_seteaza_profil(request, student_id):
    if not request.user.is_authenticated or request.user.role != "university_admin":
        return JsonResponse({"ok": False}, status=403)
    import json
    student = get_object_or_404(CustomUser, id=student_id, universitate=request.user.universitate)
    if request.method == "POST":
        data = json.loads(request.body)
        student.profil_accesibilitate = data.get("profil_accesibilitate", [])
        student.note_accesibilitate = data.get("note_accesibilitate", "")
        student.save()
        return JsonResponse({"ok": True})
    return JsonResponse({
        "ok": True,
        "profil": student.profil_accesibilitate or [],
        "note": student.note_accesibilitate or "",
        "nume": student.get_full_name() or student.username
    })
