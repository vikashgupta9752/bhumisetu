import os
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from accounts.decorators import get_landowner_profile, role_required
from accounts.models import CustomUser
from notifications.models import Notification, StatusHistory
from notifications.services import log_status_change, send_notification
from .forms import AcquisitionApplicationForm, ApplicationReviewForm, DocumentUploadForm
from .models import AcquisitionApplication, Document


def _scoped_applications_for_user(user):
    qs = AcquisitionApplication.objects.select_related(
        'landowner',
        'land_parcel',
        'project',
        'reviewed_by',
    )
    if user.is_super_admin or user.is_decision_maker:
        return qs
    if user.is_officer:
        return qs.filter(project__assigned_officer=user)
    if user.is_landowner:
        landowner = get_landowner_profile(user)
        if not landowner:
            return qs.none()
        return qs.filter(landowner=landowner)
    return qs.none()


@login_required
def application_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    project_id = request.GET.get('project', '').strip()

    applications = _scoped_applications_for_user(request.user)

    if query:
        applications = applications.filter(
            Q(application_number__icontains=query)
            | Q(subject__icontains=query)
            | Q(landowner__full_name__icontains=query)
            | Q(land_parcel__survey_number__icontains=query)
        )
    if status:
        applications = applications.filter(status=status)
    if project_id:
        applications = applications.filter(project_id=project_id)

    return render(
        request,
        'applications/application_list.html',
        {
            'applications': applications,
            'status_choices': AcquisitionApplication.Status.choices,
            'query': query,
            'selected_status': status,
        },
    )


@role_required(CustomUser.Role.LANDOWNER)
def application_create(request):
    landowner = get_landowner_profile(request.user)
    if not landowner:
        messages.error(request, 'No landowner profile is linked to your account. Contact an administrator.')
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = AcquisitionApplicationForm(request.POST, request.FILES, landowner=landowner)
        if form.is_valid():
            app = form.save(commit=False)
            app.landowner = landowner
            app.project = app.land_parcel.project
            app.save()

            uploaded_file = form.cleaned_data.get('supporting_file')
            if uploaded_file:
                Document.objects.create(
                    title=form.cleaned_data.get('supporting_document_title') or uploaded_file.name,
                    document_type=form.cleaned_data.get('supporting_document_type') or Document.DocumentType.APPLICATION_DOC,
                    file=uploaded_file,
                    uploaded_by=request.user,
                    landowner=landowner,
                    land_parcel=app.land_parcel,
                    application=app,
                )

            log_status_change(
                entity_type=StatusHistory.EntityType.APPLICATION,
                entity_id=app.pk,
                reference_code=app.application_number,
                previous_status='',
                new_status=app.status,
                updated_by=request.user,
                remarks='Application submitted by landowner.',
            )
            if app.project.assigned_officer:
                send_notification(
                    recipient=app.project.assigned_officer,
                    title='New Landowner Application',
                    message=f'{landowner.full_name} submitted {app.application_number} for Survey {app.land_parcel.survey_number}.',
                    notification_type=Notification.NotificationType.ACTION,
                    related_url=reverse('applications:detail', args=[app.pk]),
                )
            messages.success(request, f"Application {app.application_number} submitted successfully.")
            return redirect('applications:detail', pk=app.pk)
    else:
        form = AcquisitionApplicationForm(landowner=landowner)

    return render(
        request,
        'applications/application_form.html',
        {'form': form, 'page_title': 'Submit Acquisition Application'},
    )


@login_required
def application_detail(request, pk):
    app = get_object_or_404(
        AcquisitionApplication.objects.select_related(
            'landowner',
            'land_parcel',
            'project',
            'project__assigned_officer',
            'reviewed_by',
        ),
        pk=pk,
    )
    user = request.user
    if user.is_landowner:
        landowner = get_landowner_profile(user)
        if not landowner or app.landowner_id != landowner.id:
            raise PermissionDenied('You can only view your own applications.')
    elif user.is_officer and app.project.assigned_officer_id != user.id:
        raise PermissionDenied('You can only review applications for your assigned projects.')

    can_review = user.is_super_admin or (user.is_officer and app.project.assigned_officer_id == user.id)
    review_form = ApplicationReviewForm(instance=app) if can_review else None

    if request.method == 'POST' and can_review:
        old_status = app.status
        review_form = ApplicationReviewForm(request.POST, instance=app)
        if review_form.is_valid():
            updated_app = review_form.save(commit=False)
            updated_app.reviewed_by = user
            updated_app.reviewed_at = timezone.now()
            updated_app.save()
            log_status_change(
                entity_type=StatusHistory.EntityType.APPLICATION,
                entity_id=updated_app.pk,
                reference_code=updated_app.application_number,
                previous_status=old_status,
                new_status=updated_app.status,
                updated_by=user,
                remarks=updated_app.officer_remarks or f"Status updated to {updated_app.get_status_display()}.",
            )
            if updated_app.landowner.user:
                notif_type = (
                    Notification.NotificationType.SUCCESS
                    if updated_app.status == AcquisitionApplication.Status.APPROVED
                    else Notification.NotificationType.WARNING
                    if updated_app.status in (AcquisitionApplication.Status.REJECTED, AcquisitionApplication.Status.ADDITIONAL_DOCS_REQUIRED)
                    else Notification.NotificationType.INFO
                )
                send_notification(
                    recipient=updated_app.landowner.user,
                    title=f'Application {updated_app.application_number} Updated',
                    message=f'Status changed to {updated_app.get_status_display()}. {updated_app.officer_remarks}',
                    notification_type=notif_type,
                    related_url=reverse('applications:detail', args=[updated_app.pk]),
                )
            messages.success(request, f"Application {updated_app.application_number} updated to {updated_app.get_status_display()}.")
            return redirect('applications:detail', pk=updated_app.pk)

    documents = app.documents.select_related('uploaded_by')
    history = StatusHistory.objects.filter(
        entity_type=StatusHistory.EntityType.APPLICATION,
        entity_id=app.pk,
    ).select_related('updated_by')

    return render(
        request,
        'applications/application_detail.html',
        {
            'application': app,
            'documents': documents,
            'history': history,
            'review_form': review_form,
            'can_review': can_review,
        },
    )


@login_required
def document_list(request):
    user = request.user
    docs = Document.objects.select_related('uploaded_by', 'landowner', 'land_parcel', 'application')

    if user.is_super_admin:
        pass
    elif user.is_officer:
        docs = docs.filter(
            Q(uploaded_by=user)
            | Q(land_parcel__project__assigned_officer=user)
            | Q(application__project__assigned_officer=user)
            | Q(grievance__project__assigned_officer=user)
        ).distinct()
    elif user.is_landowner:
        landowner = get_landowner_profile(user)
        if landowner:
            docs = docs.filter(Q(uploaded_by=user) | Q(landowner=landowner)).distinct()
        else:
            docs = docs.none()
    else:
        raise PermissionDenied('Document vault access is restricted to operational users and landowners.')

    return render(request, 'applications/document_list.html', {'documents': docs})


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER, CustomUser.Role.LANDOWNER)
def document_upload(request):
    landowner = get_landowner_profile(request.user) if request.user.is_landowner else None
    if request.user.is_landowner and not landowner:
        messages.error(request, 'No landowner profile is linked to your account. Contact an administrator.')
        return redirect('dashboard:home')
    if request.method == 'POST':
        form = DocumentUploadForm(request.POST, request.FILES, landowner=landowner, user=request.user)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.uploaded_by = request.user
            if landowner:
                doc.landowner = landowner
            elif doc.application and not doc.landowner:
                doc.landowner = doc.application.landowner
            elif doc.land_parcel and not doc.landowner:
                doc.landowner = doc.land_parcel.landowner
            doc.save()
            messages.success(request, f"Document '{doc.title}' uploaded securely.")
            return redirect('applications:document_list')
    else:
        form = DocumentUploadForm(landowner=landowner, user=request.user)

    return render(
        request,
        'applications/document_form.html',
        {'form': form, 'page_title': 'Upload Supporting Document'},
    )


@login_required
def document_download(request, pk):
    doc = get_object_or_404(Document, pk=pk)
    if not doc.can_user_access(request.user):
        raise PermissionDenied('You do not have permission to access this private document.')

    if not doc.file or not os.path.exists(doc.file.path):
        raise Http404('Requested file could not be located on storage.')

    return FileResponse(
        doc.file.open('rb'),
        as_attachment=True,
        filename=os.path.basename(doc.file.name),
    )
