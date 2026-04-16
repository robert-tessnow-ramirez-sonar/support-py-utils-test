import json
from argparse import Namespace
from argparse import RawTextHelpFormatter
from sonar.cli.nemo.parsers import nemo
from sonar.scripts import scan as scan_script
from sonar.utils.paths import package_data
from sonar.utils.paths import package_bin


PATTERNS = package_data('scan_patterns.json')

scan = nemo.subparsers.add_parser('scan', 
    help='use included ripgrep to scan files for known errors',
    description='use ripgrep to scan files for known errors',
    usage='nemo scan [DIR] [--scope SCOPE] [--patterns FILE]', 
    formatter_class=RawTextHelpFormatter,
    parents=[]
)
scan.add_argument('--dir', default='./', help='directory to scan')
scan.add_argument('--scope', default='all', help='all, scanner, or server')
scan.add_argument('--patterns', metavar='FILE', default=PATTERNS, help='override default scan_patterns')
scan.add_argument('--dump', action='store_true', help='dump default scan patterns to .json')

def scan_func(args:Namespace):
    if not args:
        scan.print_help()
        return
    if args.dump:
        patterns = ''
        with open(PATTERNS, 'r') as f:
            patterns = f.read()
        with open('./scan_patterns.json', 'w') as f:
            f.write(patterns)
    else:
        rg_path = package_bin('rg')
        scan_script.main(args.dir, scope='all', patterns=args.patterns, rg_path=rg_path)

scan.set_defaults(func=scan_func)
