from argparse import Namespace
from argparse import RawTextHelpFormatter
from sonar.scripts.dockersq import start
from sonar.cli.nemo.parsers import nemo
from sonar.utils.dockersq import cp_sq_container_logs
from sonar.utils.dockersq import nuke
from sonar.utils.dockersq import stop_all
from sonar.utils.dockersq import ls_all_objects
from sonar.utils.dockersq import docker_installed


DOCKERSQ_START_EPILOG = """
Positional arguments:
  SQ_TAG    Docker Hub tag for the public sonarqube image (default: enterprise).
            Not used as the SQ image when --sq_version is set (JFrog build replaces it).
  DB        Optional second positional: database backend. Add :TAG to set DOCKERSQ_DBTAG
            (compose db image tag / suffix). Default: h2 (embedded H2 in the SQ container).
            The substring before the first ':' must route to a vendor (see examples).

Vendor / DB examples (compose defaults apply when :TAG is omitted):
  PostgreSQL — base names postgres, pg. Tags e.g. 15, 16, 15-alpine. Default db image tag: 16.
    postgres          postgres:15       pg       pg:16
  MSSQL — base names mssql, sqlserver. Image mcr.microsoft.com/mssql/server:<TAG>-latest.
    Tags e.g. 2022, 2019, 2017. Default TAG: 2022  ->  ...:2022-latest
    mssql             mssql:2019        sqlserver:2022
  Oracle — base name oracle (also matches paths containing 'oracle', e.g. gvenzl/oracle-free).
    Tags e.g. 23-slim, 23-full. Default: 23-slim
    oracle            oracle:23-full    gvenzl/oracle-free:23-slim
  H2 — embedded database; omit DB or pass h2:
    h2                nemo dockersq start enterprise

Other examples:
  nemo dockersq start enterprise postgres:15 --nginx
  nemo dockersq start enterprise --sq_version 2026.2.0.121052 --jfrog_token "$JFROG_TOKEN"
  nemo dockersq start enterprise oracle:23-full --set_license

Flags:
  --env_file ENV_FILE           Optional env/properties file for the SonarQube service
  --nginx                       Enable nginx reverse proxy in front of SonarQube
  --nginx_cert TLS_CERT         TLS certificate (PEM); requires --nginx_key
  --nginx_key TLS_KEY           TLS private key (PEM); requires --nginx_cert
  --nginx_conf NGINX_CONF       Custom nginx.conf path (optional)
  --keycloak                    Run Keycloak with bundled SonarQube SAML realm
  --keycloak_tag TAG            Keycloak image tag (default: latest)
  --keycloak_admin USER         Keycloak admin user (default: admin)
  --keycloak_admin_password P   Keycloak admin password (default: admin)
  --keycloak_port PORT          Keycloak HTTP port on host (default: 8080)
  --keycloak_realm_file PATH    Custom Keycloak realm JSON to import
  --no_pull                     Do not pull images; use local cache only
  -v, --verbose                 Log verbosity (-v info, -vv debug)
  --sq_version [SQ_VERSION]     Build SQ Enterprise from JFrog; bare --sq_version resolves latest
  --jfrog_token JFROG_TOKEN     JFrog token (else JFROG_TOKEN env)
  --set_license                 After startup, fetch and set EE test license (GITHUB_TOKEN or prompt)
"""


dockersq = nemo.subparsers.add_parser('dockersq',
    help='create and manage SonarQube instances with Docker',
    description=(
        'Create and manage SonarQube via Docker Compose (dockersq).\n'
        'Subcommands: start — run SQ (+ optional external DB, nginx, Keycloak); '
        'stop — stop containers (keep volumes); logs — copy container logs; '
        'ls — list containers and volumes; nuke — remove containers and volumes.'
    ),
    usage='nemo dockersq',
    formatter_class=RawTextHelpFormatter,
    parents=[]
)
subparsers = dockersq.add_subparsers(metavar='COMMAND')

dockersq_start = subparsers.add_parser('start',
    help='create and start dockersq containers',
    description=(
        'Create and start the dockersq stack. Prints database vendor, CLI DB argument, '
        'and exact compose db image to stdout before compose up.'
    ),
    formatter_class=RawTextHelpFormatter,
    epilog=DOCKERSQ_START_EPILOG,
)
dockersq_start.add_argument(
    'tag', metavar='SQ_TAG', nargs='?', default='enterprise',
    help='Docker Hub sonarqube image tag (default: enterprise); unused when using --sq_version',
)
dockersq_start.add_argument(
    'db_image', metavar='DB', nargs='?', default='h2',
    help=(
        'Database: h2 (default, embedded), or postgres/pg, mssql/sqlserver, oracle '
        '(optional :TAG sets DOCKERSQ_DBTAG for the compose db image; see epilog)'
    ),
)
dockersq_start.add_argument('--env_file', metavar='ENV_FILE', default=None, help='path to env_file to pass to docker compose')
dockersq_start.add_argument('--nginx', action='store_true', help='run nginx reverse proxy in front of sonarqube')
dockersq_start.add_argument('--nginx_cert', metavar='TLS_CERT', default=None, help='path to TLS certificate (PEM) for nginx')
dockersq_start.add_argument('--nginx_key', metavar='TLS_KEY', default=None, help='path to TLS private key (PEM) for nginx')
dockersq_start.add_argument('--nginx_conf', metavar='NGINX_CONF', default=None, help='path to nginx config file to mount')
dockersq_start.add_argument('--keycloak', action='store_true', help='run Keycloak identity provider with a pre-configured SonarQube SAML realm')
dockersq_start.add_argument('--keycloak_tag', metavar='KEYCLOAK_TAG', default=None, help='Keycloak docker image tag (default: latest)')
dockersq_start.add_argument('--keycloak_admin', metavar='KEYCLOAK_ADMIN', default=None, help='Keycloak admin username (default: admin)')
dockersq_start.add_argument('--keycloak_admin_password', metavar='KEYCLOAK_ADMIN_PASSWORD', default=None, help='Keycloak admin password (default: admin)')
dockersq_start.add_argument('--keycloak_port', metavar='KEYCLOAK_PORT', default=None, help='Keycloak HTTP port to expose on host (default: 8080)')
dockersq_start.add_argument('--keycloak_realm_file', metavar='KEYCLOAK_REALM_FILE', default=None, help='path to a custom Keycloak realm export JSON to import on startup')
dockersq_start.add_argument('--no_pull', action='store_true', help='skip pulling images and use local cache only')
dockersq_start.add_argument('--verbose', '-v', action='count', default=0, help='increase log verbosity (-v info, -vv debug)')
dockersq_start.add_argument('--sq_version', metavar='SQ_VERSION', nargs='?', const='latest', default=None,
    help='build SonarQube Enterprise from JFrog repox; omit value to auto-resolve latest (e.g. --sq_version or --sq_version 2026.2.0.121052)')
dockersq_start.add_argument('--jfrog_token', metavar='JFROG_TOKEN', default=None,
    help='JFrog identity token for repox.jfrog.io (falls back to JFROG_TOKEN env var)')
dockersq_start.add_argument('--set_license', action='store_true',
    help='fetch and activate the enterprise edition test license after startup (requires GITHUB_TOKEN or prompts for one)')

dockersq_logs = subparsers.add_parser('logs',
    help='get logs from dockersq containers',
    description='get logs from dockersq containers'
)
dockersq_logs.add_argument('--dir', help='dir to copy logs to', default='.')
dockersq_logs.add_argument('--all', action='store_true', help='cp all dockersq containers (default: just running)')

dockersq_stop = subparsers.add_parser('stop',
    help='stop running dockersq containers (volumes are preserved)'
)

dockersq_nuke = subparsers.add_parser('nuke',
    help='delete dockersq containers and volumes'
)
dockersq_nuke.add_argument('--yes', '-y', action='store_true', help='skip confirmation prompt')

dockersq_ls = subparsers.add_parser('ls',
    help='list dockersq containers and volumes'
)

def dockersq_start_func(args:Namespace):
    if docker_installed():
        tag, db_image = args.tag, args.db_image
        if db_image == 'h2' and start.db_server_service_for(tag.split(':')[0]):
            tag, db_image = 'enterprise', tag
        nginx_opts = {
            "enabled": args.nginx,
            "cert": args.nginx_cert,
            "key": args.nginx_key,
            "conf": args.nginx_conf,
        }
        keycloak_opts = {
            "enabled": args.keycloak,
            "tag": args.keycloak_tag,
            "admin": args.keycloak_admin,
            "admin_password": args.keycloak_admin_password,
            "port": args.keycloak_port,
            "realm_file": args.keycloak_realm_file,
        }
        sq_build_opts = {
            "version": args.sq_version,
            "jfrog_token": args.jfrog_token,
        }
        start.main(
            tag=tag,
            dbimage=db_image,
            env_file=args.env_file,
            nginx_opts=nginx_opts,
            keycloak_opts=keycloak_opts,
            no_pull=args.no_pull,
            sq_build_opts=sq_build_opts,
            set_license=args.set_license,
        )

def dockersq_logs_func(args:Namespace):
    if docker_installed():
        cp_sq_container_logs(destination=args.dir, all=args.all)

def dockersq_stop_func(args:Namespace):
    if docker_installed():
        stop_all()

def dockersq_nuke_func(args:Namespace):
    if docker_installed():
        nuke(yes=args.yes)

def dockersq_ls_func(args:Namespace):
    if docker_installed():
        ls_all_objects()

def dockersq_func(args:Namespace):
    dockersq.print_help()

dockersq.set_defaults(func=dockersq_func)
dockersq_start.set_defaults(func=dockersq_start_func)
dockersq_stop.set_defaults(func=dockersq_stop_func)
dockersq_logs.set_defaults(func=dockersq_logs_func)
dockersq_nuke.set_defaults(func=dockersq_nuke_func)
dockersq_ls.set_defaults(func=dockersq_ls_func)
