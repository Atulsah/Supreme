import frappe

# Production Roll me jis field se ye DocType linked hai
LINK_FIELDS = {
    "Work Order": "work_order",
    "Job Card": "job_card",
    "Batch": "batch_no",
}


def delete_production_roll(doc, method=None):
    """Work Order / Job Card / Batch delete hone par uske Production Rolls delete karo."""
    field = LINK_FIELDS.get(doc.doctype)
    if not field:
        return

    rolls = frappe.get_all(
        "Production Roll",
        filters={field: doc.name},
        fields=["name", "docstatus"],
    )

    for r in rolls:
        # Submitted roll ko pehle cancel karna padta hai
        if r.docstatus == 1:
            roll = frappe.get_doc("Production Roll", r.name)
            roll.flags.ignore_permissions = True
            roll.cancel()

        frappe.delete_doc(
            "Production Roll",
            r.name,
            force=1,
            ignore_permissions=True,
        )