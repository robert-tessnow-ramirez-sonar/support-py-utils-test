"""run scripts in sonar.scripts"""
import sys, pkgutil, importlib


def main(name, *args):
    name = f"sonar.scripts.{name}"
    importlib.import_module(name)
    pkgutil.resolve_name(name).main(*args)

if __name__ == "__main__":
    if len(sys.argv) < 0:
        main(*sys.argv[1:])
    else:
        print("Usage: run.py <file> <script_name> [args...]")
