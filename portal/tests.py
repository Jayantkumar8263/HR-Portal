from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import (Application, Category, CompanyProfile, Job, StudentProfile, User,
                     compute_match, parse_skills)


def make_student(name="stu", skills="python, django, sql", resume=True):
    u = User.objects.create_user(name, f"{name}@x.com", "pw12345!x", role=User.Role.STUDENT, first_name=name)
    sp = StudentProfile.objects.create(user=u, skills=skills)
    if resume:
        sp.resume.save("r.pdf", SimpleUploadedFile("r.pdf", b"%PDF-1.4 test"), save=True)
    return u, sp


def make_company(name="co"):
    u = User.objects.create_user(name, f"{name}@x.com", "pw12345!x", role=User.Role.COMPANY)
    return u, CompanyProfile.objects.create(user=u, name=name.title())


def make_job(company, title="Dev", skills="python, django, docker, git", openings=1):
    return Job.objects.create(company=company, category=Category.objects.get(name="Technology"),
                              title=title, skills_required=skills, description="d", openings=openings)


class SkillMathTests(TestCase):
    def test_parse_and_match(self):
        self.assertEqual(parse_skills("Python, SQL;  git\nDocker"), {"python", "sql", "git", "docker"})
        self.assertEqual(compute_match({"python", "sql"}, {"python", "sql", "git", "docker"}), 50)
        self.assertEqual(compute_match({"x"}, set()), 0)


class AccessControlTests(TestCase):
    def setUp(self):
        self.su, self.sp = make_student()
        self.cu, self.co = make_company()
        self.cu2, self.co2 = make_company("other")
        self.hr = User.objects.create_user("hr", "hr@x.com", "pw12345!x", role=User.Role.HR)
        self.job = make_job(self.co)

    def test_anonymous_redirected_to_login(self):
        for name in ["dashboard", "student_dashboard", "company_dashboard", "hr_dashboard", "job_list"]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302, name)
            self.assertIn("/login/", r["Location"])

    def test_each_role_lands_on_own_dashboard_and_is_blocked_from_others(self):
        cases = {"stu": "student_dashboard", "co": "company_dashboard", "hr": "hr_dashboard"}
        for username, own in cases.items():
            self.client.login(username=username, password="pw12345!x")
            self.assertRedirects(self.client.get(reverse("dashboard")), reverse(own))
            for page in cases.values():
                expected = 200 if page == own else 403
                self.assertEqual(self.client.get(reverse(page)).status_code, expected, (username, page))
            self.client.logout()

    def test_hr_registration_needs_invite_code(self):
        data = {"username": "newhr", "first_name": "N", "email": "n@x.com", "password1": "Str0ng!pass9", "password2": "Str0ng!pass9"}
        r = self.client.post(reverse("register_hr"), {**data, "invite_code": "wrong"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="newhr").exists())
        with override_settings(HR_INVITE_CODE="open-sesame"):
            self.client.post(reverse("register_hr"), {**data, "invite_code": "open-sesame"})
        self.assertEqual(User.objects.get(username="newhr").role, User.Role.HR)

    def test_student_cannot_self_register_as_hr_via_student_form(self):
        data = {"username": "sneaky", "first_name": "S", "email": "s@x.com", "password1": "Str0ng!pass9",
                "password2": "Str0ng!pass9", "role": "hr"}
        self.client.post(reverse("register_student"), data)
        self.assertEqual(User.objects.get(username="sneaky").role, User.Role.STUDENT)


class ApplyAndAnalyticsTests(TestCase):
    def setUp(self):
        self.su, self.sp = make_student()
        self.cu, self.co = make_company()
        self.job = make_job(self.co)
        self.client.login(username="stu", password="pw12345!x")

    def test_apply_stores_match_and_blocks_duplicates(self):
        url = reverse("job_detail", args=[self.job.pk])
        self.client.post(url, {"cover_note": "hi"})
        self.client.post(url, {"cover_note": "again"})
        apps = Application.objects.all()
        self.assertEqual(apps.count(), 1)
        self.assertEqual(apps[0].match_score, 50)  # python+django of 4 skills
        self.assertTrue(apps[0].is_relevant)

    def test_apply_requires_resume(self):
        _, sp2 = make_student("noresume", resume=False)
        self.client.login(username="noresume", password="pw12345!x")
        self.client.post(reverse("job_detail", args=[self.job.pk]))
        self.assertFalse(Application.objects.filter(student=sp2).exists())

    def test_profile_skill_change_recomputes_match(self):
        Application.objects.create(student=self.sp, job=self.job, match_score=50)
        r = self.client.post(reverse("student_profile"), {"skills": "python"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Application.objects.get().match_score, 25)

    def test_company_dashboard_counts(self):
        Application.objects.create(student=self.sp, job=self.job, match_score=80, status="selected")
        _, sp2 = make_student("s2")
        Application.objects.create(student=sp2, job=self.job, match_score=10)
        self.client.login(username="co", password="pw12345!x")
        r = self.client.get(reverse("company_dashboard"))
        kpis = dict(r.context["kpis"])
        self.assertEqual((kpis["Applicants"], kpis["Selected"], kpis["Relevant"], kpis["Not relevant"]), (2, 1, 1, 1))

    def test_hr_dashboard_counts(self):
        _, sp2 = make_student("s2")
        Application.objects.create(student=self.sp, job=self.job, match_score=80)
        User.objects.create_user("hr", "h@x.com", "pw12345!x", role=User.Role.HR)
        self.client.login(username="hr", password="pw12345!x")
        r = self.client.get(reverse("hr_dashboard"))
        k = dict(r.context["kpis"])
        self.assertEqual((k["Students registered"], k["Students who applied"], k["Companies"], k["Applications"]), (2, 1, 1, 1))


class CompanyActionTests(TestCase):
    def setUp(self):
        self.su, self.sp = make_student()
        self.cu, self.co = make_company()
        self.cu2, self.co2 = make_company("other")
        self.job = make_job(self.co, openings=1)
        self.app = Application.objects.create(student=self.sp, job=self.job, match_score=60)

    def test_company_cannot_touch_other_companys_application(self):
        self.client.login(username="other", password="pw12345!x")
        r = self.client.post(reverse("set_status", args=[self.app.pk]), {"status": "selected"})
        self.assertEqual(r.status_code, 404)

    def test_cannot_select_more_than_openings(self):
        _, sp2 = make_student("s2")
        app2 = Application.objects.create(student=sp2, job=self.job, match_score=60)
        self.client.login(username="co", password="pw12345!x")
        self.client.post(reverse("set_status", args=[self.app.pk]), {"status": "selected"})
        self.client.post(reverse("set_status", args=[app2.pk]), {"status": "selected"})
        app2.refresh_from_db(); self.app.refresh_from_db()
        self.assertEqual((self.app.status, app2.status), ("selected", "applied"))

    def test_open_redirect_is_blocked(self):
        self.client.login(username="co", password="pw12345!x")
        r = self.client.post(reverse("set_status", args=[self.app.pk]), {"status": "shortlisted", "next": "https://evil.example/"})
        self.assertEqual(r["Location"], reverse("company_applicants"))

    def test_resume_access_rules(self):
        url = reverse("resume", args=[self.sp.pk])
        other_student, _ = make_student("s2")
        for user, code in [("stu", 200), ("co", 200), ("other", 403), ("s2", 403)]:
            self.client.login(username=user, password="pw12345!x")
            self.assertEqual(self.client.get(url).status_code, code, user)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_resume_upload_rejects_bad_type(self):
        self.client.login(username="stu", password="pw12345!x")
        bad = SimpleUploadedFile("evil.exe", b"MZ")
        r = self.client.post(reverse("student_profile"), {"skills": "python", "resume": bad})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "not allowed")
