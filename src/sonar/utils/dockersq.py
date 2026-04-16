"""utils.dockersq - dockersq utils

"""
import os
import shutil
from python_on_whales import docker, DockerClient, exceptions
from sonar.utils.io import pplist
from sonar.utils.api import DockerHubWrapper, Config
from python_on_whales import ClientNotFoundError, DockerException


DockerClient = DockerClient
exceptions = exceptions

DOCKERSQ_DOTENV = os.path.expanduser('~/.dockersq/.env')


class DockerSqConfig(Config):
    """dockersq configuration loaded from ~/.dockersq/.env or os.environ

    Supported env vars (prefix DOCKERSQ_):
      DOCKERSQ_CA_CERT  - path to a custom CA certificate for TLS inspection
    """

    def __init__(self, ca_cert:str=None):
        self.ca_cert = ca_cert

    @classmethod
    def load(cls):
        config = cls()
        if os.path.exists(DOCKERSQ_DOTENV):
            return config.from_dotenv(prefix='DOCKERSQ', dotenv_path=DOCKERSQ_DOTENV)
        return config.from_os_environ('DOCKERSQ')

NO_SQ_CONTAINERS_MSG = 'No SQ containers are running.'

FILTERS = {"label": "sonar.scripts.dockersq=true"}
SQ_FILTERS = {"label": "sonar.scripts.dockersq.type=sq"}
DB_FILTERS = {"label": "sonar.scripts.dockersq.db"}
ORACLE_DB_FILTERS = {"label": "sonar.scripts.dockersq.db=oracle"}
POSTGRES_DB_FILTERS = {"label": "sonar.scripts.dockersq.db=postgres"}
MSSQL_DB_FILTERS = {"label": "sonar.scripts.dockersq.db=mssql"}

def db_container_objects():
    return docker.container.list(True, DB_FILTERS)

def oracle_db_container_objects():
    return docker.container.list(True, ORACLE_DB_FILTERS)

def oracle_db_container_names():
    return [docker.container.inspect(c).name for c in oracle_db_container_objects()]

def postgres_db_container_objects():
    return docker.container.list(True, POSTGRES_DB_FILTERS)

def postgres_db_container_names():
    return [docker.container.inspect(c).name for c in postgres_db_container_objects()]

def mssql_db_container_objects():
    return docker.container.list(True, MSSQL_DB_FILTERS)

def mssql_db_container_names():
    return [docker.container.inspect(c).name for c in mssql_db_container_objects()]

def running_sq_container_objects():
    return docker.container.list(False, SQ_FILTERS)

def sq_container_objects():
    return docker.container.list(True, SQ_FILTERS)

def running_container_objects():
    return docker.container.list(False, SQ_FILTERS)

def container_objects():
    return docker.container.list(True, FILTERS)

def db_container_names():
    return [docker.container.inspect(c).name for c in db_container_objects()]

def sq_container_names():
    return [docker.container.inspect(c).name for c in sq_container_objects()]

def running_sq_container_names():
    return [docker.container.inspect(c).name for c in running_sq_container_objects()]

def container_names():
    return [docker.container.inspect(c).name for c in container_objects()]

def volume_names():
    return docker.volume.list(FILTERS)

def ls_container_names():
    """list dockersq containers"""
    print('CONTAINER NAME')
    for n in container_names():
        print(n)

def ls_sq_container_names():
    """list dockersq containers"""
    print('SQ CONTAINER NAME')
    for n in sq_container_names():
        print(n)

def ls_db_container_names():
    """list dockersq containers"""
    print('DB CONTAINER NAME')
    for n in db_container_names():
        print(n)

def ls_volume_names():
    """list dockersq containers"""
    volumes = [["VOLUME NAME", "MOUNTPOINT"]]
    volumes.extend([[v.name, str(v.mountpoint)] for v in volume_names()])
    pplist(volumes)

def prune_containers():
    docker.container.prune(FILTERS)

def prune_volumes():
    docker.volume.prune(FILTERS, all=True)

def stop_all():
    """stop all running dockersq containers"""
    running = docker.container.list(False, FILTERS)
    if running:
        docker.container.stop(running)
        names = [docker.container.inspect(c).name for c in running]
        for name in names:
            print(f"  stopped {name}")
    else:
        print("No running dockersq containers.")

def sonarqube_tags(exclude=['datacenter']):
    """get a list of sonarqube tags from dockerhub"""
    dh = DockerHubWrapper()
    tags = dh.list_respoistory_tags()
    sonarqube_tags = []
    for obj in tags:
        if obj['tag_status'] != 'inactive' and obj['name'] not in exclude:
            sonarqube_tags.append(obj['name'])
    return sonarqube_tags

def cp_sq_container_logs(destination:str='.', all=False):
    containers = sq_container_names() if all else running_sq_container_names()
    dest = os.path.expanduser(destination)
    if len(containers) > 0:
        os.makedirs(dest, exist_ok=True)
    for sq in containers:
        final_dest = os.path.join(dest, f"{sq}_logs")
        print(final_dest)
        if os.path.exists(final_dest):
            shutil.rmtree(final_dest)
        try:
            docker.copy(f"{sq}:/opt/sonarqube/logs", final_dest)
        except DockerException:
            print(f"  skipping {sq}: no /opt/sonarqube/logs (init/helper container) "
                  "or wait a bit for SonarQube to create logs folder first")

def nuke(yes:bool=False):
    ls_all_objects()
    if yes or input("\ndelete above containers and volumes [Y/n]?: ") == 'Y':
        stop_all()
        prune_containers()
        prune_volumes()
        docker.network.prune({"label": "com.docker.compose.project=dockersq"})

def ls_all_objects():
    ls_container_names()
    print(" ")
    ls_volume_names()

def exec_psql(c:str, db_container:str=None):
    """execute a psql command on the DB for the running SQ instance
    
    :param c: a psql command or SQL query
    """
    if len(running_sq_container_names()) <= 0:
        print(NO_SQ_CONTAINERS_MSG)
        return
    sq_container = running_sq_container_names()[0]
    dbname = dbname_from_container(sq_container)
    if not db_container:
        pg_containers = postgres_db_container_names()
        if len(pg_containers) <= 0:
            print('No PostgreSQL DB containers are running.')
            return
        db_container = pg_containers[0]
    command = ['psql', '-U', 'sonar', dbname, "-c", c]
    return docker.container.execute(container=db_container, command=command)

def exec_sqlplus(c:str, db_container:str=None):
    """execute a SQL*Plus command on the Oracle DB for the running SQ instance

    :param c: an Oracle SQL statement
    """
    if len(running_sq_container_names()) <= 0:
        print(NO_SQ_CONTAINERS_MSG)
        return
    if not db_container:
        oracle_containers = oracle_db_container_names()
        if len(oracle_containers) <= 0:
            print('No Oracle DB containers are running.')
            return
        db_container = oracle_containers[0]
    db_pass = os.environ.get('DOCKERSQ_DBPASSWORD', 'sonar')
    command = [
        'sqlplus', '-s',
        f'system/{db_pass}@//localhost:1521/FREEPDB1',
    ]
    return docker.container.execute(
        container=db_container,
        command=command,
        interactive=True,
        stdin=c,
    )


def exec_sqlcmd(c:str, db_container:str=None):
    """execute a sqlcmd query on the MSSQL DB for the running SQ instance

    :param c: a T-SQL query
    """
    if len(running_sq_container_names()) <= 0:
        print(NO_SQ_CONTAINERS_MSG)
        return
    sq_container = running_sq_container_names()[0]
    dbname = dbname_from_container(sq_container)
    if not db_container:
        mssql_containers = mssql_db_container_names()
        if len(mssql_containers) <= 0:
            print('No MSSQL DB containers are running.')
            return
        db_container = mssql_containers[0]
    db_pass = os.environ.get('DOCKERSQ_DBPASSWORD', 'Sonar_pass1!')
    command = [
        '/opt/mssql-tools18/bin/sqlcmd',
        '-S', 'localhost',
        '-U', 'sa',
        '-P', db_pass,
        '-d', dbname,
        '-Q', c,
        '-C',
    ]
    return docker.container.execute(container=db_container, command=command)

def dbname_from_container(sq_container:str):
    dbname = sq_container
    dbname = dbname.replace("-", "_")
    return dbname

def docker_installed():
    try:
        docker.ps()
        return True
    except (ClientNotFoundError, DockerException):
        print('Docker is required.')
        print('    - Make sure Docker is installed.')
        print('    - Make sure the Docker daemon is running.')
        return False