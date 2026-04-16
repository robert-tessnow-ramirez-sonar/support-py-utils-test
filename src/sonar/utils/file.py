"""This module contains help functions for dealing with files"""
from csv import DictReader
from json import load as json_load


def save_csv_row(file, *args):
    """writes args to the file as a csv row"""
    with open(file, 'a') as f:
        f.write(",".join(args) + '\n')

def load_txt(file) -> list:
    """load txt as a list"""
    with open(file) as file:
        return [line.rstrip() for line in file]

def load_csv(file, *args):
    """load csv as a list of row dicts"""
    with open(file, 'r') as f:
        dict_reader = DictReader(f)
        return list(dict_reader)

def load_json(file) -> dict:
    """load dict from json file"""
    with open(file, 'r') as f:
        return (json_load(f))
    
if __name__ == "__main__":
    print(load_csv('test.csv'))