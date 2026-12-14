# HR Portal — job seekers, companies and HR with analytics dashboards

Django 5 · Django templates · HTML/CSS/JavaScript · Chart.js (bundled, works offline) · SQLite

## Run it

**Windows (PowerShell / CMD)**
```bat
run.bat
```
**Linux / macOS**
```bash
./run.sh
```
Then open http://127.0.0.1:8000

Manual steps (same thing):
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo      # optional demo data
python manage.py runserver
python manage.py test           # 15 tests
```

## Demo logins (password for all: `Demo@12345`)
| Role | Usernames |
|---|---|
| HR | `hr_admin` |
| Company | `techcorp`, `finwise`, `medicare`, `brandly` |
| Job seeker | `aarav`, `diya`, `rohan`, `sneha`, `kabir`, ... |

New accounts: `/register/student/`, `/register/company/`, `/register/hr/`.
**HR sign-up needs an invite code** (default `HR-2026-SECRET`). HR can read every resume, so open sign-up would be a data leak.
Change it: `set HR_INVITE_CODE=your-code` (Windows) / `export HR_INVITE_CODE=your-code` (Linux) before running.

## What each role gets
**Job seeker** — dashboard: open jobs by category, skills in demand (teal = you have it, amber = you don't), your application status, best-matching jobs. Browse/search/filter jobs, see required skills with your match %, apply with the resume in your profile.

**Company** — dashboard: applicants, selected, relevant, not relevant, status chart, per-job chart, 14-day trend. Post/edit/close jobs, review applicants (sorted by skill match), open resumes, set Applied / Shortlisted / Selected / Rejected. You cannot select more people than the job's openings.

**HR** — dashboard: students registered vs students applied vs open positions, applications and openings per company, what businesses hire for (by category), what students apply for, skills demand vs supply, status, 14-day trend, company table. Pages: all applications (filter by company/category/status/relevance, with resume links), all students (applied / not applied), all jobs.

Categories (Technology, Finance, Healthcare, Marketing, Design, Sales, Operations, Education) are created by migration; add more in `/admin/`.

## How "relevant" works
`match % = (skills the student has ∩ skills the job requires) / skills the job requires`.
Relevant = match ≥ 50% (`RELEVANCE_THRESHOLD` in `jobportal/settings.py`).
Matching is exact text after lowercasing, so "JS" does not equal "JavaScript". It is a simple filter, not AI.

## Admin
`python manage.py createsuperuser` → `/admin/` (superusers get the HR role automatically).

## Project layout
```
jobportal/          settings, root urls
portal/models.py    User(role), StudentProfile, CompanyProfile, Category, Job, Application
portal/analytics.py every dashboard number + chart spec (one place)
portal/views.py     role-guarded views, protected resume download
templates/ static/  UI, Chart.js (static/js/chart.umd.js)
fairhire_intelligence/  your ORIGINAL uploaded FairHire tool, untouched (separate Streamlit/FastAPI app)
```

## Before real use (known limits)
- Resumes are only served through `/resume/<id>/` after a permission check, never from a public URL. Files sit unencrypted in `media/`.
- Set `DJANGO_DEBUG=0`, a real `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, and serve behind HTTPS with a real web server; SQLite is fine for demos, use PostgreSQL for production.
- No email verification or password reset yet.
- Dashboards compute in Python/SQL on every load; fine for thousands of rows, add caching beyond that.
