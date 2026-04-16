"""search jira issues by jql and print results

usage: 
python -m sonar.scripts.jira.search "jql"
"""
import sys, json
import sonar.utils.jira as jira_utils


def search(jql):
    jira = jira_utils.init_sonar_jira()
    return jira.search(jql=jql, fields='key', per_page=100) 

def main(args):
    print(json.dumps(search(args), indent=2))

if __name__ == "__main__":
    if len(sys.argv) <= 1:
        print('enter arguments to run script')
    else:
        main(sys.argv[1])