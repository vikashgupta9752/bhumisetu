import csv
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import render

from accounts.decorators import get_landowner_profile, role_required
from accounts.models import CustomUser
from applications.models import AcquisitionApplication
from compensation.models import Compensation
from grievances.models import Grievance
from land_records.models import Landowner, LandParcel
from notifications.models import StatusHistory
from projects.models import AcquisitionProject


def _get_role_querysets(user):
    """Return scoped querysets respecting role-based data isolation."""
    projects = AcquisitionProject.objects.select_related('department', 'assigned_officer')
    parcels = LandParcel.objects.select_related('landowner', 'project')
    landowners = Landowner.objects.all()
    applications = AcquisitionApplication.objects.select_related('landowner', 'land_parcel', 'project')
    compensations = Compensation.objects.select_related('landowner', 'land_parcel', 'project')
    grievances = Grievance.objects.select_related('landowner', 'project')

    if user.is_super_admin or user.is_decision_maker:
        return {
            'projects': projects,
            'parcels': parcels,
            'landowners': landowners,
            'applications': applications,
            'compensations': compensations,
            'grievances': grievances,
        }

    if user.is_officer:
        projects = projects.filter(assigned_officer=user)
        parcels = parcels.filter(project__assigned_officer=user)
        landowners = landowners.filter(land_parcels__project__assigned_officer=user).distinct()
        applications = applications.filter(project__assigned_officer=user)
        compensations = compensations.filter(project__assigned_officer=user)
        grievances = grievances.filter(project__assigned_officer=user)
    elif user.is_landowner:
        landowner = get_landowner_profile(user)
        if not landowner:
            return {
                'projects': projects.none(),
                'parcels': parcels.none(),
                'landowners': landowners.none(),
                'applications': applications.none(),
                'compensations': compensations.none(),
                'grievances': grievances.none(),
            }
        parcels = parcels.filter(landowner=landowner)
        projects = projects.filter(land_parcels__landowner=landowner).distinct()
        landowners = landowners.filter(pk=landowner.pk)
        applications = applications.filter(landowner=landowner)
        compensations = compensations.filter(landowner=landowner)
        grievances = grievances.filter(landowner=landowner)

    return {
        'projects': projects,
        'parcels': parcels,
        'landowners': landowners,
        'applications': applications,
        'compensations': compensations,
        'grievances': grievances,
    }


@login_required
def dashboard_home(request):
    qs = _get_role_querysets(request.user)
    projects = qs['projects']
    parcels = qs['parcels']
    landowners = qs['landowners']
    applications = qs['applications']
    compensations = qs['compensations']
    grievances = qs['grievances']

    pending_app_statuses = [
        AcquisitionApplication.Status.SUBMITTED,
        AcquisitionApplication.Status.UNDER_REVIEW,
        AcquisitionApplication.Status.ADDITIONAL_DOCS_REQUIRED,
    ]

    comp_agg = compensations.aggregate(
        total=Sum('calculated_amount'),
        paid=Sum('calculated_amount', filter=Q(payment_status=Compensation.PaymentStatus.PAID)),
        pending=Sum('calculated_amount', filter=~Q(payment_status=Compensation.PaymentStatus.PAID)),
    )

    comp_total = comp_agg['total'] or Decimal('0.00')
    comp_paid = comp_agg['paid'] or Decimal('0.00')
    comp_pending = comp_agg['pending'] or Decimal('0.00')
    paid_percentage = round((comp_paid / comp_total) * 100) if comp_total > 0 else 0

    stats = {
        'total_projects': projects.count(),
        'total_parcels': parcels.count(),
        'total_landowners': landowners.count(),
        'total_area_acres': parcels.aggregate(total=Sum('land_area'))['total'] or Decimal('0.00'),
        'applications_received': applications.count(),
        'applications_pending': applications.filter(status__in=pending_app_statuses).count(),
        'applications_approved': applications.filter(status=AcquisitionApplication.Status.APPROVED).count(),
        'compensation_total': comp_total,
        'compensation_paid': comp_paid,
        'compensation_pending': comp_pending,
        'paid_percentage': paid_percentage,
        'open_grievances': grievances.exclude(status__in=[Grievance.Status.RESOLVED, Grievance.Status.REJECTED]).count(),
    }

    # Chart 1: Acquisition projects by status
    status_display_map = dict(AcquisitionProject.Status.choices)
    project_status_rows = projects.values('status').annotate(count=Count('id')).order_by('status')
    project_status_chart = {
        'labels': [status_display_map.get(row['status'], row['status']) for row in project_status_rows],
        'data': [row['count'] for row in project_status_rows],
    }

    # Chart 2: District-wise land acquisition
    district_rows = (
        parcels.values('district')
        .annotate(parcel_count=Count('id'), total_area=Sum('land_area'))
        .order_by('-parcel_count')[:10]
    )
    district_chart = {
        'labels': [row['district'] for row in district_rows],
        'parcel_counts': [row['parcel_count'] for row in district_rows],
        'areas': [float(row['total_area'] or 0) for row in district_rows],
    }

    # Chart 3: Compensation distribution by payment status
    comp_status_map = dict(Compensation.PaymentStatus.choices)
    comp_rows = compensations.values('payment_status').annotate(amount=Sum('calculated_amount')).order_by('payment_status')
    comp_chart = {
        'labels': [comp_status_map.get(row['payment_status'], row['payment_status']) for row in comp_rows],
        'amounts': [float(row['amount'] or 0) for row in comp_rows],
    }

    # Chart 4: Monthly application trends
    monthly_rows = (
        applications.annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )
    monthly_chart = {
        'labels': [row['month'].strftime('%b %Y') if row['month'] else 'N/A' for row in monthly_rows],
        'counts': [row['count'] for row in monthly_rows],
    }

    # Chart 5: Acquisition completion progress per project
    progress_projects = projects.order_by('-progress_percentage', 'project_code')[:8]
    progress_chart = {
        'labels': [p.project_code for p in progress_projects],
        'progress': [p.progress_percentage for p in progress_projects],
    }

    # District-wise summary table for Decision Maker & Super Admin
    district_summary = (
        parcels.values('district')
        .annotate(
            parcel_count=Count('id', distinct=True),
            acquired_count=Count('id', filter=Q(acquisition_status=LandParcel.AcquisitionStatus.ACQUIRED), distinct=True),
            total_area=Sum('land_area'),
            total_market_value=Sum('estimated_market_value'),
        )
        .order_by('district')
    )

    recent_projects = projects[:5]
    pending_applications = applications.filter(status__in=pending_app_statuses)[:5]
    recent_grievances = grievances[:5]
    if request.user.is_super_admin or request.user.is_decision_maker:
        recent_history = StatusHistory.objects.select_related('updated_by')[:8]
    elif request.user.is_officer:
        recent_history = StatusHistory.objects.filter(
            Q(updated_by=request.user)
            | Q(entity_type=StatusHistory.EntityType.PROJECT, entity_id__in=projects.values_list('id', flat=True))
        ).select_related('updated_by')[:8]
    else:
        recent_history = StatusHistory.objects.filter(
            Q(entity_type=StatusHistory.EntityType.APPLICATION, entity_id__in=applications.values_list('id', flat=True))
            | Q(entity_type=StatusHistory.EntityType.COMPENSATION, entity_id__in=compensations.values_list('id', flat=True))
            | Q(entity_type=StatusHistory.EntityType.GRIEVANCE, entity_id__in=grievances.values_list('id', flat=True))
        ).select_related('updated_by')[:8]

    return render(
        request,
        'dashboard/home.html',
        {
            'stats': stats,
            'chart_data': {
                'project_status': project_status_chart,
                'district': district_chart,
                'compensation': comp_chart,
                'monthly_apps': monthly_chart,
                'progress': progress_chart,
            },
            'district_summary': district_summary,
            'recent_projects': recent_projects,
            'pending_applications': pending_applications,
            'recent_grievances': recent_grievances,
            'recent_history': recent_history,
        },
    )


def _apply_report_filters(request, qs_dict):
    district = request.GET.get('district', '').strip()
    project_id = request.GET.get('project', '').strip()
    acq_status = request.GET.get('acq_status', '').strip()
    app_status = request.GET.get('app_status', '').strip()
    comp_status = request.GET.get('comp_status', '').strip()
    start_date = request.GET.get('start_date', '').strip()
    end_date = request.GET.get('end_date', '').strip()

    projects = qs_dict['projects']
    parcels = qs_dict['parcels']
    applications = qs_dict['applications']
    compensations = qs_dict['compensations']
    grievances = qs_dict['grievances']

    if district:
        projects = projects.filter(district__iexact=district)
        parcels = parcels.filter(district__iexact=district)
        applications = applications.filter(land_parcel__district__iexact=district)
        compensations = compensations.filter(land_parcel__district__iexact=district)
        grievances = grievances.filter(project__district__iexact=district)

    if project_id:
        projects = projects.filter(pk=project_id)
        parcels = parcels.filter(project_id=project_id)
        applications = applications.filter(project_id=project_id)
        compensations = compensations.filter(project_id=project_id)
        grievances = grievances.filter(project_id=project_id)

    if acq_status:
        parcels = parcels.filter(acquisition_status=acq_status)
    if app_status:
        applications = applications.filter(status=app_status)
    if comp_status:
        compensations = compensations.filter(payment_status=comp_status)

    if start_date:
        projects = projects.filter(start_date__gte=start_date)
        applications = applications.filter(created_at__date__gte=start_date)
        compensations = compensations.filter(created_at__date__gte=start_date)
        grievances = grievances.filter(submission_date__date__gte=start_date)
    if end_date:
        projects = projects.filter(start_date__lte=end_date)
        applications = applications.filter(created_at__date__lte=end_date)
        compensations = compensations.filter(created_at__date__lte=end_date)
        grievances = grievances.filter(submission_date__date__lte=end_date)

    return {
        'projects': projects,
        'parcels': parcels,
        'applications': applications,
        'compensations': compensations,
        'grievances': grievances,
    }


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER, CustomUser.Role.DECISION_MAKER)
def reports_view(request):
    base_qs = _get_role_querysets(request.user)
    filtered = _apply_report_filters(request, base_qs)

    districts = base_qs['projects'].values_list('district', flat=True).distinct().order_by('district')
    all_projects = base_qs['projects'].order_by('project_code')

    land_stats = filtered['parcels'].values('district').annotate(
        total_parcels=Count('id'),
        acquired_parcels=Count('id', filter=Q(acquisition_status=LandParcel.AcquisitionStatus.ACQUIRED)),
        total_area=Sum('land_area'),
        total_value=Sum('estimated_market_value'),
    ).order_by('district')

    comp_summary = filtered['compensations'].aggregate(
        total_records=Count('id'),
        total_amount=Sum('calculated_amount'),
        paid_amount=Sum('calculated_amount', filter=Q(payment_status=Compensation.PaymentStatus.PAID)),
        pending_amount=Sum('calculated_amount', filter=~Q(payment_status=Compensation.PaymentStatus.PAID)),
    )

    pending_apps = filtered['applications'].filter(
        status__in=[
            AcquisitionApplication.Status.SUBMITTED,
            AcquisitionApplication.Status.UNDER_REVIEW,
            AcquisitionApplication.Status.ADDITIONAL_DOCS_REQUIRED,
        ]
    )

    grievance_summary = filtered['grievances'].values('status').annotate(count=Count('id')).order_by('status')

    return render(
        request,
        'dashboard/reports.html',
        {
            'projects_report': filtered['projects'],
            'land_stats': land_stats,
            'comp_summary': comp_summary,
            'compensations_report': filtered['compensations'],
            'pending_apps': pending_apps,
            'grievances_report': filtered['grievances'],
            'grievance_summary': grievance_summary,
            'districts': districts,
            'all_projects': all_projects,
            'acq_statuses': LandParcel.AcquisitionStatus.choices,
            'app_statuses': AcquisitionApplication.Status.choices,
            'comp_statuses': Compensation.PaymentStatus.choices,
            'filters': request.GET,
        },
    )


@role_required(CustomUser.Role.SUPER_ADMIN, CustomUser.Role.OFFICER, CustomUser.Role.DECISION_MAKER)
def export_report_csv(request, report_type):
    base_qs = _get_role_querysets(request.user)
    filtered = _apply_report_filters(request, base_qs)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="bhoomisetu_{report_type}_report.csv"'
    writer = csv.writer(response)

    if report_type == 'projects':
        writer.writerow(['Project Code', 'Name', 'Department', 'District', 'State', 'Status', 'Progress %', 'Start Date', 'Expected Completion'])
        for p in filtered['projects']:
            writer.writerow([
                p.project_code,
                p.name,
                p.department.name,
                p.district,
                p.state,
                p.get_status_display(),
                p.progress_percentage,
                p.start_date,
                p.expected_completion_date,
            ])
    elif report_type == 'parcels':
        writer.writerow(['Survey No', 'Khasra No', 'Project', 'Landowner', 'District', 'Village', 'Area (Acres)', 'Land Type', 'Market Value (INR)', 'Acquisition Status'])
        for parcel in filtered['parcels']:
            writer.writerow([
                parcel.survey_number,
                parcel.khasra_number,
                parcel.project.project_code,
                parcel.landowner.full_name,
                parcel.district,
                parcel.village,
                parcel.land_area,
                parcel.get_land_type_display(),
                parcel.estimated_market_value,
                parcel.get_acquisition_status_display(),
            ])
    elif report_type == 'compensation':
        writer.writerow(['Compensation ID', 'Project', 'Survey No', 'Landowner', 'Area (Acres)', 'Market Value (INR)', 'Calculated Amount (INR)', 'Payment Status', 'Payment Reference', 'Payment Date'])
        for c in filtered['compensations']:
            writer.writerow([
                c.compensation_id,
                c.project.project_code,
                c.land_parcel.survey_number,
                c.landowner.full_name,
                c.land_area,
                c.market_value,
                c.calculated_amount,
                c.get_payment_status_display(),
                c.payment_reference,
                c.payment_date or '',
            ])
    elif report_type == 'applications':
        writer.writerow(['Application No', 'Type', 'Subject', 'Project', 'Survey No', 'Landowner', 'Status', 'Submitted On'])
        for a in filtered['applications']:
            writer.writerow([
                a.application_number,
                a.get_application_type_display(),
                a.subject,
                a.project.project_code,
                a.land_parcel.survey_number,
                a.landowner.full_name,
                a.get_status_display(),
                a.created_at.strftime('%Y-%m-%d'),
            ])
    elif report_type == 'grievances':
        writer.writerow(['Grievance ID', 'Project', 'Landowner', 'Subject', 'Status', 'Officer Remarks', 'Submitted On'])
        for g in filtered['grievances']:
            writer.writerow([
                g.grievance_id,
                g.project.project_code,
                g.landowner.full_name,
                g.subject,
                g.get_status_display(),
                g.officer_remarks,
                g.submission_date.strftime('%Y-%m-%d'),
            ])
    else:
        writer.writerow(['Error', 'Unknown report type'])

    return response
