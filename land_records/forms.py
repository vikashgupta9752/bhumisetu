from django import forms
from accounts.forms import BootstrapFormMixin
from accounts.models import CustomUser
from projects.models import AcquisitionProject
from .models import Landowner, LandParcel


class LandownerForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Landowner
        fields = ('full_name', 'email', 'phone_number', 'address', 'district', 'state', 'user')
        widgets = {
            'address': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['user'].queryset = CustomUser.objects.filter(role=CustomUser.Role.LANDOWNER)
        self.fields['user'].required = False
        self.fields['user'].help_text = 'Optional: link to an existing registered Landowner user account.'
        self._apply_bootstrap_classes()


class LandParcelForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = LandParcel
        fields = (
            'survey_number',
            'khasra_number',
            'landowner',
            'project',
            'district',
            'village',
            'land_area',
            'land_type',
            'ownership_status',
            'estimated_market_value',
            'acquisition_status',
        )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and user.is_officer and not user.is_super_admin:
            self.fields['project'].queryset = AcquisitionProject.objects.filter(assigned_officer=user)
        self._apply_bootstrap_classes()

