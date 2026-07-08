# Manual de Implementación de ERPNext con Docker

> Guía para desplegar **ERPNext** (Frappe) con Docker en **dos fases**:
>
> 1. **Fase 1 — Entorno local:** todo en tu máquina, sin dominio ni SSL, accediendo
>    por `http://erp.localhost:8080`. Sirve para desarrollo, pruebas y validar el setup.
> 2. **Fase 2 — Servidor de producción:** despliegue en un servidor con dominio público
>    y DNS, usando Traefik como reverse proxy + certificados Let's Encrypt (HTTPS).
>
> El trabajo de la Fase 1 (imagen personalizada, `apps.json`) se **reutiliza** en la
> Fase 2; solo cambia la capa de red (proxy/SSL) y la base de datos.
>
> Basado en las instrucciones de la comunidad Frappe (shashank_shirke / RocketQuack),
> adaptado y reestructurado para el proyecto FIVA.

---

## Convenciones del manual

- **Directorio de trabajo del proyecto:** este repositorio, `/home/ivan/FIVA/ERPNext`.
  Para que los comandos sean portables, al inicio de cada sesión de terminal define:

  ```bash
  export FIVA=/home/ivan/FIVA/ERPNext
  ```

- **Estructura de directorios** que crearemos dentro del proyecto:

  ```
  $FIVA/
  ├── frappe_docker/   # Repo oficial clonado (compose, overrides, Containerfile)
  ├── gitops/          # Nuestros archivos de configuración (.env, apps.json, yaml generados)
  └── manual-implementacion-docker.md
  ```

- Los comandos `docker compose` se ejecutan **desde `$FIVA/frappe_docker`** (ahí están
  los `compose.yaml` y `overrides/`). Los archivos `.env` se referencian con ruta
  absoluta `$FIVA/gitops/...`, así que funcionan independientemente de dónde estés.

- Sustituye las contraseñas de ejemplo (`changeit`, `admin`, `AdminPassword`, `123`)
  por credenciales seguras antes de producción. Ver [Anexo 12.2](#122-credenciales-a-cambiar).

---

## Tabla de contenidos

**Común**
- [1. Instalación de Docker](#1-instalación-de-docker)
- [2. Preparar el directorio de trabajo](#2-preparar-el-directorio-de-trabajo)
- [3. Definir apps y construir la imagen](#3-definir-apps-y-construir-la-imagen)

**Fase 1 — Entorno local**
- [4. Configurar el `.env` local](#4-configurar-el-env-local)
- [5. Generar y arrancar el stack local](#5-generar-y-arrancar-el-stack-local)
- [6. Crear el sitio local e instalar apps](#6-crear-el-sitio-local-e-instalar-apps)
- [7. Acceder a ERPNext en local](#7-acceder-a-erpnext-en-local)

**Desarrollo y personalización (app propia `fiva`)**
- [D1. Montar el entorno de desarrollo](#d1-montar-el-entorno-de-desarrollo)
- [D2. Crear la app `fiva`](#d2-crear-la-app-fiva)
- [D3. Personalizar logo y página de login](#d3-personalizar-logo-y-pagina-de-login)
- [D4. Flujo de trabajo (hot-reload)](#d4-flujo-de-trabajo-de-desarrollo)
- [D5. Llevar la app `fiva` a producción](#d5-llevar-la-app-fiva-a-produccion)

**Fase 2 — Servidor de producción**
- [8. Requisitos del servidor y DNS](#8-requisitos-del-servidor-y-dns)
- [9. Instalar Traefik (reverse proxy + SSL)](#9-instalar-traefik-reverse-proxy--ssl)
- [10. Instalar MariaDB](#10-instalar-mariadb)
- [11. Desplegar ERPNext en producción](#11-desplegar-erpnext-en-producción)

**Referencia**
- [12. Anexos](#12-anexos)

---

# Común

Estos tres pasos son iguales para local y producción.

## 1. Instalación de Docker

ERPNext con Docker requiere **Docker Engine** y el plugin `docker compose`.

### 1.A Windows / WSL2

Como este proyecto vive bajo WSL2 (`/home/ivan/...`), trabaja dentro de WSL2:
- Instala **Docker Desktop** y habilita la integración con tu distro WSL, **o**
- Instala **Docker Engine** directamente dentro de la distro WSL (ver 1.B).

> En PowerShell/CMD nativo algunos comandos (`sed`, `openssl`, rutas) no funcionan.
> Ejecuta todo desde la terminal de WSL.

### 1.B Linux

La instalación depende de la distribución. Guía oficial:
- https://docs.docker.com/engine/install/

Para producción, **usa la instalación por repositorio** (no el script de conveniencia).
Luego aplica los **pasos posteriores** para usar Docker sin `sudo` y que arranque con
el sistema:
- https://docs.docker.com/engine/install/linux-postinstall/

Verifica:

```bash
docker --version
docker compose version
```

---

## 2. Preparar el directorio de trabajo

```bash
export FIVA=/home/ivan/FIVA/ERPNext
cd $FIVA
```

### 2.1 Carpeta de configuración (`gitops`)

```bash
mkdir -p $FIVA/gitops
```

Aquí guardaremos nuestros `.env`, `apps.json` y los YAML generados.

> **Buena práctica:** versiona `gitops/` en git, pero **nunca** subas contraseñas en
> texto plano. Añade un `.gitignore` que excluya `*.env` (ver [Anexo 12.4](#124-gitignore-sugerido)).

### 2.2 Clonar `frappe_docker`

```bash
cd $FIVA
git clone https://github.com/frappe/frappe_docker
```

A partir de aquí, los comandos `docker compose` se ejecutan desde:

```bash
cd $FIVA/frappe_docker
```

---

## 3. Definir apps y construir la imagen

Usamos una imagen Docker propia que contiene exactamente las apps que necesitamos.
**La misma imagen sirve para local y producción.**

### 3.1 Crear `apps.json`

Crea `$FIVA/gitops/apps.json` con las apps y sus ramas. Asegúrate de que las versiones
sean **compatibles entre sí** (todas alineadas con la misma versión mayor de Frappe):

```json
[
  {
    "url": "https://github.com/frappe/erpnext",
    "branch": "version-16"
  },
  {
    "url": "https://github.com/frappe/payments",
    "branch": "version-16"
  }
]
```

> Ajusta las ramas a la versión que quieras fijar. Si añades apps personalizadas de
> FIVA, agrégalas aquí con su `url` y `branch`.

### 3.2 Construir la imagen

El **tag** identifica la versión; conviene alinearlo con la versión de ERPNext.
Usaremos `fiva-erpnext:16` como ejemplo (cámbialo a tu gusto).

El `Containerfile` de `images/layered/` lee `apps.json` desde un **secret de Docker**
llamado `apps_json`. Se pasa con `--secret`:

Desde `$FIVA/frappe_docker`:

```bash
docker build \
  --secret id=apps_json,src=$FIVA/gitops/apps.json \
  --build-arg=FRAPPE_PATH=https://github.com/frappe/frappe \
  --build-arg=FRAPPE_BRANCH=version-16 \
  --tag=fiva-erpnext:16 \
  --file=images/layered/Containerfile .
```

> **⚠️ Importante (lección aprendida):** este Containerfile **NO usa** el build-arg
> `APPS_JSON_BASE64`. Si construyes pasando `APPS_JSON_BASE64` en lugar de `--secret`,
> el build **se completa sin error pero genera una imagen solo con Frappe** (sin
> erpnext). Usa siempre `--secret id=apps_json,src=...`.
>
> **⚠️ Caché de secrets:** el contenido de un secret **no** forma parte de la clave de
> caché de Docker. Si cambias `apps.json` y reconstruyes, Docker puede reutilizar la
> capa anterior. Para forzar la reinstalación de apps añade `--no-cache` (o
> `--build-arg CACHE_BUST=$(date +%s)`).
>
> **Verifica** que la imagen contiene las apps esperadas:
>
> ```bash
> docker run --rm fiva-erpnext:16 ls apps/
> # Debe listar: erpnext  frappe  payments
> ```
>
> **Importante:** la rama `FRAPPE_BRANCH` debe ser compatible con las ramas de las
> apps en `apps.json`.
>
> **Avanzado (Fase 2):** en producción puedes construir esta imagen en un pipeline
> CI/CD, publicarla en un registry y traerla con `docker pull` en el servidor sin
> compilarla allí.

---

# Fase 1 — Entorno local

Objetivo: levantar ERPNext en tu máquina **sin dominio ni SSL**, accediendo por
`http://erp.localhost:8080`. Usa una MariaDB en contenedor (incluida) y publica el
puerto HTTP directamente (sin Traefik).

## 4. Configurar el `.env` local

### 4.1 Crear el `.env` desde la plantilla

```bash
cp $FIVA/frappe_docker/example.env $FIVA/gitops/local.env
```

### 4.2 Ajustar los valores

Edita `$FIVA/gitops/local.env`. Para local, los valores clave son:

```env
# Base de datos (MariaDB en contenedor incluido en el stack local)
DB_PASSWORD=123
DB_HOST=
DB_PORT=

# Imagen personalizada construida en el paso 3.3
CUSTOM_IMAGE=fiva-erpnext
CUSTOM_TAG=16

# Puerto en el que se publicará ERPNext en tu máquina
HTTP_PUBLISH_PORT=8080

# Usar la imagen construida localmente en vez de descargarla de un registry
PULL_POLICY=missing
```

Puedes aplicarlo por comandos:

```bash
sed -i 's/^DB_PASSWORD=.*/DB_PASSWORD=123/'        $FIVA/gitops/local.env
sed -i 's/^CUSTOM_IMAGE=.*/CUSTOM_IMAGE=fiva-erpnext/' $FIVA/gitops/local.env
sed -i 's/^CUSTOM_TAG=.*/CUSTOM_TAG=16/'           $FIVA/gitops/local.env
echo 'HTTP_PUBLISH_PORT=8080' >> $FIVA/gitops/local.env
echo 'PULL_POLICY=missing'    >> $FIVA/gitops/local.env
```

> En local **no** usamos `DB_HOST`/`DB_PORT` (la MariaDB del stack se llama `db`), ni
> `SITES_RULE` (no hay Traefik).
>
> **`PULL_POLICY=missing` es importante:** el `compose.yaml` de frappe_docker usa
> `pull_policy: always` por defecto, lo que obliga a Compose a **descargar** la imagen
> personalizada de un registry en cada arranque. Como `fiva-erpnext` solo existe en tu
> máquina, sin esta variable fallaría con `pull access denied for fiva-erpnext`. Con
> `missing`, Compose usa la imagen local y solo descarga si falta.

---

## 5. Generar y arrancar el stack local

### 5.1 Generar el compose

Para local combinamos: MariaDB en contenedor (`compose.mariadb.yaml`), Redis y el
modo **sin proxy** (`compose.noproxy.yaml`), que publica el puerto HTTP.

Desde `$FIVA/frappe_docker`:

```bash
docker compose --project-name fiva-local \
  --env-file $FIVA/gitops/local.env \
  -f compose.yaml \
  -f overrides/compose.mariadb.yaml \
  -f overrides/compose.redis.yaml \
  -f overrides/compose.noproxy.yaml \
  config > $FIVA/gitops/fiva-local.yaml
```

### 5.2 Arrancar

```bash
docker compose --project-name fiva-local -f $FIVA/gitops/fiva-local.yaml up -d
```

**Verificación:** deberían arrancar varios contenedores, incluido `backend` y `db`:

```bash
docker ps
```

---

## 6. Crear el sitio local e instalar apps

Creamos el sitio `erp.localhost` dentro del contenedor `backend`, instalando ERPNext.
`123` es la contraseña de la BD (paso 4.2); `admin` será la del administrador.

```bash
docker compose --project-name fiva-local exec backend \
  bench new-site \
  --mariadb-user-host-login-scope='%' \
  --db-root-password 123 \
  --admin-password admin \
  --install-app erpnext \
  erp.localhost
```

> **Nota:** la antigua opción `--no-mariadb-socket` está **deprecada**; usa
> `--mariadb-user-host-login-scope='%'` (su nombre real). Si el comando falla con
> `No module named 'erpnext'`, la imagen no contiene la app: revisa la sección 3.2
> (build con `--secret`) y recréala.

Instala apps adicionales si las necesitas (ej. Payments):

```bash
docker compose --project-name fiva-local exec backend \
  bench --site erp.localhost install-app payments
```

> El sitio queda como el sitio por defecto. Si creas varios sitios, usa
> `bench use erp.localhost` para fijar el activo.

---

## 7. Acceder a ERPNext en local

El sitio responde al *host* `erp.localhost`. En la mayoría de sistemas `*.localhost`
ya resuelve a `127.0.0.1`; si no, añade esta línea a `/etc/hosts`:

```
127.0.0.1   erp.localhost
```

Abre en el navegador:

```
http://erp.localhost:8080
```

Inicia sesión con el usuario `Administrator` y la contraseña `admin` (paso 6).

### Parar / reanudar el entorno local

```bash
# Parar (mantiene los datos en los volúmenes)
docker compose --project-name fiva-local -f $FIVA/gitops/fiva-local.yaml down

# Reanudar
docker compose --project-name fiva-local -f $FIVA/gitops/fiva-local.yaml up -d
```

> Para **borrar también los datos** (empezar de cero), añade `-v` al `down`.

---

# Desarrollo y personalización (app propia `fiva`)

Objetivo: tener **el código en tu disco** para personalizar ERPNext (logo, página de
login, lógica, reportes) de forma **versionable** y que se pueda **hornear en la imagen
de producción**.

> **Regla de oro de Frappe/ERPNext:** nunca se editan las apps `frappe` ni `erpnext`
> (se sobrescriben en cada actualización). **Toda** personalización vive en una **app
> propia** — aquí `fiva` — que tú controlas. El logo y el login se hacen en `fiva`.

Para desarrollar con el código en el host usamos el **entorno de desarrollo oficial de
frappe_docker**: una imagen-herramienta (`frappe/bench`) con el bench montado en tu
disco y `bench start` (servidor con **hot-reload**). Corre como proyecto Docker
**`fiva-dev`**, independiente del stack `fiva-local`.

| | `fiva-local` (Fase 1) | `fiva-dev` (desarrollo) |
|---|---|---|
| Para qué | Probar la imagen tipo-producción | Escribir y editar código en vivo |
| Código | Horneado en la imagen | **En tu disco** (`development/frappe-bench/apps/`) |
| Servidor | gunicorn (producción) | `bench start` (hot-reload) |
| Acceso | `http://erp.localhost:8080` | `http://dev.localhost:8000` |

## D1. Montar el entorno de desarrollo

Desde `$FIVA/frappe_docker`:

```bash
# 1. Copiar la plantilla del devcontainer (sirve también para VS Code)
cp -r devcontainer-example .devcontainer
cp -r development/vscode-example development/.vscode

# 2. Arrancar los contenedores de desarrollo (mariadb, redis x2, frappe)
docker compose -f .devcontainer/docker-compose.yml --project-name fiva-dev up -d

# 3. Inicializar el bench (clona y compila Frappe; tarda varios minutos)
docker compose --project-name fiva-dev exec frappe \
  bench init --skip-redis-config-generation --frappe-branch version-16 frappe-bench

# 4. Apuntar el bench a la DB y Redis de los contenedores
docker compose --project-name fiva-dev exec frappe bash -lc '
  cd frappe-bench
  bench set-config -g db_host mariadb
  bench set-config -g redis_cache redis://redis-cache:6379
  bench set-config -g redis_queue redis://redis-queue:6379
  bench set-config -g redis_socketio redis://redis-queue:6379
  sed -i "/redis/d" Procfile'

# 5. Descargar erpnext (compila; tarda varios minutos)
docker compose --project-name fiva-dev exec frappe bash -lc '
  cd frappe-bench && bench get-app --branch version-16 erpnext https://github.com/frappe/erpnext'
```

> El bench queda en `$FIVA/frappe_docker/development/frappe-bench/` **en tu disco**.
> Las apps están en `.../apps/{frappe,erpnext,fiva}`.

## D2. Crear la app `fiva`

```bash
# Crear la app (pide título, descripción, publisher, email, licencia)
docker compose --project-name fiva-dev exec frappe bash -lc '
  cd frappe-bench && bench new-app fiva --no-git'

# Crear el sitio de desarrollo con erpnext + fiva y developer_mode
docker compose --project-name fiva-dev exec frappe bash -lc '
  cd frappe-bench
  bench new-site dev.localhost \
    --mariadb-root-password 123 \
    --admin-password admin \
    --mariadb-user-host-login-scope="%" \
    --install-app erpnext \
    --install-app fiva
  bench --site dev.localhost set-config developer_mode 1
  bench use dev.localhost'
```

> **`developer_mode = 1`** es clave: permite exportar DocTypes a archivos, fixtures y
> recarga de cambios. Es lo que diferencia el bench de desarrollo del de producción.

Estructura de la app (todo lo tuyo vive aquí):

```
apps/fiva/fiva/
├── hooks.py            # Punto central: assets, eventos, overrides
├── public/
│   ├── images/         # logo.svg, favicon.svg
│   └── css/            # fiva_web.css
├── setup/install.py    # Branding reproducible (after_install / after_migrate)
├── www/                # Páginas web (override de /login si se desea)
├── templates/          # Plantillas Jinja
└── fiva/               # DocTypes y módulos
```

## D3. Personalizar logo y página de login

Cómo resuelve Frappe v16 el logo del login (investigado en el core):
`get_app_logo()` usa **primero** `Navbar Settings.app_logo`; si está vacío recurre al
hook `app_logo_url`. Como `frappe` **y** `erpnext` ya definen ese hook, lo fiable es
fijar **Navbar Settings** — y lo hacemos de forma reproducible desde la app.

**a) Archivos estáticos** en `apps/fiva/fiva/public/`:
- `images/logo.svg` — logo (navbar + login). Servido en `/assets/fiva/images/logo.svg`.
- `images/favicon.svg` — favicon.
- `css/fiva_web.css` — estilos del login y la web (tarjeta, colores de marca).

**b) `hooks.py`** — registrar assets, favicon y los eventos de branding:

```python
# Branding FIVA
app_logo_url = "/assets/fiva/images/logo.svg"      # navbar Desk + respaldo login
app_include_css = "/assets/fiva/css/fiva_web.css"  # CSS en el Desk
web_include_css = "/assets/fiva/css/fiva_web.css"  # CSS en la web (incl. /login)

website_context = {
    "favicon": "/assets/fiva/images/favicon.svg",
    "splash_image": "/assets/fiva/images/logo.svg",
}

after_install = "fiva.setup.install.after_install"
after_migrate = "fiva.setup.install.after_migrate"
```

**c) `setup/install.py`** — fija logo/nombre/favicon en los *singles* de forma
reproducible (se aplica solo al instalar la app, también en producción):

```python
import frappe

FIVA_LOGO = "/assets/fiva/images/logo.svg"
FIVA_FAVICON = "/assets/fiva/images/favicon.svg"

def after_install(): apply_branding()
def after_migrate(): apply_branding()

def apply_branding():
    _set("Navbar Settings", "app_logo", FIVA_LOGO)      # logo del login
    _set("Website Settings", "app_name", "FIVA")        # "Login to FIVA"
    _set("Website Settings", "banner_image", FIVA_LOGO)
    _set("Website Settings", "favicon", FIVA_FAVICON)
    frappe.db.commit()

def _set(doctype, fieldname, value):
    try: frappe.db.set_single_value(doctype, fieldname, value)
    except Exception: frappe.log_error(f"FIVA branding: {doctype}.{fieldname}")
```

**d) Aplicar y ver el resultado:**

```bash
docker compose --project-name fiva-dev exec frappe bash -lc '
  cd frappe-bench
  bench build --app fiva
  bench --site dev.localhost execute fiva.setup.install.apply_branding
  bench --site dev.localhost clear-cache'
```

> Para **reescribir la página de login entera** (no solo estilizarla), crea
> `apps/fiva/fiva/www/login.html` con tu propio HTML; tiene prioridad sobre la del core.

## D4. Flujo de trabajo de desarrollo

```bash
# Arrancar el servidor de desarrollo (web + socketio + workers + watch)
docker compose --project-name fiva-dev exec frappe bash -lc 'cd frappe-bench && bench start'
```

Accede en **http://dev.localhost:8000**. Si `dev.localhost` no resuelve, añade a
`/etc/hosts`:

```
127.0.0.1   dev.localhost erp.localhost
```

- **Python** (`.py`): el servidor recarga solo (werkzeug con reloader).
- **JS/CSS/imágenes** en `public/`: el proceso `watch` recompila; refresca el navegador.
  (En un build de producción se fija con `bench build --app fiva`.)
- **Cambios de branding en singles** (logo/nombre): re-ejecuta `apply_branding` o
  reinstala la app.

## D5. Llevar la app `fiva` a producción

La app `fiva` se hornea en la imagen igual que erpnext/payments, vía `apps.json`:

1. **Versiona `fiva` en git** y súbela a un repositorio (privado) — `apps.json`
   referencia apps por URL:

   ```bash
   cd $FIVA/frappe_docker/development/frappe-bench/apps/fiva
   git init && git add -A && git commit -m "FIVA: branding inicial (logo + login)"
   git remote add origin git@github.com:TU_ORG/fiva.git
   git push -u origin main
   ```

2. **Añade `fiva` a `$FIVA/gitops/apps.json`:**

   ```json
   [
     { "url": "https://github.com/frappe/erpnext", "branch": "version-16" },
     { "url": "https://github.com/frappe/payments", "branch": "version-16" },
     { "url": "https://github.com/TU_ORG/fiva",      "branch": "main" }
   ]
   ```

3. **Reconstruye la imagen** (sección 3.2, con `--secret` y `--no-cache`) y verifica:

   ```bash
   docker run --rm fiva-erpnext:16 ls apps/   # debe incluir: erpnext frappe fiva payments
   ```

4. **Instala `fiva` en el sitio** (local o producción):

   ```bash
   docker compose --project-name fiva-local exec backend \
     bench --site erp.localhost install-app fiva
   ```

   El branding se aplica solo gracias a `after_install`.

> Si el repo es privado, el `docker build` necesita credenciales para clonarlo
> (token en la URL o `--secret` de git). Para empezar puedes mantener `fiva` en un
> repo privado y construir la imagen en una máquina con acceso.

---

# Fase 2 — Servidor de producción

Objetivo: desplegar en un servidor con **dominio público y DNS**, sirviendo ERPNext
por HTTPS mediante Traefik + Let's Encrypt, con una MariaDB compartida.

> Reutilizamos la **misma imagen** `fiva-erpnext:16` de la Fase 1 (sección 3). En el
> servidor, repite la sección 3 para construirla allí, o publícala en un registry y
> haz `docker pull`.

## 8. Requisitos del servidor y DNS

### 8.1 Recursos

| Recurso | Mínimo recomendado |
|---------|--------------------|
| RAM     | 4 GB               |
| Disco   | 50 GB SSD          |
| CPU     | 2 vCPUs            |

Se recomienda un VPS Linux. Repite en el servidor las secciones **1, 2 y 3** (instalar
Docker, preparar `$FIVA`, clonar `frappe_docker` y construir la imagen).

### 8.2 Dominio y DNS

Necesitas un dominio público y poder crear subdominios. Crea dos registros **A**
(IPv4) o **AAAA** (IPv6) apuntando a la IP del servidor:

| Subdominio               | Uso                             |
|--------------------------|---------------------------------|
| `erp.tu-dominio.com`     | Acceso a ERPNext                |
| `traefik.tu-dominio.com` | Panel de administración Traefik |

> Let's Encrypt necesita que estos subdominios resuelvan públicamente **antes** de
> emitir el certificado.

---

## 9. Instalar Traefik (reverse proxy + SSL)

Traefik enruta tu dominio a ERPNext y gestiona el certificado Let's Encrypt.

### 9.1 Crear `traefik.env`

```bash
touch $FIVA/gitops/traefik.env
echo 'TRAEFIK_DOMAIN=traefik.tu-dominio.com'  > $FIVA/gitops/traefik.env
echo 'EMAIL=admin@tu-dominio.com'            >> $FIVA/gitops/traefik.env
echo 'HASHED_PASSWORD='$(openssl passwd -apr1 changeit | sed -e s/\\$/\\$\\$/g) >> $FIVA/gitops/traefik.env
```

(Sustituye `changeit` por una contraseña segura.) El archivo debería verse así:

```env
TRAEFIK_DOMAIN=traefik.tu-dominio.com
EMAIL=admin@tu-dominio.com
HASHED_PASSWORD=$apr1$K.4gp7RT$4dsR2jdh3D421b5o5fI1dGH/
```

### 9.2 Arrancar Traefik

Desde `$FIVA/frappe_docker`:

```bash
docker compose --project-name traefik \
  --env-file $FIVA/gitops/traefik.env \
  -f overrides/compose.traefik.yaml \
  -f overrides/compose.traefik-ssl.yaml \
  up -d
```

**Verificación:** abre `https://traefik.tu-dominio.com` e inicia sesión con `admin` y
la contraseña del paso 9.1. Debe servirse por HTTPS con certificado válido.

---

## 10. Instalar MariaDB

En producción usamos una MariaDB compartida (contenedor independiente del stack ERPNext).

```bash
echo "DB_PASSWORD=changeit" > $FIVA/gitops/mariadb.env
```

(Sustituye `changeit` por una contraseña segura.) Arranca, desde `$FIVA/frappe_docker`:

```bash
docker compose --project-name mariadb \
  --env-file $FIVA/gitops/mariadb.env \
  -f overrides/compose.mariadb-shared.yaml \
  up -d
```

**Verificación:**

```bash
docker ps
```

---

## 11. Desplegar ERPNext en producción

### 11.1 Crear el `.env` de producción

```bash
cp $FIVA/frappe_docker/example.env $FIVA/gitops/prod.env
```

### 11.2 Ajustar valores

**Base de datos** (`changeit` = contraseña del paso 10):

```bash
sed -i 's/DB_PASSWORD=123/DB_PASSWORD=changeit/g' $FIVA/gitops/prod.env
sed -i 's/DB_HOST=/DB_HOST=mariadb-database/g'     $FIVA/gitops/prod.env
sed -i 's/DB_PORT=/DB_PORT=3306/g'                 $FIVA/gitops/prod.env
```

**Dominio y red:**

```bash
sed -i 's/SITES_RULE=Host(`erp.example.com`)/SITES_RULE=Host(`erp.tu-dominio.com`)/g' $FIVA/gitops/prod.env
echo 'ROUTER=erpnext-prod'        >> $FIVA/gitops/prod.env
echo 'BENCH_NETWORK=erpnext-prod' >> $FIVA/gitops/prod.env
```

**Imagen** (la construida en la sección 3, `fiva-erpnext:16`):

```bash
echo 'CUSTOM_IMAGE=fiva-erpnext' >> $FIVA/gitops/prod.env
echo 'CUSTOM_TAG=16'             >> $FIVA/gitops/prod.env
```

> **`PULL_POLICY`:** si construyes la imagen **en el propio servidor** (sección 3),
> añade `echo 'PULL_POLICY=missing' >> $FIVA/gitops/prod.env` para que use la imagen
> local. Si en cambio la **publicas en un registry** y la traes con `docker pull`,
> deja el valor por defecto (`always`) para que el servidor descargue siempre la
> última versión etiquetada.

### 11.3 Generar el compose de producción

A diferencia del local, aquí usamos los overrides multi-bench con SSL (Traefik), sin
publicar puertos directamente. Desde `$FIVA/frappe_docker`:

```bash
docker compose --project-name erpnext-prod \
  --env-file $FIVA/gitops/prod.env \
  -f compose.yaml \
  -f overrides/compose.redis.yaml \
  -f overrides/compose.multi-bench.yaml \
  -f overrides/compose.multi-bench-ssl.yaml \
  config > $FIVA/gitops/prod.yaml
```

### 11.4 Arrancar

```bash
docker compose --project-name erpnext-prod -f $FIVA/gitops/prod.yaml up -d
docker ps
```

### 11.5 Crear el sitio de producción

Crea `erp.tu-dominio.com` en el contenedor `backend`. Sustituye `changeit` (BD, paso 10)
y `AdminPassword` (administrador):

```bash
docker compose --project-name erpnext-prod exec backend \
  bench new-site --mariadb-user-host-login-scope=% \
  --db-root-password changeit \
  --install-app erpnext \
  --admin-password AdminPassword \
  erp.tu-dominio.com
```

Instala apps adicionales si hace falta:

```bash
docker compose --project-name erpnext-prod exec backend \
  bench --site erp.tu-dominio.com install-app payments
```

### 11.6 Verificación final

Abre:

```
https://erp.tu-dominio.com/
```

Inicia sesión con `Administrator` y la contraseña del paso 11.5.

> Traefik gestiona el certificado Let's Encrypt automáticamente. Según el registrador
> puede tardar unos minutos (normalmente < 5 min) en estar disponible por HTTPS.

---

# 12. Anexos

## 12.1 Resumen de fases

| Fase | Entorno   | Proxy/SSL        | Base de datos        | Acceso                        | Project name   |
|------|-----------|------------------|----------------------|-------------------------------|----------------|
| 1    | Local     | Ninguno (HTTP)   | MariaDB en el stack  | `http://erp.localhost:8080`   | `fiva-local`   |
| 2    | Servidor  | Traefik + LE SSL | MariaDB compartida   | `https://erp.tu-dominio.com`  | `erpnext-prod` |

Pasos comunes a ambas: 1 (Docker), 2 (directorio), 3 (imagen).

## 12.2 Credenciales a cambiar

Reemplaza estos valores de ejemplo por credenciales seguras y únicas:

- **Local:** contraseña de BD (`123`) y admin (`admin`) — secciones 4.2 y 6.
- **Producción:**
  - Panel de Traefik (`changeit`) — sección 9.1.
  - Root de MariaDB (`changeit`) — sección 10.
  - Administrador de ERPNext (`AdminPassword`) — sección 11.5.

## 12.3 Comandos útiles de mantenimiento

```bash
# Ver contenedores
docker ps

# Logs del backend (ajusta el project-name: fiva-local o erpnext-prod)
docker compose --project-name erpnext-prod logs -f backend

# Shell dentro del backend (para comandos bench)
docker compose --project-name erpnext-prod exec backend bash

# Backup del sitio (genera dump de BD + archivos)
docker compose --project-name erpnext-prod exec backend \
  bench --site erp.tu-dominio.com backup --with-files

# Migrar tras actualizar la imagen
docker compose --project-name erpnext-prod exec backend \
  bench --site erp.tu-dominio.com migrate
```

## 12.4 `.gitignore` sugerido

En `$FIVA/.gitignore`, para versionar la configuración sin filtrar secretos ni el
repo clonado:

```gitignore
# Secretos: no versionar archivos de entorno
gitops/*.env

# Compose generados (se regeneran con `docker compose ... config`)
gitops/*.yaml

# Repo oficial clonado (no es nuestro código)
frappe_docker/
```

## 12.5 Flujo de actualización de versión

1. Edita `gitops/apps.json` con las nuevas ramas/versiones.
2. Reconstruye la imagen (sección 3) con un **tag nuevo** (ej. `fiva-erpnext:16.1`).
3. Actualiza `CUSTOM_TAG` en el `.env` correspondiente.
4. Regenera el compose (`... config > ...yaml`) y `up -d`.
5. Ejecuta `bench --site <sitio> migrate`.

> **Antes de actualizar producción**, haz siempre un `backup --with-files` (12.3) y,
> idealmente, prueba la nueva imagen primero en la Fase 1 (local).

## 12.6 Notas importantes

- Define `export FIVA=/home/ivan/FIVA/ERPNext` al abrir cada terminal.
- Ejecuta los `docker compose` desde `$FIVA/frappe_docker`, salvo el `up`/`down`/`logs`
  que apuntan a los YAML generados en `$FIVA/gitops`.
- En el servidor, las rutas `$FIVA` pueden diferir; ajusta la variable a la ruta real
  del proyecto en ese host.
- Las ramas de `apps.json` deben ser compatibles con `FRAPPE_BRANCH` al construir la imagen.
