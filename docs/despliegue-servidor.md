# Despliegue de FIVA en un servidor Linux con Docker

Guía para llevar FIVA (ERPNext + la app propia `fiva`) desde este repositorio a
un **servidor Linux con Docker**, con dominio público y HTTPS, y para **seguir
desarrollando** contra ese repositorio desde cualquier máquina.

> Complementa a [`manual-implementacion-docker.md`](manual-implementacion-docker.md)
> (detalle fino de cada comando) y a
> [`guia-personalizacion-codigo.md`](guia-personalizacion-codigo.md)
> (cómo personalizar el código). Aquí se describe el **flujo servidor + git**.

---

## 0. Modelo mental

```
   GitHub: ivuarte/FIVA  ──►  app propia `fiva` (branding + personalizaciones)
                                        │
        deploy/apps.json  ─────────────┤ define QUÉ apps lleva la imagen
        (frappe + erpnext + payments + fiva)
                                        ▼
                          Imagen Docker horneada:  fiva-erpnext:16
                                        │
             ┌──────────────────────────┴───────────────────────────┐
             ▼                                                        ▼
   Servidor PRODUCCIÓN (dominio + HTTPS)                 Tu máquina DESARROLLO
   compose + Traefik/Let's Encrypt                       bench dev + hot-reload
```

- **Frappe y ERPNext nunca se editan.** Todo lo tuyo vive en la app `fiva` (este repo).
- La imagen se **hornea** a partir de `deploy/apps.json`, que apunta a este repo.
  Actualizar FIVA en el servidor = `git push` (dev) → **rehornear imagen** + `bench migrate`.
- Los **secretos** (contraseñas, `.env` reales) **no** van al repo. Solo se suben
  las plantillas `*.env.example`.

---

## 1. Requisitos del servidor

- Linux (Ubuntu/Debian recomendado) con acceso `sudo`.
- **Docker Engine + plugin Compose v2** (`docker compose`, no `docker-compose`).
- `git`.
- Un **dominio** apuntando por DNS (registro **A**) a la IP pública del servidor
  (p. ej. `erp.midominio.com`). Puertos **80** y **443** abiertos en el firewall.
- Recomendado: 2 vCPU / 4 GB RAM mínimo para ERPNext.

### 1.1 Instalar Docker (si no está)

```bash
# Docker Engine + Compose plugin (script oficial)
curl -fsSL https://get.docker.com | sudo sh

# Ejecutar docker sin sudo (re-loguea la sesión después)
sudo usermod -aG docker $USER

# Verificar
docker --version && docker compose version
```

---

## 2. Traer el proyecto al servidor

Se necesitan **dos** repositorios: el oficial `frappe_docker` (infra) y **este** repo
(app `fiva` + configs de despliegue en `deploy/`).

```bash
# Carpeta de trabajo en el servidor
mkdir -p ~/FIVA && cd ~/FIVA

# 1) Infra oficial de Frappe
git clone --depth 1 https://github.com/frappe/frappe_docker

# 2) Este repo (app fiva + docs + deploy/)
git clone https://github.com/ivuarte/FIVA
```

Estructura resultante en el servidor:

```
~/FIVA/
├── frappe_docker/          # infra oficial (no se modifica)
├── FIVA/                    # este repo
│   ├── deploy/             # apps.json + plantillas de entorno
│   ├── docs/
│   └── fiva/               # la app
└── gitops/                 # (lo creamos abajo) configs vivas del servidor
```

Prepara la carpeta `gitops/` con los ficheros vivos (a partir de las plantillas):

```bash
cd ~/FIVA
mkdir -p gitops
cp FIVA/deploy/apps.json        gitops/apps.json
cp FIVA/deploy/prod.env.example gitops/prod.env    # editar con valores reales
```

Edita `gitops/prod.env`:
- `DB_PASSWORD` → una contraseña fuerte y única.
- `SITES_RULE=Host(\`erp.midominio.com\`)` → tu dominio real.
- `LETSENCRYPT_EMAIL` → tu email.

> `gitops/prod.env` contiene secretos → **no** lo subas a git (ya está en `.gitignore`).

---

## 3. Hornear la imagen personalizada `fiva-erpnext:16`

La imagen se construye con el `Containerfile` por capas de frappe_docker, que lee
las apps desde un **secret** `apps_json` (⚠️ **no** desde el build-arg
`APPS_JSON_BASE64`, que se ignora). Además, los secrets **no** entran en la caché,
por eso se usa `--no-cache`.

```bash
cd ~/FIVA/frappe_docker

docker build \
  --no-cache \
  --secret id=apps_json,src=$HOME/FIVA/gitops/apps.json \
  --build-arg=FRAPPE_BRANCH=version-16 \
  --tag=fiva-erpnext:16 \
  --file=images/layered/Containerfile .
```

> **¿Repo `fiva` privado?** `bench get-app` dentro del build necesitará credenciales.
> Opciones: (a) hacer el repo público; (b) usar una URL con token en `deploy/apps.json`
> (`https://<TOKEN>@github.com/ivuarte/FIVA`), **sin** commitear ese apps.json con token;
> (c) montar un secret SSH en el build. Lo más simple para empezar: repo público.

Comprueba que la imagen trae erpnext **y** fiva:

```bash
docker run --rm fiva-erpnext:16 ls apps
# Debe listar: frappe  erpnext  payments  fiva
```

---

## 4. Levantar el stack de producción (dominio + HTTPS)

frappe_docker genera el `compose.yaml` combinando *overrides*. Para producción con
Traefik + Let's Encrypt:

```bash
cd ~/FIVA/frappe_docker

docker compose --project-name fiva \
  --env-file $HOME/FIVA/gitops/prod.env \
  -f compose.yaml \
  -f overrides/compose.mariadb.yaml \
  -f overrides/compose.redis.yaml \
  -f overrides/compose.https.yaml \
  config > $HOME/FIVA/gitops/fiva-prod.yaml

# Arrancar
docker compose --project-name fiva -f $HOME/FIVA/gitops/fiva-prod.yaml up -d
```

> Traefik gestiona el certificado automáticamente al primer acceso por HTTPS.
> El DNS de tu dominio **debe** resolver ya a la IP del servidor y los puertos
> 80/443 estar abiertos, o la emisión del certificado fallará.

Estado:

```bash
docker compose --project-name fiva -f $HOME/FIVA/gitops/fiva-prod.yaml ps
```

### 4.1 Alternativa sin dominio (prueba en el servidor)

Para validar antes de tener DNS, usa el modo local (HTTP, puerto directo):

```bash
cp ~/FIVA/FIVA/deploy/local.env.example ~/FIVA/gitops/local.env   # editar DB_PASSWORD
cd ~/FIVA/frappe_docker
docker compose --project-name fiva \
  --env-file $HOME/FIVA/gitops/local.env \
  -f compose.yaml \
  -f overrides/compose.mariadb.yaml \
  -f overrides/compose.redis.yaml \
  -f overrides/compose.noproxy.yaml \
  config > $HOME/FIVA/gitops/fiva-local.yaml
docker compose --project-name fiva -f $HOME/FIVA/gitops/fiva-local.yaml up -d
```

---

## 5. Crear el sitio e instalar FIVA

Con el stack arriba, crea el sitio (su nombre **debe coincidir** con el dominio de
`SITES_RULE` en producción, p. ej. `erp.midominio.com`):

```bash
cd ~/FIVA/frappe_docker
COMPOSE="docker compose --project-name fiva -f $HOME/FIVA/gitops/fiva-prod.yaml"

# Crear sitio con erpnext + fiva
$COMPOSE exec backend \
  bench new-site erp.midominio.com \
    --mariadb-user-host-login-scope='%' \
    --db-root-password 'TU_DB_PASSWORD' \
    --admin-password 'TU_ADMIN_PASSWORD' \
    --install-app erpnext \
    --install-app fiva

# Marcar como sitio por defecto
$COMPOSE exec backend bench use erp.midominio.com
```

> El branding de FIVA (logo, login) se aplica solo, porque `fiva` define
> `after_install`/`after_migrate` en `hooks.py` → `setup/install.py`.

Accede a `https://erp.midominio.com` y entra con `Administrator` + tu admin-password.

---

## 6. Seguir desarrollando (flujo dev → git → servidor)

### 6.1 En tu máquina de desarrollo

El entorno dev (bench con hot-reload) ya tiene la app `fiva` como copia de trabajo
git. Ciclo normal:

```bash
cd .../frappe-bench/apps/fiva
# ...editas hooks.py, CSS, DocTypes, código...
git add -A
git commit -m "FIVA: nueva funcionalidad X"
git push origin main
```

- Cambios **de código** (archivos): viajan por git y se hornean en la imagen.
- Cambios **de configuración en BD** (Navbar/Website Settings, Custom Fields...):
  se reproducen con `after_migrate` (branding) o exportándolos como **fixtures**
  (ver la guía de personalización). Así el servidor los recrea sin tocar la BD a mano.

### 6.2 Publicar los cambios en el servidor

Como la imagen está **horneada**, actualizar = **rehornear + migrar**:

```bash
cd ~/FIVA

# 1) Traer el último código (apps.json/plantillas y la referencia de la app)
(cd FIVA && git pull)

# 2) Rehornear la imagen con la nueva versión de fiva
cd frappe_docker
docker build --no-cache \
  --secret id=apps_json,src=$HOME/FIVA/gitops/apps.json \
  --build-arg=FRAPPE_BRANCH=version-16 \
  --tag=fiva-erpnext:16 \
  --file=images/layered/Containerfile .

# 3) Recrear los contenedores con la imagen nueva
COMPOSE="docker compose --project-name fiva -f $HOME/FIVA/gitops/fiva-prod.yaml"
$COMPOSE up -d

# 4) Aplicar migraciones de esquema y fixtures
$COMPOSE exec backend bench --site erp.midominio.com migrate
```

> **Regla:** en producción **no** se edita código dentro de los contenedores. La
> fuente de verdad es git; el servidor solo consume imágenes horneadas.

---

## 7. Actualizar ERPNext / Frappe

Sube la versión de `FRAPPE_BRANCH` / las ramas en `deploy/apps.json` (p. ej. de
`version-16` a la siguiente), rehornea la imagen (paso 6.2) y ejecuta `bench migrate`.
Como FIVA vive en su propia app, **no se pierde** al actualizar el core.

---

## 8. Backups

```bash
COMPOSE="docker compose --project-name fiva -f $HOME/FIVA/gitops/fiva-prod.yaml"

# Backup con archivos (public/private files)
$COMPOSE exec backend bench --site erp.midominio.com backup --with-files

# Los backups quedan en el volumen 'sites'; cópialos fuera del servidor:
$COMPOSE cp backend:/home/frappe/frappe-bench/sites/erp.midominio.com/private/backups ./backups
```

Programa estos backups (cron) y súbelos a almacenamiento externo (S3, etc.).

---

## 9. Seguridad / checklist de producción

- [ ] `DB_PASSWORD` y `admin-password` **fuertes y únicos** (no los demo `123`/`admin`).
- [ ] `gitops/*.env` **fuera de git** (ya cubierto por `.gitignore`).
- [ ] Firewall: solo 80/443 (y 22 SSH) abiertos; MariaDB/Redis **sin** publicar puertos.
- [ ] DNS del dominio resolviendo a la IP antes de emitir el certificado.
- [ ] Backups automáticos + copia externa verificada.
- [ ] Actualizaciones aplicadas rehorneando imagen (nunca editando contenedores).
- [ ] (Opcional) Registry privado para la imagen `fiva-erpnext` si hay varios nodos.

---

## Referencia rápida de comandos

| Acción | Comando |
|---|---|
| Ver estado | `docker compose --project-name fiva -f gitops/fiva-prod.yaml ps` |
| Logs backend | `... logs -f backend` |
| Consola Frappe | `... exec backend bench --site SITE console` |
| Migrar | `... exec backend bench --site SITE migrate` |
| Reconstruir assets | `... exec backend bench build --app fiva` |
| Parar | `... down` |
