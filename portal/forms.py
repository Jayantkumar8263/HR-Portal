import hmac

from django import forms
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import CompanyProfile, Job, StudentProfile, User


class BaseRegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=60, label="First name")
    last_name = forms.CharField(max_length=60, label="Last name", required=False)
    email = forms.EmailField()
    role = None

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def create_profile(self, user):
        pass

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.role
        user.save()
        self.create_profile(user)
        return user


class StudentRegisterForm(BaseRegisterForm):
    role = User.Role.STUDENT

    def create_profile(self, user):
        StudentProfile.objects.create(user=user)


class CompanyRegisterForm(BaseRegisterForm):
    role = User.Role.COMPANY
    company_name = forms.CharField(max_length=150)
    industry = forms.CharField(max_length=100, required=False)

    def create_profile(self, user):
        CompanyProfile.objects.create(user=user, name=self.cleaned_data["company_name"],
                                      industry=self.cleaned_data["industry"])


class HRRegisterForm(BaseRegisterForm):
    role = User.Role.HR
    invite_code = forms.CharField(widget=forms.PasswordInput(render_value=False),
                                  help_text="Ask your administrator for the HR invite code.")

    def clean_invite_code(self):
        code = self.cleaned_data["invite_code"]
        if not hmac.compare_digest(code.encode(), settings.HR_INVITE_CODE.encode()):
            raise forms.ValidationError("Invalid invite code.")
        return code


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ["phone", "education", "cgpa", "skills", "about", "resume"]
        widgets = {"skills": forms.Textarea(attrs={"rows": 3}), "about": forms.Textarea(attrs={"rows": 3})}


class CompanyProfileForm(forms.ModelForm):
    class Meta:
        model = CompanyProfile
        fields = ["name", "industry", "website", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ["title", "category", "job_type", "location", "openings", "skills_required", "description", "is_open"]
        widgets = {"skills_required": forms.Textarea(attrs={"rows": 2}),
                   "description": forms.Textarea(attrs={"rows": 5})}
        labels = {"is_open": "Accepting applications"}
