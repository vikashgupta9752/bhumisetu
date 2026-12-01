from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction
from land_records.models import Landowner
from .models import CustomUser, Department


class BootstrapFormMixin:
    """Apply consistent Bootstrap 5 form styling to Django form fields."""

    def _apply_bootstrap_classes(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-select')
            else:
                widget.attrs.setdefault('class', 'form-control')


class BhoomiAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        self.fields['username'].widget.attrs['placeholder'] = 'Enter username'
        self.fields['password'].widget.attrs['placeholder'] = 'Enter password'


class LandownerRegistrationForm(BootstrapFormMixin, UserCreationForm):
    """Self-registration form strictly creating Landowner accounts and Landowner profiles."""

    first_name = forms.CharField(max_length=80, required=True)
    last_name = forms.CharField(max_length=80, required=True)
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=15, required=True)
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}), required=True)
    district = forms.CharField(max_length=100, required=True)
    state = forms.CharField(max_length=100, required=True)

    class Meta:
        model = CustomUser
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'phone_number',
            'district',
            'state',
            'address',
            'password1',
            'password2',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        existing_owner = Landowner.objects.filter(email__iexact=email, user__isnull=False).exists()
        if existing_owner:
            raise forms.ValidationError('A landowner account with this email is already registered.')
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = CustomUser.Role.LANDOWNER
        user.email = self.cleaned_data['email']
        user.phone_number = self.cleaned_data['phone_number']
        user.district = self.cleaned_data['district']
        user.designation = 'Registered Landowner'
        if commit:
            user.save()
            full_name = f"{self.cleaned_data['first_name']} {self.cleaned_data['last_name']}".strip()
            existing_owner = Landowner.objects.filter(email__iexact=user.email, user__isnull=True).first()
            if existing_owner:
                existing_owner.user = user
                existing_owner.full_name = full_name
                existing_owner.phone_number = self.cleaned_data['phone_number']
                existing_owner.address = self.cleaned_data['address']
                existing_owner.district = self.cleaned_data['district']
                existing_owner.state = self.cleaned_data['state']
                existing_owner.save()
            else:
                Landowner.objects.create(
                    user=user,
                    full_name=full_name,
                    email=user.email,
                    phone_number=self.cleaned_data['phone_number'],
                    address=self.cleaned_data['address'],
                    district=self.cleaned_data['district'],
                    state=self.cleaned_data['state'],
                )
        return user


class AdminUserCreateForm(BootstrapFormMixin, UserCreationForm):
    """Super Administrator form to provision role-based users."""

    class Meta:
        model = CustomUser
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'role',
            'department',
            'designation',
            'district',
            'phone_number',
            'is_active',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class AdminUserUpdateForm(BootstrapFormMixin, forms.ModelForm):
    """Super Administrator form to update existing users and role assignments."""

    class Meta:
        model = CustomUser
        fields = (
            'first_name',
            'last_name',
            'email',
            'role',
            'department',
            'designation',
            'district',
            'phone_number',
            'is_active',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class ProfileUpdateForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'email', 'phone_number', 'district', 'designation')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
        if self.instance and self.instance.is_landowner:
            self.fields['designation'].disabled = True


class DepartmentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Department
        fields = (
            'name',
            'code',
            'ministry_or_sector',
            'head_of_department',
            'contact_email',
            'description',
            'is_active',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

