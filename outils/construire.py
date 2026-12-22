#!/usr/bin/env python3
"""Construit le site DuSol.

Chaque page est écrite dans contenu/pages/<page>.html : une première ligne
<!--{...}--> donne ses métadonnées (JSON), le reste est le contenu de <main>.
Ce script ajoute l'en-tête, le pied de page, les métadonnées de partage et
écrit les pages finales à la racine du dépôt, avec sitemap.xml et robots.txt.

Les contenus modifiables depuis l'éditeur visuel (Pages CMS, voir .pages.yml) :
  contenu/donnees/site.yml        coordonnées et réseaux sociaux
  contenu/donnees/evenement.yml   événement « À la une », son programme, ses photos et vidéos
  contenu/donnees/videos.yml      vidéo principale et vidéothèque (fichiers chargés ou liens)
  contenu/actualites/*.md         actualités (une page par actualité qui a un texte, des photos ou des vidéos)
  contenu/programmes/*.md         programmes (une page par programme qui a un texte, des photos ou des vidéos)
  contenu/projets/*.md            projets (même principe)
Ils sont insérés dans les pages à la place des repères {{...}}. Les photos et vidéos chargées
depuis l'éditeur vont dans medias/images/ et medias/videos/ ; voir outils/medias.py.

Adresse du site : si un fichier CNAME existe à la racine (domaine personnalisé
configuré dans GitHub Pages), le site utilise ce domaine ; sinon l'adresse GitHub.

Utilisation : python3 outils/construire.py
Dépendances : pip install -r outils/requirements.txt
"""
import hashlib
import html
import json
import pathlib
import re
from datetime import date, datetime

import sys

import markdown
import yaml
from PIL import Image, ImageOps

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import medias  # noqa: E402  (photos, vidéos, galeries)

RACINE = pathlib.Path(__file__).resolve().parent.parent
CONTENU = RACINE / "contenu" / "pages"
DONNEES = RACINE / "contenu" / "donnees"
ACTUALITES = RACINE / "contenu" / "actualites"
PROGRAMMES = RACINE / "contenu" / "programmes"
PROJETS = RACINE / "contenu" / "projets"

_cname = RACINE / "CNAME"
_domaine = _cname.read_text().strip() if _cname.exists() else ""
URL = f"https://{_domaine}/" if _domaine else "https://dusol-global.github.io/dusol-site/"
CHEMIN = "/" if _domaine else "/dusol-site/"
# Numéro de version des feuilles de style et scripts : change seulement quand leur contenu change.
VERSION = hashlib.sha1((RACINE / "assets/css/dusol.css").read_bytes() + (RACINE / "assets/js/dusol.js").read_bytes()).hexdigest()[:10]


def lire_yaml(nom):
    return yaml.safe_load((DONNEES / nom).read_text()) or {}


def esc(texte):
    return html.escape(str(texte or "").strip(), quote=False)


def attr(texte):
    return html.escape(str(texte or "").strip(), quote=True)


def paragraphes(texte):
    return "\n".join(f"<p>{esc(p)}</p>" for p in re.split(r"\n\s*\n", str(texte or "").strip()) if p.strip())


chemin_local = medias.chemin_local


def image_valable(src):
    """Chemin relatif d'une image existante, ou chaîne vide."""
    src = chemin_local(src)
    return src if src and (RACINE / src).is_file() else ""


SITE = lire_yaml("site.yml")

# Ordre de lecture du site : sert au menu, au pied de page, au lien « Poursuivre » et au plan du site.
PAGES = [
    ("index", "Accueil"),
    ("qui-sommes-nous", "Qui sommes-nous"),
    ("domaines", "Domaines d'action"),
    ("programmes", "Programmes"),
    ("ou-nous-agissons", "Où nous agissons"),
    ("odd", "Objectifs de développement durable"),
    ("actualites", "Actualités et vidéos"),
    ("s-engager", "S'engager"),
    ("faire-un-don", "Faire un don"),
    ("contact", "Contact"),
    ("mentions-legales", "Mentions légales"),
    ("404", "Page introuvable"),
]
MENU = ["qui-sommes-nous", "domaines", "programmes", "ou-nous-agissons", "actualites", "s-engager"]
NOMS = dict(PAGES)

PLATEFORMES = {
    "facebook": ("Facebook", "i-fb"),
    "linkedin": ("LinkedIn", "i-li"),
    "instagram": ("Instagram", "i-ig"),
    "tiktok": ("TikTok", "i-tt"),
    "x": ("X", "i-x"),
}
# Une adresse vide dans site.yml affiche l'icône grisée « bientôt disponible ».
RESEAUX = [("X (Twitter)" if cle == "x" else nom, icone, (SITE.get("reseaux") or {}).get(cle) or None)
           for cle, (nom, icone) in PLATEFORMES.items()]
TELEPHONES = [str(t).strip() for t in SITE.get("telephones") or []]


def tel(numero, classe=""):
    c = f' class="{classe}"' if classe else ""
    return f'<a{c} href="tel:{re.sub(r"[^+0-9]", "", numero)}">{esc(numero)}</a>'


def lien(page):
    return "./" if page == "index" else f"{page}.html"


def reseaux(style):
    items = []
    for nom, icone, url in RESEAUX:
        svg = f'<svg aria-hidden="true"><use href="#{icone}"/></svg>'
        if url:
            items.append(f'<li><a href="{url}" target="_blank" rel="noopener" aria-label="DuSol sur {nom} (nouvel onglet)" title="{nom}">{svg}</a></li>')
        else:
            items.append(f'<li><span class="bientot" role="img" aria-label="{nom} : bientôt disponible" title="{nom} : bientôt">{svg}</span></li>')
    return f'<ul class="reseaux {style}">{"".join(items)}</ul>'


SPRITE = (RACINE / "outils" / "icones.svg").read_text().strip()

JEU = '''<canvas id="semis" aria-hidden="true"></canvas>
<div class="main-semeur" id="semeur" aria-hidden="true"><span class="anneau"></span><span class="graine"></span></div>
<div class="potager" id="potager" aria-hidden="true"><span class="pastille"><svg viewBox="0 0 20 20"><path d="M10 17V9" stroke="#F5F1E8" stroke-width="1.8" stroke-linecap="round"/><path d="M10 10C10 6 7 4 3.5 4 3.5 7.5 6 10 10 10z" fill="#9BC27E"/><path d="M10 9c0-3.5 2.6-5.5 6.5-5.5 0 3.5-2.5 5.5-6.5 5.5z" fill="#DFA851"/></svg></span><span id="pot-txt">Déplacez la souris pour semer</span><span class="jauge-pot"><i id="pot-j"></i></span></div>'''


def entete(page):
    items = []
    for p in MENU:
        courant = ' aria-current="page"' if p == page else ""
        items.append(f'<li><a href="{lien(p)}"{courant}>{NOMS[p]}</a></li>')
    courant = ' aria-current="page"' if page == "faire-un-don" else ""
    items.append(f'<li class="cta"><a href="faire-un-don.html"{courant}>Faire un don</a></li>')
    return f'''<header class="site" id="entete">
  <div class="wrap">
    <a class="brand" href="./" aria-label="DuSol, page d'accueil"><img src="logos/dusol-blanc.svg" alt="DuSol" width="160" height="50"></a>
    <button class="menu-btn" id="menu-btn" type="button" aria-expanded="false" aria-controls="nav-main">Menu</button>
    <nav class="main" id="nav-main" aria-label="Navigation principale">
      <ul>{"".join(items)}</ul>
    </nav>
  </div>
  <div class="lecture" aria-hidden="true"><i id="lecture"></i></div>
</header>'''


def pied():
    return f'''<footer class="strate site">
  <div class="wrap">
    <p class="devise">Gardiens des <em>Terres,</em><br>Bâtisseurs d'Avenir.</p>
    <div class="haut">
      <div>
        <img class="logo" src="logos/dusol-blanc.svg" alt="DuSol" width="186" height="58" loading="lazy">
        <p class="slogan">Gestion durable des sols pour un avenir résilient.</p>
        <div class="pied-reseaux">{reseaux("sombre")}</div>
      </div>
      <nav aria-label="Le réseau"><h2>DuSol</h2><ul><li><a href="qui-sommes-nous.html">Qui sommes-nous</a></li><li><a href="domaines.html">Domaines d'action</a></li><li><a href="programmes.html">Programmes</a></li><li><a href="ou-nous-agissons.html">Où nous agissons</a></li><li><a href="odd.html">Objectifs de développement durable</a></li></ul></nav>
      <nav aria-label="Agir"><h2>Agir</h2><ul><li><a href="faire-un-don.html">Faire un don</a></li><li><a href="s-engager.html">Devenir ambassadeur</a></li><li><a href="s-engager.html#partenaire">Devenir partenaire</a></li><li><a href="actualites.html">Actualités et vidéos</a></li><li><a href="contact.html">Contact</a></li></ul></nav>
      <div><h2>DuSol Togo</h2><ul><li><a href="mailto:{attr(SITE["courriel"])}">{esc(SITE["courriel"])}</a></li>{"".join("<li>" + tel(n, "num") + "</li>" for n in TELEPHONES)}<li>{esc(SITE.get("siege"))}</li></ul></div>
    </div>
    <div class="bas"><span>© <span class="num">{date.today().year}</span> DuSol Sustainable Network · Branche Togo : DuSol Togo, Lomé</span><a href="mentions-legales.html">Mentions légales et confidentialité</a></div>
  </div>
</footer>'''


def hero_page(m):
    h = m["hero"]
    parent = f'<li><a href="{lien(h["parent"])}">{NOMS[h["parent"]]}</a></li>' if h.get("parent") else ""
    fil = f'<nav class="fil" aria-label="Fil d\'Ariane"><ol><li><a href="./">Accueil</a></li>{parent}<li aria-current="page">{h.get("fil", NOMS.get(m["page"], ""))}</li></ol></nav>'
    lignes = "".join(f'<span class="l"><span style="--d:{.12 + i * .12:.2f}s">{l}</span></span>' for i, l in enumerate(h["h1"]))
    chapo = f'<p class="chapo">{h["chapo"]}</p>' if h.get("chapo") else ""
    court = " court" if h.get("court") else ""
    return f'''<section class="hero-page{court} semer">
  <div class="fond"><img src="{h["photo"]}" alt="" fetchpriority="high"></div>
  <div class="wrap">
    {fil}
    <p class="rubrique">{h["rubrique"]}</p>
    <h1>{lignes}</h1>
    {chapo}
  </div>
  {('<p class="credit">' + h["legende"] + '</p>') if h.get("legende") else ""}
</section>'''


def poursuivre(m):
    suite = m.get("suite")
    if not suite:
        return ""
    return f'''<nav class="poursuivre" aria-label="Page suivante">
  <a class="wrap" href="{lien(suite)}">
    <span class="k">Poursuivre</span>
    <span class="t">{NOMS[suite]}</span>
    <span class="fleche" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M8 24h30M28 13l11 11-11 11"/></svg></span>
  </a>
</nav>'''


def dimensions(corps):
    """Ajoute largeur et hauteur aux images locales, pour éviter les sauts de mise en page."""
    def ajoute(mo):
        balise = mo.group(0)
        if " width=" in balise:
            return balise
        src = re.search(r'src="([^"]+)"', balise)
        if not src or src.group(1).startswith("http"):
            return balise
        f = RACINE / src.group(1)
        if f.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".gif") or not f.exists():
            return balise
        with Image.open(f) as im:
            w, h = im.size
        debut = balise[:-2].rstrip() if balise.endswith("/>") else balise[:-1]
        return debut + f' width="{w}" height="{h}">'
    return re.sub(r"<img\b[^>]*>", ajoute, corps)


# ---------- Contenus modifiables : événement, actualités, vidéos ----------

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]
EVENEMENT = lire_yaml("evenement.yml")


def instant(valeur):
    """Date et heure de Lomé (UTC+0), au format ISO compris par le navigateur."""
    if isinstance(valeur, datetime):
        d = valeur
    else:
        d = datetime.fromisoformat(str(valeur).strip().replace(" ", "T"))
    return d.replace(tzinfo=None)


def evenement_tete(ev, ancre):
    debut, fin = instant(ev["debut"]), instant(ev["fin"])
    id_ancre = ' id="jms-2026"' if ancre else ""
    return f'''<section class="strate jms bande"{id_ancre}>
  <canvas id="pluie" aria-hidden="true"></canvas>
  <div class="wrap">
    <div class="grille">
      <div class="monte-in">
        <p class="rubrique">À la une · {esc(ev["nom"])}</p>
        <div class="date num" aria-label="{debut.day} {MOIS[debut.month - 1]}">{debut.day:02d}<span>.{debut.month:02d}</span></div>
        <p class="jour">{esc(ev["date_affichee"])} · {esc(ev["lieu"])}</p>
        <div class="compte num" aria-label="Temps restant avant la journée" data-debut="{debut.isoformat()}Z" data-fin="{fin.isoformat()}Z" data-en-cours="{attr(ev.get("message_en_cours"))}" data-termine="{attr(ev.get("message_termine"))}">
          <div><b id="cj">0</b><span>jours</span></div>
          <div><b id="ch">00</b><span>heures</span></div>
          <div><b id="cm">00</b><span>minutes</span></div>
          <div><b id="cs">00</b><span>secondes</span></div>
        </div>
      </div>
      <div class="monte-in">
        <h2>{esc(ev["theme"])}</h2>'''


def evenement_accueil():
    ev = EVENEMENT
    if not ev.get("afficher_accueil", True):
        return ""
    return evenement_tete(ev, False) + f'''
        <div class="txt">
{paragraphes(ev.get("resume_accueil"))}
        </div>
        <div class="btns" style="margin-top:28px"><a class="btn or" href="actualites.html#jms-2026">Découvrir le programme</a></div>
      </div>
    </div>
  </div>
</section>
'''


def evenement_complet():
    ev = EVENEMENT
    tags = "".join(f"<span>{esc(m)}</span>" for m in ev.get("mots_dieses") or [])
    tags = f'\n        <div class="tags">{tags}</div>' if tags else ""
    return evenement_tete(ev, True) + f'''
        <div class="txt">
{paragraphes(ev.get("presentation"))}
        </div>{tags}
        <div class="btns" style="margin-top:28px"><a class="btn or" href="contact.html?objet=jms">Participer à la journée</a></div>
      </div>
    </div>
  </div>
</section>
'''


def evenement_programme():
    ev = EVENEMENT
    etapes = ev.get("programme") or []
    if not etapes:
        return ""
    lignes = []
    for e in etapes:
        fort = ' class="fort"' if e.get("temps_fort") else ""
        detail = f"<small>{esc(e['detail'])}</small>" if e.get("detail") else ""
        lignes.append(f'      <li{fort}><span class="h num">{esc(e.get("heure"))}</span><span class="s">{esc(e.get("titre"))}{detail}</span></li>')
    note = f'\n      <p class="note-prog">{esc(ev["programme_note"])}</p>' if ev.get("programme_note") else ""
    return f'''<section class="strate programme-jms bande">
  <div class="wrap grille">
    <div class="monte-in">
      <p class="rubrique">Programme de la journée</p>
      <h2 class="h2">Une journée pour comprendre, apprendre et agir.</h2>{note}
    </div>
    <ol class="deroule monte-in">
''' + "\n".join(lignes) + '''
    </ol>
  </div>
</section>
'''


def evenement_medias():
    """Affiche, photos et vidéos de l'événement à la une (page Actualités), si l'équipe en a ajouté."""
    ev = EVENEMENT
    affiche = image_valable(ev.get("affiche"))
    photos = medias.galerie(ev.get("galerie"))
    videos_ev = medias.videotheque(ev.get("videos"))
    if not (affiche or photos or videos_ev):
        return ""
    bloc_affiche = ""
    if affiche:
        alt = ev.get("description_affiche") or f"Affiche : {ev.get('nom', '')}"
        bloc_affiche = (f'\n    <figure class="affiche monte-in"><a href="{attr(affiche)}" data-agrandir data-legende="{attr(alt)}">'
                        f'<img src="{attr(affiche)}" alt="{attr(alt)}" loading="lazy"></a></figure>')
    titre = esc(ev.get("titre_medias")) or "La journée en images."
    contenu = ""
    if photos:
        contenu += f"\n    <div class=\"monte-in\">{photos}</div>"
    if videos_ev:
        contenu += f"\n    <div class=\"monte-in\">{videos_ev}</div>"
    classe = " avec-affiche" if affiche else ""
    return f'''<section class="strate alt medias-ev bande">
  <div class="wrap{classe}">
    <div class="tete monte-in">
      <p class="rubrique">{esc(ev.get("nom"))} · Photos et vidéos</p>
      <h2 class="h2">{titre}</h2>
    </div>{bloc_affiche}
    <div class="medias-corps">{contenu}
    </div>
  </div>
</section>
'''


def date_texte(d):
    return f"{d.day} {MOIS[d.month - 1]} {d.year}"


def lire_collection(dossier, prefixe):
    """Fiches Markdown d'un dossier (actualités, programmes, projets), sans les brouillons.

    Chaque fiche a sa propre page (<prefixe>-<nom>.html) dès qu'elle a un texte complet,
    des photos ou des vidéos."""
    fiches = []
    for f in sorted(dossier.glob("*.md")):
        texte = f.read_text()
        entete_md, corps = {}, texte
        morceaux = re.match(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", texte, re.S)
        if morceaux:
            try:
                entete_md = yaml.safe_load(morceaux.group(1)) or {}
            except yaml.YAMLError as e:
                raise SystemExit(f"Fiche illisible : {f.relative_to(RACINE)}\n{e}")
            corps = morceaux.group(2)
        if entete_md.get("brouillon"):
            continue
        a = dict(entete_md)
        a["fichier"] = f
        a["slug"] = re.sub(r"[^a-z0-9-]+", "-", f.stem.lower()).strip("-")
        if prefixe != "actualite":  # « 02-edusolej.md » donne la page programme-edusolej.html
            a["slug"] = re.sub(r"^\d+-", "", a["slug"]) or a["slug"]
        a["corps"] = corps.strip()
        a["galerie"] = [g for g in (a.get("galerie") or []) if g]
        a["videos"] = [v for v in (a.get("videos") or []) if v and (v.get("fichier") or v.get("adresse"))]
        riche = a["corps"] or medias.nombre_photos(a["galerie"]) or a["videos"]
        a["page"] = f"{prefixe}-{a['slug']}" if riche else None
        fiches.append(a)
    return fiches


def lire_actualites():
    """Actualités de contenu/actualites, de la plus récente à la plus ancienne."""
    actus = lire_collection(ACTUALITES, "actualite")
    for a in actus:
        d = a.get("date")
        a["date"] = d if isinstance(d, date) else date.fromisoformat(str(d)[:10]) if d else date.fromtimestamp(a["fichier"].stat().st_mtime)
    actus.sort(key=lambda a: a["date"], reverse=True)
    return actus


def ordre(fiche):
    try:
        return (float(fiche.get("ordre")), fiche.get("nom") or "")
    except (TypeError, ValueError):
        return (9999, str(fiche.get("nom") or ""))


ACTUS = lire_actualites()
PROGS = sorted((p for p in lire_collection(PROGRAMMES, "programme") if p.get("nom")), key=ordre)
PROJS = sorted((p for p in lire_collection(PROJETS, "projet") if p.get("nom")), key=ordre)


def couverture(fiche):
    """Photo principale d'une fiche : sa photo, sinon la première de la galerie, sinon l'aperçu d'une vidéo."""
    photo = image_valable(fiche.get("photo"))
    if photo:
        return photo, str(fiche.get("description_photo") or "")
    photo, legende = medias.premiere_photo(fiche.get("galerie"))
    if photo:
        return photo, legende
    for v in fiche.get("videos") or []:
        d = medias.analyse(v)
        if d and d.get("apercu"):
            return d["apercu"], ""
    return "", ""


def compte_medias(fiche):
    n_photos, n_videos = medias.nombre_photos(fiche.get("galerie")), len(fiche.get("videos") or [])
    morceaux = []
    if n_photos:
        morceaux.append(f"{n_photos} photo{'s' if n_photos > 1 else ''}")
    if n_videos:
        morceaux.append(f"{n_videos} vidéo{'s' if n_videos > 1 else ''}")
    return " · ".join(morceaux)


def carte_actualite(a):
    photo, alt = couverture(a)
    classe = "actu photo monte-in" if photo else "actu monte-in"
    img = f'\n        <img src="{attr(photo)}" alt="{attr(a.get("description_photo") or alt)}" loading="lazy">' if photo else ""
    quand = esc(a.get("etiquette")) or date_texte(a["date"])
    citation = f'\n        <blockquote>« {esc(a["citation"])} »</blockquote>' if a.get("citation") else ""
    resume = f'\n        <p>{esc(a["resume"])}</p>' if a.get("resume") else ""
    nb = compte_medias(a)
    nb = f'\n        <p class="nb-medias">{nb}</p>' if nb else ""
    liens = []
    if a["page"]:
        texte = "Lire l'article" if a["corps"] else "Voir les photos et vidéos"
        liens.append(f'<a class="lien-fleche" href="{a["page"]}.html">{texte}</a>')
    if a.get("lien_texte") and a.get("lien_adresse"):
        liens.append(f'<a class="lien-fleche" href="{attr(a["lien_adresse"])}">{esc(a["lien_texte"])}</a>')
    pied_carte = f'\n        <p>{" ".join(liens)}</p>' if liens else ""
    return f'''      <article class="{classe}">{img}
        <p class="quand">{quand}</p>
        <h3>{esc(a["titre"])}</h3>{citation}{resume}{nb}{pied_carte}
      </article>'''


def actualites():
    if not ACTUS:
        return '      <p class="actu">Les prochaines actualités arrivent bientôt.</p>'
    return "\n".join(carte_actualite(a) for a in ACTUS)


def texte_riche(corps):
    """Texte complet d'une fiche (Markdown de l'éditeur) : photos, liens et vidéos insérés dans le texte."""
    if not corps:
        return ""
    h = markdown.markdown(corps, extensions=["extra", "sane_lists"], output_format="html")
    h = re.sub(r'(src|href)="/(?!/)', r'\1="', h)
    h = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', h)
    return medias.videos_dans_texte(h)


def page_fiche(m, corps_html, fiche, avant="", apres="", retour=("actualites", "Toutes les actualités")):
    """Page d'une actualité, d'un programme ou d'un projet : texte, puis photos, puis vidéos."""
    photos = medias.galerie(fiche.get("galerie"))
    vids = medias.videotheque(fiche.get("videos"))
    blocs = ""
    if photos:
        n = medias.nombre_photos(fiche.get("galerie"))
        blocs += f'\n    <section class="bloc-medias" aria-label="Photos"><h2>En images <small class="num">{n} photo{"s" if n > 1 else ""}</small></h2>{photos}</section>'
    if vids:
        blocs += f'\n    <section class="bloc-medias" aria-label="Vidéos"><h2>En vidéo</h2>{vids}</section>'
    lien_sup = ""
    if fiche.get("lien_texte") and fiche.get("lien_adresse"):
        lien_sup = f' <a class="lien-fleche" href="{attr(fiche["lien_adresse"])}">{esc(fiche["lien_texte"])}</a>'
    corps = f'''<article class="strate texte-legal article bande">
  <div class="wrap">
{avant}{corps_html}{blocs}{apres}
    <p class="retour"><a class="lien-fleche" href="{lien(retour[0])}">{retour[1]}</a>{lien_sup}</p>
  </div>
</article>'''
    photo, _ = couverture(fiche)
    if photo and pathlib.Path(photo).suffix.lower() in (".jpg", ".jpeg", ".png"):
        m["partage"] = photo
    return assemble(m, corps)


def page_actualite(a):
    photo, _ = couverture(a)
    quand = esc(a.get("etiquette")) or date_texte(a["date"])
    m = {
        "page": a["page"], "titre": a["titre"], "description": a.get("resume") or a["titre"], "suite": "actualites",
        "hero": {"photo": photo or "img/arrosage-planche.jpg", "rubrique": "Actualités", "court": True,
                 "parent": "actualites", "fil": esc(a["titre"]), "h1": [esc(a["titre"])], "chapo": esc(a.get("resume"))},
    }
    citation = f'\n    <blockquote class="citation">« {esc(a["citation"])} »</blockquote>' if a.get("citation") else ""
    avant = f'    <p class="quand"><time datetime="{a["date"].isoformat()}">{quand}</time></p>{citation}\n'
    return page_fiche(m, texte_riche(a["corps"]), a, avant=avant)


# ---------- Programmes et projets ----------

NOMBRES = ["Aucun", "Un", "Deux", "Trois", "Quatre", "Cinq", "Six", "Sept", "Huit", "Neuf", "Dix", "Onze", "Douze"]


def nombre_en_lettres(n):
    return NOMBRES[n] if n < len(NOMBRES) else str(n)


def logo(fiche, classe=""):
    src = image_valable(fiche.get("logo"))
    if not src:
        return ""
    c = f' class="{classe}"' if classe else ""
    return f'<img{c} src="{attr(src)}" alt="{attr(fiche.get("description_logo") or fiche.get("nom"))}" loading="lazy">'


def projets_de(programme):
    nom = str(programme.get("nom") or "").strip().lower()
    return [p for p in PROJS if str(p.get("programme") or "").strip().lower() == nom]


def programmes():
    if not PROGS:
        return ""
    lignes = []
    for i, p in enumerate(PROGS):
        sous = f"<small>{esc(p['sous_titre'])}</small>" if p.get("sous_titre") else ""
        badge = f'<span class="badge">{esc(p["badge"])}</span>' if p.get("badge") else ""
        plus = f'<a class="lien-fleche" href="{p["page"]}.html">Découvrir le programme</a>' if p["page"] else ""
        lignes.append(f'      <li class="monte-in"><span class="nom"><span class="num-p num">{i + 1:02d}</span>{esc(p["nom"])}{sous}</span>'
                      f'<span class="info">{esc(p.get("resume"))}{badge}{logo(p)}{plus}</span></li>')
    return '    <ol class="index">\n' + "\n".join(lignes) + "\n    </ol>"


def carte_projet(p):
    photo, alt = couverture(p)
    figure = f'<figure><img src="{attr(photo)}" alt="{attr(p.get("description_photo") or alt)}" loading="lazy"></figure>' if photo else ""
    classe = "projets monte-in" if photo else "projets sans-photo monte-in"
    programme = f"Projet · {esc(p['programme'])}" if p.get("programme") else "Projet"
    logos = logo(p)
    logos = f'\n        <div class="logos">{logos}</div>' if logos else ""
    nb = compte_medias(p)
    nb = f'\n        <p class="nb-medias">{nb}</p>' if nb else ""
    plus = f'\n        <p><a class="lien-fleche" href="{p["page"]}.html">Découvrir le projet</a></p>' if p["page"] else ""
    return f'''    <div class="{classe}">
      {figure}
      <div class="corps">
        <p class="rubrique">{programme}</p>
        <h3>{esc(p["nom"])}</h3>
        <p>{esc(p.get("resume"))}</p>{logos}{nb}{plus}
      </div>
    </div>'''


def projets():
    if not PROJS:
        return ""
    return '    <div class="liste-projets">\n' + "\n".join(carte_projet(p) for p in PROJS) + "\n    </div>"


def page_programme(p):
    photo, _ = couverture(p)
    m = {
        "page": p["page"], "titre": p["nom"], "description": p.get("resume") or p["nom"], "suite": "programmes",
        "hero": {"photo": photo or "img/restitution.jpg", "rubrique": "Programme", "court": True,
                 "parent": "programmes", "fil": esc(p["nom"]),
                 "h1": [esc(p["nom"])] + ([f"<em>{esc(p['sous_titre'])}</em>"] if p.get("sous_titre") else []),
                 "chapo": esc(p.get("resume"))},
    }
    tete = []
    if p.get("badge"):
        tete.append(f'<p class="quand">{esc(p["badge"])}</p>')
    if logo(p):
        tete.append(f'<p class="logo-fiche">{logo(p)}</p>')
    avant = ("    " + "\n    ".join(tete) + "\n") if tete else ""
    lies = projets_de(p)
    apres = ""
    if lies:
        cartes = "".join(
            f'<li><a href="{q["page"] + ".html" if q["page"] else "programmes.html"}"><b>{esc(q["nom"])}</b><span>{esc(q.get("resume"))}</span></a></li>'
            for q in lies)
        apres = f'\n    <section class="bloc-medias"><h2>Les projets du programme</h2><ul class="projets-lies">{cartes}</ul></section>'
    return page_fiche(m, texte_riche(p["corps"]), p, avant=avant, apres=apres, retour=("programmes", "Tous les programmes"))


def page_projet(p):
    photo, _ = couverture(p)
    m = {
        "page": p["page"], "titre": p["nom"], "description": p.get("resume") or p["nom"], "suite": "programmes",
        "hero": {"photo": photo or "img/formatrices.jpg", "rubrique": "Projet", "court": True,
                 "parent": "programmes", "fil": esc(p["nom"]), "h1": [esc(p["nom"])], "chapo": esc(p.get("resume"))},
    }
    tete = []
    parent = next((q for q in PROGS if str(q.get("nom", "")).lower() == str(p.get("programme", "")).strip().lower()), None)
    if parent:
        cible = f'{parent["page"]}.html' if parent["page"] else "programmes.html"
        tete.append(f'<p class="quand">Programme <a href="{cible}">{esc(parent["nom"])}</a></p>')
    elif p.get("programme"):
        tete.append(f'<p class="quand">Programme {esc(p["programme"])}</p>')
    if logo(p):
        tete.append(f'<p class="logo-fiche">{logo(p)}</p>')
    avant = ("    " + "\n    ".join(tete) + "\n") if tete else ""
    return page_fiche(m, texte_riche(p["corps"]), p, avant=avant, retour=("programmes", "Tous les programmes"))


# ---------- Vidéos ----------

VIDEOS = lire_yaml("videos.yml")


def video_une():
    """Grande vidéo de l'accueil et de la page Actualités et vidéos."""
    v = VIDEOS.get("une") or {}
    d = medias.analyse(v)
    if not d:
        return ""
    titre = esc(v.get("titre")) or "En vidéo"
    if d["type"] == "fichier":
        poster = f' poster="{attr(d["apercu"])}"' if d.get("apercu") else ""
        src = d["src"] if d.get("apercu") else d["src"] + "#t=0.5"
        duree = f" · {esc(d['duree'])}" if d.get("duree") else ""
        ecran = f'''      <div class="ecran{' vertical' if d.get('vertical') else ''} monte-in">
        <video id="video-sols" playsinline preload="metadata"{poster} aria-label="{attr(d["alt"])}">
          <source src="{attr(src)}" type="{d["mime"]}">
        </video>
        <button class="lire" id="lire" type="button" aria-label="Lire la vidéo"><span><svg viewBox="0 0 24 24"><path d="M7 4.5l13 7.5-13 7.5z"/></svg></span><em>Regarder{duree}</em></button>
      </div>'''
    else:
        ecran = f'      <div class="ecran-lien monte-in">{medias.cadre(d)}</div>'
    points = "".join(
        f'\n          <li><span class="n">{i + 1}</span><div><b>{esc(pt.get("titre"))}</b>'
        + (f'<span class="d">{esc(pt["detail"])}</span>' if pt.get("detail") else "") + "</div></li>"
        for i, pt in enumerate(v.get("points") or []) if pt and pt.get("titre"))
    points = f'\n        <ol class="gestes">{points}\n        </ol>' if points else ""
    texte = f'\n        <p class="intro-txt">{esc(v["texte"])}</p>' if v.get("texte") else ""
    return f'''    <div class="tete monte-in">
      <p class="rubrique">En vidéo</p>
      <h2 class="h2">{titre}</h2>
    </div>
    <div class="grille">
{ecran}
      <div class="monte-in">{texte}{points}
      </div>
    </div>
'''


def videos():
    return medias.videotheque(VIDEOS.get("videos"), numeros=True) or '<p class="intro-txt">De nouvelles vidéos arrivent bientôt.</p>'


def remplace_textes(texte):
    """Repères de texte simple, utilisables aussi dans la ligne de métadonnées."""
    return (texte.replace("{{courriel}}", esc(SITE["courriel"]))
                 .replace("{{telephone}}", esc(TELEPHONES[0] if TELEPHONES else ""))
                 .replace("{{siege}}", esc(SITE.get("siege")))
                 .replace("{{evenement nom}}", esc(EVENEMENT.get("nom")))
                 .replace("{{programmes nombre}}", nombre_en_lettres(len(PROGS)))
                 .replace("{{programmes noms}}", noms_programmes()))


def noms_programmes():
    """« A, B et C » : sert à la description de la page Programmes (dans la ligne JSON des métadonnées)."""
    noms = [str(p["nom"]).strip().replace('"', "'").replace("\\", "") for p in PROGS]
    return ", ".join(noms[:-1]) + " et " + noms[-1] if len(noms) > 1 else "".join(noms)


def remplace_blocs(corps):
    blocs = {
        "{{reseaux sombre}}": lambda: reseaux("sombre"),
        "{{reseaux clair}}": lambda: reseaux("clair-r"),
        "{{telephones contact}}": lambda: "".join(tel(n, "v num") for n in TELEPHONES),
        "{{telephones texte}}": lambda: ", ".join(tel(n) for n in TELEPHONES),
        "{{evenement accueil}}": evenement_accueil,
        "{{evenement complet}}": evenement_complet,
        "{{evenement programme}}": evenement_programme,
        "{{evenement medias}}": evenement_medias,
        "{{actualites}}": actualites,
        "{{programmes}}": programmes,
        "{{projets}}": projets,
        "{{video une}}": video_une,
        "{{videos}}": videos,
    }
    for repere, fonction in blocs.items():
        if repere in corps:
            corps = corps.replace(repere, fonction())
    reste = re.findall(r"\{\{[^}]*\}\}", corps)
    if reste:
        raise SystemExit(f"Repère inconnu : {reste[0]}")
    return corps


DOSSIERS_PHOTOS = [RACINE / "medias" / "images", RACINE / "img" / "actualites"]


def optimise_photos():
    """Réduit les photos ajoutées depuis l'éditeur visuel (souvent très lourdes, prises au téléphone)
    et les remet à l'endroit (les téléphones enregistrent l'orientation à part)."""
    for dossier in DOSSIERS_PHOTOS:
        for f in dossier.glob("*"):
            ext = f.suffix.lower()
            if ext not in (".jpg", ".jpeg", ".png", ".webp"):
                continue
            with Image.open(f) as im:
                tourne = im.getexif().get(0x0112, 1) not in (0, 1)
                if not tourne and max(im.size) <= 2000 and f.stat().st_size <= 600_000:
                    continue
                im = ImageOps.exif_transpose(im)
                if ext in (".jpg", ".jpeg"):
                    im = im.convert("RGB")
            im.thumbnail((2000, 2000))
            if ext in (".jpg", ".jpeg"):
                im.save(f, quality=82, optimize=True, progressive=True)
            elif ext == ".webp":
                im.save(f, quality=82)
            else:
                im.save(f, optimize=True)
            print(f"Photo optimisée : {f.relative_to(RACINE)}")


def page(nom_fichier):
    texte = remplace_textes((CONTENU / nom_fichier).read_text())
    meta_brut, corps = texte.split("\n", 1)
    m = json.loads(meta_brut.strip()[4:-3])
    m["page"] = nom_fichier[:-5]
    return assemble(m, remplace_blocs(corps))


def assemble(m, corps):
    p = m["page"]
    titre = m["titre"] if p == "index" else f'{m["titre"]} · DuSol'
    url = URL + ("" if p == "index" else f"{p}.html")
    image = URL + m.get("partage", "img/partage.jpg")
    fichier_partage = RACINE / m.get("partage", "img/partage.jpg")
    with Image.open(fichier_partage) as im:
        dims_partage = f'<meta property="og:image:width" content="{im.width}">\n<meta property="og:image:height" content="{im.height}">\n'

    desc = html.escape(m["description"], quote=True)
    jsonld = ""
    if p == "index":
        jsonld = '<script type="application/ld+json">' + json.dumps({
            "@context": "https://schema.org", "@type": "NGO", "name": "DuSol Togo",
            "alternateName": "DuSol", "url": URL, "logo": URL + "logos/favicon.png",
            "slogan": "Gestion durable des sols pour un avenir résilient", "foundingDate": "2023",
            "parentOrganization": {"@type": "Organization", "name": "DuSol Sustainable Network", "foundingDate": "2021"},
            "email": SITE["courriel"], "telephone": TELEPHONES[0] if TELEPHONES else None,
            "address": {"@type": "PostalAddress", "addressLocality": "Lomé", "addressCountry": "TG"},
            "areaServed": "Togo", "sameAs": [u for _, _, u in RESEAUX if u],
        }, ensure_ascii=False) + "</script>"
    robots = '<meta name="robots" content="noindex">' if p == "404" else ""
    # La page 404 peut être servie à n'importe quelle adresse : ses liens partent de la racine du site.
    base = f'<base href="{CHEMIN}">\n' if p == "404" else ""
    canon = "" if p == "404" else f'<link rel="canonical" href="{url}">'
    intro = hero_page(m) if "hero" in m else ""
    principal = dimensions(intro + "\n" + corps.strip() + "\n" + poursuivre(m))
    return f'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{base}<title>{html.escape(titre)}</title>
<meta name="description" content="{desc}">
{robots}{canon}
<meta name="theme-color" content="#1C2916">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="DuSol">
<meta property="og:title" content="{html.escape(titre, quote=True)}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
{dims_partage}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@DuSol_tg">
<link rel="icon" type="image/png" href="logos/favicon.png">
<link rel="apple-touch-icon" href="logos/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800;900&amp;display=swap">
<link rel="stylesheet" href="assets/css/dusol.css?v={VERSION}">
{jsonld}
</head>
<body class="page-{p}">
<a class="evitement" href="#contenu">Aller au contenu</a>
{SPRITE}
{JEU}
<div class="grain" aria-hidden="true"></div>
{entete(p)}
<main id="contenu" tabindex="-1">
{principal}
</main>
{pied()}
<button class="haut-page" id="haut" type="button" aria-label="Revenir en haut de la page"><img src="logos/embleme.png" alt="" width="58" height="58"><span class="fl" aria-hidden="true"><svg viewBox="0 0 12 12"><path d="M6 10V2M2.5 5.5L6 2l3.5 3.5"/></svg></span></button>
<script src="assets/js/dusol.js?v={VERSION}" defer></script>
</body>
</html>
'''


def ecrit_fiches(fiches, prefixe, fabrique):
    """Écrit une page par fiche et supprime les pages des fiches retirées ou passées en brouillon."""
    voulues = {f"{f['page']}.html" for f in fiches if f["page"]}
    for ancienne in RACINE.glob(f"{prefixe}-*.html"):
        if ancienne.name not in voulues:
            ancienne.unlink()
    for f in fiches:
        if f["page"]:
            (RACINE / f"{f['page']}.html").write_text(fabrique(f))
    return [f["page"] + ".html" for f in fiches if f["page"]]


def main():
    optimise_photos()
    for p, _ in PAGES:
        (RACINE / f"{p}.html").write_text(page(f"{p}.html"))
    fiches = ecrit_fiches(ACTUS, "actualite", page_actualite)
    fiches += ecrit_fiches(PROGS, "programme", page_programme)
    fiches += ecrit_fiches(PROJS, "projet", page_projet)
    medias.enregistre_cache()
    adresses = [("" if p == "index" else p + ".html") for p, _ in PAGES if p != "404"] + fiches
    plan = "".join(f"  <url><loc>{URL}{a}</loc></url>\n" for a in adresses)
    (RACINE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + plan + "</urlset>\n")
    (RACINE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {URL}sitemap.xml\n")
    print(f"{len(PAGES)} pages et {len(fiches)} fiche(s) construites (actualités, programmes, projets).")


if __name__ == "__main__":
    main()
