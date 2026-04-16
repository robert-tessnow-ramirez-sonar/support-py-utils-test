"""This module contains helpers for interacting with and retrieving file system paths"""
import sysconfig
import sonar.data as data


def package_bin(binary:str):
    """Returns the absolute installation path for a package binary dependency.
    
    Note: the binary must be installed with pip and added to install_requires in setup.py.
    """
    return f'{sysconfig.get_paths()["scripts"]}/{binary}'

def package_data(file:str):
    """Returns the absolute installation path for a package data file.
    
    Note: the file must be listed in MANIFEST.ini to be installed with package.
    """
    return data.file(file)
