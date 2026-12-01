from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.decorators import get_landowner_profile, role_required
from accounts.models import CustomUser
from notifications.models import Notification, StatusHistory
from notifications.services import log_status_change, send_notification
from .forms import LandownerForm, LandParcelForm
from .models import Landowner, LandParcel


def _scoped_parcels_for_user(user):
    qs = LandParcel.objects.select_related('landowner', 'project', 'project__assigned_officer')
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
def parcel_list(request):
    query = request.GET.get('q', '').strip()
    district = request.GET.get('district', '').strip()
    village = request.GET.get('village', '').strip()
    status = request.GET.get('status', '').strip()

    parcels = _scoped_parcels_for_user(request.user)
    districts = parcels.values_list('district', flat=True).distinct().order_by('district')
    villages = parcels.values_list('village', flat=True).distinct().order_by('village')

    if query:
        parcels = parcels.filter(
            Q(survey_number__icontains=query)
            | Q(khasra_number__icontains=query)
            | Q(landowner__full_name__icontains=query)
            | Q(project__project_code__icontains=query)
        )
    if district:
        parcels = parcels.filter(district__iexact=district)
    if village:
        parcels = parcels.filter(village__iexact=village)
    if status:
        parcels = parcels.filter(acquisition_status=status)

    return render(
        request,
        'land_records/parcel_list.html',
        {
            'parcels': parcels,
            'districts': districts,
            'villages': villages,
            'status_choices': LandParcel.AcquisitionStatus.choices,
            'query': query,
            'selected_district': district,
            'selected_village': village,
            'selected_status': status,
        },
    )


@login_required
def parcel_detail(request, pk):
    parcel = get_object_or_404(
        LandParcel.objects.select_related('landowner', 'project', 'project__department'),
        pk=pk,
    )
    user = request.user
    if user.is_officer and parcel.project.assigned_officer_id != user.id:
        raise PermissionDenied('You are not authorized to view parcels outside your assigned projects.')
    if user.is_landowner:
        landowner = get_landowner_profile(user)
        if not landowner or parcel.landowner_id != landowner.id:
            raise PermissionDenied('You can only view your own land parcels.')

    history = StatusHistory.objects.filter(
        entity_type=StatusHistory.EntityType.LAND_PARCEL,
        entity_id=parcel.pk,
    ).select_related('updated_by')

    return render(
        request,
        'land_records/parcel_detail.html',
        {
            'parcel': parcel,
            'history': history,
            'compensation': getattr(parcel, 'compensation', None),
            'applications': parcel.applications.all(),
        },
    )


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER)
def parcel_create(request):
    if request.method == 'POST':
        form = LandParcelForm(request.POST, user=request.user)
        if form.is_valid():
            parcel = form.save()
            log_status_change(
                entity_type=StatusHistory.EntityType.LAND_PARCEL,
                entity_id=parcel.pk,
                reference_code=f"{parcel.survey_number}/{parcel.khasra_number}",
                previous_status='',
                new_status=parcel.acquisition_status,
                updated_by=request.user,
                remarks='Land parcel registered in system.',
            )
            if parcel.landowner.user:
                send_notification(
                    recipient=parcel.landowner.user,
                    title='Land Parcel Registered',
                    message=f'Parcel Survey {parcel.survey_number} (Village {parcel.village}) has been linked to project {parcel.project.project_code}.',
                    notification_type=Notification.NotificationType.INFO,
                    related_url=reverse('land_records:parcel_detail', args=[parcel.pk]),
                )
            messages.success(request, f"Land parcel Survey {parcel.survey_number} added successfully.")
            return redirect('land_records:parcel_detail', pk=parcel.pk)
    else:
        form = LandParcelForm(user=request.user)

    return render(
        request,
        'land_records/parcel_form.html',
        {'form': form, 'page_title': 'Add Land Parcel'},
    )


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER)
def parcel_edit(request, pk):
    parcel = get_object_or_404(LandParcel, pk=pk)
    if request.user.is_officer and parcel.project.assigned_officer_id != request.user.id:
        raise PermissionDenied('You can only edit land parcels in your assigned projects.')

    old_status = parcel.acquisition_status
    if request.method == 'POST':
        form = LandParcelForm(request.POST, instance=parcel, user=request.user)
        if form.is_valid():
            updated = form.save()
            if old_status != updated.acquisition_status:
                log_status_change(
                    entity_type=StatusHistory.EntityType.LAND_PARCEL,
                    entity_id=updated.pk,
                    reference_code=f"{updated.survey_number}/{updated.khasra_number}",
                    previous_status=old_status,
                    new_status=updated.acquisition_status,
                    updated_by=request.user,
                    remarks='Parcel acquisition status updated.',
                )
                if updated.landowner.user:
                    send_notification(
                        recipient=updated.landowner.user,
                        title='Land Parcel Status Updated',
                        message=f'Survey {updated.survey_number} status changed to {updated.get_acquisition_status_display()}.',
                        notification_type=Notification.NotificationType.INFO,
                        related_url=reverse('land_records:parcel_detail', args=[updated.pk]),
                    )
            messages.success(request, f"Land parcel Survey {updated.survey_number} updated.")
            return redirect('land_records:parcel_detail', pk=updated.pk)
    else:
        form = LandParcelForm(instance=parcel, user=request.user)

    return render(
        request,
        'land_records/parcel_form.html',
        {'form': form, 'parcel': parcel, 'page_title': f'Edit Parcel: Survey {parcel.survey_number}'},
    )


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER)
def parcel_delete(request, pk):
    parcel = get_object_or_404(LandParcel, pk=pk)
    if request.user.is_officer and parcel.project.assigned_officer_id != request.user.id:
        raise PermissionDenied('You can only delete parcels in your assigned projects.')

    if request.method == 'POST':
        if hasattr(parcel, 'compensation'):
            messages.error(request, 'Cannot delete parcel while a compensation record exists for it.')
            return redirect('land_records:parcel_detail', pk=parcel.pk)
        survey_no = parcel.survey_number
        parcel.delete()
        messages.success(request, f"Land parcel Survey {survey_no} deleted.")
        return redirect('land_records:parcel_list')

    return render(request, 'land_records/parcel_confirm_delete.html', {'parcel': parcel})


@login_required
def landowner_list(request):
    user = request.user
    query = request.GET.get('q', '').strip()
    district = request.GET.get('district', '').strip()

    if user.is_landowner:
        landowner = get_landowner_profile(user)
        if landowner:
            return redirect('land_records:landowner_detail', pk=landowner.pk)
        landowners = Landowner.objects.none()
    elif user.is_officer:
        landowners = Landowner.objects.filter(
            land_parcels__project__assigned_officer=user
        ).distinct().annotate(parcel_count=Count('land_parcels', distinct=True))
    else:
        landowners = Landowner.objects.annotate(parcel_count=Count('land_parcels', distinct=True))

    districts = landowners.values_list('district', flat=True).distinct().order_by('district')
    if query:
        landowners = landowners.filter(
            Q(full_name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone_number__icontains=query)
            | Q(district__icontains=query)
        )
    if district:
        landowners = landowners.filter(district__iexact=district)

    return render(
        request,
        'land_records/landowner_list.html',
        {
            'landowners': landowners,
            'districts': districts,
            'query': query,
            'selected_district': district,
        },
    )


@login_required
def landowner_detail(request, pk):
    landowner = get_object_or_404(Landowner, pk=pk)
    user = request.user
    if user.is_landowner:
        own_profile = get_landowner_profile(user)
        if not own_profile or landowner.pk != own_profile.pk:
            raise PermissionDenied('You are only permitted to view your own landowner record.')
    elif user.is_officer:
        has_assigned_parcel = landowner.land_parcels.filter(project__assigned_officer=user).exists()
        if not has_assigned_parcel:
            # Allow officer to view landowner if no parcels yet or assigned
            if landowner.land_parcels.exists():
                raise PermissionDenied('This landowner does not belong to any of your assigned projects.')

    parcels = landowner.land_parcels.select_related('project')
    applications = landowner.applications.select_related('project', 'land_parcel')
    compensations = landowner.compensations.select_related('project', 'land_parcel')
    grievances = landowner.grievances.select_related('project')

    return render(
        request,
        'land_records/landowner_detail.html',
        {
            'landowner': landowner,
            'parcels': parcels,
            'applications': applications,
            'compensations': compensations,
            'grievances': grievances,
        },
    )


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER)
def landowner_create(request):
    if request.method == 'POST':
        form = LandownerForm(request.POST)
        if form.is_valid():
            owner = form.save()
            messages.success(request, f"Landowner '{owner.full_name}' added successfully.")
            return redirect('land_records:landowner_detail', pk=owner.pk)
    else:
        form = LandownerForm()

    return render(
        request,
        'land_records/landowner_form.html',
        {'form': form, 'page_title': 'Register Landowner Record'},
    )


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER)
def landowner_edit(request, pk):
    landowner = get_object_or_404(Landowner, pk=pk)
    if request.method == 'POST':
        form = LandownerForm(request.POST, instance=landowner)
        if form.is_valid():
            form.save()
            messages.success(request, f"Landowner '{landowner.full_name}' updated.")
            return redirect('land_records:landowner_detail', pk=landowner.pk)
    else:
        form = LandownerForm(instance=landowner)

    return render(
        request,
        'land_records/landowner_form.html',
        {'form': form, 'landowner': landowner, 'page_title': f'Edit Landowner: {landowner.full_name}'},
    )


@role_required(CustomUser.Role.SUPER_ADMIN)
def landowner_delete(request, pk):
    landowner = get_object_or_404(Landowner, pk=pk)
    if request.method == 'POST':
        if landowner.land_parcels.exists():
            messages.error(request, 'Cannot delete landowner while land parcels are linked to them.')
            return redirect('land_records:landowner_detail', pk=landowner.pk)
        name = landowner.full_name
        landowner.delete()
        messages.success(request, f"Landowner '{name}' deleted.")
        return redirect('land_records:landowner_list')

    return render(request, 'land_records/landowner_confirm_delete.html', {'landowner': landowner})
