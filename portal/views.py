import os
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import analytics
from .forms import (CompanyProfileForm, CompanyRegisterForm, HRRegisterForm, JobForm,
                    StudentProfileForm, StudentRegisterForm)
from .models import (Application, Category, CompanyProfile, Job, StudentProfile, User,
                     compute_match, recompute_matches)


def role_required(role):
    def deco(view):
        @login_required
        @wraps(view)
        def wrapped(request, *a, **kw):
            if request.user.role != role:
                raise PermissionDenied
            return view(request, *a, **kw)
        return wrapped
    return deco


student_only = role_required(User.Role.STUDENT)
company_only = role_required(User.Role.COMPANY)
hr_only = role_required(User.Role.HR)


def my_student(request):
    return StudentProfile.objects.get_or_create(user=request.user)[0]


def my_company(request):
    return get_object_or_404(CompanyProfile, user=request.user)


def safe_next(request, default):
    nxt = request.POST.get("next") or request.GET.get("next")
    if nxt and url_has_allowed_host_and_scheme(nxt, {request.get_host()}):
        return nxt
    return default


# ---------- public / auth ----------
def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "portal/home.html")


def register(request, form_class, role_label, template="registration/register.html"):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = form_class(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome, {user.first_name}! Your {role_label} account is ready.")
        return redirect("dashboard")
    return render(request, template, {"form": form, "role_label": role_label})


def register_student(request):
    return register(request, StudentRegisterForm, "job seeker")


def register_company(request):
    return register(request, CompanyRegisterForm, "company")


def register_hr(request):
    return register(request, HRRegisterForm, "HR")


@login_required
def dashboard(request):
    return redirect({"student": "student_dashboard", "company": "company_dashboard",
                     "hr": "hr_dashboard"}[request.user.role])


# ---------- resume (protected) ----------
@login_required
def resume_download(request, profile_id):
    sp = get_object_or_404(StudentProfile, pk=profile_id)
    u = request.user
    allowed = (u.is_hr or u.pk == sp.user_id or
               (u.is_company and Application.objects.filter(student=sp, job__company__user=u).exists()))
    if not allowed:
        raise PermissionDenied
    if not sp.resume:
        raise Http404("No resume uploaded.")
    ext = os.path.splitext(sp.resume.name)[1]
    return FileResponse(sp.resume.open("rb"), filename=f"{sp.user.username}_resume{ext}")


# ---------- student ----------
@student_only
def student_dashboard(request):
    profile = my_student(request)
    data = analytics.student_dashboard(profile)
    have = profile.skill_set
    recs = []
    applied_ids = set(profile.applications.values_list("job_id", flat=True))
    for job in Job.objects.filter(is_open=True).select_related("company", "category"):
        if job.pk not in applied_ids:
            recs.append((compute_match(have, job.skill_set), job))
    recs.sort(key=lambda t: -t[0])
    data.update(recommended=recs[:5], profile=profile, has_resume=bool(profile.resume))
    return render(request, "portal/student_dashboard.html", data)


@student_only
def job_list(request):
    profile = my_student(request)
    have = profile.skill_set
    jobs = Job.objects.filter(is_open=True).select_related("company", "category")
    cat, q = request.GET.get("category", ""), request.GET.get("q", "").strip()
    if cat.isdigit():
        jobs = jobs.filter(category_id=cat)
    if q:
        jobs = jobs.filter(Q(title__icontains=q) | Q(company__name__icontains=q) | Q(skills_required__icontains=q))
    applied = set(profile.applications.values_list("job_id", flat=True))
    rows = [{"job": j, "match": compute_match(have, j.skill_set), "applied": j.pk in applied} for j in jobs]
    if request.GET.get("sort") == "match":
        rows.sort(key=lambda r: -r["match"])
    page = Paginator(rows, 10).get_page(request.GET.get("page"))
    qs = request.GET.copy()
    qs.pop("page", None)
    return render(request, "portal/job_list.html", {"page": page, "categories": Category.objects.all(),
                                                    "cat": cat, "q": q, "qs": qs.urlencode()})


@student_only
def job_detail(request, pk):
    profile = my_student(request)
    job = get_object_or_404(Job.objects.select_related("company", "category"), pk=pk)
    existing = Application.objects.filter(student=profile, job=job).first()
    have, need = profile.skill_set, job.skill_set
    if request.method == "POST":
        if existing:
            messages.info(request, "You already applied to this job.")
        elif not job.is_open:
            messages.error(request, "This job is closed.")
        elif not profile.resume:
            messages.error(request, "Upload your resume in your profile before applying.")
            return redirect("student_profile")
        else:
            Application.objects.create(student=profile, job=job, match_score=compute_match(have, need),
                                       cover_note=request.POST.get("cover_note", "")[:1000])
            messages.success(request, f"Applied to {job.title} at {job.company.name}.")
        return redirect("job_detail", pk=pk)
    return render(request, "portal/job_detail.html", {
        "job": job, "app": existing, "match": compute_match(have, need),
        "have": sorted(need & have), "missing": sorted(need - have), "has_resume": bool(profile.resume)})


@student_only
def my_applications(request):
    apps = my_student(request).applications.select_related("job__company", "job__category")
    return render(request, "portal/my_applications.html", {"apps": apps})


@student_only
def student_profile(request):
    profile = my_student(request)
    old_resume = profile.resume.name if profile.resume else None
    form = StudentProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        if old_resume and profile.resume.name != old_resume:
            profile.resume.storage.delete(old_resume)
        recompute_matches(student=profile)
        messages.success(request, "Profile saved.")
        return redirect("student_profile")
    return render(request, "portal/profile_form.html", {"form": form, "title": "My profile", "multipart": True})


# ---------- company ----------
@company_only
def company_dashboard(request):
    data = analytics.company_dashboard(my_company(request))
    data["RELEVANCE"] = settings.RELEVANCE_THRESHOLD
    return render(request, "portal/company_dashboard.html", data)


@company_only
def company_profile(request):
    form = CompanyProfileForm(request.POST or None, instance=my_company(request))
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Company profile saved.")
        return redirect("company_profile")
    return render(request, "portal/profile_form.html", {"form": form, "title": "Company profile"})


@company_only
def company_jobs(request):
    jobs = my_company(request).jobs.select_related("category").annotate(n_apps=Count("applications"))
    return render(request, "portal/company_jobs.html", {"jobs": jobs})


@company_only
def job_form(request, pk=None):
    company = my_company(request)
    job = get_object_or_404(Job, pk=pk, company=company) if pk else None
    form = JobForm(request.POST or None, instance=job)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.company = company
        obj.save()
        if job:
            recompute_matches(job=obj)
        messages.success(request, "Job saved.")
        return redirect("company_jobs")
    return render(request, "portal/profile_form.html", {"form": form, "title": "Edit job" if job else "Post a job"})


@company_only
def company_applicants(request):
    company = my_company(request)
    apps = Application.objects.filter(job__company=company).select_related("student__user", "job")
    job_id, status, rel = request.GET.get("job", ""), request.GET.get("status", ""), request.GET.get("rel", "")
    if job_id.isdigit():
        apps = apps.filter(job_id=job_id)
    if status in Application.Status.values:
        apps = apps.filter(status=status)
    if rel == "yes":
        apps = apps.filter(match_score__gte=settings.RELEVANCE_THRESHOLD)
    elif rel == "no":
        apps = apps.filter(match_score__lt=settings.RELEVANCE_THRESHOLD)
    apps = apps.order_by("-match_score", "-applied_at")
    page = Paginator(apps, 15).get_page(request.GET.get("page"))
    qs = request.GET.copy()
    qs.pop("page", None)
    return render(request, "portal/company_applicants.html", {
        "page": page, "jobs": company.jobs.all(), "statuses": Application.Status.choices,
        "f": {"job": job_id, "status": status, "rel": rel}, "qs": qs.urlencode()})


@company_only
@require_POST
def set_status(request, pk):
    app = get_object_or_404(Application.objects.select_related("job"), pk=pk, job__company=my_company(request))
    new = request.POST.get("status")
    if new not in Application.Status.values:
        raise PermissionDenied
    if new == Application.Status.SELECTED and app.status != new:
        taken = app.job.applications.filter(status=Application.Status.SELECTED).count()
        if taken >= app.job.openings:
            messages.error(request, f"All {app.job.openings} opening(s) for {app.job.title} are already filled.")
            return redirect(safe_next(request, "company_applicants"))
    app.status = new
    app.save(update_fields=["status"])
    messages.success(request, f"{app.student.name} marked {app.get_status_display().lower()}.")
    return redirect(safe_next(request, "company_applicants"))


# ---------- HR ----------
@hr_only
def hr_dashboard(request):
    return render(request, "portal/hr_dashboard.html", analytics.hr_dashboard())


@hr_only
def hr_applications(request):
    apps = Application.objects.select_related("student__user", "job__company", "job__category")
    g = request.GET
    company, cat, status, rel, q = g.get("company", ""), g.get("category", ""), g.get("status", ""), g.get("rel", ""), g.get("q", "").strip()
    if company.isdigit():
        apps = apps.filter(job__company_id=company)
    if cat.isdigit():
        apps = apps.filter(job__category_id=cat)
    if status in Application.Status.values:
        apps = apps.filter(status=status)
    if rel == "yes":
        apps = apps.filter(match_score__gte=settings.RELEVANCE_THRESHOLD)
    elif rel == "no":
        apps = apps.filter(match_score__lt=settings.RELEVANCE_THRESHOLD)
    if q:
        apps = apps.filter(Q(student__user__first_name__icontains=q) | Q(student__user__last_name__icontains=q) |
                           Q(student__user__username__icontains=q) | Q(job__title__icontains=q))
    page = Paginator(apps, 20).get_page(g.get("page"))
    qs = g.copy()
    qs.pop("page", None)
    return render(request, "portal/hr_applications.html", {
        "page": page, "companies": CompanyProfile.objects.all(), "categories": Category.objects.all(),
        "statuses": Application.Status.choices,
        "f": {"company": company, "category": cat, "status": status, "rel": rel, "q": q}, "qs": qs.urlencode()})


@hr_only
def hr_students(request):
    students = StudentProfile.objects.select_related("user").annotate(n_apps=Count("applications"))
    flt = request.GET.get("applied", "")
    if flt == "yes":
        students = students.filter(n_apps__gt=0)
    elif flt == "no":
        students = students.filter(n_apps=0)
    page = Paginator(students.order_by("user__first_name"), 20).get_page(request.GET.get("page"))
    return render(request, "portal/hr_students.html", {"page": page, "flt": flt})


@hr_only
def hr_jobs(request):
    jobs = Job.objects.select_related("company", "category").annotate(n_apps=Count("applications"))
    page = Paginator(jobs, 20).get_page(request.GET.get("page"))
    return render(request, "portal/hr_jobs.html", {"page": page})
