from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser, Department
from applications.models import AcquisitionApplication
from compensation.models import Compensation
from grievances.models import Grievance
from land_records.models import Landowner, LandParcel
from notifications.models import Notification, StatusHistory
from projects.models import AcquisitionProject


class Command(BaseCommand):
    help = 'Populate BhoomiSetu with idempotent fictional academic demonstration data.'

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('Loading BhoomiSetu academic demonstration data...')

        # 1. Departments
        dept_highway, _ = Department.objects.get_or_create(
            code='DEMO-NHW',
            defaults={
                'name': 'National Highway Corridor Cell (Demo)',
                'ministry_or_sector': 'Road Transport & Highways',
                'head_of_department': 'Dr. Arvind Mehta (Fictional)',
                'contact_email': 'nhw.demo@bhoomisetu.edu.example',
                'description': 'Fictional demonstration department handling expressway corridor land acquisition.',
            },
        )
        dept_water, _ = Department.objects.get_or_create(
            code='DEMO-IWR',
            defaults={
                'name': 'Irrigation & Canal Development Authority (Demo)',
                'ministry_or_sector': 'Water Resources',
                'head_of_department': 'Smt. Kavita Joshi (Fictional)',
                'contact_email': 'iwr.demo@bhoomisetu.edu.example',
                'description': 'Fictional demonstration department managing reservoir and canal projects.',
            },
        )
        dept_metro, _ = Department.objects.get_or_create(
            code='DEMO-UMR',
            defaults={
                'name': 'Urban Metro Rail Corporation (Demo)',
                'ministry_or_sector': 'Urban Infrastructure',
                'head_of_department': 'Shri Vikram Nair (Fictional)',
                'contact_email': 'umr.demo@bhoomisetu.edu.example',
                'description': 'Fictional demonstration department overseeing suburban metro transit depots.',
            },
        )

        # 2. Users for all 4 roles
        admin_user, created = CustomUser.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'System',
                'last_name': 'Administrator',
                'email': 'admin.demo@bhoomisetu.edu.example',
                'role': CustomUser.Role.SUPER_ADMIN,
                'designation': 'Chief Platform Administrator',
                'district': 'New Delhi',
                'phone_number': '9000000001',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('Admin@123')
            admin_user.save()

        officer1, created = CustomUser.objects.get_or_create(
            username='officer_rajesh',
            defaults={
                'first_name': 'Rajesh',
                'last_name': 'Verma',
                'email': 'rajesh.officer@bhoomisetu.edu.example',
                'role': CustomUser.Role.OFFICER,
                'department': dept_highway,
                'designation': 'District Land Acquisition Officer',
                'district': 'Jaipur',
                'phone_number': '9000000002',
            },
        )
        if created:
            officer1.set_password('Officer@123')
            officer1.save()

        officer2, created = CustomUser.objects.get_or_create(
            username='officer_anita',
            defaults={
                'first_name': 'Anita',
                'last_name': 'Deshmukh',
                'email': 'anita.officer@bhoomisetu.edu.example',
                'role': CustomUser.Role.OFFICER,
                'department': dept_water,
                'designation': 'Special Acquisition Officer',
                'district': 'Nagpur',
                'phone_number': '9000000003',
            },
        )
        if created:
            officer2.set_password('Officer@123')
            officer2.save()

        decision_user, created = CustomUser.objects.get_or_create(
            username='decision_maker',
            defaults={
                'first_name': 'Sanjay',
                'last_name': 'Kulkarni',
                'email': 'decision.demo@bhoomisetu.edu.example',
                'role': CustomUser.Role.DECISION_MAKER,
                'designation': 'Director of Monitoring & Policy',
                'district': 'Pune',
                'phone_number': '9000000004',
            },
        )
        if created:
            decision_user.set_password('Decision@123')
            decision_user.save()

        owner_user1, created = CustomUser.objects.get_or_create(
            username='landowner_ramesh',
            defaults={
                'first_name': 'Ramesh',
                'last_name': 'Choudhary',
                'email': 'ramesh.demo@bhoomisetu.edu.example',
                'role': CustomUser.Role.LANDOWNER,
                'designation': 'Registered Landowner',
                'district': 'Jaipur',
                'phone_number': '9000000005',
            },
        )
        if created:
            owner_user1.set_password('Owner@123')
            owner_user1.save()

        owner_user2, created = CustomUser.objects.get_or_create(
            username='landowner_sunita',
            defaults={
                'first_name': 'Sunita',
                'last_name': 'Patil',
                'email': 'sunita.demo@bhoomisetu.edu.example',
                'role': CustomUser.Role.LANDOWNER,
                'designation': 'Registered Landowner',
                'district': 'Nagpur',
                'phone_number': '9000000006',
            },
        )
        if created:
            owner_user2.set_password('Owner@123')
            owner_user2.save()

        # 3. Landowners
        owner1, _ = Landowner.objects.get_or_create(
            email='ramesh.demo@bhoomisetu.edu.example',
            defaults={
                'user': owner_user1,
                'full_name': 'Ramesh Choudhary (Demo)',
                'phone_number': '9000000005',
                'address': 'Plot 14, Sample Gram Panchayat, Jaipur Rural',
                'district': 'Jaipur',
                'state': 'Rajasthan',
            },
        )
        owner2, _ = Landowner.objects.get_or_create(
            email='sunita.demo@bhoomisetu.edu.example',
            defaults={
                'user': owner_user2,
                'full_name': 'Sunita Patil (Demo)',
                'phone_number': '9000000006',
                'address': 'House 22, Demo Ward 4, Hingna',
                'district': 'Nagpur',
                'state': 'Maharashtra',
            },
        )
        owner3, _ = Landowner.objects.get_or_create(
            email='mahesh.demo@bhoomisetu.edu.example',
            defaults={
                'full_name': 'Mahesh Solanki (Demo)',
                'phone_number': '9000000007',
                'address': 'Village Samplepur, Tehsil Mhow',
                'district': 'Indore',
                'state': 'Madhya Pradesh',
            },
        )
        owner4, _ = Landowner.objects.get_or_create(
            email='meera.demo@bhoomisetu.edu.example',
            defaults={
                'full_name': 'Meera Bhosale (Demo)',
                'phone_number': '9000000008',
                'address': 'Sector 7, Fictional Township, Mulshi',
                'district': 'Pune',
                'state': 'Maharashtra',
            },
        )

        # 4. Acquisition Projects
        today = date.today()
        proj1, _ = AcquisitionProject.objects.get_or_create(
            project_code='BS-PRJ-2026-001',
            defaults={
                'name': 'Jaipur Ring Expressway Phase II (Demo)',
                'description': 'Fictional 6-lane bypass corridor designed to decongest freight traffic around Jaipur.',
                'department': dept_highway,
                'district': 'Jaipur',
                'state': 'Rajasthan',
                'location': 'Chaksu – Bassi Corridor',
                'purpose': 'Greenfield Highway Widening & Interchange',
                'start_date': today - timedelta(days=150),
                'expected_completion_date': today + timedelta(days=210),
                'status': AcquisitionProject.Status.COMPENSATION_PROCESSING,
                'progress_percentage': 68,
                'assigned_officer': officer1,
                'created_by': admin_user,
            },
        )
        proj2, _ = AcquisitionProject.objects.get_or_create(
            project_code='BS-PRJ-2026-002',
            defaults={
                'name': 'Vidarbha Feeder Canal Expansion (Demo)',
                'description': 'Fictional minor irrigation canal network for drought-prone agricultural blocks.',
                'department': dept_water,
                'district': 'Nagpur',
                'state': 'Maharashtra',
                'location': 'Hingna – Kalmeshwar Stretch',
                'purpose': 'Irrigation Canal & Check Dam Construction',
                'start_date': today - timedelta(days=120),
                'expected_completion_date': today + timedelta(days=240),
                'status': AcquisitionProject.Status.SURVEY_IN_PROGRESS,
                'progress_percentage': 45,
                'assigned_officer': officer2,
                'created_by': admin_user,
            },
        )
        proj3, _ = AcquisitionProject.objects.get_or_create(
            project_code='BS-PRJ-2026-003',
            defaults={
                'name': 'Indore Logistics Multimodal Hub (Demo)',
                'description': 'Fictional freight terminal and rail siding project.',
                'department': dept_highway,
                'district': 'Indore',
                'state': 'Madhya Pradesh',
                'location': 'Pithampur – Mhow Belt',
                'purpose': 'Multimodal Logistics Park',
                'start_date': today - timedelta(days=90),
                'expected_completion_date': today + timedelta(days=300),
                'status': AcquisitionProject.Status.OBJECTION_REVIEW,
                'progress_percentage': 35,
                'assigned_officer': officer1,
                'created_by': admin_user,
            },
        )
        proj4, _ = AcquisitionProject.objects.get_or_create(
            project_code='BS-PRJ-2026-004',
            defaults={
                'name': 'Pune West Metro Depot Extension (Demo)',
                'description': 'Fictional metro rolling-stock stabling yard and maintenance depot.',
                'department': dept_metro,
                'district': 'Pune',
                'state': 'Maharashtra',
                'location': 'Mulshi Corridor Extension',
                'purpose': 'Public Urban Transit Depot',
                'start_date': today - timedelta(days=260),
                'expected_completion_date': today - timedelta(days=10),
                'status': AcquisitionProject.Status.ACQUISITION_COMPLETED,
                'progress_percentage': 100,
                'assigned_officer': officer2,
                'created_by': admin_user,
            },
        )

        # 5. Land Parcels
        parcel_specs = [
            ('SRV-JPR-101', 'KH-11/1', owner1, proj1, 'Jaipur', 'Bassi', Decimal('2.50'), LandParcel.LandType.AGRICULTURAL, LandParcel.OwnershipStatus.FREEHOLD, Decimal('1850000.00'), LandParcel.AcquisitionStatus.COMPENSATION_PENDING),
            ('SRV-JPR-102', 'KH-11/2', owner1, proj1, 'Jaipur', 'Chaksu', Decimal('1.75'), LandParcel.LandType.AGRICULTURAL, LandParcel.OwnershipStatus.JOINT, Decimal('1240000.00'), LandParcel.AcquisitionStatus.ACQUIRED),
            ('SRV-NGP-201', 'KH-44/A', owner2, proj2, 'Nagpur', 'Hingna', Decimal('3.10'), LandParcel.LandType.AGRICULTURAL, LandParcel.OwnershipStatus.FREEHOLD, Decimal('2100000.00'), LandParcel.AcquisitionStatus.SURVEYED),
            ('SRV-NGP-202', 'KH-45/B', owner2, proj2, 'Nagpur', 'Kalmeshwar', Decimal('0.85'), LandParcel.LandType.RESIDENTIAL, LandParcel.OwnershipStatus.FREEHOLD, Decimal('1600000.00'), LandParcel.AcquisitionStatus.NOTICE_ISSUED),
            ('SRV-IND-301', 'KH-78/1', owner3, proj3, 'Indore', 'Mhowgaon', Decimal('4.20'), LandParcel.LandType.BARREN, LandParcel.OwnershipStatus.FREEHOLD, Decimal('2450000.00'), LandParcel.AcquisitionStatus.UNDER_OBJECTION),
            ('SRV-IND-302', 'KH-79/3', owner3, proj3, 'Indore', 'Rau', Decimal('1.90'), LandParcel.LandType.COMMERCIAL, LandParcel.OwnershipStatus.LEASEHOLD, Decimal('3100000.00'), LandParcel.AcquisitionStatus.VALUED),
            ('SRV-PUN-401', 'KH-90/1', owner4, proj4, 'Pune', 'Hinjewadi West', Decimal('2.00'), LandParcel.LandType.INDUSTRIAL, LandParcel.OwnershipStatus.FREEHOLD, Decimal('4500000.00'), LandParcel.AcquisitionStatus.ACQUIRED),
            ('SRV-PUN-402', 'KH-91/2', owner1, proj4, 'Pune', 'Mulshi', Decimal('1.25'), LandParcel.LandType.AGRICULTURAL, LandParcel.OwnershipStatus.FREEHOLD, Decimal('1950000.00'), LandParcel.AcquisitionStatus.ACQUIRED),
        ]

        parcels = {}
        for srv, khasra, owner, proj, dist, vil, area, ltype, ostatus, val, astatus in parcel_specs:
            parcel, _ = LandParcel.objects.get_or_create(
                project=proj,
                survey_number=srv,
                khasra_number=khasra,
                defaults={
                    'landowner': owner,
                    'district': dist,
                    'village': vil,
                    'land_area': area,
                    'land_type': ltype,
                    'ownership_status': ostatus,
                    'estimated_market_value': val,
                    'acquisition_status': astatus,
                },
            )
            parcels[srv] = parcel

        # 6. Applications
        app_specs = [
            ('APP-DEMO-0001', owner1, parcels['SRV-JPR-101'], proj1, AcquisitionApplication.ApplicationType.COMPENSATION_CLAIM, 'Claim for Survey SRV-JPR-101 Compensation Release', 'Submitting verified revenue extract and consent declaration for demonstration processing.', AcquisitionApplication.Status.UNDER_REVIEW, 'Under verification by Tehsil revenue cell.', officer1, 65),
            ('APP-DEMO-0002', owner1, parcels['SRV-JPR-102'], proj1, AcquisitionApplication.ApplicationType.CONSENT_SUBMISSION, 'Signed Acquisition Consent for SRV-JPR-102', 'Voluntary acquisition consent submitted by landowner.', AcquisitionApplication.Status.APPROVED, 'Consent accepted and forwarded to compensation disbursement.', officer1, 45),
            ('APP-DEMO-0003', owner2, parcels['SRV-NGP-201'], proj2, AcquisitionApplication.ApplicationType.OBJECTION_RESURVEY, 'Boundary Re-survey Request for SRV-NGP-201', 'Requesting re-measurement of eastern irrigation bund boundary.', AcquisitionApplication.Status.SUBMITTED, '', None, 15),
            ('APP-DEMO-0004', owner2, parcels['SRV-NGP-202'], proj2, AcquisitionApplication.ApplicationType.OWNERSHIP_MUTATION, 'Updated Heirship Mutation Entry Request', 'Supporting mutation extract requested before final valuation.', AcquisitionApplication.Status.ADDITIONAL_DOCS_REQUIRED, 'Please upload certified Tehsildar mutation copy.', officer2, 25),
            ('APP-DEMO-0005', owner3, parcels['SRV-IND-301'], proj3, AcquisitionApplication.ApplicationType.REHABILITATION_BENEFIT, 'Rehabilitation Grant Eligibility Check', 'Requesting review of rehabilitation allowance.', AcquisitionApplication.Status.REJECTED, 'Parcel classified as barren non-residential; rehabilitation grant inapplicable.', officer1, 80),
        ]

        for app_no, owner, parcel, proj, atype, subj, det, status, remarks, rev_by, days_ago in app_specs:
            app, created = AcquisitionApplication.objects.get_or_create(
                application_number=app_no,
                defaults={
                    'landowner': owner,
                    'land_parcel': parcel,
                    'project': proj,
                    'application_type': atype,
                    'subject': subj,
                    'details': det,
                    'status': status,
                    'officer_remarks': remarks,
                    'reviewed_by': rev_by,
                    'reviewed_at': timezone.now() - timedelta(days=days_ago - 2) if rev_by else None,
                },
            )
            if created:
                AcquisitionApplication.objects.filter(pk=app.pk).update(
                    created_at=timezone.now() - timedelta(days=days_ago)
                )

        # 7. Compensation Records
        comp_specs = [
            ('CMP-DEMO-0001', parcels['SRV-JPR-101'], Decimal('30.00'), Decimal('75000.00'), Compensation.PaymentStatus.APPROVED, 'DEMO-REF-JPR-101', None, officer1, 'Approved for next disbursement batch.'),
            ('CMP-DEMO-0002', parcels['SRV-JPR-102'], Decimal('30.00'), Decimal('50000.00'), Compensation.PaymentStatus.PAID, 'DEMO-REF-JPR-102', today - timedelta(days=20), officer1, 'Demonstration payment completed.'),
            ('CMP-DEMO-0003', parcels['SRV-NGP-202'], Decimal('30.00'), Decimal('25000.00'), Compensation.PaymentStatus.PENDING, '', None, officer2, 'Awaiting mutation document verification.'),
            ('CMP-DEMO-0004', parcels['SRV-IND-302'], Decimal('30.00'), Decimal('0.00'), Compensation.PaymentStatus.PROCESSING, 'DEMO-REF-IND-302', None, officer1, 'Under finance cell scrutiny.'),
            ('CMP-DEMO-0005', parcels['SRV-PUN-401'], Decimal('30.00'), Decimal('100000.00'), Compensation.PaymentStatus.PAID, 'DEMO-REF-PUN-401', today - timedelta(days=40), officer2, 'Settled prior to depot handover.'),
            ('CMP-DEMO-0006', parcels['SRV-PUN-402'], Decimal('30.00'), Decimal('40000.00'), Compensation.PaymentStatus.PAID, 'DEMO-REF-PUN-402', today - timedelta(days=35), officer2, 'Settled in full (Demo).'),
        ]

        for cid, parcel, sol, bonus, pstatus, pref, pdate, proc_by, remarks in comp_specs:
            Compensation.objects.get_or_create(
                land_parcel=parcel,
                defaults={
                    'compensation_id': cid,
                    'landowner': parcel.landowner,
                    'project': parcel.project,
                    'land_area': parcel.land_area,
                    'market_value': parcel.estimated_market_value,
                    'solatium_rate': sol,
                    'rehabilitation_bonus': bonus,
                    'payment_status': pstatus,
                    'payment_reference': pref,
                    'payment_date': pdate,
                    'processed_by': proc_by,
                    'remarks': remarks,
                },
            )

        # 8. Grievances
        grv_specs = [
            ('GRV-DEMO-0001', owner1, proj1, parcels['SRV-JPR-101'], 'Delay in Disbursement Date Notification', 'Compensation CMP-DEMO-0001 shows Approved but tentative disbursement date is not listed.', Grievance.Status.UNDER_REVIEW, 'Scheduled for review in Friday district committee meeting.', officer1),
            ('GRV-DEMO-0002', owner2, proj2, parcels['SRV-NGP-201'], 'Request for Joint Measurement Date Notice', 'Kindly provide 7 days prior intimation before canal alignment survey.', Grievance.Status.SUBMITTED, '', None),
            ('GRV-DEMO-0003', owner4, proj4, parcels['SRV-PUN-401'], 'Access Road Alignment Clarification', 'Requested confirmation of service road access to remaining non-acquired plot.', Grievance.Status.RESOLVED, 'Service lane access confirmed in final site layout drawing.', officer2),
        ]

        for gid, owner, proj, parcel, subj, desc, status, remarks, handler in grv_specs:
            Grievance.objects.get_or_create(
                grievance_id=gid,
                defaults={
                    'landowner': owner,
                    'project': proj,
                    'land_parcel': parcel,
                    'subject': subj,
                    'description': desc,
                    'status': status,
                    'officer_remarks': remarks,
                    'handled_by': handler,
                },
            )

        # 9. Initial StatusHistory & Notifications (if none exist)
        if not StatusHistory.objects.exists():
            StatusHistory.objects.create(
                entity_type=StatusHistory.EntityType.PROJECT,
                entity_id=proj1.pk,
                reference_code=proj1.project_code,
                previous_status='SURVEY_IN_PROGRESS',
                new_status='COMPENSATION_PROCESSING',
                updated_by=admin_user,
                remarks='Demo project advanced to compensation processing stage.',
            )
            StatusHistory.objects.create(
                entity_type=StatusHistory.EntityType.APPLICATION,
                entity_id=AcquisitionApplication.objects.get(application_number='APP-DEMO-0002').pk,
                reference_code='APP-DEMO-0002',
                previous_status='UNDER_REVIEW',
                new_status='APPROVED',
                updated_by=officer1,
                remarks='Consent declaration verified and approved.',
            )

        if not Notification.objects.exists():
            Notification.objects.create(
                recipient=owner_user1,
                title='Welcome to BhoomiSetu Landowner Portal',
                message='Your demo parcels (SRV-JPR-101, SRV-JPR-102, SRV-PUN-402) and compensation records are ready for review.',
                notification_type=Notification.NotificationType.INFO,
                related_url='/compensation/',
            )
            Notification.objects.create(
                recipient=officer1,
                title='Pending Application Review',
                message='Application APP-DEMO-0001 from Ramesh Choudhary is awaiting your review.',
                notification_type=Notification.NotificationType.ACTION,
                related_url='/applications/',
            )

        self.stdout.write(self.style.SUCCESS('Demonstration data loaded successfully!'))

