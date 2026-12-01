from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.decorators import get_landowner_profile, role_required
from accounts.models import CustomUser
from notifications.models import Notification, StatusHistory
from notifications.services import log_status_change, send_notification
from .forms import AcquisitionProjectForm, ProjectProgressUpdateForm
from .models import AcquisitionProject


def _scoped_projects_for_user(user):
    qs = AcquisitionProject.objects.select_related('department', 'assigned_officer').annotate(
        parcel_count=Count('land_parcels', distinct=True),
        total_area=Sum('land_parcels__land_area'),
    )
    if user.is_super_admin or user.is_decision_maker:
        return qs
    if user.is_officer:
        return qs.filter(assigned_officer=user)
    if user.is_landowner:
        landowner = get_landowner_profile(user)
        if not landowner:
            return qs.none()
        return qs.filter(land_parcels__landowner=landowner).distinct()
    return qs.none()


@login_required
def project_list(request):
    query = request.GET.get('q', '').strip()
    district = request.GET.get('district', '').strip()
    status = request.GET.get('status', '').strip()

    projects = _scoped_projects_for_user(request.user)
    districts = projects.values_list('district', flat=True).distinct().order_by('district')

    if query:
        projects = projects.filter(
            Q(project_code__icontains=query)
            | Q(name__icontains=query)
            | Q(location__icontains=query)
            | Q(purpose__icontains=query)
            | Q(department__name__icontains=query)
        )
    if district:
        projects = projects.filter(district__iexact=district)
    if status:
        projects = projects.filter(status=status)

    return render(
        request,
        'projects/project_list.html',
        {
            'projects': projects,
            'districts': districts,
            'status_choices': AcquisitionProject.Status.choices,
            'query': query,
            'selected_district': district,
            'selected_status': status,
        },
    )


@login_required
def project_detail(request, pk):
    project = get_object_or_404(
        AcquisitionProject.objects.select_related('department', 'assigned_officer', 'created_by'),
        pk=pk,
    )
    user = request.user
    if user.is_officer and project.assigned_officer_id != user.id:
        raise PermissionDenied('You are not assigned to this project.')
    if user.is_landowner:
        landowner = get_landowner_profile(user)
        if not landowner or not project.land_parcels.filter(landowner=landowner).exists():
            raise PermissionDenied('You can only view projects linked to your land parcels.')

    parcels = project.land_parcels.select_related('landowner')
    if user.is_landowner:
        parcels = parcels.filter(landowner=get_landowner_profile(user))

    history = StatusHistory.objects.filter(
        entity_type=StatusHistory.EntityType.PROJECT,
        entity_id=project.pk,
    ).select_related('updated_by')

    progress_form = None
    if user.is_super_admin or (user.is_officer and project.assigned_officer_id == user.id):
        progress_form = ProjectProgressUpdateForm(instance=project)

    return render(
        request,
        'projects/project_detail.html',
        {
            'project': project,
            'parcels': parcels,
            'history': history,
            'progress_form': progress_form,
        },
    )


@role_required(CustomUser.Role.SUPER_ADMIN)
def project_create(request):
    if request.method == 'POST':
        form = AcquisitionProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.created_by = request.user
            project.save()
            log_status_change(
                entity_type=StatusHistory.EntityType.PROJECT,
                entity_id=project.pk,
                reference_code=project.project_code,
                previous_status='',
                new_status=project.status,
                updated_by=request.user,
                remarks='Acquisition project created.',
            )
            if project.assigned_officer:
                send_notification(
                    recipient=project.assigned_officer,
                    title='New Project Assigned',
                    message=f'You have been assigned to project {project.project_code}: {project.name}.',
                    notification_type=Notification.NotificationType.ACTION,
                    related_url=reverse('projects:detail', args=[project.pk]),
                )
            messages.success(request, f"Project '{project.project_code}' created successfully.")
            return redirect('projects:detail', pk=project.pk)
    else:
        form = AcquisitionProjectForm()

    return render(
        request,
        'projects/project_form.html',
        {'form': form, 'page_title': 'Create Land Acquisition Project'},
    )


@role_required(CustomUser.Role.SUPER_ADMIN)
def project_edit(request, pk):
    project = get_object_or_404(AcquisitionProject, pk=pk)
    old_status = project.status
    old_officer_id = project.assigned_officer_id

    if request.method == 'POST':
        form = AcquisitionProjectForm(request.POST, instance=project)
        if form.is_valid():
            updated_project = form.save()
            if old_status != updated_project.status:
                log_status_change(
                    entity_type=StatusHistory.EntityType.PROJECT,
                    entity_id=updated_project.pk,
                    reference_code=updated_project.project_code,
                    previous_status=old_status,
                    new_status=updated_project.status,
                    updated_by=request.user,
                    remarks='Updated via project management form.',
                )
            if updated_project.assigned_officer and updated_project.assigned_officer_id != old_officer_id:
                send_notification(
                    recipient=updated_project.assigned_officer,
                    title='Project Assignment Updated',
                    message=f'Project {updated_project.project_code} ({updated_project.name}) is now assigned to you.',
                    notification_type=Notification.NotificationType.ACTION,
                    related_url=reverse('projects:detail', args=[updated_project.pk]),
                )
            messages.success(request, f"Project '{updated_project.project_code}' updated.")
            return redirect('projects:detail', pk=updated_project.pk)
    else:
        form = AcquisitionProjectForm(instance=project)

    return render(
        request,
        'projects/project_form.html',
        {'form': form, 'project': project, 'page_title': f'Edit Project: {project.project_code}'},
    )


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER)
def project_update_progress(request, pk):
    project = get_object_or_404(AcquisitionProject, pk=pk)
    if request.user.is_officer and project.assigned_officer_id != request.user.id:
        raise PermissionDenied('You can only update progress on projects assigned to you.')

    if request.method == 'POST':
        old_status = project.status
        form = ProjectProgressUpdateForm(request.POST, instance=project)
        if form.is_valid():
            updated = form.save()
            remarks = form.cleaned_data.get('remarks') or f"Progress updated to {updated.progress_percentage}%."
            log_status_change(
                entity_type=StatusHistory.EntityType.PROJECT,
                entity_id=updated.pk,
                reference_code=updated.project_code,
                previous_status=old_status,
                new_status=updated.status,
                updated_by=request.user,
                remarks=remarks,
            )
            messages.success(request, f"Progress for '{updated.project_code}' updated.")
        else:
            messages.error(request, 'Invalid progress update values provided.')
    return redirect('projects:detail', pk=project.pk)


@role_required(CustomUser.Role.SUPER_ADMIN)
def project_delete(request, pk):
    project = get_object_or_404(AcquisitionProject, pk=pk)
    if request.method == 'POST':
        if project.land_parcels.exists():
            messages.error(
                request,
                'Cannot delete project while land parcels are linked to it. Reassign or remove parcels first.',
            )
            return redirect('projects:detail', pk=project.pk)
        code = project.project_code
        project.delete()
        messages.success(request, f"Project '{code}' has been deleted.")
        return redirect('projects:list')

    return render(request, 'projects/project_confirm_delete.html', {'project': project})
