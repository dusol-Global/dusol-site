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

# Ordre de lecture du site : sert au menu, au pied de page, au plan du site.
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
# Un réseau dont l'adresse est vide dans site.yml n'est pas affiché.
RESEAUX = [(nom, icone, (SITE.get("reseaux") or {}).get(cle) or None)
           for cle, (nom, icone) in PLATEFORMES.items()]
TELEPHONES = [str(t).strip() for t in SITE.get("telephones") or []]


def tel(numero, classe=""):
    c = f' class="{classe}"' if classe else ""
    return f'<a{c} href="tel:{re.sub(r"[^+0-9]", "", numero)}">{esc(numero)}</a>'


def lien(page):
    return "./" if page == "index" else f"{page}.html"


def reseaux():
    items = "".join(
        f'<li><a href="{url}" target="_blank" rel="noopener"><svg aria-hidden="true"><use href="#{icone}"/></svg>{nom}</a></li>'
        for nom, icone, url in RESEAUX if url)
    return f'<ul class="reseaux">{items}</ul>'


SPRITE = (RACINE / "outils" / "icones.svg").read_text().strip()

def entete(page):
    items = []
    for p in MENU:
        courant = ' aria-current="page"' if p == page else ""
        items.append(f'<li><a href="{lien(p)}"{courant}>{NOMS[p]}</a></li>')
    courant = ' aria-current="page"' if page == "faire-un-don" else ""
    items.append(f'<li><a class="bouton don" href="faire-un-don.html"{courant}>Faire un don</a></li>')
    return f'''<header class="entete">
  <div class="wrap">
    <a class="marque" href="./"><img src="logos/dusol-couleur.svg" alt="DuSol, accueil" width="173" height="54"></a>
    <button class="ouvre-menu" id="ouvre-menu" type="button" aria-expanded="false" aria-controls="menu">Menu</button>
    <nav class="menu" id="menu" aria-label="Navigation principale">
      <ul>{"".join(items)}</ul>
    </nav>
  </div>
</header>'''


def pied():
    pages = ["qui-sommes-nous", "domaines", "programmes", "ou-nous-agissons", "odd", "actualites", "s-engager", "faire-un-don", "contact"]
    liens = "".join(f'<li><a href="{lien(p)}">{NOMS[p]}</a></li>' for p in pages)
    numeros = "".join(f"<li>{tel(n, 'num')}</li>" for n in TELEPHONES)
    return f'''<footer class="pied">
  <div class="wrap">
    <div class="haut">
      <div>
        <img class="logo" src="logos/dusol-blanc.svg" alt="DuSol" width="205" height="64" loading="lazy">
        <p class="devise">Gardiens des Terres,<br>Bâtisseurs d'Avenir</p>
      </div>
      <nav aria-label="Pages du site"><ul>{liens}</ul></nav>
      <div>
        <h2>DuSol Togo</h2>
        <ul><li>{esc(SITE.get("siege"))}</li><li><a href="mailto:{attr(SITE["courriel"])}">{esc(SITE["courriel"])}</a></li>{numeros}</ul>
        {reseaux()}
      </div>
    </div>
    <div class="bas"><span>© {date.today().year} DuSol Sustainable Network</span><a href="mentions-legales.html">Mentions légales et confidentialité</a></div>
  </div>
</footer>'''


def titre_page(m):
    h = m["hero"]
    parent = f'<li><a href="{lien(h["parent"])}">{NOMS[h["parent"]]}</a></li>' if h.get("parent") else ""
    fil = f'<nav class="fil" aria-label="Fil d\'Ariane"><ol><li><a href="./">Accueil</a></li>{parent}<li aria-current="page">{h.get("fil") or NOMS.get(m["page"], "")}</li></ol></nav>'
    chapo = f'<p class="chapo">{h["chapo"]}</p>' if h.get("chapo") else ""
    photo, classe = "", " sans-photo"
    if h.get("photo"):
        classe = ""
        legende = f'<figcaption>{h["legende"]}</figcaption>' if h.get("legende") else ""
        photo = f'\n      <figure><img src="{h["photo"]}" alt="{attr(h.get("alt"))}" fetchpriority="high">{legende}</figure>'
    return f'''<div class="titre-page{classe}">
  <div class="wrap">
    {fil}
    <div class="grille">
      <div><h1>{h["h1"]}</h1>{chapo}</div>{photo}
    </div>
  </div>
</div>'''





REDUITES = RACINE / "medias" / "reduites"
REDUITES_UTILES = set()


def versions_reduites(chemin, largeur):
    """Copies WebP d'une photo, en 800 et 1400 px de large, pour les téléphones et les connexions lentes."""
    empreinte = hashlib.sha1(chemin.read_bytes()).hexdigest()[:8]
    sources = []
    for cible in (800, 1400):
        if largeur <= cible:
            continue
        f = REDUITES / f"{chemin.stem}-{empreinte}-{cible}.webp"
        REDUITES_UTILES.add(f.name)
        if not f.exists():
            REDUITES.mkdir(parents=True, exist_ok=True)
            with Image.open(chemin) as im:
                im = im.convert("RGB")
                im.thumbnail((cible, cible * 3))
                im.save(f, quality=78, method=6)
        sources.append(f"medias/reduites/{f.name} {cible}w")
    return ", ".join(sources)


def dimensions(corps):
    """Complète les images locales : largeur et hauteur (pas de saut de mise en page) et versions réduites."""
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
        attributs = f' width="{w}" height="{h}"'
        if f.suffix.lower() in (".jpg", ".jpeg") and w > 800:
            tailles = "" if " sizes=" in balise else ' sizes="(max-width: 860px) 100vw, 640px"'
            attributs += f' srcset="{versions_reduites(f, w)}"{tailles}'
        debut = balise[:-2].rstrip() if balise.endswith("/>") else balise[:-1]
        return debut + attributs + ">"
    return re.sub(r"<img\b[^>]*>", ajoute, corps)


def typographie(page_html):
    """Apostrophes et espaces insécables à la française, dans le texte seulement (pas dans les balises ni les scripts)."""
    morceaux = re.split(r"(<(?:script|style)\b.*?</(?:script|style)>|<[^>]+>)", page_html, flags=re.S)
    for i in range(0, len(morceaux), 2):
        t = re.sub(r"(?<=\w)'(?=\w)", "’", morceaux[i])
        t = re.sub(r" (?=[:;?!»%])", "\u00a0", t)
        morceaux[i] = t.replace("« ", "«\u00a0")
    return "".join(morceaux)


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


def evenement_accueil():
    ev = EVENEMENT
    if not ev.get("afficher_accueil", True):
        return ""
    return f'''<section class="section vert evenement">
  <div class="wrap cote inverse">
    <div>
      <p class="quand">{esc(ev["nom"])}</p>
      <h2>{esc(ev["theme"])}</h2>
      {evenement_etat()}
    </div>
    <div class="texte">
{paragraphes(ev.get("resume_accueil"))}
      <p><a class="suite" href="actualites.html#jms-2026">Le programme de la journée</a></p>
    </div>
  </div>
</section>
'''


def evenement_etat():
    """Date et lieu, puis « Dans N jours », « En ce moment » ou « Terminé », mis à jour par le navigateur."""
    ev = EVENEMENT
    debut, fin = instant(ev["debut"]), instant(ev["fin"])
    return (f'<p class="etat">{esc(ev["date_affichee"])}, {esc(ev["lieu"])}</p>'
            f'<p class="discret" data-debut="{debut.isoformat()}Z" data-fin="{fin.isoformat()}Z" '
            f'data-en-cours="{attr(ev.get("message_en_cours"))}" data-termine="{attr(ev.get("message_termine"))}"></p>')


def evenement_complet():
    ev = EVENEMENT
    return f'''<section class="section creme evenement" id="jms-2026">
  <div class="wrap cote inverse">
    <div>
      <p class="quand">{esc(ev["nom"])}</p>
      <h2>{esc(ev["theme"])}</h2>
      {evenement_etat()}
    </div>
    <div class="texte">
{paragraphes(ev.get("presentation"))}
      <p data-avant hidden><a class="bouton" href="contact.html?objet=jms">Participer à la journée</a></p>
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
        lignes.append(f'      <div{fort}><dt class="num">{esc(e.get("heure"))}</dt><dd>{esc(e.get("titre"))}{detail}</dd></div>')
    note = f'\n      <p class="discret">{esc(ev["programme_note"])}</p>' if ev.get("programme_note") else ""
    return f'''<section class="section">
  <div class="wrap cote">
    <div class="texte">
      <h2>Programme de la journée</h2>{note}
    </div>
    <dl class="horaires">
''' + "\n".join(lignes) + '''
    </dl>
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
        bloc_affiche = (f'\n    <figure class="affiche"><a href="{attr(affiche)}" data-agrandir data-legende="{attr(alt)}">'
                        f'<img src="{attr(affiche)}" alt="{attr(alt)}" loading="lazy"></a></figure>')
    titre = esc(ev.get("titre_medias")) or "La journée en images"
    contenu = ""
    if photos:
        contenu += f"\n    {photos}"
    if videos_ev:
        contenu += f"\n    {videos_ev}"
    return f'''<section class="section">
  <div class="wrap">
    <h2>{titre}</h2>{bloc_affiche}{contenu}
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
    img = f'\n        <img src="{attr(photo)}" alt="{attr(a.get("description_photo") or alt)}" loading="lazy">' if photo else ""
    quand = date_texte(a["date"]) + (f", {esc(a['etiquette'])}" if a.get("etiquette") else "")
    citation = f'\n          <blockquote>« {esc(a["citation"])} »</blockquote>' if a.get("citation") else ""
    resume = f'\n          <p>{esc(a["resume"])}</p>' if a.get("resume") else ""
    nb = compte_medias(a)
    nb = f'\n          <p class="discret">{nb}</p>' if nb else ""
    titre, liens = esc(a["titre"]), []
    if a["page"]:
        texte = "Lire l'article" if a["corps"] else "Voir les photos et vidéos"
        liens.append(f'<a class="suite" href="{a["page"]}.html">{texte}</a>')
    if a.get("lien_texte") and a.get("lien_adresse"):
        liens.append(f'<a class="suite" href="{attr(a["lien_adresse"])}">{esc(a["lien_texte"])}</a>')
    pied_carte = f'\n          <p>{" ".join(liens)}</p>' if liens else ""
    return f'''      <article class="actu{" avec-photo" if photo else ""}">{img}
        <div class="corps">
          <p class="quand">{quand}</p>
          <h3>{titre}</h3>{resume}{citation}{nb}{pied_carte}
        </div>
      </article>'''


def actualites(limite=None):
    if not ACTUS:
        return '      <p>Les prochaines actualités arrivent bientôt.</p>'
    return "\n".join(carte_actualite(a) for a in ACTUS[:limite])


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
        lien_sup = f' <a class="suite" href="{attr(fiche["lien_adresse"])}">{esc(fiche["lien_texte"])}</a>'
    corps = f'''<article class="section article" style="padding-top:0">
  <div class="wrap lecture">
{avant}{corps_html}{blocs}{apres}
    <p><a class="suite" href="{lien(retour[0])}">{retour[1]}</a>{lien_sup}</p>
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
        "page": a["page"], "titre": a["titre"], "description": a.get("resume") or a["titre"],
        "hero": {"photo": photo, 
                 "parent": "actualites", "fil": esc(a["titre"]), "h1": esc(a["titre"]), "chapo": esc(a.get("resume"))},
    }
    citation = f'\n    <blockquote>« {esc(a["citation"])} »</blockquote>' if a.get("citation") else ""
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
    for p in PROGS:
        nom = f'<a href="{p["page"]}.html">{esc(p["nom"])}</a>' if p["page"] else esc(p["nom"])
        sous = f'<p class="sous">{esc(p["sous_titre"])}</p>' if p.get("sous_titre") else ""
        zone = f'<p class="zone">{esc(p["badge"])}</p>' if p.get("badge") else ""
        lignes.append(f'      <li><div><h3>{nom}</h3>{sous}</div><div><p>{esc(p.get("resume"))}</p>{zone}</div>{logo(p)}</li>')
    return '    <ul class="programmes">\n' + "\n".join(lignes) + "\n    </ul>"


def carte_projet(p):
    photo, alt = couverture(p)
    programme = f'<p class="discret">Programme {esc(p["programme"])}</p>' if p.get("programme") and p["programme"].lower() != p["nom"].lower() else ""
    nb = compte_medias(p)
    nb = f'<p class="discret">{nb}</p>' if nb else ""
    plus = f'<p><a class="suite" href="{p["page"]}.html">Découvrir le projet</a></p>' if p["page"] else ""
    texte = f'<h3>{esc(p["nom"])}</h3>{programme}<p>{esc(p.get("resume"))}</p>{nb}{plus}'
    embleme = logo(p, "logo-projet")
    if photo:
        return (f'    <div class="projet">\n      <figure><img src="{attr(photo)}" alt="{attr(p.get("description_photo") or alt)}" loading="lazy"></figure>'
                f'\n      <div>{embleme}{texte}</div>\n    </div>')
    return f'    <div class="projet sans-photo">\n      <div>{embleme}</div>\n      <div>{texte}</div>\n    </div>'


def projets():
    if not PROJS:
        return ""
    return "\n".join(carte_projet(p) for p in PROJS)


def page_programme(p):
    photo, _ = couverture(p)
    m = {
        "page": p["page"], "titre": p["nom"], "description": p.get("resume") or p["nom"],
        "hero": {"photo": photo, 
                 "parent": "programmes", "fil": esc(p["nom"]),
                 "h1": esc(p["nom"]) + (f" : {esc(p['sous_titre'])}" if p.get("sous_titre") else ""),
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
            f'<li><a href="{q["page"] + ".html" if q["page"] else "programmes.html"}">{esc(q["nom"])}</a> : {esc(q.get("resume"))}</li>'
            for q in lies)
        apres = f'\n    <section class="bloc-medias"><h2>Les projets du programme</h2><ul>{cartes}</ul></section>'
    return page_fiche(m, texte_riche(p["corps"]), p, avant=avant, apres=apres, retour=("programmes", "Tous les programmes"))


def page_projet(p):
    photo, _ = couverture(p)
    m = {
        "page": p["page"], "titre": p["nom"], "description": p.get("resume") or p["nom"],
        "hero": {"photo": photo, 
                 "parent": "programmes", "fil": esc(p["nom"]), "h1": esc(p["nom"]), "chapo": esc(p.get("resume"))},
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
        ecran = f'''<div class="ecran{' vertical' if d.get('vertical') else ''}">
        <video controls playsinline preload="none"{poster} aria-label="{attr(d["alt"])}"><source src="{attr(src)}" type="{d["mime"]}"></video>
      </div>'''
    else:
        ecran = medias.cadre(d)
    points = "".join(
        f'<li><b>{esc(pt.get("titre"))}</b>{esc(pt.get("detail"))}</li>'
        for pt in v.get("points") or [] if pt and pt.get("titre"))
    points = f'\n        <ul class="points">{points}</ul>' if points else ""
    texte = f'\n        <p style="margin-top:16px">{esc(v["texte"])}</p>' if v.get("texte") else ""
    return f'''    <div class="cote inverse">
      {ecran}
      <div>
        <h2>{titre}</h2>{texte}{points}
      </div>
    </div>
'''


def videos():
    return medias.videotheque(VIDEOS.get("videos")) or '<p>De nouvelles vidéos arrivent bientôt.</p>'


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
        "{{reseaux}}": reseaux,
        "{{telephones contact}}": lambda: "".join(tel(n, "num") for n in TELEPHONES),
        "{{telephones texte}}": lambda: ", ".join(tel(n) for n in TELEPHONES),
        "{{evenement accueil}}": evenement_accueil,
        "{{evenement complet}}": evenement_complet,
        "{{evenement programme}}": evenement_programme,
        "{{evenement medias}}": evenement_medias,
        "{{actualites}}": actualites,
        "{{actualites recentes}}": lambda: actualites(3),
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
    intro = titre_page(m) if "hero" in m else ""
    principal = dimensions(intro + "\n" + corps.strip())
    return typographie(f'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{base}<title>{html.escape(titre)}</title>
<meta name="description" content="{desc}">
{robots}{canon}
<meta name="theme-color" content="#436336">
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
<link rel="preload" href="assets/polices/montserrat.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/css/dusol.css?v={VERSION}">
{jsonld}
</head>
<body class="page-{p}">
<a class="evitement" href="#contenu">Aller au contenu</a>
{SPRITE}
{entete(p)}
<main id="contenu" tabindex="-1">
{principal}
</main>
{pied()}
<script src="assets/js/dusol.js?v={VERSION}" defer></script>
</body>
</html>
''')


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
    for ancienne in REDUITES.glob("*.webp"):
        if ancienne.name not in REDUITES_UTILES:
            ancienne.unlink()
    medias.enregistre_cache()
    adresses = [("" if p == "index" else p + ".html") for p, _ in PAGES if p != "404"] + fiches
    plan = "".join(f"  <url><loc>{URL}{a}</loc></url>\n" for a in adresses)
    (RACINE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + plan + "</urlset>\n")
    (RACINE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {URL}sitemap.xml\n")
    print(f"{len(PAGES)} pages et {len(fiches)} fiche(s) construites (actualités, programmes, projets).")


if __name__ == "__main__":
    main()
