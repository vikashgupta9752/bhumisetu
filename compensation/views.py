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
from .forms import CompensationCreateForm, CompensationUpdateForm
from .models import Compensation


def _scoped_compensations_for_user(user):
    qs = Compensation.objects.select_related('land_parcel', 'landowner', 'project', 'processed_by')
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
def compensation_list(request):
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    view_tab = request.GET.get('tab', 'all').strip()

    base_qs = _scoped_compensations_for_user(request.user)
    summary = base_qs.aggregate(
        total_amount=Sum('calculated_amount'),
        paid_amount=Sum('calculated_amount', filter=Q(payment_status=Compensation.PaymentStatus.PAID)),
        pending_amount=Sum('calculated_amount', filter=~Q(payment_status=Compensation.PaymentStatus.PAID)),
        total_count=Count('id'),
        paid_count=Count('id', filter=Q(payment_status=Compensation.PaymentStatus.PAID)),
        pending_count=Count('id', filter=~Q(payment_status=Compensation.PaymentStatus.PAID)),
    )

    records = base_qs
    if view_tab == 'pending':
        records = records.exclude(payment_status=Compensation.PaymentStatus.PAID)
    elif view_tab == 'paid':
        records = records.filter(payment_status=Compensation.PaymentStatus.PAID)

    if query:
        records = records.filter(
            Q(compensation_id__icontains=query)
            | Q(payment_reference__icontains=query)
            | Q(landowner__full_name__icontains=query)
            | Q(land_parcel__survey_number__icontains=query)
            | Q(project__project_code__icontains=query)
        )
    if status_filter:
        records = records.filter(payment_status=status_filter)

    return render(
        request,
        'compensation/compensation_list.html',
        {
            'compensations': records,
            'summary': summary,
            'status_choices': Compensation.PaymentStatus.choices,
            'query': query,
            'selected_status': status_filter,
            'view_tab': view_tab,
        },
    )


@login_required
def compensation_detail(request, pk):
    comp = get_object_or_404(
        Compensation.objects.select_related('land_parcel', 'landowner', 'project', 'processed_by'),
        pk=pk,
    )
    user = request.user
    if user.is_landowner:
        landowner = get_landowner_profile(user)
        if not landowner or comp.landowner_id != landowner.id:
            raise PermissionDenied('You can only view your own compensation records.')
    elif user.is_officer and comp.project.assigned_officer_id != user.id:
        raise PermissionDenied('You can only view compensation records for your assigned projects.')

    history = StatusHistory.objects.filter(
        entity_type=StatusHistory.EntityType.COMPENSATION,
        entity_id=comp.pk,
    ).select_related('updated_by')

    return render(
        request,
        'compensation/compensation_detail.html',
        {'comp': comp, 'history': history},
    )


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER)
def compensation_create(request):
    if request.method == 'POST':
        form = CompensationCreateForm(request.POST, user=request.user)
        if form.is_valid():
            comp = form.save(commit=False)
            comp.processed_by = request.user
            comp.save()
            log_status_change(
                entity_type=StatusHistory.EntityType.COMPENSATION,
                entity_id=comp.pk,
                reference_code=comp.compensation_id,
                previous_status='',
                new_status=comp.payment_status,
                updated_by=request.user,
                remarks=f'Compensation record calculated at ₹{comp.calculated_amount} (Academic Demo Formula).',
            )
            if comp.landowner.user:
                send_notification(
                    recipient=comp.landowner.user,
                    title=f'Compensation Record Generated ({comp.compensation_id})',
                    message=f'Calculated demonstration compensation for Survey {comp.land_parcel.survey_number}: ₹{comp.calculated_amount}.',
                    notification_type=Notification.NotificationType.INFO,
                    related_url=reverse('compensation:detail', args=[comp.pk]),
                )
            messages.success(request, f"Compensation {comp.compensation_id} created (₹{comp.calculated_amount}).")
            return redirect('compensation:detail', pk=comp.pk)
    else:
        form = CompensationCreateForm(user=request.user)

    return render(
        request,
        'compensation/compensation_form.html',
        {'form': form, 'page_title': 'Calculate & Record Compensation'},
    )


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER)
def compensation_update(request, pk):
    comp = get_object_or_404(Compensation, pk=pk)
    if request.user.is_officer and comp.project.assigned_officer_id != request.user.id:
        raise PermissionDenied('You can only update compensation for your assigned projects.')

    old_status = comp.payment_status
    if request.method == 'POST':
        form = CompensationUpdateForm(request.POST, instance=comp)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.processed_by = request.user
            updated.save()
            if old_status != updated.payment_status:
                log_status_change(
                    entity_type=StatusHistory.EntityType.COMPENSATION,
                    entity_id=updated.pk,
                    reference_code=updated.compensation_id,
                    previous_status=old_status,
                    new_status=updated.payment_status,
                    updated_by=request.user,
                    remarks=updated.remarks or f'Payment status updated to {updated.get_payment_status_display()}.',
                )
                if updated.landowner.user:
                    notif_type = (
                        Notification.NotificationType.SUCCESS
                        if updated.payment_status == Compensation.PaymentStatus.PAID
                        else Notification.NotificationType.INFO
                    )
                    send_notification(
                        recipient=updated.landowner.user,
                        title=f'Compensation {updated.compensation_id} Updated',
                        message=f'Payment status is now {updated.get_payment_status_display()}.',
                        notification_type=notif_type,
                        related_url=reverse('compensation:detail', args=[updated.pk]),
                    )
            messages.success(request, f"Compensation {updated.compensation_id} updated.")
            return redirect('compensation:detail', pk=updated.pk)
    else:
        form = CompensationUpdateForm(instance=comp)

    return render(
        request,
        'compensation/compensation_form.html',
        {'form': form, 'comp': comp, 'page_title': f'Update Compensation: {comp.compensation_id}'},
    )
