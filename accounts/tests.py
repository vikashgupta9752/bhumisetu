from django.test import TestCase
from django.urls import reverse
from land_records.models import Landowner
from .models import CustomUser, Department


class AccountsAuthAndRBACTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Highways Demo', code='HW-01')
        self.admin = CustomUser.objects.create_user(
            username='superadmin', password='Password@123', role=CustomUser.Role.SUPER_ADMIN
        )
        self.officer = CustomUser.objects.create_user(
            username='officer1', password='Password@123', role=CustomUser.Role.OFFICER, department=self.dept
        )
        self.decision = CustomUser.objects.create_user(
            username='decision1', password='Password@123', role=CustomUser.Role.DECISION_MAKER
        )

    def test_landowner_registration_creates_profile(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'newowner',
                'first_name': 'Kiran',
                'last_name': 'Rao',
                'email': 'kiran.rao@example.com',
                'phone_number': '9876543210',
                'district': 'Jaipur',
                'state': 'Rajasthan',
                'address': '12 Demo Street',
                'password1': 'StrongPass@123',
                'password2': 'StrongPass@123',
            },
        )
        self.assertRedirects(response, reverse('dashboard:home'))
        user = CustomUser.objects.get(username='newowner')
        self.assertEqual(user.role, CustomUser.Role.LANDOWNER)
        self.assertTrue(Landowner.objects.filter(user=user).exists())

    def test_login_and_logout_flow(self):
        logged_in = self.client.login(username='officer1', password='Password@123')
        self.assertTrue(logged_in)
        resp = self.client.get(reverse('dashboard:home'))
        self.assertEqual(resp.status_code, 200)
        logout_resp = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(logout_resp, reverse('accounts:login'))

    def test_unauthorized_role_cannot_access_user_management(self):
        self.client.login(username='officer1', password='Password@123')
        resp = self.client.get(reverse('accounts:user_list'))
        self.assertEqual(resp.status_code, 403)

        self.client.login(username='decision1', password='Password@123')
        resp2 = self.client.get(reverse('accounts:department_list'))
        self.assertEqual(resp2.status_code, 403)

        self.client.login(username='superadmin', password='Password@123')
        resp3 = self.client.get(reverse('accounts:user_list'))
        self.assertEqual(resp3.status_code, 200)
