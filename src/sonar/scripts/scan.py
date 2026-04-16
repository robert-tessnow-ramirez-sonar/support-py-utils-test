"""script for detecting known errors in logs and other files.

This script is intentionally free of dependencies so that it can be
potentially shared with customers in the future or used as a standalone script.

Usage: scan.py <search_dir> <error_file>"""
import os
import sys
from json import load as json_load
from ripgrepy import Ripgrepy


class ScanPattern(object):
    def __init__(self, name=None, pattern=None, references=None, is_blocker=False, scanner=False, server=False):
        self.name = name
        self.pattern_str = pattern
        self.references = references
        self.is_blocker = is_blocker
        self.scanner = scanner
        self.server = server
        self.results = []
    
    def print_header(self):
        print("=" * 80)
        print(self.name)
        if len(self.references) > 0:
            print(*self.references, sep="\n")
        print("=" * 80)

    def print_results(self):
        if self.results:
            self.print_header()
            print(self.results)
        print()


def main(search_dir, scope='all', patterns=None, rg_path='rg'):
    errors = load_errors(patterns=patterns, scope=scope)
    for error in errors:
        rg = Ripgrepy(error.pattern_str, os.path.expanduser(search_dir), rg_path=rg_path)
        error.results = rg.H().n().m(1).o().run().as_string
    for error in errors:
        if error.results:
            error.print_results()

def load_errors(patterns=None, scope='all') -> list[ScanPattern]:
    errors = None
    if patterns:
        errors = load_errors_from_json(patterns)

    if scope == 'server':
        return [e for e in errors if e.server]
    elif scope == 'scanner':
        return [e for e in errors if e.scanner]
    else:
        return errors

def load_errors_from_json(file) -> list:
    return load_errors_from_dict(load_json(file))

def load_errors_from_dict(errors_dict) -> list:
    return [ScanPattern(**err) for err in errors_dict.get('errors', [])]

def load_json(file) -> dict:
    """load dict from json file"""
    with open(file, 'r') as f:
        return (json_load(f))

if __name__ == "__main__":
    main(*sys.argv[1:])
