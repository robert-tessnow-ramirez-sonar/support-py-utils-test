"""utility script for opening and writing to .env files

Usage:
    ```bash
    python -m sonar.scripts.env <path to .env dir> [json]
    ```
"""
import sys, os, logging, platform, json
from argparse import Namespace


def main(args):
    """
    open or write to .env file

    :param args[0]: path to .env dir
    :param args[1]: json key values
    """
    args = format_args(args)
    logging.getLogger(__name__).debug("args: %s", str(args))
    if len(args) > 0:
        path = os.path.expanduser(args[0])
        open_env(path)
    if len(args) > 1:
        write_env(path, args[1])
        open_env(path)
        
    else:
        print("Usage: python -m sonar.scripts.env <path to .env dir> [json]")

def format_args(args):
    if isinstance(args, list) and len(args) > 1 and isinstance(args[1], str):
        args[1] = json.loads(args[1])
    if isinstance(args, Namespace):
        args = [args.path, args.vars]
    if isinstance(args, str):
        args = args.split(' ')
    return args

def open_env(path):
    open_using_default_editor(path, file='.env')

def write_env(path, example:dict={}):
    if not os.path.exists(path):
        os.mkdir(path)
    if not os.path.exists(os.path.join(path, '.env')):
        with open(os.path.join(path, '.env'), 'w') as f:
            kv_strings = [f'{k}={v}' for k,v in example.items()]
            print(kv_strings)
            example = "\n".join(kv_strings)
            f.write(example)

def open_using_default_editor(path, file=''):
    filepath = os.path.join(path, file)
    editor = os.getenv('EDITOR', None)
    if editor:
        os.system(f"{editor} {filepath}")
    elif platform.system() == "Darwin":
        os.system(f'open {filepath}')
    elif platform.system() == 'Windows':
        os.system(f"{filepath}")
    else:
        logging.getLogger(__name__).warning("Can't open files because EDITOR env var not set.")

if __name__ == "__main__":
    main(sys.argv[1:])