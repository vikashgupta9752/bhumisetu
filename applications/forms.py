from django import forms
from accounts.forms import BootstrapFormMixin
from land_records.models import LandParcel
from .models import AcquisitionApplication, Document
from .validators import validate_document_file


class AcquisitionApplicationForm(BootstrapFormMixin, forms.ModelForm):
    """Form for landowners to submit acquisition-related applications with optional supporting file."""

    supporting_document_title = forms.CharField(
        max_length=150,
        required=False,
        help_text='Optional title for the supporting document.',
    )
    supporting_document_type = forms.ChoiceField(
        choices=Document.DocumentType.choices,
        required=False,
        initial=Document.DocumentType.APPLICATION_DOC,
    )
    supporting_file = forms.FileField(
        required=False,
        validators=[validate_document_file],
        help_text='Optional PDF, PNG, JPG, or DOC/DOCX (max 5 MB).',
    )

    class Meta:
        model = AcquisitionApplication
        fields = ('land_parcel', 'application_type', 'subject', 'details')
        widgets = {
            'details': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, landowner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if landowner is not None:
            self.fields['land_parcel'].queryset = LandParcel.objects.filter(
                landowner=landowner
            ).select_related('project')
        else:
            self.fields['land_parcel'].queryset = LandParcel.objects.none()
        self._apply_bootstrap_classes()

    def clean(self):
        cleaned = super().clean()
        uploaded_file = cleaned.get('supporting_file')
        doc_title = cleaned.get('supporting_document_title', '').strip()
        if uploaded_file and not doc_title:
            cleaned['supporting_document_title'] = uploaded_file.name
        return cleaned


class ApplicationReviewForm(BootstrapFormMixin, forms.ModelForm):
    """Officer/Admin form to review and update application status with remarks."""

    class Meta:
        model = AcquisitionApplication
        fields = ('status', 'officer_remarks')
        widgets = {
            'officer_remarks': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Enter review remarks or document requests...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class DocumentUploadForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Document
        fields = ('title', 'document_type', 'file', 'land_parcel', 'application')

    def __init__(self, *args, landowner=None, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if landowner is not None:
            self.fields['land_parcel'].queryset = LandParcel.objects.filter(landowner=landowner)
            self.fields['application'].queryset = AcquisitionApplication.objects.filter(landowner=landowner)
        elif user and user.is_landowner:
            self.fields['land_parcel'].queryset = LandParcel.objects.none()
            self.fields['application'].queryset = AcquisitionApplication.objects.none()
        elif user and user.is_officer:
            self.fields['land_parcel'].queryset = LandParcel.objects.filter(project__assigned_officer=user)
            self.fields['application'].queryset = AcquisitionApplication.objects.filter(project__assigned_officer=user)
        self.fields['land_parcel'].required = False
        self.fields['application'].required = False
        self._apply_bootstrap_classes()

