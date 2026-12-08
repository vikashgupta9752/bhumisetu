from datetime import date, timedelta
from decimal import Decimal
import tempfile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from accounts.models import CustomUser, Department
from land_records.models import Landowner, LandParcel
from projects.models import AcquisitionProject
from .models import Grievance


class GrievanceTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Water Dept', code='WT-01')
        self.officer = CustomUser.objects.create_user(
            username='off_grv', password='Password@123', role=CustomUser.Role.OFFICER
        )
        self.owner_u1 = CustomUser.objects.create_user(
            username='own_grv1', password='Password@123', role=CustomUser.Role.LANDOWNER
        )
        self.owner1 = Landowner.objects.create(
            user=self.owner_u1, full_name='Grv Owner', email='grv@example.com',
            phone_number='9833333333', address='Addr', district='Nagpur', state='Maharashtra'
        )
        self.project = AcquisitionProject.objects.create(
            project_code='BS-GRV-001', name='Canal Project', description='Demo',
            department=self.dept, district='Nagpur', state='Maharashtra', location='Hingna',
            purpose='Canal', start_date=date.today(), expected_completion_date=date.today() + timedelta(days=30),
            assigned_officer=self.officer,
        )
        self.parcel = LandParcel.objects.create(
            survey_number='SG-1', khasra_number='KG-1', landowner=self.owner1, project=self.project,
            district='Nagpur', village='Hingna', land_area=Decimal('1.00'),
            estimated_market_value=Decimal('500000.00'),
        )

    def test_landowner_submit_and_officer_resolve_grievance(self):
        self.client.login(username='own_grv1', password='Password@123')
        resp = self.client.post(
            reverse('grievances:create'),
            {
                'project': self.project.pk,
                'land_parcel': self.parcel.pk,
                'subject': 'Survey boundary mismatch',
                'description': 'Eastern boundary marker needs verification.',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Pending')
        grv = Grievance.objects.get()
        self.assertEqual(grv.status, Grievance.Status.SUBMITTED)

        self.client.login(username='off_grv', password='Password@123')
        res_resp = self.client.post(
            reverse('grievances:detail', args=[grv.pk]),
            {'status': Grievance.Status.RESOLVED, 'officer_remarks': 'Boundary re-verified.'},
            follow=True,
        )
        self.assertEqual(res_resp.status_code, 200)
        self.assertContains(res_resp, 'off_grv')
        grv.refresh_from_db()
        self.assertEqual(grv.status, Grievance.Status.RESOLVED)

    @override_settings(MEDIA_ROOT=tempfile.gettempdir())
    def test_landowner_submit_grievance_with_supporting_file(self):
        self.client.login(username='own_grv1', password='Password@123')
        evidence = SimpleUploadedFile('evidence.pdf', b'%PDF-1.4 evidence', content_type='application/pdf')
        resp = self.client.post(
            reverse('grievances:create'),
            {
                'project': self.project.pk,
                'land_parcel': self.parcel.pk,
                'subject': 'Boundary evidence attached',
                'description': 'Attaching survey evidence.',
                'supporting_file': evidence,
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Attached Evidence')
