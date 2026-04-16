import shlex
import subprocess
from argparse import Namespace
from argparse import RawTextHelpFormatter
from sonar.cli.nemo.parsers import nemo
from sonar.utils.paths import package_bin


rg = nemo.subparsers.add_parser('rg', 
    help='pass args to included ripgrep',
    formatter_class=RawTextHelpFormatter,
    prefix_chars='+'
)
rg.add_argument('params', default='', nargs='?')

def rg_func(args:Namespace):
    subprocess.Popen(args=shlex.split(f'{package_bin("rg")} {args.params}'))

rg.set_defaults(func=rg_func)
