"""This module contains static helper functions for interacting with Jira APIs.

Usage:

```python
atlassian_jira = init_atlassian_jira()
add_issue_labels(atlassian_jira, 'SUPPORT-1234')
```
"""
from sonar.utils.api import load_from_dotenv, ApiConfig, JiraWrapper, ServiceDeskWrapper
from atlassian import Jira as AtlassianJira
from atlassian import ServiceDesk as AtlassianSD
import urllib.parse
import json,urllib
import logging

LOG=logging.getLogger(__name__)

def init_atlassian_jira() -> AtlassianJira:
    """
    initialize official atlassian jira wrapper

    docs: https://github.com/atlassian-api/atlassian-python-api
    """
    config = load_from_dotenv(prefix='JIRA', path='~/.jira/.env')
    return AtlassianJira(url=config.origin, 
                username=config.username, 
                password=config.password,
                cloud=True
            )

def init_atlassian_sd() -> AtlassianSD:
    """
     initialize official atlassian SD/JSM wrapper

    docs: https://github.com/atlassian-api/atlassian-python-api
    """
    config = load_from_dotenv(ApiConfig, prefix='JIRA', path='~/.jira/.env')

    return AtlassianSD(
                url=config.origin, 
                username=config.username,
                password=config.password,
                cloud=True
            )

def init_sonar_jira() -> JiraWrapper:
    """
    init custom jira wrapper
    """
    return JiraWrapper()

def init_sonar_sd() -> ServiceDeskWrapper:
    """
    init custom service desk wrapper
    """
    return ServiceDeskWrapper()

###############################################################################
# issues
###############################################################################

def jql(jira:JiraWrapper, jql:str):
    """Search issues with jql.
    
    Ex: `jql(jira, 'status in (open)')`
    """
    # jql = "project in (SUPPORT, SCSUPPORT, PREMSUPP) AND status not in (resolved, closed) and labels not in (zd-migrated)"
    # return jira.enhanced_jql_get_list_of_tickets(
    #     jql,
    #     fields='*navigable,customfield_10197,attachment', 
    #     expand='renderedFields'
    # )
    return jira.search(jql=jql, fields='*navigable,customfield_10197,attachment', expand='renderedFields')

def issue_labels_add(jira:AtlassianJira, issue_id_or_key, labels):
    """returns None if succesful, throws exception on error."""
    return jira.label_issue(issue_id_or_key, labels)

def issue_comments_get(jira:JiraWrapper, issue_id_or_key):
    """get all issue comments"""
    return jira.all('/issue/{id}/comment', list_key='comments', path_params=dict(id=issue_id_or_key), max_key='maxResults', query_params=dict(expand='renderedBody'))

def issue_comments_add(jira:AtlassianJira, issue_id_or_key, comment:str, visibility:dict|None):
    return jira.issue_add_comment(issue_id_or_key, comment,visibility)

if __name__ == "__main__":
    jira = init_sonar_jira()
    search_jql = 'project in (SUPPORT, SCSUPPORT, PREMSUPP) and labels in (zd-phase-1)'
    issues = jira.search(jql=search_jql, fields='key', per_page=100)
    print(len(issues))
    # jira = init_atlassian_jira()
    # r = jira.get_issue('SUPPORT-54707', fields='*navigable,customfield_10197,attachment', expand='renderedFields')
    # json.dumps(r, indent=2)