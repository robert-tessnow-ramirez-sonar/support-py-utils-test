from argparse import Namespace
from argparse import RawTextHelpFormatter
from sonar.scripts import env as envscript
from sonar.cli.nemo.parsers import nemo
from sonar.cli.nemo.utils import dotdir
from sonar.cli.nemo.utils import example_vars


env = nemo.subparsers.add_parser('env', 
    help='create or open .env file', 
    description='open or create .env file',
    usage='nemo env', 
    formatter_class=RawTextHelpFormatter,
    parents=[]
)
env.add_argument('--path', 
    help='path to directory containing .env file (will be created if it does not exist)', 
    default=dotdir(),
    nargs='?'
)
env.add_argument('--vars', 
    help='json string of example env vars to populate .env file if it does not exist', 
    default=example_vars(),
    nargs='?'
)
env.add_argument('--verbose', '-v', action='count', default=0)


def env_func(args:Namespace):
    """passes args to env main"""
    envscript.main(args)

env.set_defaults(func=env_func)
