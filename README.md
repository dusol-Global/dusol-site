# DuSol — site web

Site du réseau DuSol (DuSol Sustainable Network) et de sa branche Togo, DuSol Togo.
En ligne : https://dusol-global.github.io/dusol-site/

## Pages

| Page | Fichier |
| --- | --- |
| Accueil | `index.html` |
| Qui sommes-nous | `qui-sommes-nous.html` |
| Domaines d'action | `domaines.html` |
| Programmes | `programmes.html` |
| Où nous agissons | `ou-nous-agissons.html` |
| Objectifs de développement durable | `odd.html` |
| Actualités et vidéos | `actualites.html` |
| S'engager | `s-engager.html` |
| Faire un don | `faire-un-don.html` |
| Contact | `contact.html` |
| Mentions légales et confidentialité | `mentions-legales.html` |
| Page introuvable | `404.html` |

## Modifier le contenu sans coder : l'éditeur visuel

L'équipe modifie les actualités, les programmes, les projets, l'événement à la une, les vidéos et
les coordonnées depuis **Pages CMS** (https://app.pagescms.org), un éditeur en ligne relié à ce dépôt.
Photos et vidéos se chargent directement depuis l'éditeur.

**Mode d'emploi complet pour l'équipe : [GUIDE-EDITION.md](GUIDE-EDITION.md).**

| Rubrique de l'éditeur | Ce qu'elle change | Fichier |
| --- | --- | --- |
| Actualités | Cartes de la page Actualités ; une page par actualité qui a un texte, des photos ou des vidéos | `contenu/actualites/*.md` |
| Programmes | Liste de la page Programmes ; une page par programme détaillé | `contenu/programmes/*.md` |
| Projets | Projets de la page Programmes et de la page de leur programme ; une page par projet détaillé | `contenu/projets/*.md` |
| Événement à la une | Bloc de l'accueil, date et état (à venir, en cours, terminé), programme, affiche, photos et vidéos | `contenu/donnees/evenement.yml` |
| Vidéos | Vidéo principale (accueil, Actualités) et vidéothèque | `contenu/donnees/videos.yml` |
| Coordonnées et réseaux sociaux | Courriel, téléphones, liens des réseaux, partout sur le site | `contenu/donnees/site.yml` |

Les photos chargées vont dans `medias/images/` (réduites et remises à l'endroit automatiquement),
les vidéos dans `medias/videos/`. Une vidéo peut aussi être un lien (YouTube, Facebook, Instagram,
TikTok, Vimeo, LinkedIn, X) : son lecteur ne se charge qu'au clic, et son image d'aperçu est
récupérée automatiquement quand la plateforme le permet (`medias/apercus/`).
Une fiche cochée « Brouillon » n'est pas publiée.

## Modifier le site (personne technique)

Les pages à la racine sont **générées** : ne les modifiez pas directement.

- Textes des pages : `contenu/pages/<page>.html`. La première ligne contient les informations de
  la page (titre, description, photo d'en-tête). Les repères `{{...}}` sont remplacés
  par les contenus de l'éditeur visuel.
- En-tête, menu, pied de page, métadonnées et rendu des contenus : `outils/construire.py`.
- Photos, galeries, lecteurs vidéo et images d'aperçu : `outils/medias.py`
  (aperçus des vidéos chargées tirés avec ffmpeg, installé par l'action GitHub).
- Copies allégées des photos pour les téléphones : créées à la construction dans `medias/reduites/`.
- Police Montserrat (licence OFL) : `assets/polices/`.
- Champs de l'éditeur visuel : `.pages.yml`.
- Styles : `assets/css/dusol.css`. Comportements (menu, carte, formulaires, vidéos, photos agrandies) : `assets/js/dusol.js`.

Pour vérifier en local :

```bash
pip install -r outils/requirements.txt
python3 outils/construire.py
```

Il n'est pas obligatoire de reconstruire avant d'envoyer : l'action GitHub **Construire le site**
(`.github/workflows/construire.yml`) reconstruit les pages à chaque modification de `main`.
Si la construction échoue (par exemple une date mal saisie), le site en ligne reste inchangé
et l'erreur est visible dans l'onglet **Actions**.

Carte du Togo : limites régionales geoBoundaries, d'après © contributeurs d'OpenStreetMap (ODbL).

## Nom de domaine personnalisé

1. Acheter le domaine, puis créer chez le bureau d'enregistrement :
   - quatre enregistrements `A` pour `@` : `185.199.108.153`, `185.199.109.153`,
     `185.199.110.153`, `185.199.111.153` ;
   - un enregistrement `CNAME` pour `www` : `dusol-global.github.io`.
2. Dans GitHub : Settings → Pages → Custom domain, saisir le domaine et enregistrer.
   GitHub ajoute un fichier `CNAME` au dépôt.
3. L'action reconstruit alors le site avec la nouvelle adresse (liens de partage, sitemap, page 404).
4. Une fois le certificat émis, cocher **Enforce HTTPS**.

## À compléter

- Adresses Instagram et TikTok (rubrique « Coordonnées et réseaux sociaux »).
- Moyens de paiement pour les dons (le formulaire prépare aujourd'hui un courriel).
- Présentation du programme SolVie, titres et images d'aperçu des vidéos Facebook (rubrique « Vidéos »).

## Publication avec GitHub Pages

Settings → Pages → « Deploy from a branch », branche `main`, dossier `/ (root)`.
