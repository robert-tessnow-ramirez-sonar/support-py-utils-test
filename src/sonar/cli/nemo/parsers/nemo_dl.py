import logging
from argparse import Namespace
from argparse import RawTextHelpFormatter
from sonar.cli.nemo.parsers import nemo
from sonar.cli.nemo.parsers.nemo_token import token_func
from sonar.cli.nemo.utils import dotdir
from sonar.cli.nemo.utils import example_vars
from sonar.cli.nemo.utils import dotenv_file
from sonar.cli.nemo.utils import dotenv_file_exists
from sonar.cli.nemo.utils import token_file_exists
from sonar.cli.nemo.utils import cli_input
from sonar.cli.nemo.utils import cli_print
from sonar.cli.nemo.utils import prep_args_for_dl
from sonar.scripts import env
from sonar.scripts.zendesk import dl as dlscript
from sonar.utils.api import HTTPError


dl = nemo.subparsers.add_parser('dl',
    help='download zd ticket attachments',
    description='download zd ticket attachments',
    usage='nemo dl [tickets|views|queries]',
    formatter_class=RawTextHelpFormatter,
    parents=[]
)
dl.add_argument('params', nargs="+", help="ticket or view id(s)")
dl.add_argument('--type', choices=['tickets', 'views', 'search', 'sifs'], metavar="TYPE", default='tickets', help='ticket, view, search, sifs')
dl.add_argument('--dir', default='./', help='download dir')
dl.add_argument('--flat', action='store_true', help='don\'t use issue dirs')
dl.add_argument('--regex', metavar='REGEX', default='.*', help='file_name pattern')
dl.add_argument('--env', 
    help='path to .env file', 
    default=dotenv_file(),
    nargs='?'
)
dl.add_argument('--verbose', '-v', action='count', default=0, help='debug log level')

def dl_func(args:Namespace):
    """passes args to attachments main"""
    if not getattr(args, 'params', None):
        return dl.print_help()
    if not dotenv_file_exists():
        if cli_input(".env not found. Create?[y/n]: ").lower() == 'y':
            env.main([dotdir(), example_vars()])
    if not token_file_exists() and dotenv_file_exists():
        if cli_input(".zendesk_token not found. Create?[y/n]: ").lower() == 'y':
            token_func(args)
            cli_print('Token created. Re-run command.')
            return 
    if dotenv_file_exists():
        try:
            dlscript.main(prep_args_for_dl(args))
        except HTTPError as e:
            if len(e.args) > 0 and e.args[0] == 401:
                logging.getLogger(__name__).error(f"check ZENDESK_PASSWORD in {dotenv_file()}")
    else:
        logging.getLogger(__name__).error(f".env not found at: {dotenv_file()}")


dl.set_defaults(func=dl_func)
