"""
BhoomiSetu Final Verification Script
Runs a comprehensive ORM audit: DB counts, role properties, model integrity,
compensation formula, search/filter logic, notification model, status history.
"""
import os, sys
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

import django
django.setup()

from django.db import connection
from django.db.models import Sum, Count, Q
from decimal import Decimal

from accounts.models import CustomUser, Department
from projects.models import AcquisitionProject
from land_records.models import LandParcel, Landowner
from applications.models import AcquisitionApplication, Document
from compensation.models import Compensation
from grievances.models import Grievance
from notifications.models import Notification, StatusHistory

PASS = "[PASS]"
FAIL = "[FAIL]"
INFO = "[INFO]"

results = []

def check(label, condition, detail=""):
    status = PASS if condition else FAIL
    results.append((status, label, detail))
    print(f"{status} {label}" + (f" — {detail}" if detail else ""))

def info(label, detail=""):
    results.append((INFO, label, detail))
    print(f"{INFO} {label}" + (f": {detail}" if detail else ""))

print("\n" + "="*60)
print("BHOOMISETU FINAL VERIFICATION AUDIT")
print("="*60)

# ── 1. DATABASE RECORD COUNTS ─────────────────────────────────
print("\n--- 1. DATABASE RECORD COUNTS ---")
proj_count = AcquisitionProject.objects.count()
parcel_count = LandParcel.objects.count()
lo_count = Landowner.objects.count()
app_count = AcquisitionApplication.objects.count()
comp_count = Compensation.objects.count()
grv_count = Grievance.objects.count()
dept_count = Department.objects.count()
doc_count = Document.objects.count()
notif_count = Notification.objects.count()
hist_count = StatusHistory.objects.count()
user_count = CustomUser.objects.count()

info("AcquisitionProject", proj_count)
info("LandParcel", parcel_count)
info("Landowner", lo_count)
info("AcquisitionApplication", app_count)
info("Compensation", comp_count)
info("Grievance", grv_count)
info("Department", dept_count)
info("Document", doc_count)
info("Notification", notif_count)
info("StatusHistory", hist_count)
info("CustomUser", user_count)

check("Minimum 4 projects exist", proj_count >= 4, str(proj_count))
check("Minimum 8 land parcels exist", parcel_count >= 8, str(parcel_count))
check("Minimum 4 landowners exist", lo_count >= 4, str(lo_count))
check("Minimum 5 applications exist", app_count >= 5, str(app_count))
check("Minimum 6 compensation records", comp_count >= 6, str(comp_count))
check("Minimum 3 grievances exist", grv_count >= 3, str(grv_count))
check("Minimum 3 departments exist", dept_count >= 3, str(dept_count))

# ── 2. ORM AGGREGATIONS (dashboard stats) ────────────────────
print("\n--- 2. ORM AGGREGATION VERIFICATION ---")
total_area = LandParcel.objects.aggregate(t=Sum("land_area"))["t"] or Decimal("0")
total_comp = Compensation.objects.aggregate(t=Sum("calculated_amount"))["t"] or Decimal("0")
paid_comp  = Compensation.objects.filter(payment_status=Compensation.PaymentStatus.PAID).aggregate(t=Sum("calculated_amount"))["t"] or Decimal("0")
pending_comp = total_comp - paid_comp

info("Total land area (Ac)", f"{float(total_area):.2f}")
info("Total compensation", f"Rs {float(total_comp):,.2f}")
info("Paid compensation", f"Rs {float(paid_comp):,.2f}")
info("Pending compensation", f"Rs {float(pending_comp):,.2f}")

check("Total area > 0", total_area > 0, f"{float(total_area):.2f} Ac")
check("Total compensation > 0", total_comp > 0)
check("Paid + pending == total", abs((paid_comp + pending_comp) - total_comp) < Decimal("0.01"))

open_grv = Grievance.objects.exclude(status__in=[Grievance.Status.RESOLVED, Grievance.Status.REJECTED]).count()
pending_apps = AcquisitionApplication.objects.filter(
    status__in=[AcquisitionApplication.Status.SUBMITTED,
                AcquisitionApplication.Status.UNDER_REVIEW,
                AcquisitionApplication.Status.ADDITIONAL_DOCS_REQUIRED]
).count()
info("Open grievances", open_grv)
info("Pending applications", pending_apps)

# ── 3. USER ROLE PROPERTIES ──────────────────────────────────
print("\n--- 3. USER ROLE & AUTHENTICATION PROPERTIES ---")
superuser = CustomUser.objects.filter(is_superuser=True).first()
officer_user = CustomUser.objects.filter(role=CustomUser.Role.OFFICER, is_superuser=False).first()
landowner_user = CustomUser.objects.filter(role=CustomUser.Role.LANDOWNER, is_superuser=False).first()
dm_user = CustomUser.objects.filter(role=CustomUser.Role.DECISION_MAKER, is_superuser=False).first()

check("Superuser exists", superuser is not None, superuser.username if superuser else "MISSING")
check("Officer user exists", officer_user is not None, officer_user.username if officer_user else "MISSING")
check("Landowner user exists", landowner_user is not None, landowner_user.username if landowner_user else "MISSING")
check("Decision Maker user exists", dm_user is not None, dm_user.username if dm_user else "MISSING")

if superuser:
    check("Superuser.is_super_admin == True", superuser.is_super_admin)
    check("Superuser.is_officer == False", not superuser.is_officer)
    check("Superuser.is_landowner == False", not superuser.is_landowner)
    check("Superuser.effective_role_display == 'Super Administrator'", superuser.effective_role_display == "Super Administrator", superuser.effective_role_display)
    check("Superuser.can_manage_operations == True", superuser.can_manage_operations)

if officer_user:
    check("Officer.is_officer == True", officer_user.is_officer)
    check("Officer.is_super_admin == False", not officer_user.is_super_admin)
    check("Officer.can_manage_operations == True", officer_user.can_manage_operations)

if landowner_user:
    check("Landowner.is_landowner == True", landowner_user.is_landowner)
    check("Landowner.can_manage_operations == False", not landowner_user.can_manage_operations)
    check("Landowner.can_view_analytics == False", not landowner_user.can_view_analytics)

if dm_user:
    check("Decision Maker.is_decision_maker == True", dm_user.is_decision_maker)
    check("Decision Maker.can_view_analytics == True", dm_user.can_view_analytics)
    check("Decision Maker.can_manage_operations == False", not dm_user.can_manage_operations)

# ── 4. FK INTEGRITY ──────────────────────────────────────────
print("\n--- 4. FOREIGN KEY INTEGRITY ---")
check("All parcels have valid project FK",
      not LandParcel.objects.filter(project__isnull=True).exists())
check("All parcels have valid landowner FK",
      not LandParcel.objects.filter(landowner__isnull=True).exists())
check("All compensations have valid parcel FK",
      not Compensation.objects.filter(land_parcel__isnull=True).exists())
check("All compensations have valid landowner FK",
      not Compensation.objects.filter(landowner__isnull=True).exists())
check("All applications have valid parcel FK",
      not AcquisitionApplication.objects.filter(land_parcel__isnull=True).exists())
check("All applications have valid project FK",
      not AcquisitionApplication.objects.filter(project__isnull=True).exists())
check("All grievances have valid project FK",
      not Grievance.objects.filter(project__isnull=True).exists())
check("All projects have valid department FK",
      not AcquisitionProject.objects.filter(department__isnull=True).exists())

# ── 5. COMPENSATION FORMULA VALIDATION ───────────────────────
print("\n--- 5. COMPENSATION FORMULA VALIDATION ---")
for comp in Compensation.objects.select_related("land_parcel").all():
    # Academic formula: base = market_value * multiplier (1.25 agri / 1.00 non-agri)
    # + solatium + rehabilitation_bonus
    if comp.land_parcel.land_type == LandParcel.LandType.AGRICULTURAL:
        base = comp.market_value * Decimal("1.25")
    else:
        base = comp.market_value * Decimal("1.00")
    solatium_amount = base * (comp.solatium_rate / 100)
    expected = (base + solatium_amount + comp.rehabilitation_bonus).quantize(Decimal("0.01"))
    actual = comp.calculated_amount.quantize(Decimal("0.01"))
    check(f"Comp {comp.compensation_id} formula correct", abs(expected - actual) < Decimal("1"),
          f"expected~{expected} actual={actual}")

# ── 6. APPLICATION STATUS COVERAGE ───────────────────────────
print("\n--- 6. APPLICATION STATUS DISTRIBUTION ---")
for status_val, label in AcquisitionApplication.Status.choices:
    cnt = AcquisitionApplication.objects.filter(status=status_val).count()
    info(f"Applications with status {label}", cnt)

# ── 7. GRIEVANCE STATUS COVERAGE ─────────────────────────────
print("\n--- 7. GRIEVANCE STATUS DISTRIBUTION ---")
for status_val, label in Grievance.Status.choices:
    cnt = Grievance.objects.filter(status=status_val).count()
    info(f"Grievances with status {label}", cnt)

# ── 8. PROJECT STATUS COVERAGE ───────────────────────────────
print("\n--- 8. PROJECT STATUS & PROGRESS ---")
for p in AcquisitionProject.objects.all():
    check(f"Project {p.project_code} has valid progress (0-100)",
          0 <= p.progress_percentage <= 100, f"{p.progress_percentage}%")
    info(f"  {p.project_code}: {p.name}", f"{p.get_status_display()} {p.progress_percentage}%")

# ── 9. DISTRICT-WISE AGGREGATION (dashboard table) ───────────
print("\n--- 9. DISTRICT-WISE AGGREGATION ---")
district_summary = (
    LandParcel.objects.values("district")
    .annotate(parcel_count=Count("id"), total_area=Sum("land_area"))
    .order_by("district")
)
check("District summary query returns rows", district_summary.count() > 0)
for row in district_summary:
    info(f"  District {row['district']}", f"{row['parcel_count']} parcels, {float(row['total_area'] or 0):.2f} Ac")

# ── 10. NOTIFICATIONS & STATUS HISTORY ───────────────────────
print("\n--- 10. NOTIFICATIONS & STATUS HISTORY ---")
check("Notification records exist", notif_count > 0, str(notif_count))
check("StatusHistory records exist", hist_count > 0, str(hist_count))
# Check StatusHistory entity types
entity_types = StatusHistory.objects.values_list("entity_type", flat=True).distinct()
info("StatusHistory entity types present", list(entity_types))

# ── 11. DOCUMENT UPLOAD MODEL ────────────────────────────────
print("\n--- 11. DOCUMENT UPLOAD MODEL ---")
info("Documents in DB", doc_count)
# Check document has application FK
check("Document model has application FK field",
      hasattr(Document, "application"))

# ── 12. SEARCH / FILTER ORM CHECK ───────────────────────────
print("\n--- 12. SEARCH & FILTER ORM LOGIC ---")
# Simulate a district filter
first_district = LandParcel.objects.values_list("district", flat=True).first()
if first_district:
    filtered = LandParcel.objects.filter(district__iexact=first_district)
    check(f"District filter '{first_district}' returns results", filtered.count() > 0)

# Simulate text search on survey number
first_survey = LandParcel.objects.values_list("survey_number", flat=True).first()
if first_survey:
    search_q = Q(survey_number__icontains=first_survey[:4])
    found = LandParcel.objects.filter(search_q).count()
    check(f"Survey number search returns results", found > 0, f"found {found}")

# Simulate application search
first_app = AcquisitionApplication.objects.first()
if first_app:
    subject_search = AcquisitionApplication.objects.filter(subject__icontains=first_app.subject[:5])
    check("Application subject search works", subject_search.count() > 0)

# ── 13. CSV EXPORT DATA CHECK ────────────────────────────────
print("\n--- 13. CSV EXPORT DATA AVAILABILITY ---")
check("Projects export: has data", AcquisitionProject.objects.count() > 0)
check("Parcels export: has data", LandParcel.objects.count() > 0)
check("Compensation export: has data", Compensation.objects.count() > 0)
check("Applications export: has data", AcquisitionApplication.objects.count() > 0)
check("Grievances export: has data", Grievance.objects.count() > 0)

# ── 14. DATABASE FILE PERSISTENCE ───────────────────────────
print("\n--- 14. DATABASE FILE PERSISTENCE ---")
db_path = connection.settings_dict["NAME"]
import os as _os
db_exists = _os.path.isfile(db_path)
db_size_kb = _os.path.getsize(db_path) // 1024 if db_exists else 0
check("SQLite db.sqlite3 file exists on disk", db_exists, db_path)
check("Database file has content (>50 KB)", db_size_kb > 50, f"{db_size_kb} KB")

# ── 15. DEMO DATA IDEMPOTENCY ────────────────────────────────
print("\n--- 15. DEMO DATA IDEMPOTENCY ---")
from django.core.management import call_command
import io
out = io.StringIO()
try:
    call_command("load_demo_data", stdout=out)
    output = out.getvalue()
    check("load_demo_data runs without error", True)
    check("Idempotent: project count unchanged after re-run",
          AcquisitionProject.objects.count() == proj_count,
          f"before={proj_count} after={AcquisitionProject.objects.count()}")
    check("Idempotent: parcel count unchanged after re-run",
          LandParcel.objects.count() == parcel_count,
          f"before={parcel_count} after={LandParcel.objects.count()}")
except Exception as e:
    check("load_demo_data runs without error", False, str(e))

# ── SUMMARY ──────────────────────────────────────────────────
print("\n" + "="*60)
print("SUMMARY")
print("="*60)
passed = sum(1 for s, _, _ in results if s == PASS)
failed = sum(1 for s, _, _ in results if s == FAIL)
infos  = sum(1 for s, _, _ in results if s == INFO)
print(f"PASS: {passed}  FAIL: {failed}  INFO: {infos}")
if failed:
    print("\nFAILED CHECKS:")
    for s, label, detail in results:
        if s == FAIL:
            print(f"  {FAIL} {label} — {detail}")
else:
    print("All checks PASSED.")

