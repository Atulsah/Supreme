"""
Integration tests for the SGPL year-end transfer (EL -> CL) Server Script:

  "SGPL Leave Year End EL to CL"   (Scheduler Event, cron: 1 April)

Place this file at:  apps/supreme/supreme/tests/test_leave_year_end_transfer.py
Run on a TEST / STAGING site only (see the guide for the command).

How it works
  - The script is run on demand with execute_scheduled_method(), with the clock frozen
    at 1 April 2030 (needs the `freezegun` package; the tests are skipped without it).
  - A throwaway employee gets an EL and a CL allocation for the leave year
    2029-04-01 .. 2030-03-31. The script must then create a new CL allocation for
    2030-04-01 .. 2031-03-31 holding: old CL balance (carried forward) + min(EL balance, 14).

IMPORTANT: the script processes EVERY active employee on the site, not only the test
employee. So after each run these tests delete the Leave Allocations (and their ledger
entries and error logs) that the script created for all other employees. They are
recognised by from_date = 2030-04-01 and a creation date in 2030 (the frozen clock),
so real data is never touched.
"""

import unittest

import frappe

try:  # Frappe v15+/v16
    from frappe.tests import IntegrationTestCase as BaseTestCase
except ImportError:  # older Frappe
    from frappe.tests.utils import FrappeTestCase as BaseTestCase

from hrms.hr.doctype.leave_application.leave_application import get_leave_balance_on

EL = "Earned Leave"
CL = "Casual Leave"

YEAR_END_SCRIPT = "SGPL Leave Year End EL to CL"

OLD_FROM = "2029-04-01"          # leave year that is ending
OLD_TO = "2030-03-31"
NEW_FROM = "2030-04-01"          # leave year that the script creates
NEW_TO = "2031-03-31"
FROZEN_NOW = "2030-04-01 12:00:00"   # midday UTC, so the date is 1 April in any timezone near India

HOLIDAY_LIST = "SGPL-YE-TEST"
HOLIDAY_FROM = "2020-01-01"      # assignment must start in the past (HRMS also looks up "today")
HOLIDAY_TO = "2031-12-31"
CAP = 14


class TestLeaveYearEndTransfer(BaseTestCase):
    # ------------------------------------------------------------------ setup
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")

        try:
            from freezegun import freeze_time
        except ImportError:
            raise unittest.SkipTest(
                "freezegun is not installed. Run: ./env/bin/pip install freezegun (from the bench folder)"
            )
        cls.freeze_time = staticmethod(freeze_time)

        if not frappe.db.exists("Server Script", {"name": YEAR_END_SCRIPT, "disabled": 0}):
            raise AssertionError(
                "Server Script '%s' is missing or disabled. Create/enable it first (Step 4 of the guide)."
                % YEAR_END_SCRIPT
            )
        for leave_type in (EL, CL):
            if not frappe.db.exists("Leave Type", leave_type):
                raise AssertionError("Leave Type '%s' does not exist." % leave_type)

        companies = frappe.get_all("Company", pluck="name")
        cls.company = (
            "Supreme Geotech Private Limited"
            if "Supreme Geotech Private Limited" in companies
            else companies[0]
        )

        if frappe.db.exists("Holiday List", HOLIDAY_LIST):
            frappe.db.set_value("Holiday List", HOLIDAY_LIST,
                                {"from_date": HOLIDAY_FROM, "to_date": HOLIDAY_TO})
        else:
            frappe.get_doc({
                "doctype": "Holiday List",
                "holiday_list_name": HOLIDAY_LIST,
                "from_date": HOLIDAY_FROM,
                "to_date": HOLIDAY_TO,
            }).insert(ignore_permissions=True)

        employee = frappe.get_doc({
            "doctype": "Employee",
            "first_name": "YE Test Employee",
            "gender": "Male",
            "date_of_birth": "1990-01-01",
            "date_of_joining": "2020-01-01",
            "company": cls.company,
            "status": "Active",
        }).insert(ignore_permissions=True)
        cls.emp = employee.name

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
            cls._remove_data_created_for_other_employees()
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

    @classmethod
    def _remove_data_created_for_other_employees(cls):
        """Undo what the script did for real employees while the clock was frozen."""
        names = frappe.get_all(
            "Leave Allocation",
            filters={
                "employee": ["!=", cls.emp],
                "from_date": NEW_FROM,
                "creation": [">=", NEW_FROM],
            },
            pluck="name",
        )
        if names:
            frappe.db.delete("Leave Ledger Entry",
                             {"transaction_type": "Leave Allocation", "transaction_name": ["in", names]})
            frappe.db.delete("Leave Allocation", {"name": ["in", names]})
        try:
            frappe.db.delete("Error Log", {
                "creation": [">=", NEW_FROM],
                "method": ["like", "SGPL EL to CL transfer failed: %"],
            })
        except Exception:
            pass

    def setUp(self):
        frappe.set_user("Administrator")
        self._wipe_leave_data()
        self.script_errors = []

    # ---------------------------------------------------------------- helpers
    def allocate_old_year(self, leave_type, days):
        if not days:
            return
        doc = frappe.get_doc({
            "doctype": "Leave Allocation",
            "employee": self.emp,
            "leave_type": leave_type,
            "from_date": OLD_FROM,
            "to_date": OLD_TO,
            "new_leaves_allocated": days,
        })
        doc.insert(ignore_permissions=True)
        doc.submit()

    def take_el(self, from_date, to_date):
        doc = frappe.get_doc({
            "doctype": "Leave Application",
            "employee": self.emp,
            "leave_type": EL,
            "from_date": from_date,
            "to_date": to_date,
            "status": "Approved",
            "leave_approver": "Administrator",
            "company": self.company,
        })
        doc.insert(ignore_permissions=True)
        doc.submit()

    def run_year_end_script(self):
        script = frappe.get_doc("Server Script", YEAR_END_SCRIPT)
        try:
            with self.freeze_time(FROZEN_NOW):
                script.execute_scheduled_method()
            try:  # keep any error the script logged for OUR employee, to show it on failure
                logs = frappe.get_all(
                    "Error Log",
                    filters={"creation": [">=", NEW_FROM],
                             "method": ["like", "SGPL EL to CL transfer failed: %"]},
                    fields=["method", "error"],
                )
                self.script_errors = [l.error for l in logs if (l.method or "").endswith(self.emp)]
            except Exception:
                self.script_errors = []
        finally:
            self._remove_data_created_for_other_employees()

    def new_allocations(self):
        return frappe.get_all(
            "Leave Allocation",
            filters={"employee": self.emp, "leave_type": CL, "from_date": NEW_FROM, "docstatus": 1},
            fields=["new_leaves_allocated", "unused_leaves", "total_leaves_allocated",
                    "carry_forward", "to_date"],
        )

    def only_new_allocation(self):
        rows = self.new_allocations()
        if not rows:
            self.fail(
                "The script did not create the new Casual Leave allocation. Script error: %s"
                % (self.script_errors[0][-1500:] if self.script_errors else "none found in Error Log")
            )
        self.assertEqual(len(rows), 1, "expected exactly one new CL allocation, got %s" % len(rows))
        return rows[0]

    def balance(self, leave_type, on_date):
        return float(get_leave_balance_on(self.emp, leave_type, on_date))

    # ------------------------------------------------------------------ tests
    def test_transfers_14_when_el_balance_is_above_cap(self):
        self.allocate_old_year(EL, 20)
        self.allocate_old_year(CL, 10)
        self.run_year_end_script()

        alloc = self.only_new_allocation()
        self.assertEqual(float(alloc.new_leaves_allocated), 14.0)       # capped
        self.assertEqual(float(alloc.unused_leaves), 10.0)              # old CL carried forward
        self.assertEqual(float(alloc.total_leaves_allocated), 24.0)
        self.assertEqual(alloc.carry_forward, 1)
        self.assertEqual(str(alloc.to_date), NEW_TO)
        self.assertEqual(self.balance(CL, NEW_TO), 24.0)
        self.assertEqual(self.balance(EL, NEW_TO), 0.0)                 # the other 6 EL days lapse

    def test_transfers_full_balance_when_below_cap(self):
        self.allocate_old_year(EL, 9)
        self.allocate_old_year(CL, 10)
        self.run_year_end_script()

        alloc = self.only_new_allocation()
        self.assertEqual(float(alloc.new_leaves_allocated), 9.0)
        self.assertEqual(float(alloc.total_leaves_allocated), 19.0)

    def test_zero_transfer_still_carries_casual_balance(self):
        self.allocate_old_year(CL, 10)                                  # no EL at all
        self.run_year_end_script()

        alloc = self.only_new_allocation()
        self.assertEqual(float(alloc.new_leaves_allocated), 0.0)
        self.assertEqual(float(alloc.total_leaves_allocated), 10.0)
        self.assertEqual(self.balance(CL, NEW_TO), 10.0)

    def test_el_balance_is_measured_after_leaves_taken(self):
        self.allocate_old_year(EL, 20)
        self.allocate_old_year(CL, 10)
        self.take_el("2030-03-11", "2030-03-18")                        # 8 days used, 12 left
        self.run_year_end_script()

        alloc = self.only_new_allocation()
        self.assertEqual(float(alloc.new_leaves_allocated), 12.0)
        self.assertEqual(float(alloc.total_leaves_allocated), 22.0)

    def test_running_twice_does_not_create_a_duplicate(self):
        self.allocate_old_year(EL, 20)
        self.allocate_old_year(CL, 10)
        self.run_year_end_script()
        self.run_year_end_script()

        alloc = self.only_new_allocation()                              # also asserts exactly one
        self.assertEqual(float(alloc.total_leaves_allocated), 24.0)