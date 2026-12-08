from datetime import date, timedelta
from decimal import Decimal
import tempfile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from accounts.models import CustomUser, Department
from land_records.models import Landowner, LandParcel
from notifications.models import Notification, StatusHistory
from projects.models import AcquisitionProject
from .models import AcquisitionApplication, Document


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class ApplicationAndDocumentTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Roads Dept', code='RD-01')
        self.officer = CustomUser.objects.create_user(
            username='off_app', password='Password@123', role=CustomUser.Role.OFFICER
        )
        self.owner_u1 = CustomUser.objects.create_user(
            username='own_app1', password='Password@123', role=CustomUser.Role.LANDOWNER
        )
        self.owner_u2 = CustomUser.objects.create_user(
            username='own_app2', password='Password@123', role=CustomUser.Role.LANDOWNER
        )
        self.owner1 = Landowner.objects.create(
            user=self.owner_u1, full_name='App Owner 1', email='a1@example.com',
            phone_number='9811111111', address='Addr', district='Jaipur', state='Rajasthan'
        )
        self.owner2 = Landowner.objects.create(
            user=self.owner_u2, full_name='App Owner 2', email='a2@example.com',
            phone_number='9811111112', address='Addr', district='Jaipur', state='Rajasthan'
        )
        self.project = AcquisitionProject.objects.create(
            project_code='BS-APP-001', name='Road Bypass', description='Demo',
            department=self.dept, district='Jaipur', state='Rajasthan', location='Bassi',
            purpose='Bypass', start_date=date.today(), expected_completion_date=date.today() + timedelta(days=30),
            assigned_officer=self.officer,
        )
        self.parcel1 = LandParcel.objects.create(
            survey_number='SA-1', khasra_number='KA-1', landowner=self.owner1, project=self.project,
            district='Jaipur', village='Bassi', land_area=Decimal('1.00'),
            estimated_market_value=Decimal('400000.00'),
        )

    def test_application_submission_file_validation_and_private_doc_isolation(self):
        self.client.login(username='own_app1', password='Password@123')

        # Reject invalid extension
        bad_file = SimpleUploadedFile('malware.exe', b'bad', content_type='application/octet-stream')
        bad_resp = self.client.post(
            reverse('applications:create'),
            {
                'land_parcel': self.parcel1.pk,
                'application_type': AcquisitionApplication.ApplicationType.COMPENSATION_CLAIM,
                'subject': 'Test Claim',
                'details': 'Claim details',
                'supporting_file': bad_file,
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertEqual(AcquisitionApplication.objects.count(), 0)

        # Accept valid PDF
        good_file = SimpleUploadedFile('deed.pdf', b'%PDF-1.4 sample', content_type='application/pdf')
        good_resp = self.client.post(
            reverse('applications:create'),
            {
                'land_parcel': self.parcel1.pk,
                'application_type': AcquisitionApplication.ApplicationType.COMPENSATION_CLAIM,
                'subject': 'Valid Claim',
                'details': 'Claim details',
                'supporting_document_title': 'Sale Deed',
                'supporting_document_type': Document.DocumentType.OWNERSHIP_DOC,
                'supporting_file': good_file,
            },
            follow=True,
        )
        self.assertEqual(good_resp.status_code, 200)
        self.assertContains(good_resp, 'Pending Review')
        app = AcquisitionApplication.objects.get()
        doc = Document.objects.get()

        # Other landowner cannot view application or download document
        self.client.login(username='own_app2', password='Password@123')
        self.assertEqual(self.client.get(reverse('applications:detail', args=[app.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse('applications:document_download', args=[doc.pk])).status_code, 403)

        # Officer reviews application -> creates StatusHistory & Notification
        self.client.login(username='off_app', password='Password@123')
        rev_resp = self.client.post(
            reverse('applications:detail', args=[app.pk]),
            {'status': AcquisitionApplication.Status.APPROVED, 'officer_remarks': 'Verified'},
        )
        self.assertEqual(rev_resp.status_code, 302)
        app.refresh_from_db()
        self.assertEqual(app.status, AcquisitionApplication.Status.APPROVED)
        self.assertTrue(StatusHistory.objects.filter(entity_id=app.pk, new_status='APPROVED').exists())
        self.assertTrue(Notification.objects.filter(recipient=self.owner_u1).exists())

    def test_landowner_document_upload_and_download(self):
        self.client.login(username='own_app1', password='Password@123')
        get_resp = self.client.get(reverse('applications:document_upload'))
        self.assertEqual(get_resp.status_code, 200)

        pdf = SimpleUploadedFile('id_proof.pdf', b'%PDF-1.4 id', content_type='application/pdf')
        post_resp = self.client.post(
            reverse('applications:document_upload'),
            {
                'title': 'Identity Proof',
                'document_type': Document.DocumentType.IDENTITY_PROOF,
                'land_parcel': self.parcel1.pk,
                'file': pdf,
            },
            follow=True,
        )
        self.assertEqual(post_resp.status_code, 200)
        self.assertContains(post_resp, 'Identity Proof')
        doc = Document.objects.get(title='Identity Proof')
        dl_resp = self.client.get(reverse('applications:document_download', args=[doc.pk]))
        self.assertEqual(dl_resp.status_code, 200)
