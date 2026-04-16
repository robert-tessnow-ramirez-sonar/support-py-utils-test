"""example parser for nemo CLI that runs hello_world script"""
from argparse import Namespace
from argparse import RawTextHelpFormatter
from sonar.cli.nemo.parsers import nemo
from sonar.scripts import hello_world as hello_world_script # import your script here


# define the argparse subparser
hello_world_subparser = nemo.subparsers.add_parser('mycommand', 
    help='run mycommand',
    description='run mycommand',
    usage='nemo mycommand', 
    formatter_class=RawTextHelpFormatter,
    parents=[]
)

# add CLI optional args to the subparser
hello_world_subparser.add_argument('--arg1', help='an optional argument', default='hello')
hello_world_subparser.add_argument('--arg2', help='another optional argument', default='world')

# create a function that takes argparse Namespace and calls the script's main function
def hello_world_func(args:Namespace):
    hello_world_script.main(args.arg1, args.arg2)

# set the above function as the subparser's default function
hello_world_subparser.set_defaults(func=hello_world_func)