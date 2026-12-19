# HTL Team : base de projet Django

Base générique préparée avant l'Impact Challenge du 21 décembre 2026. Elle contient les comptes utilisateurs, une page d'accueil et un dashboard vide. Le code propre au sujet sera ajouté le jour J, après 9h.

## Installation

Il faut **Python 3.10 à 3.13** et **git**. Faites l'installation avant le jour J : les bibliothèques sont lourdes et le Wi-Fi sur place peut être lent.

Récupérez le projet (dépôt git ou copie du dossier), puis ouvrez un terminal dans le dossier qui contient `manage.py`.

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py runserver
```

Si PowerShell bloque l'activation, lancez d'abord `Set-ExecutionPolicy -Scope Process RemoteSigned`.

Ouvrez ensuite http://127.0.0.1:8000/ et créez un compte avec « Sign up ». Pour accéder à l'administration, créez un compte admin avec `python manage.py createsuperuser`.

Si vous copiez le dossier par clé USB, ne copiez pas `.venv` : il ne fonctionne que sur la machine où il a été créé.

## Pages

| URL | Contenu | Accès |
|---|---|---|
| `/` | Accueil | Public |
| `/accounts/register/` | Inscription | Public |
| `/accounts/login/` | Connexion | Public |
| `/dashboard/` | Dashboard | Connecté |
| `/admin/` | Administration Django | Admin |

## Architecture

```text
htl-project/
├── config/              Réglages (settings.py) et URLs principales
├── core/                Application principale : accueil, dashboard
│   ├── views/           Un fichier par vue ou par fonctionnalité
│   ├── models.py        Modèles de données (vide pour l'instant)
│   ├── urls.py
│   └── tests.py
├── users/               Comptes : modèle User, formulaires, connexion
│   ├── views/
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── tests.py
├── templates/
│   ├── includes/        Messages et champs de formulaire, partagés
│   ├── home/            Pages publiques, et auth/ pour la connexion
│   ├── dashboard/       Pages de l'espace connecté
│   └── emails/          Base des emails
├── static/
│   ├── css/main.css     Nos styles
│   └── vendor/          Bootstrap, Bootstrap Icons, Chart.js (hors ligne)
├── .env.example         Modèle de configuration locale
├── requirements.txt     Dépendances Python
└── manage.py
```

Trajet d'une requête : `config/urls.py` → `urls.py` de l'application → vue → modèle si besoin → template.

## Ajouter une page

1. Créez la vue dans `core/views/`, par exemple `example_view.py`.
2. Ajoutez son URL dans `core/urls.py`.
3. Créez son template. Il commence par `{% extends "dashboard/base.html" %}` (espace connecté) ou `{% extends "home/base.html" %}` (page publique).
4. Pour l'espace connecté, ajoutez `LoginRequiredMixin` à la vue et un lien dans `templates/dashboard/includes/_sidebar.html`.

Chart.js est déjà chargé dans le dashboard. Placez vos scripts dans `{% block extra_js %}`.

## Commandes utiles

| Besoin | Commande |
|---|---|
| Après une modification de `models.py` | `python manage.py makemigrations` puis `python manage.py migrate` |
| Après avoir récupéré le code des autres | `pip install -r requirements.txt` puis `python manage.py migrate` |
| Lancer les tests | `python manage.py test` |
| Après l'ajout d'une bibliothèque | `pip freeze > requirements.txt` |

## Travailler à trois

- Une branche par fonctionnalité : `git switch -c nom-fonctionnalite`.
- De petits commits, fusionnés souvent dans `main`.
- Prévenez l'équipe avant de modifier `models.py` ou `settings.py`, pour éviter les conflits.
- Ne commitez jamais `.env` ni `db.sqlite3`.

## Ressources utilisées

Le règlement demande de lister les bibliothèques, les ressources et les assistants IA. Complétez cette liste le jour J. Chaque membre doit pouvoir expliquer le code.

| Ressource | Usage |
|---|---|
| Django | Framework web |
| Django REST Framework | API (installé, pas encore utilisé) |
| pandas, openpyxl | Données et fichiers Excel (installés, pas encore utilisés) |
| scikit-learn | Machine learning (installé, pas encore utilisé) |
| requests | Appels HTTP (installé, pas encore utilisé) |
| Pillow | Images (installé, pas encore utilisé) |
| python-dotenv | Lecture du fichier `.env` |
| Bootstrap 5.3.3, Bootstrap Icons 1.13.2 | Interface et icônes |
| Chart.js 4.6.3 | Graphiques (chargé, pas encore utilisé) |
| Claude Code (assistant IA) | Aide à l'écriture de cette base et de ce README |
