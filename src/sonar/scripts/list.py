"""list scripts in the sonar.scripts"""
import os.path, pkgutil
import sonar.scripts as scripts
from sonar.utils.io import pplist


def excluded_scripts():
    """list of scripts to exclude from the listing"""
    return [
        'utils', 
        'run', 
        'list', 
        'zendesk_migration.label_phase_1',
        'zendesk_migration.migrate',
        'zendesk_migration.utils',
        'zendesk.token_app',
        'zendesk.dl',
        'env',
        'dockersq.start',
        'jira.export_customers',
        'jira.search',
        'jira.account_names',
        'zendesk.team_emails_ids',
        'zendesk.user_emails_ids',
        'hello_world'
    ]

def main(*args):
    pkgpath = os.path.dirname(scripts.__file__)
    gen = pkgutil.walk_packages([pkgpath], prefix='sonar.scripts.')
    name_and_doc = [[get_name(g), get_doc(g)] for g in gen if not g.ispkg and get_name(g) not in excluded_scripts()]
    pplist(name_and_doc)

def get_doc(g:pkgutil.ModuleInfo) -> str:
    name = g.name
    """Get the docstring of a script."""
    module = pkgutil.resolve_name(name)
    return module.__doc__.splitlines()[0] if module.__doc__ else ""

def get_name(g:pkgutil.ModuleInfo) -> str:
    """Get the name of a script."""
    return g.name.replace('sonar.scripts.', '')

if __name__ == "__main__":
    main()