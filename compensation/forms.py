from datetime import date
from decimal import Decimal
from django import forms
from accounts.forms import BootstrapFormMixin
from land_records.models import LandParcel
from .models import Compensation


class CompensationValidationMixin:
    def clean_solatium_rate(self):
        rate = self.cleaned_data.get('solatium_rate')
        if rate is not None and (rate < Decimal('0') or rate > Decimal('100')):
            raise forms.ValidationError('Solatium rate must be between 0% and 100%.')
        return rate

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('payment_status') == Compensation.PaymentStatus.PAID and not cleaned.get('payment_date'):
            cleaned['payment_date'] = date.today()
        return cleaned


class CompensationCreateForm(BootstrapFormMixin, CompensationValidationMixin, forms.ModelForm):
    class Meta:
        model = Compensation
        fields = (
            'land_parcel',
            'market_value',
            'solatium_rate',
            'rehabilitation_bonus',
            'payment_status',
            'payment_reference',
            'payment_date',
            'remarks',
        )
        widgets = {
            'payment_date': forms.DateInput(attrs={'type': 'date'}),
            'remarks': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        parcels = LandParcel.objects.filter(compensation__isnull=True).select_related('landowner', 'project')
        if user and user.is_officer and not user.is_super_admin:
            parcels = parcels.filter(project__assigned_officer=user)
        self.fields['land_parcel'].queryset = parcels
        self._apply_bootstrap_classes()


class CompensationUpdateForm(BootstrapFormMixin, CompensationValidationMixin, forms.ModelForm):
    class Meta:
        model = Compensation
        fields = (
            'market_value',
            'solatium_rate',
            'rehabilitation_bonus',
            'payment_status',
            'payment_reference',
            'payment_date',
            'remarks',
        )
        widgets = {
            'payment_date': forms.DateInput(attrs={'type': 'date'}),
            'remarks': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

