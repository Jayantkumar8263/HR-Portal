from django.contrib.auth import views as auth_views
from django.urls import path

from . import views as v

urlpatterns = [
    path("", v.home, name="home"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("register/student/", v.register_student, name="register_student"),
    path("register/company/", v.register_company, name="register_company"),
    path("register/hr/", v.register_hr, name="register_hr"),
    path("dashboard/", v.dashboard, name="dashboard"),
    path("resume/<int:profile_id>/", v.resume_download, name="resume"),

    path("student/dashboard/", v.student_dashboard, name="student_dashboard"),
    path("student/profile/", v.student_profile, name="student_profile"),
    path("student/jobs/", v.job_list, name="job_list"),
    path("student/jobs/<int:pk>/", v.job_detail, name="job_detail"),
    path("student/applications/", v.my_applications, name="my_applications"),

    path("company/dashboard/", v.company_dashboard, name="company_dashboard"),
    path("company/profile/", v.company_profile, name="company_profile"),
    path("company/jobs/", v.company_jobs, name="company_jobs"),
    path("company/jobs/new/", v.job_form, name="job_new"),
    path("company/jobs/<int:pk>/edit/", v.job_form, name="job_edit"),
    path("company/applicants/", v.company_applicants, name="company_applicants"),
    path("company/applications/<int:pk>/status/", v.set_status, name="set_status"),

    path("hr/dashboard/", v.hr_dashboard, name="hr_dashboard"),
    path("hr/applications/", v.hr_applications, name="hr_applications"),
    path("hr/students/", v.hr_students, name="hr_students"),
    path("hr/jobs/", v.hr_jobs, name="hr_jobs"),
]
