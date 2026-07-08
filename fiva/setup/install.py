"""Branding de FIVA aplicado automáticamente.

Se ejecuta tras instalar la app (`after_install`) y tras cada
migración (`after_migrate`), de modo que la marca (logo, nombre,
favicon) queda configurada de forma reproducible en cualquier
sitio donde se instale `fiva`, incluido el de producción.
"""

import frappe

# Rutas servidas desde fiva/public tras `bench build`
FIVA_LOGO = "/assets/fiva/images/st.jpeg"
FIVA_FAVICON = "/assets/fiva/images/favicon.svg"
FIVA_APP_NAME = "FIVA"


def after_install():
	apply_branding()


def after_migrate():
	apply_branding()


def apply_branding():
	"""Configura logo, nombre y favicon en los singles de Frappe.

	Se usa set_single_value envuelto en try/except por si algún
	campo no existe en una versión concreta de Frappe.
	"""
	_set("Navbar Settings", "app_logo", FIVA_LOGO)
	_set("Website Settings", "app_name", FIVA_APP_NAME)
	_set("Website Settings", "banner_image", FIVA_LOGO)
	_set("Website Settings", "favicon", FIVA_FAVICON)
	_set("Website Settings", "splash_image", FIVA_LOGO)
	frappe.db.commit()


def _set(doctype: str, fieldname: str, value: str):
	try:
		frappe.db.set_single_value(doctype, fieldname, value)
	except Exception:
		frappe.log_error(f"FIVA branding: no se pudo fijar {doctype}.{fieldname}")
