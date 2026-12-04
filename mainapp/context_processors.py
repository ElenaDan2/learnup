def cursuri_count(request):
    if request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role == "student" and request.user.grupa:
        from mainapp.models import Curs
        count = Curs.objects.filter(grupe__grupa=request.user.grupa).count()
        return {"cursuri_count": count}
    return {"cursuri_count": None}

from mainapp.models import Notificare

def notificari_context(request):
    if request.user.is_authenticated:
        notificari_recente = Notificare.objects.filter(
            utilizator=request.user
        ).order_by('-creat_la')[:10]
        notificari_necitite = Notificare.objects.filter(
            utilizator=request.user, citita=False
        ).count()
        return {
            'notificari_recente': notificari_recente,
            'notificari_necitite': notificari_necitite,
        }
    return {}