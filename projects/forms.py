from django import forms
from accounts.forms import BootstrapFormMixin
from accounts.models import CustomUser
from .models import AcquisitionProject


class AcquisitionProjectForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = AcquisitionProject
        fields = (
            'project_code',
            'name',
            'description',
            'department',
            'district',
            'state',
            'location',
            'purpose',
            'start_date',
            'expected_completion_date',
            'status',
            'progress_percentage',
            'assigned_officer',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'expected_completion_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_officer'].queryset = CustomUser.objects.filter(
            role=CustomUser.Role.OFFICER,
            is_active=True,
        )
        self._apply_bootstrap_classes()


class ProjectProgressUpdateForm(BootstrapFormMixin, forms.ModelForm):
    """Focused form allowing assigned officers to update acquisition status and progress."""

    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional progress remarks for audit history'}),
    )

    class Meta:
        model = AcquisitionProject
        fields = ('status', 'progress_percentage')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

