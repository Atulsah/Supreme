"""
Integration tests for the SGPL leave waterfall (EL -> CL -> LWP).

These tests run the REAL Server Scripts that exist on the site:
  - "SGPL Leave Waterfall EL-CL-LWP"   (Leave Application, Before Submit)
  - "SGPL Leave Cancel Sync"           (Leave Application, Before Cancel)

Place this file at:  apps/supreme/supreme/tests/test_leave_waterfall.py
Run on a TEST / STAGING site only (see the guide for the command).

How the tests stay predictable:
  - A throwaway employee ("WF Test Employee") is created with an empty Holiday List
    (linked through a Holiday List Assignment, as HRMS 16 requires),
    so every calendar day counts as exactly one leave day.
  - All leave dates are in 2030, far away from real data.
  - Everything the tests create is deleted again at the end.
"""

import frappe
from frappe.utils import add_days

try:  # Frappe v15+/v16
    from frappe.tests import IntegrationTestCase as BaseTestCase
except ImportError:  # older Frappe
    from frappe.tests.utils import FrappeTestCase as BaseTestCase

from hrms.hr.doctype.leave_application.leave_application import get_leave_balance_on

EL = "Earned Leave"
CL = "Casual Leave"
LWP = "Leave Without Pay"

WATERFALL_SCRIPT = "SGPL Leave Waterfall EL-CL-LWP"
CANCEL_SCRIPT = "SGPL Leave Cancel Sync"

ALLOC_FROM = "2030-01-01"
ALLOC_TO = "2030-12-31"
START = "2030-03-04"            # first leave day used by the tests
HOLIDAY_LIST = "SGPL-WF-TEST"
# HRMS also looks up the holiday list "as of today" (e.g. when attendance is updated
# after submit), so the assignment must start in the past. The list therefore spans
# 2020-2030 and has no holidays, so every day still counts as exactly one leave day.
HOLIDAY_FROM = "2020-01-01"


class TestLeaveWaterfall(BaseTestCase):
    # ------------------------------------------------------------------ setup
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")

        if not frappe.db.exists("Server Script", {"name": WATERFALL_SCRIPT, "disabled": 0}):
            raise AssertionError(
                "Server Script '%s' is missing or disabled. Create/enable it first." % WATERFALL_SCRIPT
            )
        for leave_type in (EL, CL):
            if not frappe.db.exists("Leave Type", leave_type):
                raise AssertionError("Leave Type '%s' does not exist." % leave_type)
        if not frappe.db.exists("Leave Type", LWP):
            frappe.get_doc({
                "doctype": "Leave Type",
                "leave_type_name": LWP,
                "is_lwp": 1,
            }).insert(ignore_permissions=True)

        cls.has_cancel_script = bool(
            frappe.db.exists("Server Script", {"name": CANCEL_SCRIPT, "disabled": 0})
        )

        companies = frappe.get_all("Company", pluck="name")
        cls.company = (
            "Supreme Geotech Private Limited"
            if "Supreme Geotech Private Limited" in companies
            else companies[0]
        )

        if frappe.db.exists("Holiday List", HOLIDAY_LIST):
            # left over from an earlier run: make sure it has the right range
            frappe.db.set_value("Holiday List", HOLIDAY_LIST,
                                {"from_date": HOLIDAY_FROM, "to_date": ALLOC_TO})
        else:
            frappe.get_doc({
                "doctype": "Holiday List",
                "holiday_list_name": HOLIDAY_LIST,
                "from_date": HOLIDAY_FROM,
                "to_date": ALLOC_TO,
            }).insert(ignore_permissions=True)

        employee = frappe.get_doc({
            "doctype": "Employee",
            "first_name": "WF Test Employee",
            "gender": "Male",
            "date_of_birth": "1990-01-01",
            "date_of_joining": "2020-01-01",
            "company": cls.company,
            "status": "Active",
        }).insert(ignore_permissions=True)
        cls.emp = employee.name

        # HRMS 16 finds holidays through a submitted "Holiday List Assignment"
        assignment = frappe.get_doc({
            "doctype": "Holiday List Assignment",
            "applicable_for": "Employee",
            "assigned_to": cls.emp,
            "holiday_list": HOLIDAY_LIST,
            "from_date": HOLIDAY_FROM,
        })
        assignment.insert(ignore_permissions=True)
        assignment.submit()

    @classmethod
    def tearDownClass(cls):
        try:
            cls._wipe_leave_data()
            frappe.db.delete("Holiday List Assignment", {"assigned_to": cls.emp})
            frappe.delete_doc("Employee", cls.emp, force=True, ignore_permissions=True)
            frappe.delete_doc("Holiday List", HOLIDAY_LIST, force=True, ignore_permissions=True)
        finally:
            super().tearDownClass()

    @classmethod
    def _wipe_leave_data(cls):
        for doctype in ("Leave Ledger Entry", "Leave Application", "Leave Allocation"):
            frappe.db.delete(doctype, {"employee": cls.emp})

    def setUp(self):
        frappe.set_user("Administrator")
        self._wipe_leave_data()

    # ---------------------------------------------------------------- helpers
    def allocate(self, leave_type, days):
        if not days:
            return
        doc = frappe.get_doc({
            "doctype": "Leave Allocation",
            "employee": self.emp,
            "leave_type": leave_type,
            "from_date": ALLOC_FROM,
            "to_date": ALLOC_TO,
            "new_leaves_allocated": days,
        })
        doc.insert(ignore_permissions=True)
        doc.submit()

    def apply(self, from_date, to_date, status="Approved", submit=True,
              half_day=0, half_day_date=None):
        """Create an Earned Leave application (employees always apply as EL)."""
        doc = frappe.get_doc({
            "doctype": "Leave Application",
            "employee": self.emp,
            "leave_type": EL,
            "from_date": from_date,
            "to_date": to_date,
            "half_day": half_day,
            "half_day_date": half_day_date,
            "status": status,
            "leave_approver": "Administrator",
            "company": self.company,
        })
        doc.insert(ignore_permissions=True)
        if submit:
            doc.submit()
        return doc

    def submitted(self):
        """Submitted applications of the test employee as plain tuples."""
        rows = frappe.get_all(
            "Leave Application",
            filters={"employee": self.emp, "docstatus": 1},
            fields=["leave_type", "from_date", "to_date", "total_leave_days"],
            order_by="from_date asc, creation asc",
        )
        return [
            (r.leave_type, str(r.from_date), str(r.to_date), float(r.total_leave_days))
            for r in rows
        ]

    def days_by_type(self):
        totals = {}
        for leave_type, _from, _to, days in self.submitted():
            totals[leave_type] = totals.get(leave_type, 0) + days
        return totals

    def balance(self, leave_type):
        return float(get_leave_balance_on(self.emp, leave_type, ALLOC_TO))

    # ------------------------------------------------------------------ tests
    def test_no_split_when_el_balance_is_enough(self):
        self.allocate(EL, 10)
        self.allocate(CL, 20)
        self.apply(START, add_days(START, 4))            # 5 days

        self.assertEqual(self.submitted(), [(EL, START, add_days(START, 4), 5.0)])
        self.assertEqual(self.balance(EL), 5.0)
        self.assertEqual(self.balance(CL), 20.0)

    def test_split_el_then_cl(self):
        self.allocate(EL, 3)
        self.allocate(CL, 20)
        self.apply(START, add_days(START, 4))            # 5 days, EL covers only 3

        self.assertEqual(self.submitted(), [
            (EL, START, add_days(START, 2), 3.0),
            (CL, add_days(START, 3), add_days(START, 4), 2.0),
        ])
        self.assertEqual(self.balance(EL), 0.0)
        self.assertEqual(self.balance(CL), 18.0)

    def test_split_el_cl_then_lwp(self):
        self.allocate(EL, 1)
        self.allocate(CL, 1)
        self.apply(START, add_days(START, 4))            # 5 days: 1 EL + 1 CL + 3 LWP

        self.assertEqual(self.submitted(), [
            (EL, START, START, 1.0),
            (CL, add_days(START, 1), add_days(START, 1), 1.0),
            (LWP, add_days(START, 2), add_days(START, 4), 3.0),
        ])
        self.assertEqual(self.balance(EL), 0.0)
        self.assertEqual(self.balance(CL), 0.0)

    def test_all_casual_when_el_balance_is_zero(self):
        self.allocate(CL, 20)                            # no EL allocation at all
        self.apply(START, add_days(START, 4))

        self.assertEqual(self.submitted(), [(CL, START, add_days(START, 4), 5.0)])
        self.assertEqual(self.balance(CL), 15.0)

    def test_pending_open_applications_reduce_available_el(self):
        self.allocate(EL, 10)
        self.allocate(CL, 20)
        # an Open (not yet approved) EL application for 4 days, different dates
        self.apply("2030-03-20", "2030-03-23", status="Open", submit=False)
        # approving 8 days now: only 10 - 4 = 6 EL days are really available
        self.apply(START, add_days(START, 7))

        self.assertEqual(self.days_by_type(), {EL: 6.0, CL: 2.0})

    def test_half_day_boundary_between_el_and_cl(self):
        # EL 2.5: day 3 is half EL and half CL. Needs HRMS to accept two half-day
        # applications on the same date; if this test fails with an overlap error,
        # that is the known limitation, not a problem with the other tests.
        self.allocate(EL, 2.5)
        self.allocate(CL, 20)
        self.apply(START, add_days(START, 4))            # 5 days

        self.assertEqual(self.days_by_type(), {EL: 2.5, CL: 2.5})
        self.assertEqual(self.balance(EL), 0.0)
        self.assertEqual(self.balance(CL), 17.5)

    def test_real_case_55_days_el_17_5_cl_70(self):
        self.allocate(EL, 17.5)
        self.allocate(CL, 70)
        self.apply(START, add_days(START, 54))           # 55 days

        self.assertEqual(self.days_by_type(), {EL: 17.5, CL: 37.5})
        self.assertEqual(self.balance(EL), 0.0)
        self.assertEqual(self.balance(CL), 32.5)

    def test_cancelling_original_cancels_split_applications(self):
        if not self.has_cancel_script:
            self.skipTest("Server Script '%s' not created yet" % CANCEL_SCRIPT)

        self.allocate(EL, 3)
        self.allocate(CL, 20)
        original = self.apply(START, add_days(START, 4))
        self.assertEqual(len(self.submitted()), 2)

        original.reload()
        original.cancel()

        self.assertEqual(self.submitted(), [])
        self.assertEqual(self.balance(EL), 3.0)
        self.assertEqual(self.balance(CL), 20.0)