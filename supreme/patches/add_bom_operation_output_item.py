import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def execute():
    create_custom_fields({
        "BOM Operation": [
            {
                "fieldname": "custom_output_item",
                "label": "Output Item (this operation)",
                "fieldtype": "Link",
                "options": "Item",
                "insert_after": "workstation",
                "in_list_view": 1,
                "description": "Semi-finished item produced by this operation, e.g. SF-Test1-001. Leave empty at the last operation to use the finished item.",
            }
        ]
    })