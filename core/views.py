# -*- coding: utf-8 -*-
"""Vues des ecrans principaux."""
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from espaces.models import ItemCommunaute, MediaSenegal, Ressource
from multimedia.models import Media
from comptes.models import Contribution
from redaction.models import Article, Categorie
from veille.models import RevueItem

POLES = {
    'Investigation': "Enquêtes de terrain et révélations documentées.",
    'Économie': "Budget, secteurs, emploi et décryptage des chiffres.",
    'Politique': "Institutions, pouvoir et vie publique.",
    'Environnement': "Littoral, climat, ressources et territoires.",
    'Science & Tech': "Numérique, innovation et recherche.",
    'Santé': "Système de soins, prévention et accès.",
    'Culture & Religion': "Arts, société et faits religieux.",
    'Sport': "Disciplines, clubs et grands rendez-vous.",
    'Général': "Toutes les autres actualités et sujets transverses.",
}

# Libelles des sous-onglets "Medias du Senegal".
MEDIA_TABS = [('histoire', 'Histoire des médias'), ('portrait', 'Portraits de journalistes'),
              ('tv', 'Chaînes TV'), ('radio', 'Radios'), ('presse', 'Presse écrite'),
              ('numerique', 'Médias numériques'), ('podcast', 'Podcasts')]


def _hero_publications(limite=4):
    """Jusqu'à 4 publications Xamsa pour le carrousel d'accueil. L'admin choisit
    en cochant « Dernière minute » sur les articles voulus ou en publiant une
    contribution avec destination = 'À la une' ; on complète ensuite avec les
    plus récentes si besoin."""
    from comptes.models import Contribution
    # 1) Contributions marquees "A la une" par l'admin (via le formulaire /publier/).
    hero = list(Contribution.objects.filter(statut='publie', destination='a_la_une')
                .order_by('-date')[:limite])
    # 2) Articles editoriaux coches "Derniere minute".
    if len(hero) < limite:
        hero += list(Article.objects.filter(publie=True, derniere_minute=True)
                     .order_by('-date_publication')[:limite - len(hero)])
    # 3) Completer avec les articles les plus recents.
    if len(hero) < limite:
        deja_ids = [a.id for a in hero if isinstance(a, Article)]
        hero += list(Article.objects.filter(publie=True).exclude(id__in=deja_ids)
                     .order_by('-date_publication')[:limite - len(hero)])
    return hero


def _vraie_image(url):
    """Vrai si l'URL est une vraie photo distante (pas une illustration /static .svg)."""
    return bool(url) and (url.startswith('http') or url.startswith('//')) \
        and not url.lower().endswith('.svg')


def _mur_items(limite=16):
    """Éléments du « mur de la presse ». D'ABORD les publications de Xamsa Média
    (avec image), PUIS la revue de presse externe — uniquement les items qui ont
    une VRAIE image (les items sans photo gâchent le rendu), diversifiée (2 par
    source). Résultat mis en cache 60 s (clé de la montée en charge : un pic de
    visiteurs ne frappe la base qu'une fois par minute, pas une fois par requête)."""
    from django.core.cache import cache
    cle = 'mur_items_v2_%d' % limite
    en_cache = cache.get(cle)
    if en_cache is not None:
        return en_cache

    from comptes.models import Contribution
    # Contributions marquees "Mur de la presse" par l'admin (prioritaires sur les articles).
    mur_contribs = [{'titre': c.titre, 'url': c.get_absolute_url(), 'image': c.visuel,
                     'source': 'Xamsa Média', 'date': c.date, 'externe': False}
                    for c in Contribution.objects.filter(statut='publie',
                                                         destination='mur_presse')
                                                 .order_by('-date')[:6]
                    if c.visuel]
    xamsa = mur_contribs + [{'titre': a.titre, 'url': a.get_absolute_url(), 'image': a.visuel,
              'source': 'Xamsa Média', 'date': a.date_publication, 'externe': False}
             for a in Article.objects.filter(publie=True).order_by('-date_publication')[:10]
             if a.visuel]
    xamsa = xamsa[:6]

    externes, par_source = [], {}
    for it in RevueItem.objects.select_related('source').order_by('-date')[:250]:
        if not _vraie_image(it.image_url):       # on écarte les items sans vraie photo
            continue
        nom = it.source.nom
        if par_source.get(nom, 0) >= 2:          # 2 items max par source
            continue
        par_source[nom] = par_source.get(nom, 0) + 1
        externes.append({'titre': it.titre_propre, 'url': it.url, 'image': it.image_url,
                         'source': nom, 'date': it.date, 'externe': True})

    # Xamsa en premier (par date), puis les externes (par date).
    xamsa.sort(key=lambda d: d['date'], reverse=True)
    externes.sort(key=lambda d: d['date'], reverse=True)
    resultat = (xamsa + externes)[:limite]
    cache.set(cle, resultat, 300)
    return resultat


_brief_essai_ts = 0.0


def _rafraichir_brief_si_perime():
    """Régénère le brief en tâche de fond s'il n'est pas d'aujourd'hui (non bloquant,
    au plus une tentative toutes les 10 min). Filet de sécurité si le planificateur
    est en veille (Render gratuit)."""
    import time
    import threading
    from django.utils import timezone
    from veille.models import Brief
    global _brief_essai_ts
    # Protection anti-crash si la DB est injoignable (quota Neon, panne, etc.) :
    # on retourne silencieusement pour laisser l'accueil s'afficher depuis le cache.
    try:
        dernier = Brief.objects.first()
    except Exception:
        return
    if dernier and dernier.date == timezone.localdate():
        return
    now = time.time()
    if now - _brief_essai_ts < 600:
        return
    _brief_essai_ts = now

    def _run():
        from django.db import connections
        try:
            from assistant.brief import generer_brief_du_jour
            generer_brief_du_jour()
        except Exception:
            pass
        finally:
            for conn in connections.all():
                conn.close()
    threading.Thread(target=_run, daemon=True).start()


def _accueil_bundle():
    """Toutes les données de l'accueil, mises en cache 60 s. Sous un pic de trafic,
    la page d'accueil ne déclenche les requêtes lourdes qu'une fois par minute."""
    from django.core.cache import cache
    from django.templatetags.static import static
    from veille.models import Brief
    data = cache.get('accueil_bundle_v2')
    if data is not None:
        return data

    der_actu = Article.objects.filter(publie=True).order_by('-date_publication').first()
    der_aca = Ressource.objects.filter(publie=True).order_by('-date').first()
    der_com = Contribution.objects.filter(statut='publie').order_by('-date').first()

    sec_actu_img = der_actu.visuel if der_actu and der_actu.visuel else static('img/sections/actualites.jpg')
    sec_aca_img = static('img/sections/academie.jpg')
    if der_aca:
        if der_aca.logo:
            sec_aca_img = der_aca.logo.url
        elif der_aca.image_url:
            sec_aca_img = der_aca.image_url
    sec_com_img = der_com.image.url if der_com and der_com.image else static('img/sections/communaute.jpg')

    data = {
        'hero_pubs': _hero_publications(),
        'enquetes': list(Article.objects.filter(publie=True, type='enquete')
                         .order_by('-date_publication')[:3]),
        'mur': _mur_items(),
        'brief': Brief.objects.first(),
        'sec_actu_img': sec_actu_img, 'sec_aca_img': sec_aca_img, 'sec_com_img': sec_com_img,
    }
    cache.set('accueil_bundle_v2', data, 300)
    return data


def home(request):
    _rafraichir_brief_si_perime()
    resp = render(request, 'home.html', _accueil_bundle())
    # Cache navigateur court pour les anonymes : visite repetee = instantanee,
    # sans sacrifier la fraicheur (60 s). Les connectes ne sont pas caches
    # (contenu personnalise : notifications, favoris, etc.).
    if not request.user.is_authenticated:
        resp['Cache-Control'] = 'public, max-age=60, stale-while-revalidate=120'
    return resp


# ---------- RUBRIQUES ----------
def rubriques(request):
    cats = [{'obj': c, 'desc': POLES.get(c.nom, ''),
             'count': c.articles.filter(publie=True).count()} for c in Categorie.objects.all()]
    return render(request, 'rubriques.html', {'cats': cats})


def rubrique_detail(request, slug):
    categorie = get_object_or_404(Categorie, slug=slug)
    return render(request, 'rubrique_detail.html',
                  {'categorie': categorie, 'articles': categorie.articles.filter(publie=True),
                   'desc': POLES.get(categorie.nom, '')})


def medias_senegal(request, type_slug=None):
    qs = MediaSenegal.objects.filter(publie=True)
    if type_slug:
        qs = qs.filter(type=type_slug)
    tabs = [{'slug': None, 'label': 'Tout', 'url': reverse('medias_senegal')}]
    for slug, lbl in MEDIA_TABS:
        tabs.append({'slug': slug, 'label': lbl, 'url': reverse('medias_senegal_type', args=[slug])})
    media_dests = ['histoire', 'portrait']
    contribs = _contribs_pour([type_slug] if type_slug in media_dests else media_dests)
    return render(request, 'medias_senegal.html', {
        'items': qs, 'tabs': tabs, 'current': type_slug,
        'contributions': contribs, 'contrib_titre': 'Contributions sur les médias du Sénégal',
        'label': dict(MEDIA_TABS).get(type_slug) if type_slug else None})


# ---------- DOSSIERS ----------
def dossiers(request):
    return render(request, 'dossiers.html', {
        'nos_dossiers': Article.objects.filter(
            publie=True, type__in=['dossier', 'enquete', 'reportage'])[:9],
        'curation': RevueItem.objects.select_related('source').order_by('-date')[:8],
        'contributions': _contribs_pour(['enquete', 'reportage', 'dossier', 'politique']),
        'contrib_titre': 'Enquêtes et dossiers de la communauté'})


def bibliotheque(request):
    """Bibliothèque des productions de Xamsa Média. Réservée à l'administrateur :
    pour un utilisateur non-admin, la page n'existe pas (404), elle est donc
    totalement invisible. L'admin ajoute une production via le formulaire de la
    page (upload de fichier), sans passer par l'admin Django."""
    from django.contrib import messages
    from django.http import Http404
    if not request.user.is_superuser:
        raise Http404()
    from multimedia.models import Bibliotheque
    from multimedia.forms import BibliothequeForm
    form = BibliothequeForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Production ajoutée à la bibliothèque.")
        return redirect('bibliotheque')
    return render(request, 'bibliotheque.html',
                  {'items': Bibliotheque.objects.all(), 'form': form})


def audio_video(request):
    return render(request, 'audio_video.html', {
        'docs': Media.objects.filter(publie=True, type='documentaire'),
        'podcasts': Media.objects.filter(publie=True, type='podcast')})


# ---------- ACADEMIE / COMMUNAUTE ----------
def _espace(request, template, model, types, type_slug, titre, intro, urlbase, extra=None):
    qs = model.objects.filter(publie=True)
    if type_slug:
        qs = qs.filter(type=type_slug)
    tabs = [{'slug': None, 'label': 'Tout', 'url': reverse(urlbase)}]
    for slug, lbl in types:
        tabs.append({'slug': slug, 'label': lbl, 'url': reverse(urlbase + '_type', args=[slug])})
    ctx = {'items': qs, 'tabs': tabs, 'current': type_slug, 'titre': titre, 'intro': intro,
           'label': dict(types).get(type_slug) if type_slug else None}
    if extra:
        ctx.update(extra)
    return render(request, template, ctx)


def _contribs_pour(destinations, limite=12):
    """Contributions publiees dont la destination (choisie par l'auteur, validee
    par l'admin) tombe dans l'une des rubriques demandees."""
    return (Contribution.objects.filter(statut='publie', destination__in=destinations)
            .select_related('auteur')[:limite])


def academie(request, type_slug=None):
    dests = ['cours', 'formation']
    contribs = _contribs_pour([type_slug] if type_slug in dests else dests)
    return _espace(request, 'academie.html', Ressource, Ressource.TYPES, type_slug, "Académie",
                   "Se former au journalisme et à l'analyse des médias.", 'academie',
                   extra={'contributions': contribs,
                          'contrib_titre': 'Ressources proposées par la communauté'})


def communaute(request, type_slug=None):
    # Onglets « concours / opportunité / association » : contributions destinées à
    # ces rubriques ; sinon (onglet contribution ou vue globale) : contributions par défaut.
    if type_slug in ('concours', 'opportunite', 'association'):
        contributions = _contribs_pour([type_slug])
    else:
        contributions = _contribs_pour([''])
    return _espace(request, 'communaute.html', ItemCommunaute, ItemCommunaute.TYPES, type_slug,
                   "Communauté", "Contribuez, participez et saisissez les opportunités.", 'communaute',
                   extra={'contributions': contributions})


# ---------- RECHERCHE (moteur type Google : resultats classes + reponse rapide) ----------
def _est_une_question(texte):
    """Detecte si la requete ressemble a une question (point d'interrogation OU
    mot interrogatif en debut). Permet d'afficher une reponse rapide type
    'featured snippet' Google uniquement quand c'est pertinent."""
    t = texte.lower().strip()
    if not t:
        return False
    if '?' in t:
        return True
    mots_q = ('qui ', 'quoi ', 'quand ', 'ou ', 'où ', 'comment ', 'pourquoi ',
              'quel ', 'quelle ', 'quels ', 'quelles ', 'que ', "qu'est", 'est-ce',
              'combien ', 'c\'est quoi', 'c est quoi')
    return any(t.startswith(m) for m in mots_q)


def recherche(request):
    q = (request.GET.get('q') or '').strip()
    articles = revue = autres = []
    reponse_rapide = None
    total = 0
    if q:
        from django.db.models import Case, When, IntegerField, Value
        # Reponse rapide (snippet Google) : uniquement pour les questions.
        if _est_une_question(q):
            try:
                from assistant.engine import repondre as _repondre_ia
                reponse_rapide = _repondre_ia(q)
            except Exception:
                reponse_rapide = None
        # Classement par pertinence : titre > chapo > corps. Un match dans le titre
        # vaut 3 points, dans le chapo 2, dans le corps 1. On trie par score decroissant.
        articles = (Article.objects.filter(
                Q(titre__icontains=q) | Q(chapo__icontains=q) | Q(corps__icontains=q),
                publie=True)
            .annotate(score=(
                Case(When(titre__icontains=q, then=Value(3)), default=Value(0), output_field=IntegerField())
                + Case(When(chapo__icontains=q, then=Value(2)), default=Value(0), output_field=IntegerField())
                + Case(When(corps__icontains=q, then=Value(1)), default=Value(0), output_field=IntegerField())
            ))
            .order_by('-score', '-date_publication')[:20])
        revue = (RevueItem.objects.filter(
                Q(titre__icontains=q) | Q(resume__icontains=q))
            .select_related('source')
            .annotate(score=(
                Case(When(titre__icontains=q, then=Value(2)), default=Value(0), output_field=IntegerField())
                + Case(When(resume__icontains=q, then=Value(1)), default=Value(0), output_field=IntegerField())
            ))
            .order_by('-score', '-date')[:20])
        autres = []
        for model, espace in ((Ressource, 'Académie'), (ItemCommunaute, 'Communauté'),
                              (MediaSenegal, 'Médias du Sénégal')):
            for o in model.objects.filter(
                    Q(titre__icontains=q) | Q(description__icontains=q), publie=True)[:6]:
                autres.append({'titre': o.titre, 'espace': espace,
                               'desc': o.description, 'lien': o.lien})
        total = len(articles) + len(revue) + len(autres)
    return render(request, 'recherche.html', {'q': q, 'articles': articles,
                                               'revue': revue, 'autres': autres,
                                               'total': total, 'reponse_rapide': reponse_rapide})


def newsletter(request):
    """Inscription à la lettre d'information depuis le pied de page (toutes pages)."""
    from django.contrib import messages
    from django.core.validators import validate_email
    from django.core.exceptions import ValidationError
    from core.models import AbonneNewsletter

    suivant = request.POST.get('next') or request.META.get('HTTP_REFERER') or reverse('home')
    if request.method != 'POST':
        return redirect(suivant)
    email = (request.POST.get('email') or '').strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        messages.error(request, "Veuillez saisir une adresse email valide.")
        return redirect(suivant)
    _, cree = AbonneNewsletter.objects.get_or_create(email=email)
    if cree:
        messages.success(request, "Merci ! Vous êtes bien inscrit(e) à la lettre d'information.")
    else:
        messages.success(request, "Vous êtes déjà inscrit(e) à la lettre d'information.")
    return redirect(suivant)


def ping(request):
    """Point de santé ultra-léger (aucune requête DB) pour garder le service
    éveillé via un pinger externe (UptimeRobot / Cloudflare Worker Cron)."""
    from django.http import HttpResponse
    resp = HttpResponse('ok', content_type='text/plain')
    resp['Cache-Control'] = 'no-store'
    return resp


def robots_txt(request):
    """robots.txt : écarte les robots des zones sensibles et limite le rythme."""
    from django.http import HttpResponse
    lignes = [
        'User-agent: *',
        'Disallow: /admin/',
        'Disallow: /mon-compte/',
        'Disallow: /moderation/',
        'Disallow: /assistant/',
        'Disallow: /connexion/',
        'Disallow: /inscription/',
        'Disallow: /reinitialiser/',
        'Disallow: /mot-de-passe/',
        'Disallow: /dossiers/bibliotheque/',
        'Crawl-delay: 5',
    ]
    return HttpResponse('\n'.join(lignes) + '\n', content_type='text/plain')


def service_worker(request):
    """Service worker servi a la racine (/sw.js) pour couvrir tout le site (PWA)."""
    resp = render(request, 'sw.js', content_type='application/javascript')
    resp['Cache-Control'] = 'no-cache'   # que le navigateur detecte vite les MAJ du SW
    resp['Service-Worker-Allowed'] = '/'
    return resp


def hors_ligne(request):
    """Page de secours affichee hors connexion (mise en cache par le service worker)."""
    return render(request, 'offline.html')


def latest_json(request):
    from django.http import JsonResponse
    items = []
    for d in _mur_items():
        items.append({
            'titre': d['titre'], 'source': d['source'], 'url': d['url'],
            'time': d['date'].strftime('%H:%M'), 'datetime': d['date'].strftime('%d/%m %H:%M'),
            'image': d['image'], 'externe': d['externe'],
        })
    resp = JsonResponse({'items': items})
    # Mise en cache courte (navigateur + CDN) : allège le serveur face aux sondages.
    resp['Cache-Control'] = 'public, max-age=45'
    return resp
