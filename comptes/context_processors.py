# -*- coding: utf-8 -*-
"""Contextes globaux : notifications non lues + suggestions du chatbot."""
import re


def notifications(request):
    from django.conf import settings
    ctx = {'notifs_non_lues': 0, 'moderation_en_attente': 0,
           'google_active': getattr(settings, 'GOOGLE_OAUTH_ACTIF', False)}
    # IMPORTANT : ce processor s'execute pour TOUTES les pages (via base.html).
    # Si la base est injoignable (quota Neon depasse par ex.), on ne doit PAS
    # planter la page avec un 500 : on renvoie simplement des valeurs par defaut
    # (la page s'affiche sans compteurs de notifs, ce qui est acceptable).
    try:
        if request.user.is_authenticated:
            ctx['notifs_non_lues'] = request.user.notifications.filter(lu=False).count()
            if request.user.is_superuser:
                from .models import Contribution
                ctx['moderation_en_attente'] = Contribution.objects.filter(statut='attente').count()
    except Exception:
        pass
    return ctx


def chatbot_suggestions(request):
    """Puces du chatbot dérivées des sujets de l'actualité récente (revue de presse)."""
    from veille.models import RevueItem
    vus, sugg = set(), []
    try:
        for it in RevueItem.objects.select_related('source').order_by('-date')[:15]:
            # Le sujet = ce qui precede le premier separateur (:, tiret long, |).
            sujet = re.split(r'[:–—|]', it.titre_propre, 1)[0].strip()
            mots = sujet.split()
            if len(mots) > 6:
                sujet = ' '.join(mots[:6])
            cle = sujet.lower()
            if len(sujet) < 10 or cle in vus:
                continue
            vus.add(cle)
            sugg.append(sujet)
            if len(sugg) >= 4:
                break
    except Exception:
        return {'chatbot_suggestions': []}
    return {'chatbot_suggestions': sugg}
