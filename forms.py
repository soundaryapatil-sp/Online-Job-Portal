from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Application, Job, Profile


class RegisterForm(UserCreationForm):
    email = forms.EmailField()
    role = forms.ChoiceField(choices=Profile.ROLES, label="I am a")

    class Meta:
        model = User
        fields = ["username", "email", "role", "password1", "password2"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.save()
        Profile.objects.create(user=user, role=self.cleaned_data["role"])
        return user


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ["title", "company", "location", "description"]


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ["resume"]
        labels = {"resume": "Resume (PDF only, max 2 MB)"}

    def clean_resume(self):
        resume = self.cleaned_data["resume"]
        if resume.size > 2 * 1024 * 1024:
            raise forms.ValidationError("File is too big. Maximum size is 2 MB.")
        return resume