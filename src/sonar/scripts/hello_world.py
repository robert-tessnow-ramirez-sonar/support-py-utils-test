"""example script for nemo run

Usage: hello_world.py <argument>"""
import sys


def main(*args):
    return print(__doc__) if not any(args) else print(*args)

if __name__ == "__main__":
    main(*sys.argv[1:])