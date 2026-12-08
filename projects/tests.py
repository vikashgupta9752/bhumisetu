from datetime import date, timedelta
from django.test import TestCase
from django.urls import reverse
from accounts.models import CustomUser, Department
from .models import AcquisitionProject


class ProjectWorkflowTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Railways Demo', code='RL-01')
        self.admin = CustomUser.objects.create_user(
            username='admin_p', password='Password@123', role=CustomUser.Role.SUPER_ADMIN
        )
        self.officer1 = CustomUser.objects.create_user(
            username='off_p1', password='Password@123', role=CustomUser.Role.OFFICER
        )
        self.officer2 = CustomUser.objects.create_user(
            username='off_p2', password='Password@123', role=CustomUser.Role.OFFICER
        )
        self.project = AcquisitionProject.objects.create(
            project_code='BS-TST-001',
            name='Test Rail Spur',
            description='Test description',
            department=self.dept,
            district='Jaipur',
            state='Rajasthan',
            location='Bassi',
            purpose='Rail line',
            start_date=date.today(),
            expected_completion_date=date.today() + timedelta(days=90),
            assigned_officer=self.officer1,
        )

    def test_super_admin_can_create_project(self):
        self.client.login(username='admin_p', password='Password@123')
        resp = self.client.post(
            reverse('projects:create'),
            {
                'project_code': 'BS-TST-002',
                'name': 'Highway Link',
                'description': 'Demo road corridor',
                'department': self.dept.pk,
                'district': 'Nagpur',
                'state': 'Maharashtra',
                'location': 'Hingna',
                'purpose': 'Highway',
                'start_date': date.today().isoformat(),
                'expected_completion_date': (date.today() + timedelta(days=60)).isoformat(),
                'status': AcquisitionProject.Status.PLANNING,
                'progress_percentage': 10,
                'assigned_officer': self.officer1.pk,
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(AcquisitionProject.objects.filter(project_code='BS-TST-002').exists())

    def test_officer_cannot_view_unassigned_project_or_create_project(self):
        self.client.login(username='off_p2', password='Password@123')
        resp_detail = self.client.get(reverse('projects:detail', args=[self.project.pk]))
        self.assertEqual(resp_detail.status_code, 403)
        resp_create = self.client.get(reverse('projects:create'))
        self.assertEqual(resp_create.status_code, 403)

    def test_unassigned_project_renders_detail_and_list(self):
        unassigned = AcquisitionProject.objects.create(
            project_code='BS-TST-003',
            name='Unassigned Corridor',
            description='No officer yet',
            department=self.dept,
            district='Pune',
            state='Maharashtra',
            location='Mulshi',
            purpose='Road',
            start_date=date.today(),
            expected_completion_date=date.today() + timedelta(days=45),
            assigned_officer=None,
        )
        self.client.login(username='admin_p', password='Password@123')
        list_resp = self.client.get(reverse('projects:list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Unassigned')
        detail_resp = self.client.get(reverse('projects:detail', args=[unassigned.pk]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Unassigned')
