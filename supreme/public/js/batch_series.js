// Batch form
frappe.ui.form.on('Batch', {
    setup(frm) {
        if (frm.doctype !== 'Batch') return;
        frm.set_query('custom_batch_series', () => ({
            filters: { item_code: frm.doc.item }
        }));
    },
    item(frm) {
        if (frm.doctype !== 'Batch') return;
        frm.set_value('custom_batch_series', null);
    }
});

// Transactions: items child table
['Purchase Receipt', 'Purchase Invoice', 'Stock Entry', 'Stock Reconciliation']
.forEach(dt => {
    frappe.ui.form.on(dt, {
        setup(frm) {
            frm.set_query('custom_batch_series', 'items', (doc, cdt, cdn) => ({
                filters: { item_code: locals[cdt][cdn].item_code }
            }));
        }
    });
});