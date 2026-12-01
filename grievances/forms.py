from django import forms
from accounts.forms import BootstrapFormMixin
from applications.models import Document
from applications.validators import validate_document_file
from land_records.models import LandParcel
from projects.models import AcquisitionProject
from .models import Grievance


class GrievanceSubmitForm(BootstrapFormMixin, forms.ModelForm):
    supporting_file = forms.FileField(
        required=False,
        validators=[validate_document_file],
        help_text='Optional supporting evidence (PDF, PNG, JPG, DOC/DOCX, max 5 MB).',
    )

    class Meta:
        model = Grievance
        fields = ('project', 'land_parcel', 'subject', 'description')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, landowner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if landowner is not None:
            parcels = LandParcel.objects.filter(landowner=landowner).select_related('project')
            self.fields['land_parcel'].queryset = parcels
            project_ids = parcels.values_list('project_id', flat=True).distinct()
            self.fields['project'].queryset = AcquisitionProject.objects.filter(id__in=project_ids)
            if not project_ids:
                self.fields['project'].queryset = AcquisitionProject.objects.all()
        self.fields['land_parcel'].required = False
        self._apply_bootstrap_classes()


    def clean(self):
        cleaned = super().clean()
        parcel = cleaned.get('land_parcel')
        project = cleaned.get('project')
        if parcel and project and parcel.project_id != project.id:
            raise forms.ValidationError(
                'Selected land parcel does not belong to the chosen acquisition project.'
            )
        return cleaned


class GrievanceReviewForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Grievance
        fields = ('status', 'officer_remarks')
        widgets = {
            'officer_remarks': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Provide official response or resolution notes...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

