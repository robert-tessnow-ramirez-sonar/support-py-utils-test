from argparse import Namespace
from argparse import RawTextHelpFormatter
from sonar.cli.nemo.parsers import nemo
from sonar.scripts import run as run_script
from sonar.scripts import list as list_scripts


run_subparser = nemo.subparsers.add_parser('run', 
    help='run scripts in sonar.scripts',
    description='run scripts in sonar.scripts',
    usage='nemo run [SCRIPT] [PARAMS...]', 
    formatter_class=RawTextHelpFormatter,
    parents=[]
)
run_subparser.add_argument('script', nargs='?', help="script to run (ex: list)", default='list')
run_subparser.add_argument('params', nargs="*", help="cves,txt files, or tickets containing cves")

def run_func(args:Namespace):
    if str(args.script).lower() == 'ls':
        return list_scripts.main()
    run_script.main(args.script, *args.params)


run_subparser.set_defaults(func=run_func)
