from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from accounts.decorators import get_landowner_profile, role_required
from accounts.models import CustomUser
from applications.models import Document
from notifications.models import Notification, StatusHistory
from notifications.services import log_status_change, send_notification
from .forms import GrievanceReviewForm, GrievanceSubmitForm
from .models import Grievance


def _scoped_grievances_for_user(user):
    qs = Grievance.objects.select_related('landowner', 'project', 'land_parcel', 'handled_by')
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
def grievance_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()

    grievances = _scoped_grievances_for_user(request.user)
    if query:
        grievances = grievances.filter(
            Q(grievance_id__icontains=query)
            | Q(subject__icontains=query)
            | Q(landowner__full_name__icontains=query)
            | Q(project__project_code__icontains=query)
        )
    if status:
        grievances = grievances.filter(status=status)

    return render(
        request,
        'grievances/grievance_list.html',
        {
            'grievances': grievances,
            'status_choices': Grievance.Status.choices,
            'query': query,
            'selected_status': status,
        },
    )


@role_required(CustomUser.Role.LANDOWNER)
def grievance_create(request):
    landowner = get_landowner_profile(request.user)
    if not landowner:
        messages.error(request, 'No landowner profile is linked to your account.')
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = GrievanceSubmitForm(request.POST, request.FILES, landowner=landowner)
        if form.is_valid():
            grievance = form.save(commit=False)
            grievance.landowner = landowner
            grievance.save()

            uploaded_file = form.cleaned_data.get('supporting_file')
            if uploaded_file:
                Document.objects.create(
                    title=f"Grievance Evidence - {grievance.grievance_id}",
                    document_type=Document.DocumentType.SUPPORTING_EVIDENCE,
                    file=uploaded_file,
                    uploaded_by=request.user,
                    landowner=landowner,
                    land_parcel=grievance.land_parcel,
                    grievance=grievance,
                )

            log_status_change(
                entity_type=StatusHistory.EntityType.GRIEVANCE,
                entity_id=grievance.pk,
                reference_code=grievance.grievance_id,
                previous_status='',
                new_status=grievance.status,
                updated_by=request.user,
                remarks='Grievance submitted by landowner.',
            )
            if grievance.project.assigned_officer:
                send_notification(
                    recipient=grievance.project.assigned_officer,
                    title=f'New Grievance Filed ({grievance.grievance_id})',
                    message=f'{landowner.full_name} filed a grievance under {grievance.project.project_code}: {grievance.subject}.',
                    notification_type=Notification.NotificationType.WARNING,
                    related_url=reverse('grievances:detail', args=[grievance.pk]),
                )
            messages.success(request, f"Grievance {grievance.grievance_id} submitted successfully.")
            return redirect('grievances:detail', pk=grievance.pk)
    else:
        form = GrievanceSubmitForm(landowner=landowner)

    return render(
        request,
        'grievances/grievance_form.html',
        {'form': form, 'page_title': 'Submit Grievance'},
    )


@login_required
def grievance_detail(request, pk):
    grievance = get_object_or_404(
        Grievance.objects.select_related('landowner', 'project', 'land_parcel', 'handled_by'),
        pk=pk,
    )
    user = request.user
    if user.is_landowner:
        landowner = get_landowner_profile(user)
        if not landowner or grievance.landowner_id != landowner.id:
            raise PermissionDenied('You can only view your own grievances.')
    elif user.is_officer and grievance.project.assigned_officer_id != user.id:
        raise PermissionDenied('You can only handle grievances for your assigned projects.')

    can_handle = user.is_super_admin or (user.is_officer and grievance.project.assigned_officer_id == user.id)
    review_form = GrievanceReviewForm(instance=grievance) if can_handle else None

    if request.method == 'POST' and can_handle:
        old_status = grievance.status
        review_form = GrievanceReviewForm(request.POST, instance=grievance)
        if review_form.is_valid():
            updated = review_form.save(commit=False)
            updated.handled_by = user
            if updated.status in (Grievance.Status.RESOLVED, Grievance.Status.REJECTED):
                updated.resolved_at = timezone.now()
            updated.save()
            log_status_change(
                entity_type=StatusHistory.EntityType.GRIEVANCE,
                entity_id=updated.pk,
                reference_code=updated.grievance_id,
                previous_status=old_status,
                new_status=updated.status,
                updated_by=user,
                remarks=updated.officer_remarks or f'Grievance marked as {updated.get_status_display()}.',
            )
            if updated.landowner.user:
                send_notification(
                    recipient=updated.landowner.user,
                    title=f'Grievance {updated.grievance_id} Updated',
                    message=f'Status updated to {updated.get_status_display()}. {updated.officer_remarks}',
                    notification_type=Notification.NotificationType.SUCCESS if updated.status == Grievance.Status.RESOLVED else Notification.NotificationType.INFO,
                    related_url=reverse('grievances:detail', args=[updated.pk]),
                )
            messages.success(request, f"Grievance {updated.grievance_id} updated.")
            return redirect('grievances:detail', pk=updated.pk)

    documents = grievance.documents.all()
    history = StatusHistory.objects.filter(
        entity_type=StatusHistory.EntityType.GRIEVANCE,
        entity_id=grievance.pk,
    ).select_related('updated_by')

    return render(
        request,
        'grievances/grievance_detail.html',
        {
            'grievance': grievance,
            'documents': documents,
            'history': history,
            'review_form': review_form,
            'can_handle': can_handle,
        },
    )
