# FIVA

Software de contabilidad robusto construido sobre **ERPNext / Frappe (version-16)**.
Este repositorio contiene la **app propia `fiva`** (branding + personalizaciones) y
toda la **documentación y configuración de despliegue** en Docker.

> Regla de oro: nunca se edita el core de Frappe/ERPNext. Toda personalización
> (visual y funcional) vive en la app `fiva` de este repo.

## Estructura del repositorio

```
FIVA/
├── fiva/                 # La app Frappe (hooks, branding, setup, DocTypes, assets)
├── deploy/               # Configuración de despliegue
│   ├── apps.json         #   apps que se hornean en la imagen (erpnext + payments + fiva)
│   ├── local.env.example #   plantilla de entorno LOCAL (sin proxy)
│   └── prod.env.example  #   plantilla de entorno PRODUCCIÓN (dominio + HTTPS)
├── docs/
│   ├── despliegue-servidor.md          # ← desplegar en un servidor + flujo git
│   ├── manual-implementacion-docker.md # detalle de la instalación Docker (local y prod)
│   └── guia-personalizacion-codigo.md  # cómo personalizar código, módulos y addons
├── pyproject.toml
└── license.txt
```

## Empezar aquí

- **Desplegar en un servidor y trabajar desde git:** [`docs/despliegue-servidor.md`](docs/despliegue-servidor.md)
- **Instalación Docker paso a paso (local → producción):** [`docs/manual-implementacion-docker.md`](docs/manual-implementacion-docker.md)
- **Personalizar el código (logo, login, módulos, addons):** [`docs/guia-personalizacion-codigo.md`](docs/guia-personalizacion-codigo.md)

## Instalar la app en un bench existente

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app https://github.com/ivuarte/FIVA --branch main
bench --site TU_SITIO install-app fiva
```

## Personalización incluida

- Branding de login y Desk (logo STEFIT HOYOS, colores de marca) vía `hooks.py`
  (`app_logo_url`, `web_include_css`, `website_context`).
- Aplicación reproducible del branding en cualquier sitio mediante
  `after_install` / `after_migrate` → `fiva/setup/install.py`.

## Nota sobre nombres

El **repositorio** se llama `FIVA` y el **módulo de la app** es `fiva` (minúsculas).
`bench get-app` resuelve el nombre real del módulo desde `pyproject.toml`, así que la
diferencia de mayúsculas no supone problema.

## Licencia

MIT — ver [`license.txt`](license.txt).
