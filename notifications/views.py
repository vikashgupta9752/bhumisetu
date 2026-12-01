from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import CustomUser
from projects.models import AcquisitionProject
from .models import Notification, StatusHistory


@login_required
def notification_list(request):
    notifications = Notification.objects.filter(recipient=request.user)
    return render(
        request,
        'notifications/notification_list.html',
        {'notifications': notifications},
    )


@login_required
def mark_notification_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if not notif.is_read:
        notif.is_read = True
        notif.save(update_fields=['is_read'])
    if notif.related_url and url_has_allowed_host_and_scheme(notif.related_url, allowed_hosts={request.get_host()}):
        return redirect(notif.related_url)
    return redirect('notifications:list')


@login_required
@require_POST
def mark_all_read(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    messages.success(request, 'All notifications marked as read.')
    return redirect('notifications:list')


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER, CustomUser.Role.DECISION_MAKER)
def status_history_list(request):
    entity_type = request.GET.get('entity_type', '').strip()
    query = request.GET.get('q', '').strip()

    histories = StatusHistory.objects.select_related('updated_by')
    if request.user.is_officer:
        assigned_project_ids = AcquisitionProject.objects.filter(assigned_officer=request.user).values_list('id', flat=True)
        histories = histories.filter(
            Q(updated_by=request.user)
            | Q(entity_type=StatusHistory.EntityType.PROJECT, entity_id__in=assigned_project_ids)
        )
    if entity_type:
        histories = histories.filter(entity_type=entity_type)
    if query:
        histories = histories.filter(
            Q(reference_code__icontains=query)
            | Q(remarks__icontains=query)
            | Q(new_status__icontains=query)
        )

    return render(
        request,
        'notifications/status_history_list.html',
        {
            'histories': histories[:200],
            'entity_choices': StatusHistory.EntityType.choices,
            'selected_entity': entity_type,
            'query': query,
        },
    )
