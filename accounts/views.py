from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy

from .decorators import role_required
from .forms import (
    AdminUserCreateForm,
    AdminUserUpdateForm,
    BhoomiAuthenticationForm,
    DepartmentForm,
    LandownerRegistrationForm,
    ProfileUpdateForm,
)
from .models import CustomUser, Department


class BhoomiLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = BhoomiAuthenticationForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f"Welcome back, {form.get_user().get_full_name() or form.get_user().username}.")
        return super().form_valid(form)


class BhoomiLogoutView(LogoutView):
    next_page = reverse_lazy('accounts:login')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            messages.info(request, 'You have been securely logged out.')
        return super().dispatch(request, *args, **kwargs)


def register_landowner(request):
    """Public registration view exclusively for Landowner accounts."""
    if request.user.is_authenticated:
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = LandownerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                'Registration successful! Your landowner portal account is now active.',
            )
            return redirect('dashboard:home')
    else:
        form = LandownerRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


@login_required
def profile_view(request):
    """Allow authenticated users to view and update their contact details."""
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            user = form.save()
            landowner = getattr(user, 'landowner_profile', None)
            if landowner:
                landowner.full_name = user.get_full_name().strip() or user.username
                landowner.email = user.email
                landowner.phone_number = user.phone_number or landowner.phone_number
                landowner.district = user.district or landowner.district
                landowner.save()
            messages.success(request, 'Your profile details were updated.')
            return redirect('accounts:profile')
    else:
        form = ProfileUpdateForm(instance=request.user)

    return render(request, 'accounts/profile.html', {'form': form})


@role_required(CustomUser.Role.SUPER_ADMIN)
def user_list(request):
    """Super Administrator user directory with role and search filters."""
    query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip()

    users = CustomUser.objects.select_related('department').order_by('role', 'username')
    if query:
        users = users.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(district__icontains=query)
        )
    if role_filter:
        users = users.filter(role=role_filter)

    return render(
        request,
        'accounts/user_list.html',
        {
            'users': users,
            'query': query,
            'role_filter': role_filter,
            'role_choices': CustomUser.Role.choices,
        },
    )


@role_required(CustomUser.Role.SUPER_ADMIN)
def user_create(request):
    if request.method == 'POST':
        form = AdminUserCreateForm(request.POST)
        if form.is_valid():
            new_user = form.save()
            messages.success(request, f"User '{new_user.username}' created with role {new_user.get_role_display()}.")
            return redirect('accounts:user_list')
    else:
        form = AdminUserCreateForm()

    return render(
        request,
        'accounts/user_form.html',
        {'form': form, 'page_title': 'Create System User', 'is_edit': False},
    )


@role_required(CustomUser.Role.SUPER_ADMIN)
def user_edit(request, pk):
    target_user = get_object_or_404(CustomUser, pk=pk)
    if request.method == 'POST':
        form = AdminUserUpdateForm(request.POST, instance=target_user)
        if form.is_valid():
            form.save()
            messages.success(request, f"User '{target_user.username}' updated successfully.")
            return redirect('accounts:user_list')
    else:
        form = AdminUserUpdateForm(instance=target_user)

    return render(
        request,
        'accounts/user_form.html',
        {
            'form': form,
            'target_user': target_user,
            'page_title': f'Edit User: {target_user.username}',
            'is_edit': True,
        },
    )


@role_required(CustomUser.Role.SUPER_ADMIN)
def department_list(request):
    query = request.GET.get('q', '').strip()
    departments = Department.objects.annotate(
        project_count=Count('projects', distinct=True),
        officer_count=Count('officers', distinct=True),
    )
    if query:
        departments = departments.filter(
            Q(name__icontains=query) | Q(code__icontains=query) | Q(ministry_or_sector__icontains=query)
        )
    return render(
        request,
        'accounts/department_list.html',
        {'departments': departments, 'query': query},
    )


@role_required(CustomUser.Role.SUPER_ADMIN)
def department_create(request):
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            dept = form.save()
            messages.success(request, f"Department '{dept.name}' created.")
            return redirect('accounts:department_list')
    else:
        form = DepartmentForm()
    return render(
        request,
        'accounts/department_form.html',
        {'form': form, 'page_title': 'Add Government Department'},
    )


@role_required(CustomUser.Role.SUPER_ADMIN)
def department_edit(request, pk):
    dept = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=dept)
        if form.is_valid():
            form.save()
            messages.success(request, f"Department '{dept.name}' updated.")
            return redirect('accounts:department_list')
    else:
        form = DepartmentForm(instance=dept)
    return render(
        request,
        'accounts/department_form.html',
        {'form': form, 'department': dept, 'page_title': f'Edit Department: {dept.code}'},
    )


@role_required(CustomUser.Role.SUPER_ADMIN)
def department_delete(request, pk):
    dept = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        if dept.projects.exists():
            messages.error(request, 'Cannot delete department while acquisition projects are assigned to it.')
            return redirect('accounts:department_list')
        dept_name = dept.name
        dept.delete()
        messages.success(request, f"Department '{dept_name}' deleted.")
        return redirect('accounts:department_list')
    return render(
        request,
        'accounts/department_confirm_delete.html',
        {'department': dept},
    )
