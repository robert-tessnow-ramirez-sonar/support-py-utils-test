"""root argument parser for nemo"""
from argparse import ArgumentParser


nemo = ArgumentParser(
    prog='nemo', 
    description='The Support Team CLI.', 
    usage='nemo <command> [options]',
    epilog='''
    "The sea does not belong to tyrants. On its surface, they can still 
    exercise their iniquitous rights, fighting, destroying one another and indulging in 
    their other earthly horrors. But thirty feet below its surface their power ceases, 
    their influence dies out and their domination disappears! Ah, Monsieur, one must 
    live—live within the ocean! Only there can one be independent! Only there do I have no master! 
    There I am free! -- Captain Nemo"
    '''
)

subparsers = nemo.add_subparsers(metavar='COMMAND')

def nemo_func(args):
    return True

nemo.set_defaults(func=nemo_func)
