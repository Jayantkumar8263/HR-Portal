"""All dashboard numbers live here so views stay thin and the logic is testable."""
from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from .models import Application, Category, CompanyProfile, Job, StudentProfile, parse_skills

REL = settings.RELEVANCE_THRESHOLD
STATUS_ORDER = [Application.Status.APPLIED, Application.Status.SHORTLISTED,
                Application.Status.SELECTED, Application.Status.REJECTED]
STATUS_COLORS = ["#6b7c93", "#d99a1f", "#1f9d6b", "#c4503c"]


def chart(type_, labels, datasets, **extra):
    return {"type": type_, "labels": list(labels), "datasets": datasets, **extra}


def status_counts(app_qs):
    rows = dict(app_qs.values_list("status").annotate(n=Count("id")))
    return [rows.get(s.value, 0) for s in STATUS_ORDER]


def status_chart(app_qs):
    return chart("doughnut", [s.label for s in STATUS_ORDER],
                 [{"label": "Applications", "data": status_counts(app_qs), "colors": STATUS_COLORS}])


def skill_counter(texts):
    c = Counter()
    for t in texts:
        c.update(parse_skills(t))
    return c


def daily_chart(app_qs, days=14, label="Applications"):
    start = timezone.localdate() - timedelta(days=days - 1)
    rows = (app_qs.filter(applied_at__date__gte=start).annotate(d=TruncDate("applied_at"))
            .values("d").annotate(n=Count("id")))
    by_day = {r["d"]: r["n"] for r in rows}
    days_list = [start + timedelta(days=i) for i in range(days)]
    return chart("line", [d.strftime("%d %b") for d in days_list],
                 [{"label": label, "data": [by_day.get(d, 0) for d in days_list], "color": "#0f7c8a"}])


def category_job_chart():
    rows = (Category.objects.annotate(n_jobs=Count("jobs", filter=Q(jobs__is_open=True)))
            .filter(n_jobs__gt=0).order_by("-n_jobs"))
    return chart("bar", [c.name for c in rows], [{"label": "Open jobs", "data": [c.n_jobs for c in rows]}])


# ---------- Student ----------
def student_dashboard(profile):
    open_jobs = Job.objects.filter(is_open=True)
    mine = Application.objects.filter(student=profile)
    mine_sel = mine.filter(status=Application.Status.SELECTED).count()
    demand = skill_counter(open_jobs.values_list("skills_required", flat=True)).most_common(10)
    have = profile.skill_set
    charts = {
        "categories": category_job_chart(),
        "skills": chart("bar", [s for s, _ in demand],
                        [{"label": "Open jobs asking for this skill", "data": [n for _, n in demand],
                          "colors": ["#0f7c8a" if s in have else "#d99a1f" for s, _ in demand]}],
                        horizontal=True),
        "status": status_chart(mine),
    }
    return {
        "kpis": [("Open jobs", open_jobs.count()), ("Companies hiring", open_jobs.values("company").distinct().count()),
                 ("My applications", mine.count()), ("Selected", mine_sel)],
        "charts": charts,
    }


# ---------- Company ----------
def company_dashboard(company):
    apps = Application.objects.filter(job__company=company)
    total = apps.count()
    relevant = apps.filter(match_score__gte=REL).count()
    selected = apps.filter(status=Application.Status.SELECTED).count()
    jobs = (company.jobs.annotate(
        n_apps=Count("applications"),
        n_rel=Count("applications", filter=Q(applications__match_score__gte=REL)),
        n_sel=Count("applications", filter=Q(applications__status=Application.Status.SELECTED)))
        .order_by("-created_at"))
    labels = [j.title[:28] for j in jobs]
    charts = {
        "relevance": chart("doughnut", ["Relevant", "Not relevant"],
                           [{"label": "Applicants", "data": [relevant, total - relevant],
                             "colors": ["#1f9d6b", "#c4503c"]}]),
        "status": status_chart(apps),
        "per_job": chart("bar", labels, [
            {"label": "Relevant", "data": [j.n_rel for j in jobs], "color": "#1f9d6b"},
            {"label": "Not relevant", "data": [j.n_apps - j.n_rel for j in jobs], "color": "#c4503c"},
            {"label": "Selected", "data": [j.n_sel for j in jobs], "color": "#3b5bdb"}]),
        "daily": daily_chart(apps),
    }
    return {
        "kpis": [("Applicants", total), ("Selected", selected), ("Relevant", relevant),
                 ("Not relevant", total - relevant)],
        "charts": charts, "jobs": jobs,
    }


# ---------- HR ----------
def hr_dashboard():
    students = StudentProfile.objects.all()
    apps = Application.objects.all()
    jobs = Job.objects.filter(is_open=True)
    n_students = students.count()
    applied = apps.values("student").distinct().count()
    openings = jobs.aggregate(s=Sum("openings"))["s"] or 0

    companies = (CompanyProfile.objects.annotate(
        open_jobs=Count("jobs", filter=Q(jobs__is_open=True), distinct=True),
        n_apps=Count("jobs__applications", distinct=True),
        n_sel=Count("jobs__applications", filter=Q(jobs__applications__status=Application.Status.SELECTED), distinct=True),
        n_rel=Count("jobs__applications", filter=Q(jobs__applications__match_score__gte=REL), distinct=True),
    ).order_by("-n_apps", "name"))
    openings_by_company = dict(jobs.values_list("company_id").annotate(s=Sum("openings")))
    for c in companies:
        c.openings = openings_by_company.get(c.id, 0)

    demand = skill_counter(jobs.values_list("skills_required", flat=True))
    supply = skill_counter(students.values_list("skills", flat=True))
    top = [s for s, _ in demand.most_common(8)]
    cat_apps = (Category.objects.annotate(n=Count("jobs__applications")).filter(n__gt=0).order_by("-n"))
    top_companies = list(companies[:8])

    charts = {
        "supply_demand": chart("bar", ["Students available", "Applications made", "Open positions"],
                               [{"label": "Count", "data": [n_students, apps.count(), openings],
                                 "colors": ["#0f7c8a", "#d99a1f", "#3b5bdb"]}]),
        "company_apps": chart("bar", [c.name for c in top_companies],
                              [{"label": "Applications", "data": [c.n_apps for c in top_companies], "color": "#0f7c8a"},
                               {"label": "Openings", "data": [c.openings for c in top_companies], "color": "#3b5bdb"}]),
        "categories": category_job_chart(),
        "cat_apps": chart("doughnut", [c.name for c in cat_apps],
                          [{"label": "Applications", "data": [c.n for c in cat_apps]}]),
        "status": status_chart(apps),
        "daily": daily_chart(apps),
        "skills": chart("bar", top, [
            {"label": "Jobs asking (demand)", "data": [demand[s] for s in top], "color": "#3b5bdb"},
            {"label": "Students having (supply)", "data": [supply[s] for s in top], "color": "#0f7c8a"}]),
    }
    return {
        "kpis": [("Students registered", n_students), ("Students who applied", applied),
                 ("Companies", companies.count()), ("Open positions", openings),
                 ("Applications", apps.count()), ("Selected", apps.filter(status=Application.Status.SELECTED).count())],
        "charts": charts, "companies": companies,
        "recent": apps.select_related("student__user", "job__company", "job__category")[:8],
    }
