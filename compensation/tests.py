from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from accounts.models import CustomUser, Department
from land_records.models import Landowner, LandParcel
from projects.models import AcquisitionProject
from .models import Compensation


class CompensationTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Infra Dept', code='IN-01')
        self.officer = CustomUser.objects.create_user(
            username='off_comp', password='Password@123', role=CustomUser.Role.OFFICER
        )
        self.owner_user = CustomUser.objects.create_user(
            username='own_comp', password='Password@123', role=CustomUser.Role.LANDOWNER
        )
        self.owner = Landowner.objects.create(
            user=self.owner_user, full_name='Comp Owner', email='comp@example.com',
            phone_number='9822222222', address='Addr', district='Indore', state='MP'
        )
        self.project = AcquisitionProject.objects.create(
            project_code='BS-CMP-001', name='Logistics Hub', description='Demo',
            department=self.dept, district='Indore', state='MP', location='Mhow',
            purpose='Hub', start_date=date.today(), expected_completion_date=date.today() + timedelta(days=30),
            assigned_officer=self.officer,
        )
        self.parcel = LandParcel.objects.create(
            survey_number='SC-1', khasra_number='KC-1', landowner=self.owner, project=self.project,
            district='Indore', village='Mhow', land_area=Decimal('2.00'),
            land_type=LandParcel.LandType.AGRICULTURAL,
            estimated_market_value=Decimal('1000000.00'),
        )

    def test_academic_formula_and_creation(self):
        # Agricultural: 1,000,000 * 1.25 = 1,250,000 + 30% (375,000) + 50,000 = 1,675,000.00
        self.client.login(username='off_comp', password='Password@123')
        resp = self.client.post(
            reverse('compensation:create'),
            {
                'land_parcel': self.parcel.pk,
                'market_value': '1000000.00',
                'solatium_rate': '30.00',
                'rehabilitation_bonus': '50000.00',
                'payment_status': Compensation.PaymentStatus.PAID,
                'payment_reference': 'DEMO-123',
                'payment_date': date.today().isoformat(),
                'remarks': 'Demo settlement',
            },
        )
        self.assertEqual(resp.status_code, 302)
        comp = Compensation.objects.get()
        self.assertEqual(comp.calculated_amount, Decimal('1675000.00'))

    def test_landowner_cannot_create_compensation(self):
        self.client.login(username='own_comp', password='Password@123')
        resp = self.client.get(reverse('compensation:create'))
        self.assertEqual(resp.status_code, 403)
