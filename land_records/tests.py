from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from accounts.models import CustomUser, Department
from projects.models import AcquisitionProject
from .models import Landowner, LandParcel


class LandRecordIsolationTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Urban Dept', code='UR-01')
        self.officer = CustomUser.objects.create_user(
            username='off_lr', password='Password@123', role=CustomUser.Role.OFFICER
        )
        self.owner_u1 = CustomUser.objects.create_user(
            username='own_u1', password='Password@123', role=CustomUser.Role.LANDOWNER
        )
        self.owner_u2 = CustomUser.objects.create_user(
            username='own_u2', password='Password@123', role=CustomUser.Role.LANDOWNER
        )
        self.owner1 = Landowner.objects.create(
            user=self.owner_u1, full_name='Owner One', email='o1@example.com',
            phone_number='9800000001', address='Addr 1', district='Pune', state='Maharashtra'
        )
        self.owner2 = Landowner.objects.create(
            user=self.owner_u2, full_name='Owner Two', email='o2@example.com',
            phone_number='9800000002', address='Addr 2', district='Pune', state='Maharashtra'
        )
        self.project = AcquisitionProject.objects.create(
            project_code='BS-LR-001', name='Metro Extension', description='Demo',
            department=self.dept, district='Pune', state='Maharashtra', location='Mulshi',
            purpose='Metro', start_date=date.today(), expected_completion_date=date.today() + timedelta(days=30),
            assigned_officer=self.officer,
        )
        self.parcel1 = LandParcel.objects.create(
            survey_number='S-101', khasra_number='K-1', landowner=self.owner1, project=self.project,
            district='Pune', village='Mulshi', land_area=Decimal('1.50'),
            estimated_market_value=Decimal('500000.00'),
        )

    def test_officer_can_create_parcel(self):
        self.client.login(username='off_lr', password='Password@123')
        resp = self.client.post(
            reverse('land_records:parcel_create'),
            {
                'survey_number': 'S-102',
                'khasra_number': 'K-2',
                'landowner': self.owner2.pk,
                'project': self.project.pk,
                'district': 'Pune',
                'village': 'Hinjewadi',
                'land_area': '2.00',
                'land_type': LandParcel.LandType.AGRICULTURAL,
                'ownership_status': LandParcel.OwnershipStatus.FREEHOLD,
                'estimated_market_value': '750000.00',
                'acquisition_status': LandParcel.AcquisitionStatus.IDENTIFIED,
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(LandParcel.objects.filter(survey_number='S-102').exists())

    def test_landowner_cannot_view_other_landowners_parcel_or_profile(self):
        self.client.login(username='own_u2', password='Password@123')
        resp_parcel = self.client.get(reverse('land_records:parcel_detail', args=[self.parcel1.pk]))
        self.assertEqual(resp_parcel.status_code, 403)
        resp_owner = self.client.get(reverse('land_records:landowner_detail', args=[self.owner1.pk]))
        self.assertEqual(resp_owner.status_code, 403)
