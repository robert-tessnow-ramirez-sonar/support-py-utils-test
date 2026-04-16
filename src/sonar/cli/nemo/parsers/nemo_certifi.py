from argparse import Namespace
from argparse import RawTextHelpFormatter
from sonar.cli.nemo.parsers import nemo
from sonar.utils.api import certifi_where
from sonar.utils.api import certifi_contents


certifi = nemo.subparsers.add_parser('certifi', 
    help='find python env certs file', 
    description='find python env certs file',
    usage='nemo certifi', 
    formatter_class=RawTextHelpFormatter,
    parents=[]
)
certifi.add_argument('--contents', action='store_true', help='display cert file contents')

def certifi_func(args:Namespace):
    if args.contents:
        print(certifi_contents())
    else:
        print(certifi_where())

certifi.set_defaults(func=certifi_func)

