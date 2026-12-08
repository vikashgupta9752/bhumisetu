from django import template

register = template.Library()

STATUS_BADGE_MAP = {
    'PLANNING': 'bg-secondary-subtle text-secondary border border-secondary-subtle',
    'NOTIFICATION_ISSUED': 'bg-info-subtle text-info-emphasis border border-info-subtle',
    'SURVEY_IN_PROGRESS': 'bg-primary-subtle text-primary border border-primary-subtle',
    'OBJECTION_REVIEW': 'bg-warning-subtle text-warning-emphasis border border-warning-subtle',
    'COMPENSATION_PROCESSING': 'bg-warning-subtle text-warning-emphasis border border-warning-subtle',
    'ACQUISITION_COMPLETED': 'bg-success-subtle text-success border border-success-subtle',
    'ON_HOLD': 'bg-danger-subtle text-danger border border-danger-subtle',
    'IDENTIFIED': 'bg-secondary-subtle text-secondary',
    'SURVEYED': 'bg-info-subtle text-info-emphasis',
    'VALUED': 'bg-primary-subtle text-primary',
    'NOTICE_ISSUED': 'bg-info-subtle text-info-emphasis',
    'UNDER_OBJECTION': 'bg-warning-subtle text-warning-emphasis',
    'COMPENSATION_PENDING': 'bg-warning-subtle text-warning-emphasis',
    'ACQUIRED': 'bg-success-subtle text-success',
    'SUBMITTED': 'bg-primary-subtle text-primary',
    'UNDER_REVIEW': 'bg-info-subtle text-info-emphasis',
    'APPROVED': 'bg-success-subtle text-success',
    'REJECTED': 'bg-danger-subtle text-danger',
    'ADDITIONAL_DOCS_REQUIRED': 'bg-warning-subtle text-warning-emphasis',
    'PENDING': 'bg-warning-subtle text-warning-emphasis',
    'PROCESSING': 'bg-info-subtle text-info-emphasis',
    'PAID': 'bg-success-subtle text-success',
    'RESOLVED': 'bg-success-subtle text-success',
}


@register.filter
def status_badge_class(status_code):
    return STATUS_BADGE_MAP.get(status_code, 'bg-secondary-subtle text-secondary')


def _format_inr(val):
    """Return Indian-format rupee string: ₹ with lakhs/crore grouping."""
    # Convert to paise (integer) to avoid float precision issues
    paise = round(val * 100)
    rupees = paise // 100
    paise_part = paise % 100

    s = str(rupees)
    # Indian grouping: last 3 digits, then groups of 2
    if len(s) <= 3:
        formatted = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while rest:
            groups.append(rest[-2:])
            rest = rest[:-2]
        formatted = ','.join(reversed(groups)) + ',' + last3

    return f'₹{formatted}.{paise_part:02d}'


@register.filter
def inr_format(amount):
    """Format a numeric value as an Indian-style rupee amount (₹ X,XX,XXX.XX)."""
    if amount is None:
        return '₹0.00'
    try:
        val = float(amount)
        return _format_inr(val)
    except (ValueError, TypeError):
        return f'₹{amount}'


@register.filter
def area_format(value):
    """Format a land area DecimalField to exactly 2 decimal places followed by ' Ac'."""
    if value is None:
        return '0.00 Ac'
    try:
        return f'{float(value):.2f} Ac'
    except (ValueError, TypeError):
        return f'{value} Ac'


@register.filter
def area_num(value):
    """Format a land area DecimalField to exactly 2 decimal places (no unit suffix)."""
    if value is None:
        return '0.00'
    try:
        return f'{float(value):.2f}'
    except (ValueError, TypeError):
        return str(value)


@register.filter
def user_display(user, fallback='—'):
    """Return user's full name, username, or fallback when user is None."""
    if not user:
        return fallback
    return user.get_full_name() or user.username

