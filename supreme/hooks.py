app_name = "supreme"
app_title = "Supreme"
app_publisher = "Atul Sah"
app_description = "Custome app for Supreme"
app_email = "atul.sah7@gmail.com"
app_license = "mit"

required_apps = ["erpnext", "hrms", "india_compliance"]


doctype_js = {
    "Batch": "public/js/batch_series.js",
    "Purchase Receipt": "public/js/batch_series.js",
    "Purchase Invoice": "public/js/batch_series.js",
    "Stock Entry": "public/js/batch_series.js",
    "Stock Reconciliation": "public/js/batch_series.js",
}


fixtures = [
    {
        "dt": "Custom Field",
        "or_filters": [
            # Item, Work Order, Stock Entry, Employee, Sales Order ke saare custom fields
            ["dt", "in", ["Item", "Work Order", "Stock Entry", "Employee", "Sales Order"]],
            # Item Batch Series wale fields
            ["name", "in", [
                "Batch-custom_batch_series",
                "Purchase Receipt Item-custom_batch_series",
                "Purchase Invoice Item-custom_batch_series",
                "Stock Entry Detail-custom_batch_series",
                "Stock Reconciliation Item-custom_batch_series",
            ]],
            # Jis bhi field ka "Module (for export)" = Supreme ho
            ["module", "=", "Supreme"],
        ],
    },
    {
        "dt": "Property Setter",
        "or_filters": [
            ["doc_type", "in", ["Item", "Work Order", "Stock Entry", "Employee", "Sales Order"]],
            ["module", "=", "Supreme"],
        ],
    },
    {
        "dt": "Server Script",
        "filters": [["name", "in", [
            "SGPL Leave Year End EL to CL",
            "SGPL Leave Waterfall EL-CL-LWP",
            "SGPL Leave Cancel Sync",
            "SGPL CL Encashment 56 Days",
            "Production Roll Server Script",
            "Batch Server Script",
            "ServerScript - Stock Entry",
            "Delivery Note roll check",
            "Delivery Note mark rolls dispatched",
            "Delivery Note release rolls",
        ]]],
    },
    {
        "dt": "Client Script",
        "filters": [["name", "in", [
            "Custome Job Card",
            "Custom Sales Order",
            "Delivery Note Client Script",
            
        ]]],
    },
]


doc_events = {
    # == Production Roll == #
    "Work Order": {
        "on_trash": "supreme.api.delete_production_roll",
    },
    "Job Card": {
        "on_trash": "supreme.api.delete_production_roll",
    },

    # == Batch: Production Roll + Item Batch Series dono == #
    "Batch": {
        "before_insert": "supreme.batch.set_batch_id_from_series",
        "on_trash": "supreme.api.delete_production_roll",
    },

    # == Item Batch Series == #
    "Purchase Receipt": {
        "before_validate": "supreme.batch.create_batches_for_rows",
        "after_insert": "supreme.batch.link_batch_references",
    },
    "Purchase Invoice": {
        "before_validate": "supreme.batch.create_batches_for_rows",
        "after_insert": "supreme.batch.link_batch_references",
    },
    "Stock Entry": {
        "before_validate": "supreme.batch.create_batches_for_rows",
        "after_insert": "supreme.batch.link_batch_references",
    },
    "Stock Reconciliation": {
        "before_validate": "supreme.batch.create_batches_for_rows",
        "after_insert": "supreme.batch.link_batch_references",
    },
}