"""search jira issues by jql and print results

usage: 
python -m sonar.scripts.jira.search "jql"
"""
import sys, json
import sonar.utils.jira as jira_utils


def main():
    print(account_names())

def account_names():
    issues = search('project in (SUPPORT, SCSUPPORT, PREMSUPP) and "Account Name[Short text]" !~ EMPTY')
    return [i['fields']['customfield_10223'] for i in issues]

def search(jql):
    jira = jira_utils.init_sonar_jira()
    return jira.search(jql=jql, fields='key,customfield_10223', per_page=100)
    
if __name__ == "__main__":
    main()