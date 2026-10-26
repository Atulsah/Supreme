app_name = "supreme"
app_title = "Supreme"
app_publisher = "Atul Sah"
app_description = "Custome app for Supreme"
app_email = "atul.sah7@gmail.com"
app_license = "mit"


fixtures = [
    {"dt": "Custom Field", "filters": [["dt", "in", ["Item", "Work Order", "Stock Entry"]]]},
    {"dt": "Property Setter", "filters": [["doc_type", "in", ["Item", "Work Order", "Stock Entry"]]]},
    {
        "dt": "Server Script",
        "filters": [["name", "in", [
            "SGPL Leave Year End EL to CL",
            "SGPL Leave Waterfall EL-CL-LWP",
            "SGPL Leave Cancel Sync",
            "SGPL CL Encashment 56 Days",
            "Production Roll Server Script",
            "Batch Server Script"
        ]]],
    },
    {
        "dt": "Client Script",
        "filters": [["name", "in", [
            "Custome Job Card",
            "Custom Sales Order" 
        ]]],
    }
]

doc_events = {
    "Work Order": {"on_trash": "supreme.api.delete_production_roll"},
    "Job Card": {"on_trash": "supreme.api.delete_production_roll"},
    "Batch": {"on_trash": "supreme.api.delete_production_roll"},
}

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "supreme",
# 		"logo": "/assets/supreme/logo.png",
# 		"title": "Supreme",
# 		"route": "/supreme",
# 		"has_permission": "supreme.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/supreme/css/supreme.css"
# app_include_js = "/assets/supreme/js/supreme.js"

# include js, css files in header of web template
# web_include_css = "/assets/supreme/css/supreme.css"
# web_include_js = "/assets/supreme/js/supreme.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "supreme/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "supreme/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "supreme.utils.jinja_methods",
# 	"filters": "supreme.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "supreme.install.before_install"
# after_install = "supreme.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "supreme.uninstall.before_uninstall"
# after_uninstall = "supreme.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "supreme.utils.before_app_install"
# after_app_install = "supreme.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "supreme.utils.before_app_uninstall"
# after_app_uninstall = "supreme.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "supreme.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "supreme.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["supreme.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"supreme.tasks.all"
# 	],
# 	"daily": [
# 		"supreme.tasks.daily"
# 	],
# 	"hourly": [
# 		"supreme.tasks.hourly"
# 	],
# 	"weekly": [
# 		"supreme.tasks.weekly"
# 	],
# 	"monthly": [
# 		"supreme.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "supreme.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "supreme.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "supreme.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "supreme.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["supreme.utils.before_request"]
# after_request = ["supreme.utils.after_request"]

# Job Events
# ----------
# before_job = ["supreme.utils.before_job"]
# after_job = ["supreme.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"supreme.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

