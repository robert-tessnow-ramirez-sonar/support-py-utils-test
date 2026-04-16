"""helper module for tests"""
import os
import contextlib
import io
import sonar.utils.file


DIR = os.path.abspath(os.path.dirname(__file__))

def load_data(file):
    if '.json' in (file):
        return sonar.utils.file.load_json(f"{DIR}/data/{file}")
    else:
        raise Exception('File extension not supported')
    

def redirect_stdout(func:callable, *args, **kwargs):
    """redirects stdout to keep test output clean"""
    with contextlib.redirect_stdout(io.StringIO()) as buffer:
        return func(*args, **kwargs)

