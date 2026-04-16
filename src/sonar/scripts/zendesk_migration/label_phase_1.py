"""search jira issues by jql and print results

usage: 
python -m sonar.scripts.jira.search "jql"
"""
import sys, json, logging
import sonar.utils.jira as jira_utils
from sonar.utils.api import Request
from sonar.utils.file import load_txt
from concurrent.futures import ThreadPoolExecutor


DRY_RUN = False

SONAR_JIRA = jira_utils.init_sonar_jira()
ATLASSIAN_JIRA = jira_utils.init_atlassian_jira()


def main(args):
    DRY_RUN = args[0].lower() == 'test'
    if DRY_RUN:
        if len(args) < 2: 
            print('include a filename to run script')
            return
        accounts_or_reporters = load_txt(args[1])
    else:
        accounts_or_reporters = load_txt(args[0])

    thread(accounts_or_reporters, label_by_account_or_reporter)

    
def thread(things:list, func:callable , works:int=50):
    with ThreadPoolExecutor(max_workers=50) as executor:
        results = list(executor.map(func, things))
    executor.shutdown()
    return results

def label_by_account_or_reporter(arg):
    print(arg)
    if "@" in arg:
        return label_by_reporter(arg)
    else:
        return label_by_account(arg)

def label_by_account(account:str):
    JQL = 'project in (SUPPORT, SCSUPPORT, PREMSUPP) and "Account Name[Short text]" ~ "{}" and (labels = EMPTY or labels not in (zd-phase-1))'
    issues = SONAR_JIRA.search(jql=JQL.format(account), fields='key', per_page=100)
    num_issues = len(issues)
    logging.getLogger(__name__).info(f"found {num_issues} issues for {account}")
    for i in issues:
        label(i)

def label_by_reporter(reporter:str):
    JQL = f'project in (SUPPORT, SCSUPPORT, PREMSUPP) and reporter in ("{reporter}") and (labels = EMPTY or labels not in (zd-phase-1))'
    issues = SONAR_JIRA.search(jql=JQL, fields='key', per_page=100)
    num_issues = len(issues)
    logging.getLogger(__name__).info(f"found {num_issues} issues for {reporter}")
    for i in issues:
        label(i)

def label(i:dict):
    try:
        key = i['key']
        if not DRY_RUN:
            r = jira_utils.issue_labels_add(ATLASSIAN_JIRA, key, ['zd-phase-2'])
            logging.getLogger(__name__).info(f"labeled {key}")
        else:
            logging.getLogger(__name__).info(f"labeled {key}")
    except Exception as e:
        logging.getLogger(__name__).error(f"error labeling issues {key}", exc_info=1)



if __name__ == "__main__":
    if len(sys.argv) <= 1:
        print('enter arguments to run script')
    else:
        main(sys.argv[1:])
