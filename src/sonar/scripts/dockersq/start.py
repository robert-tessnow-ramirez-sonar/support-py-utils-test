"""script to create and start dockersq containers

Usage: 

```bash
python -m sonar.scripts.dockersq.start 2025.3.1-enterprise
```
"""
import sys, os, logging, time, json
from getpass import getpass
import xml.etree.ElementTree as ET
import requests
from requests.auth import HTTPBasicAuth
from sonar.utils.dockersq import DockerClient, DockerSqConfig


def _load_vendor_data() -> list:
    """load vendor metadata from src/sonar/data/dockersq_vendors.json"""
    path = os.path.normpath(os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', 'data', 'dockersq_vendors.json'))
    with open(path) as f:
        return json.load(f)

_VENDOR_DATA = _load_vendor_data()
_VENDOR_BY_SERVICE = {v['service']: v for v in _VENDOR_DATA}
_DOCKERSQ_COMPOSE_DEFAULT_DBTAG = {v['service']: v['default_tag'] for v in _VENDOR_DATA}
_DOCKERSQ_VENDOR_LABEL = {v['service']: v['display_name'] for v in _VENDOR_DATA}


def _resolve_sq_build_opts(sq_build_opts:dict, tag:str) -> tuple:
    """resolve sq_build_opts: validate jfrog_token and fetch latest version if needed.

    :returns: (resolved sq_build_opts, resolved tag)
    """
    if not sq_build_opts or not sq_build_opts.get('version'):
        return sq_build_opts, tag
    jfrog_token = sq_build_opts.get('jfrog_token') or os.environ.get('JFROG_TOKEN')
    if not jfrog_token:
        sys.exit(
            'error: --sq_version requires a JFrog identity token.\n'
            'Pass --jfrog_token TOKEN or set the JFROG_TOKEN environment variable.'
        )
    if sq_build_opts['version'] == 'latest':
        print("Resolving latest SonarQube Enterprise version from JFrog ...")
        resolved = _fetch_latest_sq_version(jfrog_token)
        print(f"  Resolved: {resolved}")
        sq_build_opts = {**sq_build_opts, 'version': resolved}
    sq_build_opts = {**sq_build_opts, 'jfrog_token': jfrog_token}
    return sq_build_opts, sq_build_opts['version']


def _build_compose_files(data:str, db_server_service:str, ca_cert:str, nginx_opts:dict, keycloak_opts:dict, sq_build_opts:dict) -> list:
    """build the ordered list of compose files for this dockersq configuration"""
    compose_files = [f"{data}/h2.yml"]
    if db_server_service:
        compose_files.append(f"{data}/{db_server_service}.yml")
    if ca_cert and db_server_service == 'sqlserver':
        compose_files.append(f"{data}/sqlserver-ca-cert.yml")
    if nginx_opts.get('enabled'):
        compose_files.append(f"{data}/nginx.yml")
        if nginx_opts.get('cert') and nginx_opts.get('key'):
            compose_files.append(f"{data}/nginx-custom-certs.yml")
    if keycloak_opts.get('enabled'):
        compose_files.append(f"{data}/keycloak.yml")
    if sq_build_opts and sq_build_opts.get('version'):
        set_sq_build_vars(sq_build_opts)
        compose_files.append(f"{data}/sq-build.yml")
    return compose_files


def main(
    tag:str='enterprise',
    dbimage:str='h2',
    dbname:str=None,
    env_file:str=None,
    nginx_opts:dict=None,
    keycloak_opts:dict=None,
    no_pull:bool=False,
    sq_build_opts:dict=None,
    set_license:bool=False,
):
    """create and start dockersq instances

    Usage:

    ```python
    sonar.script.dockersq.start.main('2025.3.1-enterprise')
    ```

    :param tag: sonarqube docker hub tag (ex: 2025.3.1-enterprise)
    :param nginx_opts: optional dict with keys: enabled, cert, key, conf
    :param keycloak_opts: optional dict with keys: enabled, tag, admin, admin_password, port, realm_file
    :param no_pull: if True, skip pulling images and use local cache only
    :param sq_build_opts: optional dict with keys: version, jfrog_token; builds enterprise image from JFrog
    :param set_license: if True, fetch and activate the enterprise edition test license after startup
    """
    sq_build_opts, tag = _resolve_sq_build_opts(sq_build_opts, tag)

    dbtag = None
    dbimage_split = dbimage.split(":")
    db = dbimage_split[0]
    if len(dbimage_split) > 1:
        dbtag = dbimage_split[1]
    data = f"{script_dir()}/data"
    db_server_service = db_server_service_for(db)
    dbname = dbname if dbname else dbname_from_tag(tag)
    ca_cert = DockerSqConfig.load().ca_cert
    if db_server_service == 'sqlserver' and not ca_cert:
        ca_cert = f"{data}/Sonar-CloudFlare-Inspection-Cert.crt"

    _nginx_opts = nginx_opts or {}
    _keycloak_opts = keycloak_opts or {}

    set_compose_file_vars(
        tag,
        db_server_service,
        dbname,
        data,
        dbtag,
        env_file,
        ca_cert,
        _nginx_opts,
        _keycloak_opts,
    )

    print(format_dockersq_db_info_line(dockersq_db_info(db_server_service, dbtag, dbimage)))

    compose_files = _build_compose_files(data, db_server_service, ca_cert, _nginx_opts, _keycloak_opts, sq_build_opts)
    docker_client = init_docker_client(compose_files)

    if sq_build_opts and sq_build_opts.get('version'):
        print(f"Building SonarQube Enterprise {sq_build_opts['version']} from JFrog ...")
        docker_client.compose.build()
    start_sq(docker_client, db_server_service, _nginx_opts, _keycloak_opts.get('enabled'), no_pull)
    sq_container = f"dockersq_{tag}"
    print(f"\nSonarQube is starting up. Follow progress with:")
    print(f"  docker logs -f {sq_container}")
    print(f"SonarQube will be available at: http://localhost:9000  (admin / admin)")
    if set_license:
        activate_enterprise_license()

    if _keycloak_opts.get('enabled'):
        port = _keycloak_opts.get('port') or '8080'
        realm = _keycloak_opts.get('realm') or 'sonarqube'
        configure_saml(keycloak_port=port, keycloak_realm=realm)


def init_docker_client(compose_files:list):
    """initialize a docker client for dockersq"""
    return DockerClient(
        compose_files=compose_files,
        compose_project_name='dockersq'
    )


def script_dir():
    """this file's dir"""
    return os.path.dirname(os.path.realpath(__file__))


def db_server_service_for(db:str):
    if not db:
        return
    elif 'postgres' in db.lower() or db.lower() == 'pg':
        return 'postgresql'
    elif 'oracle' in db.lower():
        return 'oracle'
    elif db.lower() in ['mssql', 'sqlserver']:
        return 'sqlserver'




def dockersq_db_info(db_server_service, dbtag, dbimage_cli):
    """Summarize DB vendor, effective tag, CLI argument, and compose ``db`` image.

    Vendor metadata (display names, default tags, image templates) comes from
    src/sonar/data/dockersq_vendors.json — the single source of truth shared
    with docs/config-generator.html.

    :param db_server_service: ``postgresql`` / ``sqlserver`` / ``oracle``, or falsy for H2
    :param dbtag: tag after first ``:`` on the CLI DB argument, or None/empty if omitted
    :param dbimage_cli: full ``DB`` value passed to ``main`` (e.g. ``postgres:15``, ``h2``)
    :returns: dict with keys ``vendor``, ``resolved_tag``, ``cli_db_argument``, ``compose_db_image``
    """
    if not db_server_service:
        return {
            'vendor': 'H2 (embedded in SonarQube container)',
            'resolved_tag': None,
            'cli_db_argument': dbimage_cli,
            'compose_db_image': None,
        }
    vendor = _VENDOR_BY_SERVICE[db_server_service]
    effective = (dbtag or '').strip() or vendor['default_tag']
    compose_db_image = vendor['compose_image_template'].replace('{tag}', effective)
    return {
        'vendor': vendor['display_name'],
        'resolved_tag': effective,
        'cli_db_argument': dbimage_cli,
        'compose_db_image': compose_db_image,
    }


def format_dockersq_db_info_line(info:dict) -> str:
    """Single stdout line matching the config-generator shell comment (non-H2)."""
    if info.get('compose_db_image') is None:
        return f"Dockersq database: {info['vendor']}"
    return (
        f"Dockersq database: {info['vendor']} | "
        f"CLI db argument: {info['cli_db_argument']} | "
        f"Compose db image: {info['compose_db_image']}"
    )


def resolve_file_path(path:str, argname:str):
    expanded = os.path.expanduser(path)
    absolute = os.path.abspath(expanded)
    if not os.path.exists(absolute):
        raise ValueError(f"{argname} not found: {absolute}")
    return absolute


def set_nginx_vars(build_context:str, nginx_opts:dict):
    cert = nginx_opts.get('cert')
    key = nginx_opts.get('key')
    conf = nginx_opts.get('conf')

    if cert and not key:
        raise ValueError('--nginx_key is required when --nginx_cert is provided.')
    if key and not cert:
        raise ValueError('--nginx_cert is required when --nginx_key is provided.')

    os.environ['DOCKERSQ_NGINX_CONF'] = resolve_file_path(conf, '--nginx_conf') if conf else f"{build_context}/nginx.conf"

    if cert and key:
        os.environ['DOCKERSQ_NGINX_CERT'] = resolve_file_path(cert, '--nginx_cert')
        os.environ['DOCKERSQ_NGINX_KEY'] = resolve_file_path(key, '--nginx_key')
        os.environ['DOCKERSQ_NGINX_CUSTOM_CERTS'] = 'true'
    else:
        os.environ['DOCKERSQ_NGINX_CUSTOM_CERTS'] = 'false'


def set_keycloak_vars(data:str, keycloak_opts:dict):
    if keycloak_opts.get('tag'):
        os.environ['DOCKERSQ_KEYCLOAK_TAG'] = keycloak_opts['tag']
    if keycloak_opts.get('admin'):
        os.environ['DOCKERSQ_KEYCLOAK_ADMIN'] = keycloak_opts['admin']
    if keycloak_opts.get('admin_password'):
        os.environ['DOCKERSQ_KEYCLOAK_ADMIN_PASSWORD'] = keycloak_opts['admin_password']
    if keycloak_opts.get('port'):
        os.environ['DOCKERSQ_KEYCLOAK_PORT'] = keycloak_opts['port']
    if keycloak_opts.get('realm_file'):
        os.environ['DOCKERSQ_KEYCLOAK_REALM_FILE'] = resolve_file_path(keycloak_opts['realm_file'], '--keycloak_realm_file')
    else:
        os.environ['DOCKERSQ_KEYCLOAK_REALM_FILE'] = f"{data}/keycloak-realm.json"


def _fetch_latest_sq_version(jfrog_token:str) -> str:
    """resolve the latest sonarqube-enterprise build version from Artifactory"""
    url = (
        'https://repox.jfrog.io/artifactory/api/storage/'
        'sonarsource-private-builds/com/sonarsource/sonarqube/sonarqube-enterprise'
    )
    r = requests.get(url, headers={'Authorization': f'Bearer {jfrog_token}'}, timeout=15)
    r.raise_for_status()
    versions = [c['uri'].lstrip('/') for c in r.json().get('children', []) if c.get('folder')]
    if not versions:
        raise ValueError("No SonarQube Enterprise versions found in Artifactory")
    return max(versions)

def set_sq_build_vars(sq_build_opts:dict):
    """set env vars required by sq-build.yml for a custom JFrog-sourced enterprise build"""
    os.environ['DOCKERSQ_VERSION'] = sq_build_opts['version']
    os.environ['DOCKERSQ_JFROG_TOKEN'] = sq_build_opts['jfrog_token']

def set_compose_file_vars(
    tag,
    db_server_service:str,
    dbname:str,
    build_context:str,
    dbtag:str,
    env_file:str,
    ca_cert:str,
    nginx_opts:dict=None,
    keycloak_opts:dict=None,
):
    """set env vars for compose.yml

    :param tag: sonarqube docker tag
    :param db_server_service: compose file db server service
    :param dbname: the name of the db to connect to
    :param build_context: build context for db client service
    :param nginx_opts: dict of nginx options (enabled, cert, key, conf)
    :param keycloak_opts: dict of keycloak options (enabled, tag, admin, admin_password, port, realm_file)
    """
    logging.getLogger(__name__).warning(f"build_context={build_context}")
    os.environ['DOCKERSQ_TAG'] = tag
    os.environ['DOCKERSQ_BUILDCONTEXT'] = f"{build_context}"
    if db_server_service:
        os.environ['DOCKERSQ_DEPS'] = db_server_service
        os.environ['DOCKERSQ_DBNAME'] = dbname
    if dbtag:
        os.environ['DOCKERSQ_DBTAG'] = dbtag
    if env_file:
        os.environ['DOCKERSQ_ENV_FILE'] = resolve_file_path(env_file, '--env_file')
    if nginx_opts and nginx_opts.get('enabled'):
        set_nginx_vars(build_context, nginx_opts)
    if keycloak_opts and keycloak_opts.get('enabled'):
        set_keycloak_vars(build_context, keycloak_opts)
    if ca_cert:
        os.environ['DOCKERSQ_CA_CERT'] = resolve_file_path(ca_cert, 'DOCKERSQ_CA_CERT')


def dbname_from_tag(tag:str) -> str:
    """convert sq tag to a dbname"""
    dbname = tag
    dbname = dbname.replace(".", "_")
    dbname = dbname.replace("-", "_")
    return f"dockersq_{dbname}"


def start_sq(docker, db_server_service, nginx_opts:dict=None, keycloak:bool=False, no_pull:bool=False):
    services = ['sq', 'db'] if db_server_service else ['sq']
    if nginx_opts and nginx_opts.get('enabled'):
        services.append('nginx')
    if keycloak:
        services.append('keycloak')
    docker.compose.up(
        services=services,
        detach=True,
        force_recreate=True,
        remove_orphans=True,
        pull='never' if no_pull else 'missing',
        build=True,
    )


def _sq_auth() -> HTTPBasicAuth:
    """Basic-auth for the SonarQube API using SONAR_TOKEN or admin:admin"""
    token = os.environ.get('SONAR_TOKEN', 'admin:admin')
    user, _, password = token.partition(':')
    return HTTPBasicAuth(user, password)


def _wait_for_url(url:str, label:str, timeout:int=120, interval:int=5):
    """poll url until it returns HTTP 200 or timeout expires"""
    log = logging.getLogger(__name__)
    start = time.time()
    deadline = start + timeout
    while time.time() < deadline:
        elapsed = int(time.time() - start)
        try:
            r = requests.get(url, timeout=3)
            if r.status_code == 200:
                log.info(f"{label} ready after {elapsed}s")
                return True
        except Exception as e:
            log.info(f"{label} not ready yet ({elapsed}s elapsed) — {e}")
        time.sleep(interval)
    raise TimeoutError(f"{label} did not become ready within {timeout}s ({url})")


def _wait_for_sq_ready(health_url:str, timeout:int=300, interval:int=10):
    """poll SonarQube status endpoint until status is UP"""
    log = logging.getLogger(__name__)
    start = time.time()
    deadline = start + timeout
    while time.time() < deadline:
        elapsed = int(time.time() - start)
        try:
            r = requests.get(health_url, timeout=5)
            status = r.json().get('status', 'UNKNOWN')
            if status == 'UP':
                log.info(f"SonarQube UP after {elapsed}s")
                return True
            log.info(f"SonarQube status={status} ({elapsed}s elapsed)")
        except Exception as e:
            log.info(f"SonarQube not reachable yet ({elapsed}s elapsed) — {e}")
        time.sleep(interval)
    raise TimeoutError(f"SonarQube did not reach UP status within {timeout}s")


def _fetch_keycloak_cert(keycloak_port:str, realm:str) -> str:
    """fetch the RS256 signing certificate from Keycloak's SAML descriptor"""
    url = f"http://localhost:{keycloak_port}/realms/{realm}/protocol/saml/descriptor"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    ns = {
        'md': 'urn:oasis:names:tc:SAML:2.0:metadata',
        'ds': 'http://www.w3.org/2000/09/xmldsig#',
    }
    cert = root.find('.//md:IDPSSODescriptor/md:KeyDescriptor[@use="signing"]/ds:KeyInfo/ds:X509Data/ds:X509Certificate', ns)
    if cert is None:
        cert = root.find('.//{http://www.w3.org/2000/09/xmldsig#}X509Certificate')
    if cert is None:
        raise ValueError("Could not find X509Certificate in Keycloak SAML descriptor")
    return cert.text.strip()


def _configure_sonarqube_saml(sq_url:str, keycloak_port:str, realm:str, cert:str):
    """set SonarQube SAML settings via the web API"""
    auth = _sq_auth()
    settings = {
        'sonar.auth.saml.enabled': 'true',
        'sonar.auth.saml.applicationId': 'sonarqube',
        'sonar.auth.saml.providerName': 'Keycloak',
        'sonar.auth.saml.providerId': f'http://localhost:{keycloak_port}/realms/{realm}',
        'sonar.auth.saml.loginUrl': f'http://localhost:{keycloak_port}/realms/{realm}/protocol/saml',
        'sonar.auth.saml.certificate.secured': cert,
        'sonar.auth.saml.user.login': 'login',
        'sonar.auth.saml.user.name': 'name',
        'sonar.auth.saml.user.email': 'email',
        'sonar.auth.saml.group.name': 'groups',
    }
    log = logging.getLogger(__name__)
    for key, value in settings.items():
        r = requests.post(f'{sq_url}/api/settings/set', data={'key': key, 'value': value}, auth=auth, timeout=10)
        r.raise_for_status()
        log.debug(f"set {key}")
    log.info("SonarQube SAML settings applied")


def _create_sonarqube_group(sq_url:str, group:str):
    """create a SonarQube user group if it does not already exist"""
    log = logging.getLogger(__name__)
    r = requests.post(f'{sq_url}/api/user_groups/create', data={'name': group}, auth=_sq_auth(), timeout=10)
    if r.status_code == 400:
        log.info(f"SonarQube group '{group}' already exists")
    else:
        r.raise_for_status()
        log.info(f"created SonarQube group '{group}'")


def _prompt_github_token() -> str:
    """resolve GITHUB_TOKEN from env; if absent, prompt the user to create and enter one"""
    token = os.environ.get('GITHUB_TOKEN')
    if token:
        return token
    print(
        "\nGITHUB_TOKEN is not set. A GitHub personal access token with read access to\n"
        "github.com/SonarSource/licenses is required to fetch the enterprise license.\n"
        "\nCreate one at:\n"
        "  https://github.com/settings/tokens/new?scopes=repo&description=dockersq-license\n"
    )
    token = getpass("Enter your GitHub token (or Ctrl+C to cancel): ").strip()
    if not token:
        sys.exit("error: GitHub token is required to activate the enterprise license.")
    return token


def _fetch_ee_license(github_token:str=None) -> str:
    """fetch the enterprise edition test license from SonarSource/licenses (line 4)"""
    token = github_token or os.environ.get('GITHUB_TOKEN')
    url = 'https://raw.githubusercontent.com/SonarSource/licenses/master/edition_testing/ee.txt'
    headers = {'Authorization': f'token {token}'} if token else {}
    r = requests.get(url, headers=headers, timeout=10)
    r.raise_for_status()
    lines = r.text.splitlines()
    return lines[3]


def _activate_sq_license(license_key:str, sq_url:str='http://localhost:9000') -> None:
    """activate the SonarQube enterprise license via the editions API"""
    log = logging.getLogger(__name__)
    url = f'{sq_url}/api/editions/set_license'
    r = requests.post(url, data={'license': license_key}, auth=_sq_auth(), timeout=15)
    if r.status_code == 200:
        log.info("SonarQube license activated successfully (HTTP 200)")
        print("SonarQube license activated successfully.")
    else:
        log.warning(f"License activation returned HTTP {r.status_code}: {r.text}")
        r.raise_for_status()


def activate_enterprise_license(github_token:str=None, sq_url:str='http://localhost:9000'):
    """fetch and activate the SonarQube enterprise edition test license"""
    token = github_token or _prompt_github_token()
    sq_base = sq_url.rstrip('/')
    print("Fetching enterprise license ...")
    license_key = _fetch_ee_license(token)
    print("Waiting for SonarQube to be ready (this may take ~2min) ...")
    _wait_for_sq_ready(f'{sq_base}/api/system/status')
    print("Activating SonarQube enterprise license ...")
    _activate_sq_license(license_key, sq_base)


def configure_saml(keycloak_port:str='8080', keycloak_realm:str='sonarqube', sq_port:str='9000'):
    """wait for Keycloak and SonarQube to be ready, then auto-configure SAML"""
    sq_url = f'http://localhost:{sq_port}'
    kc_health = f'http://localhost:{keycloak_port}/realms/{keycloak_realm}'
    sq_health = f'{sq_url}/api/system/status'

    print("Waiting for Keycloak to be ready (this may take ~30s) ...")
    _wait_for_url(kc_health, 'Keycloak', timeout=180, interval=2)

    print("Waiting for SonarQube to be ready (this may take ~2min) ...")
    _wait_for_sq_ready(sq_health, timeout=300)

    print("Fetching Keycloak SAML certificate ...")
    cert = _fetch_keycloak_cert(keycloak_port, keycloak_realm)

    print("Configuring SonarQube SAML settings ...")
    _configure_sonarqube_saml(sq_url, keycloak_port, keycloak_realm, cert)

    print("Creating SonarQube groups ...")
    _create_sonarqube_group(sq_url, 'opsteam')

    print("\nKeycloak SAML SSO configured successfully.")
    print(f"  Keycloak admin: http://localhost:{keycloak_port}  (admin / admin)")
    print("  Test user:      sonaruser / sonaruser  (groups: opsteam)")
    print(f"  SonarQube:      {sq_url}")


if __name__ == '__main__':
    if len(sys.argv) > 1:
        main(*sys.argv[1:])
    else:
        main()
