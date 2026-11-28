import frappe
from frappe.model.naming import make_autoname


def set_batch_id_from_series(doc, method=None):
    """Batch save hote waqt series se Batch ID banana."""
    if doc.batch_id or not doc.get("custom_batch_series"):
        return

    s = frappe.db.get_value(
        "Item Batch Series", doc.custom_batch_series,
        ["item_code", "series"], as_dict=True
    )
    if not s:
        frappe.throw(f"Item Batch Series {doc.custom_batch_series} nahi mila")
    if s.item_code != doc.item:
        frappe.throw(f"Series {doc.custom_batch_series} item {doc.item} ki nahi hai")

    doc.batch_id = make_autoname(s.series)


def create_batches_for_rows(doc, method=None):
    """Inward rows mein series choose ki ho aur Batch No khali ho, toh batch banao."""

    # Purchase Invoice mein sirf tab jab Update Stock on ho
    if doc.doctype == "Purchase Invoice" and not doc.get("update_stock"):
        return

    for row in doc.items:
        if row.get("batch_no") or not row.get("custom_batch_series"):
            continue

        # Stock Entry: sirf inward rows (target warehouse wali)
        if doc.doctype == "Stock Entry" and not row.get("t_warehouse"):
            continue

        # Stock Reconciliation: qty 0 wali row par batch nahi
        if doc.doctype == "Stock Reconciliation" and not row.get("qty"):
            continue

        if not frappe.db.get_value("Item", row.item_code, "has_batch_no"):
            continue

        series_item = frappe.db.get_value(
            "Item Batch Series", row.custom_batch_series, "item_code"
        )
        if series_item != row.item_code:
            frappe.throw(
                f"Row {row.idx}: Series {row.custom_batch_series} "
                f"item {row.item_code} ki nahi hai"
            )

        batch_data = {
            "doctype": "Batch",
            "item": row.item_code,
            "custom_batch_series": row.custom_batch_series,
        }
        # Document pehle se saved hai tabhi reference daalo
        if not doc.is_new():
            batch_data["reference_doctype"] = doc.doctype
            batch_data["reference_name"] = doc.name

        batch = frappe.get_doc(batch_data).insert(ignore_permissions=True)
        row.batch_no = batch.name


def link_batch_references(doc, method=None):
    """Pehli baar save ke baad naye batches mein Source Document bhar do."""
    for row in doc.items:
        if not (row.get("batch_no") and row.get("custom_batch_series")):
            continue
        if not frappe.db.get_value("Batch", row.batch_no, "reference_name"):
            frappe.db.set_value("Batch", row.batch_no, {
                "reference_doctype": doc.doctype,
                "reference_name": doc.name,
            })