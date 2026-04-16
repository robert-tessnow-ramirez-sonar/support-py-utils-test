import webbrowser
from argparse import Namespace
from argparse import RawTextHelpFormatter
from dotenv import set_key
from sonar.cli.nemo.parsers import nemo
from sonar.cli.nemo.utils import token_file
from sonar.cli.nemo.utils import dotenv_file
from sonar.scripts.zendesk import token_app
from sonar.utils.file import load_txt


token = nemo.subparsers.add_parser('token', 
    help='create oauth token for zd', 
    description='start token app to create oauth token',
    usage='nemo token [options]', 
    formatter_class=RawTextHelpFormatter,
    parents=[]
)
token.add_argument('--env', 
    help='path to .env file', 
    default=dotenv_file(),
    nargs='?'
)
token.add_argument('--verbose', '-v', action='count', default=0)

def token_func(args:Namespace):
    """passes args to token main"""
    webbrowser.open("http://localhost:5000")
    token_app.main([args.env])
    tokenfile = token_file()
    set_key(args.env, 'ZENDESK_PASSWORD', load_txt(tokenfile)[0])

token.set_defaults(func=token_func)
