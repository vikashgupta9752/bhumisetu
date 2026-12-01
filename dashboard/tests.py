from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from accounts.models import CustomUser


class DashboardAndReportsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('load_demo_data')

    def test_demo_data_loader_is_idempotent(self):
        from projects.models import AcquisitionProject
        initial_count = AcquisitionProject.objects.count()
        call_command('load_demo_data')
        self.assertEqual(AcquisitionProject.objects.count(), initial_count)

    def test_decision_maker_dashboard_and_csv_export(self):
        self.client.login(username='decision_maker', password='Decision@123')
        dash = self.client.get(reverse('dashboard:home'))
        self.assertEqual(dash.status_code, 200)
        self.assertIn('chart_data', dash.context)

        rep = self.client.get(reverse('dashboard:reports'))
        self.assertEqual(rep.status_code, 200)

        csv_resp = self.client.get(reverse('dashboard:export_csv', args=['projects']))
        self.assertEqual(csv_resp.status_code, 200)
        self.assertEqual(csv_resp['Content-Type'], 'text/csv')
        self.assertIn(b'BS-PRJ-2026-001', csv_resp.content)

    def test_landowner_cannot_access_reports(self):
        self.client.login(username='landowner_ramesh', password='Owner@123')
        resp = self.client.get(reverse('dashboard:reports'))
        self.assertEqual(resp.status_code, 403)
