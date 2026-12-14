import os
import re
import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.utils import timezone


def parse_skills(text):
    """'Python, Django; SQL' -> {'python','django','sql'}"""
    return {s.strip().lower() for s in re.split(r"[,;\n]+", text or "") if s.strip()}


def compute_match(student_skills, job_skills):
    """% of the job's required skills the student has (0-100)."""
    if not job_skills:
        return 0
    return round(100 * len(student_skills & job_skills) / len(job_skills))


class AppUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra):
        extra.setdefault("role", User.Role.HR)
        return super().create_superuser(username, email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Job seeker"
        COMPANY = "company", "Company"
        HR = "hr", "HR"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT)
    objects = AppUserManager()

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_company(self):
        return self.role == self.Role.COMPANY

    @property
    def is_hr(self):
        return self.role == self.Role.HR


def validate_resume_size(f):
    if f.size > 2 * 1024 * 1024:
        raise ValidationError("Resume must be 2 MB or smaller.")


def resume_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"resumes/{uuid.uuid4().hex}{ext}"


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    phone = models.CharField(max_length=20, blank=True)
    education = models.CharField(max_length=150, blank=True, help_text="e.g. B.Tech CSE, 2027")
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True,
                               validators=[MinValueValidator(0)])
    skills = models.TextField(blank=True, help_text="Comma separated, e.g. Python, Django, SQL")
    about = models.TextField(blank=True)
    resume = models.FileField(upload_to=resume_path, blank=True,
                              validators=[FileExtensionValidator(["pdf", "doc", "docx"]), validate_resume_size])

    @property
    def skill_set(self):
        return parse_skills(self.skills)

    @property
    def skill_list(self):
        return sorted(self.skill_set)

    @property
    def name(self):
        return self.user.get_full_name() or self.user.username

    def __str__(self):
        return self.name


class CompanyProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="company_profile")
    name = models.CharField(max_length=150)
    industry = models.CharField(max_length=100, blank=True)
    website = models.URLField(blank=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Job(models.Model):
    class Type(models.TextChoices):
        FULL = "Full-time", "Full-time"
        INTERN = "Internship", "Internship"
        PART = "Part-time", "Part-time"

    company = models.ForeignKey(CompanyProfile, on_delete=models.CASCADE, related_name="jobs")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="jobs")
    title = models.CharField(max_length=150)
    job_type = models.CharField(max_length=20, choices=Type.choices, default=Type.FULL)
    location = models.CharField(max_length=100, blank=True)
    openings = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    skills_required = models.TextField(help_text="Comma separated, e.g. Python, Django, SQL")
    description = models.TextField()
    is_open = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    @property
    def skill_set(self):
        return parse_skills(self.skills_required)

    @property
    def skill_list(self):
        return sorted(self.skill_set)

    def __str__(self):
        return f"{self.title} @ {self.company.name}"


class Application(models.Model):
    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        SHORTLISTED = "shortlisted", "Shortlisted"
        SELECTED = "selected", "Selected"
        REJECTED = "rejected", "Rejected"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="applications")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.APPLIED)
    match_score = models.PositiveSmallIntegerField(default=0)
    cover_note = models.TextField(blank=True)
    applied_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [models.UniqueConstraint(fields=["student", "job"], name="one_application_per_job")]

    @property
    def is_relevant(self):
        return self.match_score >= settings.RELEVANCE_THRESHOLD

    def __str__(self):
        return f"{self.student} -> {self.job}"


def recompute_matches(student=None, job=None):
    """Refresh stored match scores after a skill list changes."""
    qs = Application.objects.select_related("student", "job")
    if student:
        qs = qs.filter(student=student)
    if job:
        qs = qs.filter(job=job)
    for app in qs:
        score = compute_match(app.student.skill_set, app.job.skill_set)
        if score != app.match_score:
            Application.objects.filter(pk=app.pk).update(match_score=score)
