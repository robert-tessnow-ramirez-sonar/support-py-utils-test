# nemo dockersq

Create and manage SonarQube instances with Docker.

## Table of Contents

- [Commands](#commands)
- [start](#start)
  - [Basic Usage](#basic-usage)
  - [Enterprise License Activation](#enterprise-license-activation)
  - [MSSQL Database Backend](#mssql-database-backend)
  - [Oracle Database Backend](#oracle-database-backend)
  - [Environment Files](#environment-files)
  - [Keycloak SAML SSO](#keycloak-saml-sso)
  - [JFrog Enterprise Builds](#jfrog-enterprise-builds)
  - [Nginx Reverse Proxy](#nginx-reverse-proxy)
  - [Other Start Options](#other-start-options)
- [stop](#stop)
- [logs](#logs)
- [ls](#ls)
- [nuke](#nuke)

## Commands

```bash
usage: nemo dockersq

create and manager sq instances with docker

positional arguments:
  COMMAND
    start     create and start dockersq containers
    stop      stop running dockersq containers (volumes are preserved)
    logs      get logs from dockersq containers
    nuke      delete dockersq containers and volumes
    ls        list dockersq containers and volumes
```

## start

Create and start SonarQube (and DB) docker containers.

### Basic Usage

```bash
# sonarqube:2025.3.1-enterprise with h2 db
nemo dockersq start 2025.3.1-enterprise

# sonarqube:enterprise with postgres db
nemo dockersq start enterprise postgres

# sonarqube:2025.1.1-developer with postgres:15 db 
nemo dockersq start 2025.1.1-developer postgres:15
```

### Enterprise License Activation

Pass `--set_license` to automatically fetch and activate the enterprise edition test license after startup:

```bash
nemo dockersq start enterprise --set_license
```

When `--set_license` is used, `nemo` will:

1. Fetch the test license from the [`SonarSource/licenses`](https://github.com/SonarSource/licenses) repo (`edition_testing/ee.txt`, line 4)
2. Poll `GET /api/system/status` until `status` is `UP` (same readiness check as SAML auto-configuration)
3. Call `POST /api/editions/set_license` and verify a `200` response

A confirmation message is printed on success:

```
SonarQube license activated successfully.
```

> **API note:** The newer `POST /api/v2/entitlements/online-activation` endpoint is intentionally **not used**. That endpoint phones home to Sonar's license server and validates the server ID, which will always fail for a locally-running Docker instance (server ID mismatch). The older `api/editions/set_license` endpoint performs offline activation and has no such constraint.

**GitHub token**: a personal access token with read access to `SonarSource/licenses` is required. Set it via the `GITHUB_TOKEN` environment variable and no further input is needed:

```bash
export GITHUB_TOKEN=<your-github-token>
nemo dockersq start enterprise --set_license
```

If `GITHUB_TOKEN` is not set, `nemo` will prompt you to create one and enter it interactively:

```
GITHUB_TOKEN is not set. A GitHub personal access token with read access to
github.com/SonarSource/licenses is required to fetch the enterprise license.

Create one at:
  https://github.com/settings/tokens/new?scopes=repo&description=dockersq-license

Enter your GitHub token (or Ctrl+C to cancel):
```

### MSSQL Database Backend

The `Sonar-CloudFlare-Inspection-Cert.crt` cert is bundled in the repo and injected automatically into the MSSQL client build.

**macOS only** — the MSSQL Docker image is pulled from `mcr.microsoft.com`, which also goes through the Cloudflare proxy. Add the cert to the Docker engine's trust store once so the image pull succeeds:

```bash
mkdir -p ~/.docker/certs.d/mcr.microsoft.com
cp /path/to/Sonar-CloudFlare-Inspection-Cert.crt \
  ~/.docker/certs.d/mcr.microsoft.com/ca.crt

# restart your docker engine, for example with colima:
colima restart
```

Create and start SonarQube with an MSSQL backend:

```bash
# sonarqube:enterprise with mssql 2022 (default) db
nemo dockersq start enterprise mssql

# sonarqube:2026.1.0-enterprise with mssql:2019 db
nemo dockersq start 2026.1.0-enterprise mssql:2019
```

### Oracle Database Backend

Create and start SonarQube with an Oracle backend using [gvenzl/oracle-free](https://hub.docker.com/r/gvenzl/oracle-free):

```bash
# sonarqube:enterprise with Oracle 23ai Free (default)
nemo dockersq start enterprise oracle

# sonarqube:enterprise with a specific Oracle image tag
nemo dockersq start enterprise oracle:23-full
```

The Oracle container uses the `FREEPDB1` pluggable database. A `sonar` user is automatically created with the privileges required by SonarQube. The Oracle listener is exposed on host port `1521`.

> **Note:** The Oracle Free image is large (~1.5 GB for the slim variant). The first start may take several minutes while the image is pulled and the database is initialized.

### Environment Files

Configure SonarQube properties using a `.env` file:

```bash
nemo dockersq start enterprise postgres --env_file /path/to/.env
```

### Keycloak SAML SSO

`--keycloak` starts a Keycloak identity provider pre-configured with a SonarQube SAML realm. After both services are up, SAML is automatically configured in SonarQube (IdP settings, certificate, group mapping). A test user `sonaruser / sonaruser` (member of group `opsteam`) is created in the realm.

```bash
# start with Keycloak SAML SSO
nemo dockersq start enterprise postgres --keycloak

# specify a custom Keycloak image tag (default: latest)
nemo dockersq start enterprise postgres --keycloak --keycloak_tag 24.0.5

# custom admin credentials (default: admin / admin)
nemo dockersq start enterprise postgres --keycloak --keycloak_admin myadmin --keycloak_admin_password secret

# expose Keycloak on a different host port (default: 8080)
nemo dockersq start enterprise postgres --keycloak --keycloak_port 8888

# bring your own realm export JSON
nemo dockersq start enterprise postgres --keycloak --keycloak_realm_file /path/to/realm.json
```

### JFrog Enterprise Builds

`--sq_version` builds a custom SonarQube Enterprise Docker image by downloading a versioned artifact directly from JFrog/Repox instead of pulling from Docker Hub. A JFrog identity token with read access to `sonarsource-private-builds` is required.

```bash
# auto-resolve and build the latest enterprise version from JFrog
nemo dockersq start --sq_version --jfrog_token $JFROG_TOKEN

# build a specific enterprise version from JFrog
nemo dockersq start --sq_version 2026.2.0.121052 --jfrog_token $JFROG_TOKEN

# token can also be set via env var (no --jfrog_token flag needed)
export JFROG_TOKEN=<your-token>
nemo dockersq start --sq_version 2026.2.0.121052

# combine with postgres db
nemo dockersq start --sq_version 2026.2.0.121052 postgres --jfrog_token $JFROG_TOKEN
```

When `--sq_version` is passed without a value, `nemo` queries the Artifactory storage API to find the latest available version before building. Valid version numbers are the folder names visible in the `sonarqube-enterprise` repository on [repox.jfrog.io](https://repox.jfrog.io/ui/repos/tree/General/sonarsource-private-builds/com/sonarsource/sonarqube/sonarqube-enterprise) (e.g. `2026.2.0.121052`).

### Nginx Reverse Proxy

`--nginx` starts a dedicated nginx container, which will run a reverse proxy with HTTPS forwarding to SonarQube. HTTP (`:80`) redirects to HTTPS (`:443`) by default.

```bash
# sonarqube with DB and reverse proxy, using auto-generated cert and key
nemo dockersq start enterprise postgres --nginx

# pass your own cert and key
nemo dockersq start enterprise postgres --nginx --nginx_cert /path/to/tls.crt --nginx_key /path/to/tls.key

# pass your own nginx config file
nemo dockersq start enterprise postgres --nginx --nginx_conf /path/to/nginx.conf
```

### Other Start Options

```bash
# skip pulling images and use local cache only
nemo dockersq start enterprise postgres --no_pull

# increase log verbosity (-v for info, -vv for debug)
nemo dockersq start enterprise postgres -v
nemo dockersq start enterprise postgres -vv
```

## stop

Stop all running `dockersq` containers. Volumes are preserved so the next `start` resumes from the same state.

```bash
nemo dockersq stop
```

## logs

Get SonarQube logs from running `dockersq` containers.

```bash
nemo dockersq logs 
```

Get SonarQube logs from all `dockersq` containers.

```bash
nemo dockersq logs --all
```

Get SonarQube logs from all `dockersq` containers and specify destination directory.

```bash
nemo dockersq logs --all --dir ~/dockersq
```

## ls

List containers and volumes created by `nemo dockersq`.

```bash
nemo dockersq ls --all
```

## nuke

List, then delete *all* containers and volumes created by `nemo dockersq` (requires confirmation).

```bash
nemo dockersq nuke
```
