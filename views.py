from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ApplicationForm, JobForm, RegisterForm
from .models import Application, Job


def has_role(user, role):
    """Return True if the logged-in user has this role."""
    profile = getattr(user, "profile", None)
    return profile is not None and profile.role == role


def check_role(user, role):
    """Stop the request if the user does not have this role."""
    if not has_role(user, role):
        raise PermissionDenied


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Account created successfully.")
        return redirect("job_list")
    return render(request, "jobs/form.html", {"form": form, "heading": "Register"})


# ---------- Everyone ----------

def job_list(request):
    query = request.GET.get("q", "").strip()
    jobs = Job.objects.all()
    if query:
        jobs = jobs.filter(
            Q(title__icontains=query)
            | Q(company__icontains=query)
            | Q(location__icontains=query)
        )
    return render(request, "jobs/job_list.html", {"jobs": jobs, "query": query})


def job_detail(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    applied = (
        request.user.is_authenticated
        and job.applications.filter(seeker=request.user).exists()
    )
    return render(request, "jobs/job_detail.html", {"job": job, "applied": applied})


# ---------- Job seeker ----------

@login_required
def apply_job(request, job_id):
    check_role(request.user, "seeker")
    job = get_object_or_404(Job, id=job_id)

    if job.applications.filter(seeker=request.user).exists():
        messages.info(request, "You have already applied for this job.")
        return redirect("my_applications")

    application = Application(job=job, seeker=request.user)
    form = ApplicationForm(request.POST or None, request.FILES or None, instance=application)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Application sent.")
        return redirect("my_applications")
    return render(request, "jobs/form.html", {"form": form, "heading": f"Apply: {job.title}"})


@login_required
def my_applications(request):
    check_role(request.user, "seeker")
    applications = request.user.applications.select_related("job")
    return render(request, "jobs/my_applications.html", {"applications": applications})


# ---------- Recruiter ----------

@login_required
def my_jobs(request):
    check_role(request.user, "recruiter")
    return render(request, "jobs/my_jobs.html", {"jobs": request.user.jobs.all()})


@login_required
def add_job(request):
    check_role(request.user, "recruiter")
    form = JobForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        job = form.save(commit=False)
        job.recruiter = request.user
        job.save()
        messages.success(request, "Job posted.")
        return redirect("my_jobs")
    return render(request, "jobs/form.html", {"form": form, "heading": "Post a Job"})


@login_required
def edit_job(request, job_id):
    check_role(request.user, "recruiter")
    # recruiter=request.user means you can edit only your own jobs
    job = get_object_or_404(Job, id=job_id, recruiter=request.user)
    form = JobForm(request.POST or None, instance=job)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Job updated.")
        return redirect("my_jobs")
    return render(request, "jobs/form.html", {"form": form, "heading": "Edit Job"})


@login_required
@require_POST
def delete_job(request, job_id):
    check_role(request.user, "recruiter")
    job = get_object_or_404(Job, id=job_id, recruiter=request.user)
    job.delete()
    messages.success(request, "Job deleted.")
    return redirect("my_jobs")


@login_required
def applicants(request, job_id):
    check_role(request.user, "recruiter")
    job = get_object_or_404(Job, id=job_id, recruiter=request.user)
    return render(request, "jobs/applicants.html", {"job": job, "statuses": Application.STATUS})


@login_required
@require_POST
def update_status(request, application_id):
    check_role(request.user, "recruiter")
    application = get_object_or_404(
        Application, id=application_id, job__recruiter=request.user
    )
    status = request.POST.get("status")
    if status in dict(Application.STATUS):
        application.status = status
        application.save()
        messages.success(request, "Status updated.")
    return redirect("applicants", job_id=application.job.id)


@login_required
def download_resume(request, application_id):
    application = get_object_or_404(Application, id=application_id)
    # Only the applicant or the recruiter of that job can see the resume
    if request.user not in (application.seeker, application.job.recruiter):
        raise PermissionDenied
    return FileResponse(
        application.resume.open("rb"),
        as_attachment=True,
        filename=f"{application.seeker.username}_resume.pdf",
    )