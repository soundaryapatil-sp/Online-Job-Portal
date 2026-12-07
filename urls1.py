from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.job_list, name="job_list"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),

    path("job/<int:job_id>/", views.job_detail, name="job_detail"),
    path("job/<int:job_id>/apply/", views.apply_job, name="apply_job"),
    path("my-applications/", views.my_applications, name="my_applications"),

    path("my-jobs/", views.my_jobs, name="my_jobs"),
    path("job/add/", views.add_job, name="add_job"),
    path("job/<int:job_id>/edit/", views.edit_job, name="edit_job"),
    path("job/<int:job_id>/delete/", views.delete_job, name="delete_job"),
    path("job/<int:job_id>/applicants/", views.applicants, name="applicants"),
    path("application/<int:application_id>/status/", views.update_status, name="update_status"),
    path("application/<int:application_id>/resume/", views.download_resume, name="download_resume"),
]