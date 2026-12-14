import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from django.utils import timezone

from portal.models import (Application, Category, CompanyProfile, Job, StudentProfile, User,
                           compute_match, parse_skills)

PASSWORD = "Demo@12345"

COMPANIES = {
    "techcorp": ("TechCorp Solutions", "Software", [
        ("Python Backend Developer", "Technology", "Python, Django, SQL, REST, Git", 3),
        ("Frontend Developer", "Technology", "JavaScript, React, HTML, CSS, Git", 2),
        ("Data Analyst Intern", "Technology", "Python, SQL, Excel, Statistics", 4)]),
    "finwise": ("FinWise Capital", "Finance", [
        ("Financial Analyst", "Finance", "Excel, Accounting, Financial Modelling, SQL", 2),
        ("Risk Associate", "Finance", "Statistics, Excel, Python, Risk Analysis", 2)]),
    "medicare": ("MediCare Plus", "Healthcare", [
        ("Health Data Specialist", "Healthcare", "SQL, Python, Excel, Data Visualization", 2),
        ("Clinic Operations Executive", "Operations", "Communication, Excel, Scheduling", 3)]),
    "brandly": ("Brandly Studio", "Marketing", [
        ("Digital Marketing Executive", "Marketing", "SEO, Content Writing, Analytics, Social Media", 3),
        ("UI/UX Designer", "Design", "Figma, HTML, CSS, User Research", 2)]),
}
STUDENTS = [
    ("Aarav Sharma", "Python, Django, SQL, Git, REST, Docker"), ("Diya Verma", "JavaScript, React, HTML, CSS, Git"),
    ("Rohan Patel", "Python, SQL, Excel, Statistics, Data Visualization"), ("Sneha Iyer", "SEO, Content Writing, Social Media, Analytics"),
    ("Kabir Singh", "Excel, Accounting, Financial Modelling"), ("Ananya Rao", "Figma, HTML, CSS, User Research"),
    ("Vikram Joshi", "Python, Statistics, Excel, Risk Analysis, SQL"), ("Meera Nair", "Communication, Excel, Scheduling"),
    ("Arjun Das", "Java, Spring, SQL"), ("Pooja Gupta", "Python, SQL, Data Visualization, Excel"),
    ("Ishaan Kapoor", "JavaScript, HTML, CSS"), ("Riya Mehta", "Social Media, Content Writing, Canva"),
]


class Command(BaseCommand):
    help = "Create demo users, jobs and applications (safe to re-run)."

    def handle(self, *args, **opts):
        rnd = random.Random(7)
        if not User.objects.filter(username="hr_admin").exists():
            User.objects.create_user("hr_admin", "hr@example.com", PASSWORD, first_name="Hema", last_name="HR", role=User.Role.HR)
        jobs = []
        for uname, (cname, industry, joblist) in COMPANIES.items():
            user, _ = User.objects.get_or_create(username=uname, defaults={"email": f"{uname}@example.com", "role": User.Role.COMPANY, "first_name": cname.split()[0]})
            if _:
                user.set_password(PASSWORD); user.save()
            comp, _ = CompanyProfile.objects.get_or_create(user=user, defaults={"name": cname, "industry": industry})
            for title, cat, skills, n in joblist:
                job, _ = Job.objects.get_or_create(company=comp, title=title, defaults={
                    "category": Category.objects.get(name=cat), "skills_required": skills, "openings": n,
                    "location": rnd.choice(["Raipur", "Bhilai", "Remote", "Bengaluru"]),
                    "job_type": rnd.choice(["Full-time", "Internship"]),
                    "description": f"Join {cname} as {title}. You will work with a small team on real projects.",
                    "created_at": timezone.now() - timedelta(days=rnd.randint(1, 12))})
                jobs.append(job)
        profiles = []
        for i, (full, skills) in enumerate(STUDENTS):
            uname = full.split()[0].lower()
            user, created = User.objects.get_or_create(username=uname, defaults={
                "first_name": full.split()[0], "last_name": full.split()[1], "email": f"{uname}@example.com", "role": User.Role.STUDENT})
            if created:
                user.set_password(PASSWORD); user.save()
            sp, _ = StudentProfile.objects.get_or_create(user=user)
            sp.skills, sp.education, sp.cgpa = skills, "B.Tech, 2027", round(rnd.uniform(6.2, 9.2), 2)
            if not sp.resume:
                sp.resume.save("resume.pdf", ContentFile(b"%PDF-1.4\n% demo resume for " + full.encode() + b"\n%%EOF"), save=False)
            sp.save()
            profiles.append(sp)
        statuses = ["applied"] * 5 + ["shortlisted"] * 2 + ["selected", "rejected", "rejected"]
        for sp in profiles:
            for job in rnd.sample(jobs, rnd.randint(1, 4)):
                if Application.objects.filter(student=sp, job=job).exists():
                    continue
                score = compute_match(sp.skill_set, job.skill_set)
                st = rnd.choice(statuses)
                if st == "selected" and job.applications.filter(status="selected").count() >= job.openings:
                    st = "shortlisted"
                Application.objects.create(student=sp, job=job, match_score=score, status=st,
                                           applied_at=timezone.now() - timedelta(days=rnd.randint(0, 13), hours=rnd.randint(0, 20)))
        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready. Password for all demo users: {PASSWORD}\n"
            "  HR: hr_admin | Companies: techcorp, finwise, medicare, brandly | Students: aarav, diya, rohan, ..."))
