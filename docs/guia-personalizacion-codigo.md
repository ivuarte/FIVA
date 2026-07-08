# Guía de Personalización de ERPNext — App propia `fiva`

> Cómo tener **control total del código** para personalizar ERPNext/Frappe en el
> proyecto FIVA: tanto lo **visual** (logo, login, temas, estilos, scripts de
> formulario) como lo **funcional** (módulos, DocTypes, lógica de negocio, APIs,
> reportes, tareas programadas, addons completos).
>
> Documento complementario al `manual-implementacion-docker.md` (que cubre el
> despliegue). Aquí nos centramos en **desarrollar personalizaciones**.

---

## 0. Regla de oro

> **Nunca se edita el código de `frappe` ni de `erpnext`.** En cada actualización se
> sobrescriben y perderías tus cambios. **Todo** lo tuyo vive en una **app propia**,
> aquí **`fiva`**, que tú versionas en git y horneas en la imagen de producción.

Esto aplica a TODO: un color, un campo nuevo, una validación, un módulo entero. Si te
ves tentado a "tocar erpnext", existe la forma correcta de hacerlo desde `fiva`
(override, custom field, hook…). Esta guía es el catálogo de esas formas.

---

## Tabla de contenidos

1. [Acceso total al código](#1-acceso-total-al-código)
2. [Anatomía de la app `fiva`](#2-anatomía-de-la-app-fiva)
3. [`hooks.py`: el panel de control](#3-hookspy-el-panel-de-control)
4. [Personalizaciones visuales](#4-personalizaciones-visuales)
5. [Personalizaciones funcionales (lógica)](#5-personalizaciones-funcionales-lógica)
6. [Crear un módulo y DocTypes](#6-crear-un-módulo-y-doctypes)
7. [Crear un addon completo (ejemplo integrador)](#7-crear-un-addon-completo-ejemplo-integrador)
8. [De la UI al código: fixtures y Customize Form](#8-de-la-ui-al-código-fixtures-y-customize-form)
9. [Cheat-sheet de comandos](#9-cheat-sheet-de-comandos)
10. [De desarrollo a producción](#10-de-desarrollo-a-producción)

---

## 1. Acceso total al código

### 1.1 Dónde vive todo

En el **entorno de desarrollo** (`fiva-dev`), el código está **en tu disco**:

```
/home/ivan/FIVA/ERPNext/frappe_docker/development/frappe-bench/
├── apps/
│   ├── frappe/      # framework  (solo lectura conceptual — referencia)
│   ├── erpnext/     # ERP        (solo lectura conceptual — referencia)
│   └── fiva/        # ← AQUÍ trabajas tú
├── sites/
│   └── dev.localhost/   # tu sitio de desarrollo
└── env/             # virtualenv de Python
```

Puedes abrir esa carpeta directamente en **VS Code** (hay un `.devcontainer` listo) o
editar los archivos con cualquier editor: son archivos normales en tu sistema.

> **Leer el core es tu mejor documentación.** Para saber cómo se hace algo, mira cómo
> lo hace erpnext: `apps/erpnext/erpnext/...`. Copias el patrón en `fiva`, no editas
> erpnext.

### 1.2 Las tres herramientas de acceso

Todos los comandos se ejecutan dentro del contenedor `frappe`:

```bash
# Prefijo común (desde $FIVA/frappe_docker)
docker compose --project-name fiva-dev exec frappe bash -lc 'cd frappe-bench && <COMANDO>'
```

| Herramienta | Para qué | Ejemplo |
|---|---|---|
| **`bench console`** | Shell Python con acceso a la base de datos y la API de Frappe | `bench --site dev.localhost console` |
| **`bench execute`** | Ejecutar una función concreta de tu código | `bench --site dev.localhost execute fiva.api.mi_funcion` |
| **`bench start` + logs** | Servidor con hot-reload; los errores salen por consola | ver sección 9 |

Ejemplo de `console` (inspeccionar y modificar datos en vivo):

```python
# bench --site dev.localhost console
frappe.get_all("Item", filters={"is_stock_item": 1}, fields=["name", "item_name"], limit=5)
doc = frappe.get_doc("Customer", "CUST-0001")
doc.customer_name = "Nuevo Nombre"
doc.save()
frappe.db.commit()
```

### 1.3 `developer_mode` — el interruptor que lo habilita todo

Tu sitio `dev.localhost` ya tiene `developer_mode = 1`. Esto es lo que hace posible el
desarrollo por código:

- Al crear/editar un **DocType**, **Report**, **Print Format**, etc. desde la UI,
  Frappe **escribe los archivos** (`.json`, `.py`, `.js`) **dentro de tu app** en vez
  de guardarlos solo en la base de datos.
- Muestra trazas de error completas y desactiva cachés agresivas.

> **Nunca** actives `developer_mode` en producción. En producción las
> personalizaciones llegan **horneadas** en la app `fiva`, no se editan en vivo.

---

## 2. Anatomía de la app `fiva`

Mapa de `apps/fiva/fiva/` y para qué sirve cada parte:

```
apps/fiva/fiva/
├── hooks.py            # Registro central: assets, eventos, overrides, fixtures
├── modules.txt         # Lista de módulos de la app (uno por línea)
├── patches.txt         # Migraciones de datos (se ejecutan en `bench migrate`)
│
├── public/             # Recursos estáticos → servidos en /assets/fiva/
│   ├── images/         #   logos, favicon, imágenes
│   ├── css/            #   hojas de estilo
│   └── js/             #   javascript
│
├── www/                # Páginas web públicas/portal (cada ruta = archivo)
│   └── login.html      #   (opcional) override completo de /login
│
├── templates/          # Plantillas Jinja reutilizables (includes, páginas)
│
├── fixtures/           # Registros exportados a JSON (Custom Fields, Roles, etc.)
│
├── setup/install.py    # after_install / after_migrate (branding, datos base)
├── api.py              # Métodos de servidor expuestos (whitelisted)
│
└── <modulo>/           # Un directorio por módulo (ver sección 6)
    ├── doctype/        #   DocTypes del módulo
    ├── report/         #   Reportes
    └── page/           #   Páginas de Desk
```

---

## 3. `hooks.py`: el panel de control

`hooks.py` es el archivo donde "enchufas" tu código al sistema. Categorías clave:

### Recursos visuales
```python
app_include_css = "/assets/fiva/css/fiva_desk.css"   # CSS en el Desk
app_include_js  = "/assets/fiva/js/fiva_desk.js"     # JS en el Desk
web_include_css = "/assets/fiva/css/fiva_web.css"    # CSS en la web (incl. /login)
web_include_js  = "/assets/fiva/js/fiva_web.js"      # JS en la web
app_logo_url    = "/assets/fiva/images/logo.svg"
website_context = {"favicon": "/assets/fiva/images/favicon.svg"}
```

### Scripts de cliente por DocType (formularios)
```python
doctype_js      = {"Sales Invoice": "public/js/sales_invoice.js"}
doctype_list_js = {"Sales Invoice": "public/js/sales_invoice_list.js"}
```

### Lógica de servidor (eventos de documentos)
```python
doc_events = {
    "Sales Invoice": {
        "validate": "fiva.eventos.sales_invoice.validar",
        "on_submit": "fiva.eventos.sales_invoice.al_enviar",
    }
}
```

### Tareas programadas
```python
scheduler_events = {
    "daily":  ["fiva.tareas.cierre_diario"],
    "cron":   {"0 7 * * *": ["fiva.tareas.reporte_matutino"]},
}
```

### Sobrescribir clases y métodos del core
```python
override_doctype_class = {"Sales Invoice": "fiva.overrides.sales_invoice.SalesInvoiceFIVA"}
override_whitelisted_methods = {"frappe.client.get_count": "fiva.api.get_count"}
```

### Exportar customizaciones de UI como código
```python
fixtures = [
    "Custom Field",
    "Property Setter",
    {"dt": "Role", "filters": [["name", "in", ["Contador FIVA"]]]},
]
```

### Permisos, rutas, jinja, sesión
```python
permission_query_conditions = {"Sales Invoice": "fiva.permisos.solo_mi_sucursal"}
website_route_rules = [{"from_route": "/facturas/<name>", "to_route": "factura"}]
jinja = {"methods": ["fiva.utils.jinja.formato_moneda"]}
boot_session = "fiva.boot.extender_boot"
after_install = "fiva.setup.install.after_install"
after_migrate = "fiva.setup.install.after_migrate"
```

> Tras editar `hooks.py` ejecuta `bench --site dev.localhost migrate` (o reinicia
> `bench start`) para que se apliquen los cambios.

---

## 4. Personalizaciones visuales

### 4.1 Logo, favicon y página de login
Ya implementado (ver `manual-implementacion-docker.md`, sección D3). Resumen:
- Archivos en `public/images/` + `app_logo_url` / `website_context` en `hooks.py`.
- Logo del login: se fija en **Navbar Settings** desde `setup/install.py` (reproducible).
- Estilos del login: `public/css/fiva_web.css` cargado por `web_include_css`.
- Reescribir el login entero: crear `www/login.html`.

### 4.2 CSS/JS: Desk vs Web
Frappe tiene dos "mundos":
- **Desk** (la aplicación interna `/app`) → `app_include_css` / `app_include_js`.
- **Web/Portal** (páginas públicas, login, portal de cliente) → `web_include_css` / `web_include_js`.

Crea el archivo en `public/css/` o `public/js/`, regístralo en `hooks.py`, y ejecuta
`bench build --app fiva`. En desarrollo el proceso `watch` recompila solo.

### 4.3 Temas y colores del Desk
- **Sin código (rápido):** *Settings → Workspace/Theme*, o el selector de tema del usuario.
- **Con código (marca global):** SCSS de tema de website:
  ```python
  # hooks.py
  website_theme_scss = "fiva/public/scss/website"
  ```
  y creas `public/scss/website.scss` con tus variables de Bootstrap/marca.

### 4.4 Barra de navegación, footer y marca
- **Navbar Settings** (Desk): logo, items del menú de ayuda, dropdowns.
- **Website Settings**: nombre de marca, banner, footer, redes sociales.
- Ambos son *singles*; los fijas de forma reproducible en `setup/install.py`
  (`frappe.db.set_single_value(...)`) o como **fixtures**.

### 4.5 Scripts de formulario (comportamiento visual de un DocType)
Lo más habitual para "que la pantalla X haga Y". Archivo en `public/js/` y registro en
`doctype_js`:

```javascript
// apps/fiva/fiva/public/js/sales_invoice.js
frappe.ui.form.on("Sales Invoice", {
    refresh(frm) {
        // Botón personalizado
        frm.add_custom_button("Recalcular FIVA", () => {
            frappe.msgprint("Acción personalizada de FIVA");
        });
    },
    customer(frm) {
        // Reacciona al cambiar el cliente
        if (frm.doc.customer) {
            frm.set_value("remarks", `Cliente: ${frm.doc.customer}`);
        }
    },
});
```

```python
# hooks.py
doctype_js = {"Sales Invoice": "public/js/sales_invoice.js"}
```

### 4.6 Páginas web / portal
Cada archivo en `www/` es una ruta. `www/precios.html` → `https://tu-sitio/precios`.
Para lógica, añade `www/precios.py` con una función `get_context(context)`.

---

## 5. Personalizaciones funcionales (lógica)

### 5.1 Eventos de documento (la vía principal)
Para ejecutar lógica cuando un documento se valida, guarda, envía, cancela, etc.

```python
# apps/fiva/fiva/eventos/sales_invoice.py
import frappe
from frappe import _

def validar(doc, method):
    # Se ejecuta en cada guardado, antes de persistir
    if doc.grand_total <= 0:
        frappe.throw(_("El total debe ser mayor que cero"))

def al_enviar(doc, method):
    # Se ejecuta al hacer Submit
    frappe.msgprint(_("Factura {0} enviada").format(doc.name))
```

```python
# hooks.py
doc_events = {
    "Sales Invoice": {
        "validate": "fiva.eventos.sales_invoice.validar",
        "on_submit": "fiva.eventos.sales_invoice.al_enviar",
    }
}
```

Eventos disponibles: `before_insert`, `after_insert`, `validate`, `before_save`,
`on_update`, `before_submit`, `on_submit`, `on_cancel`, `on_trash`, etc.

### 5.2 Métodos de API (servidor, llamables desde JS o HTTP)
```python
# apps/fiva/fiva/api.py
import frappe

@frappe.whitelist()
def resumen_ventas(desde, hasta):
    return frappe.db.sql("""
        SELECT customer, SUM(grand_total) AS total
        FROM `tabSales Invoice`
        WHERE docstatus = 1 AND posting_date BETWEEN %s AND %s
        GROUP BY customer
    """, (desde, hasta), as_dict=True)
```

Se invoca desde JS (`frappe.call({method: "fiva.api.resumen_ventas", args: {...}})`) o
por HTTP (`/api/method/fiva.api.resumen_ventas`).

### 5.3 Tareas programadas (cron)
```python
# apps/fiva/fiva/tareas.py
import frappe

def cierre_diario():
    frappe.logger().info("FIVA: ejecutando cierre diario")
    # ... lógica ...
```
```python
# hooks.py
scheduler_events = {"daily": ["fiva.tareas.cierre_diario"]}
```

### 5.4 Sobrescribir el comportamiento de un DocType del core
Cuando necesitas cambiar la lógica de, p. ej., `Sales Invoice`, **sin tocar erpnext**:

```python
# apps/fiva/fiva/overrides/sales_invoice.py
from erpnext.accounts.doctype.sales_invoice.sales_invoice import SalesInvoice

class SalesInvoiceFIVA(SalesInvoice):
    def validate(self):
        super().validate()
        # tu lógica adicional, hereda todo lo de erpnext
        self.aplicar_reglas_fiva()

    def aplicar_reglas_fiva(self):
        ...
```
```python
# hooks.py
override_doctype_class = {"Sales Invoice": "fiva.overrides.sales_invoice.SalesInvoiceFIVA"}
```

### 5.5 Reportes
- **Query Report** (SQL): se crea desde *New → Report*, tipo *Query Report*. Con
  `developer_mode`, se exporta a `apps/fiva/fiva/<modulo>/report/<nombre>/`.
- **Script Report** (Python): igual, pero la lógica va en un `.py` con `def execute(filters)`.

### 5.6 Permisos a nivel de fila
```python
# apps/fiva/fiva/permisos.py
def solo_mi_sucursal(user):
    sucursal = frappe.db.get_value("User", user, "branch")
    return f"`tabSales Invoice`.branch = {frappe.db.escape(sucursal)}"
```
```python
# hooks.py
permission_query_conditions = {"Sales Invoice": "fiva.permisos.solo_mi_sucursal"}
```

---

## 6. Crear un módulo y DocTypes

Un **DocType** es el bloque fundamental de Frappe: define una tabla, su formulario, su
API y su lógica. Un **módulo** agrupa DocTypes/reportes relacionados (≈ un "addon").

### 6.1 Crear un módulo
Un módulo se declara añadiéndolo a `modules.txt` y existiendo como carpeta:

```bash
# Opción por código: añadir el módulo a modules.txt
docker compose --project-name fiva-dev exec frappe bash -lc '
  cd frappe-bench
  echo "Contabilidad FIVA" >> apps/fiva/fiva/modules.txt'
```

O por UI: *New → Module Def*, nombre "Contabilidad FIVA", app `fiva`. Con
`developer_mode`, Frappe crea la carpeta del módulo en la app.

### 6.2 Crear un DocType (flujo recomendado: UI + developer_mode)
1. Abre `http://dev.localhost:8000/app/doctype/new`.
2. Rellena: **Name** (p. ej. `Solicitud de Gasto`), **Module** = un módulo de `fiva`.
3. Añade campos (Field Type, Label, etc.), permisos y opciones.
4. Guarda. Como `developer_mode=1`, Frappe **escribe los archivos en la app**:
   ```
   apps/fiva/fiva/contabilidad_fiva/doctype/solicitud_de_gasto/
   ├── solicitud_de_gasto.json   # definición (campos, permisos)
   ├── solicitud_de_gasto.py     # controlador (lógica de servidor)
   ├── solicitud_de_gasto.js     # script de formulario (cliente)
   └── test_solicitud_de_gasto.py
   ```
5. Esos archivos ya son **tu código versionable**. La lógica va en el `.py`:

   ```python
   # solicitud_de_gasto.py
   import frappe
   from frappe.model.document import Document

   class SolicitudDeGasto(Document):
       def validate(self):
           if self.monto <= 0:
               frappe.throw("El monto debe ser positivo")
   ```

> **Alternativa por consola:** también puedes crear DocTypes programáticamente, pero el
> flujo UI + `developer_mode` es el estándar y el más rápido.

### 6.3 Aplicar el DocType a la base de datos
```bash
docker compose --project-name fiva-dev exec frappe bash -lc '
  cd frappe-bench && bench --site dev.localhost migrate'
```

---

## 7. Crear un addon completo (ejemplo integrador)

"Addon" = un módulo con DocTypes + lógica + UI + permisos, todo en `fiva`. Pasos típicos
para una funcionalidad nueva (p. ej. *Control de Anticipos*):

1. **Módulo**: añade "Control de Anticipos" a `modules.txt`.
2. **DocType(s)**: crea `Anticipo` (UI + developer_mode) con sus campos y permisos.
3. **Lógica de servidor**: validaciones en `anticipo.py`; eventos en `doc_events` si
   debe reaccionar a documentos de erpnext.
4. **UI**: script de formulario en `anticipo.js` (botones, automatismos).
5. **API**: métodos en `api.py` para integraciones o el portal.
6. **Reporte**: un Query/Script Report "Anticipos pendientes".
7. **Permisos**: rol "Tesorería FIVA" (exportado como fixture).
8. **Datos base**: registros iniciales en `setup/install.py` (`after_install`).
9. **Workspace**: una página de inicio del módulo (exportada como fixture).
10. `bench migrate` + `bench build` → probar en `dev.localhost`.

Todo queda dentro de `apps/fiva/` → un solo repo, versionable y horneable a producción.

---

## 8. De la UI al código: fixtures y Customize Form

Muchas personalizaciones se hacen cómodamente por la **interfaz**, pero por defecto se
guardan **solo en la base de datos** (no en tu app). Para versionarlas y llevarlas a
producción, se exportan como **fixtures**.

### 8.1 Customize Form (campos y propiedades sobre DocTypes existentes)
Para añadir un campo a `Customer`, `Sales Invoice`, etc. **sin** sobrescribir el DocType:
1. *Customize Form* → eliges el DocType → añades **Custom Field** o cambias propiedades
   (genera **Property Setter**).
2. Estos cambios son registros `Custom Field` / `Property Setter` en la DB.

### 8.2 Exportarlos a código (fixtures)
```python
# hooks.py
fixtures = [
    "Custom Field",
    "Property Setter",
    {"dt": "Role", "filters": [["name", "in", ["Tesorería FIVA"]]]},
    {"dt": "Workspace", "filters": [["module", "=", "Control de Anticipos"]]},
    "Client Script",
    "Print Format",
]
```
```bash
# Exporta los registros a apps/fiva/fiva/fixtures/*.json
docker compose --project-name fiva-dev exec frappe bash -lc '
  cd frappe-bench && bench --site dev.localhost export-fixtures'
```

Al instalar/migrar `fiva` en otro sitio (incluida producción), esos fixtures se
**reimportan automáticamente**. Así, lo que hiciste por UI viaja como código.

> Regla práctica: **lógica y estructura** → archivos en la app (DocTypes, .py, hooks).
> **Configuración hecha por UI** (custom fields, roles, workspaces, print formats) →
> **fixtures**.

---

## 9. Cheat-sheet de comandos

Prefijo: `docker compose --project-name fiva-dev exec frappe bash -lc 'cd frappe-bench && ...'`

```bash
# --- Servidor de desarrollo ---
bench start                                   # web + workers + watch (hot-reload)

# --- Aplicar cambios ---
bench --site dev.localhost migrate            # aplica DocTypes nuevos + patches + fixtures
bench build --app fiva                         # recompila JS/CSS de la app
bench --site dev.localhost clear-cache         # limpia cachés

# --- Inspección / depuración ---
bench --site dev.localhost console             # shell Python
bench --site dev.localhost execute fiva.api.resumen_ventas --kwargs '{"desde":"2026-01-01","hasta":"2026-12-31"}'
bench --site dev.localhost mariadb             # consola SQL

# --- Apps y sitios ---
bench new-app <nombre>                          # crear otra app
bench --site dev.localhost install-app fiva     # instalar app en el sitio
bench --site dev.localhost list-apps            # apps instaladas

# --- UI -> código ---
bench --site dev.localhost export-fixtures      # exporta fixtures a la app
bench --site dev.localhost reload-doctype "Sales Invoice"
```

---

## 10. De desarrollo a producción

El ciclo completo, uniendo esta guía con el `manual-implementacion-docker.md`:

1. **Desarrollas** en `fiva-dev` (`dev.localhost`) con hot-reload y `developer_mode`.
2. **Exportas** lo hecho por UI a fixtures y confirmas que `migrate` + `build` aplican
   todo limpio en `dev.localhost`.
3. **Versionas** `apps/fiva` en git y lo subes a un repo (privado).
4. **Añades** `fiva` a `gitops/apps.json` y **reconstruyes la imagen**
   (`docker build --secret id=apps_json,... --no-cache`).
5. **Despliegas**: en el sitio de producción, `bench --site <sitio> install-app fiva`
   (o `migrate` si ya estaba). Los fixtures y `after_install` aplican tus
   personalizaciones automáticamente.

> Resultado: las personalizaciones visuales y funcionales que desarrollaste con acceso
> total al código llegan a producción **reproducibles y versionadas**, sin tocar nunca
> el core ni configurar nada a mano en el servidor.

---

### Referencias del core (tu mejor documentación)
- Cómo erpnext define hooks: `apps/erpnext/erpnext/hooks.py`
- Ejemplos de controladores: `apps/erpnext/erpnext/accounts/doctype/sales_invoice/sales_invoice.py`
- Ejemplos de scripts de formulario: `apps/erpnext/erpnext/**/*.js`
- Framework: `apps/frappe/frappe/` (model, www, core/doctype)
