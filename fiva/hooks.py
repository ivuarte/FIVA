app_name = "fiva"
app_title = "FIVA"
app_publisher = "FIVA SAC"
app_description = "Personalizaciones y branding de FIVA para ERPNext"
app_email = "ivuarte@gmail.com"
app_license = "mit"

# ============================================================
# FIVA · Branding
# ============================================================

# Logo usado en la barra de navegación del Desk y como respaldo
# en la página de login. (El logo definitivo del login se fija
# en Navbar Settings desde setup/install.py, que tiene prioridad.)
app_logo_url = "/assets/fiva/images/st.jpeg"

# CSS de marca en el Desk y en la web pública (incluida /login)
app_include_css = "/assets/fiva/css/fiva_web.css"
web_include_css = "/assets/fiva/css/fiva_web.css"

# Favicon e imagen de marca del sitio web público
website_context = {
	"favicon": "/assets/fiva/images/favicon.svg",
	"splash_image": "/assets/fiva/images/st.jpeg",
}

# Aplica el branding (logo, nombre, favicon) de forma reproducible
# al instalar la app y tras cada migración.
after_install = "fiva.setup.install.after_install"
after_migrate = "fiva.setup.install.after_migrate"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "fiva",
# 		"logo": "/assets/fiva/logo.png",
# 		"title": "FIVA",
# 		"route": "/fiva",
# 		"has_permission": "fiva.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/fiva/css/fiva.css"
# app_include_js = "/assets/fiva/js/fiva.js"

# include js, css files in header of web template
# web_include_css = "/assets/fiva/css/fiva.css"
# web_include_js = "/assets/fiva/js/fiva.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "fiva/public/scss/website"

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
# app_include_icons = "fiva/public/icons.svg"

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
# 	"methods": "fiva.utils.jinja_methods",
# 	"filters": "fiva.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "fiva.install.before_install"
# after_install = "fiva.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "fiva.uninstall.before_uninstall"
# after_uninstall = "fiva.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "fiva.utils.before_app_install"
# after_app_install = "fiva.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "fiva.utils.before_app_uninstall"
# after_app_uninstall = "fiva.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "fiva.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "fiva.notifications.get_notification_config"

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
# 		"fiva.tasks.all"
# 	],
# 	"daily": [
# 		"fiva.tasks.daily"
# 	],
# 	"hourly": [
# 		"fiva.tasks.hourly"
# 	],
# 	"weekly": [
# 		"fiva.tasks.weekly"
# 	],
# 	"monthly": [
# 		"fiva.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "fiva.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "fiva.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "fiva.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "fiva.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["fiva.utils.before_request"]
# after_request = ["fiva.utils.after_request"]

# Job Events
# ----------
# before_job = ["fiva.utils.before_job"]
# after_job = ["fiva.utils.after_job"]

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
# 	"fiva.auth.validate"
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

