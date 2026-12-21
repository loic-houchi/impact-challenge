# HTL Team: Django starter project

Generic starter prepared before the Impact Challenge on 21 December 2026. It contains user accounts, a home page and an empty dashboard. Code specific to the challenge topic will be added on the day, after 9am.

## Setup

You need **Python 3.10 to 3.13** and **git**. Do the setup before the day: the libraries are large and the Wi-Fi on site may be slow.

Get the project (git repository or a copy of the folder), then open a terminal in the folder that contains `manage.py`.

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

If PowerShell blocks the activation, first run `Set-ExecutionPolicy -Scope Process RemoteSigned`.

Then open http://127.0.0.1:8000/ and create an account with "Sign up". To use the admin site, create an admin account with `python manage.py createsuperuser`.

If you copy the folder with a USB stick, do not copy `.venv`: it only works on the machine where it was created.

## Pages

| URL | Content | Access |
|---|---|---|
| `/` | Home | Public |
| `/accounts/register/` | Sign up | Public |
| `/accounts/login/` | Log in | Public |
| `/dashboard/` | Dashboard | Logged-in users |
| `/admin/` | Django admin | Admins |

## Architecture

```text
htl-project/
├── config/              Settings (settings.py) and main URLs
├── core/                Main app: home, dashboard
│   ├── views/           One file per view or feature
│   ├── models.py        Data models (empty for now)
│   ├── urls.py
│   └── tests.py
├── users/               Accounts: User model, forms, login
│   ├── views/
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── tests.py
├── templates/
│   ├── includes/        Shared messages and form fields
│   ├── home/            Public pages, with auth/ for login and sign-up
│   ├── dashboard/       Pages for logged-in users
│   └── emails/          Base email template
├── static/
│   ├── css/main.css     Our styles
│   └── vendor/          Bootstrap, Bootstrap Icons, Chart.js (offline)
├── .env.example         Template for the local configuration
├── requirements.txt     Python dependencies
└── manage.py
```

Path of a request: `config/urls.py` → the app's `urls.py` → view → model if needed → template.

## Database

The project uses SQLite, configured under `DATABASES` in `config/settings.py`. There is no server to install: `python manage.py migrate` creates the `db.sqlite3` file.

This file is not in git, so each machine has its own data. Only the table structure is shared, through the migration files. Always commit new migrations.

## Adding a page

1. Create the view in `core/views/`, for example `example_view.py`.
2. Add its URL to `core/urls.py`.
3. Create its template. Start it with `{% extends "dashboard/base.html" %}` (logged-in pages) or `{% extends "home/base.html" %}` (public pages).
4. For logged-in pages, add `LoginRequiredMixin` to the view and a link in `templates/dashboard/includes/_sidebar.html`.

Chart.js is already loaded in the dashboard. Put your scripts in `{% block extra_js %}`.

## Useful commands

| When | Command |
|---|---|
| After changing `models.py` | `python manage.py makemigrations`, then `python manage.py migrate` |
| After pulling the team's code | `pip install -r requirements.txt`, then `python manage.py migrate` |
| To run the tests | `python manage.py test` |
| After installing a new library | `pip freeze > requirements.txt` |

## Working as a team

- One branch per feature: `git switch -c feature-name`.
- Make small commits and merge into `main` often.
- Tell the team before changing `models.py` or `settings.py`, to avoid conflicts.
- Never commit `.env` or `db.sqlite3`.
- Split for the jam: Loic works in `game/engine/` (engine + AI), Nadine works in `game/templates/` and `static/` (UI). Separate folders mean fewer merge conflicts.

Jam documents are in [docs/](docs/): game rules (`game_rules.pdf`), architecture diagram (`architecture.png`) and the challenge brief photos.

## Resources used

The rules require us to list libraries, resources and AI assistants. Complete this list on the day. Every team member must be able to explain the code.

| Resource | Use |
|---|---|
| Django | Web framework |
| Django REST Framework | API (installed, not used yet) |
| pandas, openpyxl | Data and Excel files (installed, not used yet) |
| scikit-learn | Machine learning (installed, not used yet) |
| requests | HTTP calls (installed, not used yet) |
| Pillow | Images (installed, not used yet) |
| python-dotenv | Reads the `.env` file |
| Bootstrap 5.3.3, Bootstrap Icons 1.13.2 | Interface and icons |
| Chart.js 4.6.3 | Charts (loaded, not used yet) |
| Claude Code (AI assistant) | Helped write this starter and this README |
