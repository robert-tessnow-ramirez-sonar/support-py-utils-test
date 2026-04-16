"""This module contains static helper functions for Zendesk migration scripts."""
import json
from sonar.utils.file import save_csv_row as utils_save_csv_row
from concurrent.futures import ThreadPoolExecutor
from zdesk import ZendeskError


class ZendeskError(ZendeskError):
    pass

ACCOUNT_ALIAS = {
}

class UserNotInZendeskException(Exception):
    pass

class OrgNotInZendeskException(Exception):
    pass

def thread(things:list, func:callable , workers:int=50):
    with ThreadPoolExecutor(max_workers=workers) as executor:
        results = list(executor.map(func, things))
    executor.shutdown()
    return results

###############################################################################
# file helpers
###############################################################################

def load_json_file(file):
    with open(file, 'r') as f:
        return json.load(f)
    
def load_list_from_txt(file):
    with open(file) as file:
        return [line.rstrip() for line in file]

save_csv_row = utils_save_csv_row

###############################################################################
# mapping helpers
###############################################################################

def build_ticket_from_jira_issue_for_import(issue:dict, users_emails_ids:dict, team_emails_ids:dict) -> dict:
    ticket = build_ticket_from_jira_issue(issue, users_emails_ids, team_emails_ids)
    ticket['description'] = issue['renderedFields']['description']
    ticket['comments'] = []
    ticket['created_at'] = issue['fields']['created']
    ticket['updated_at'] = issue['fields']['updated']
    return ticket

def build_ticket_from_jira_issue(issue:dict, users_emails_ids:dict, team_emails_ids:dict) -> dict:
    """build a ticket from a jira issue"""
    ticket = {
        "requester_id": determine_requester_id(issue, users_emails_ids),
        "assignee_id": determine_assignee_id(issue, team_emails_ids),
        'subject': issue['fields']['summary'],
        'status': status_map(issue['fields']['status']['name']),
        'custom_status_id': custom_status_map(issue['fields']['status']['name']),
        'comment': {'html_body': issue['renderedFields']['description']},
        'tags': determine_tags(issue, team_emails_ids),
        'custom_fields': determine_custom_fields(issue),
        'external_id': issue['key']
    }
    return ticket

def priority_map(priority:str) -> str:
    """map priority to zendesk priority"""
    priority_map = {
        'blocker': 'urgent',
        'critical': 'high',
        'major': 'normal',
        'medium': 'normal',
        'normal': 'normal',
        'trivial': 'low'
    }
    return priority_map.get(priority.lower(), 'normal')

def status_map(status:str) -> str:
    """map status to zendesk status"""
    return {
        'In Qualification': 'open',
        'Waiting for Engineering': 'hold',
        'Waiting for Release': 'hold',
        'Waiting for customer': 'pending',
        'Provide more information': 'pending',
        'Resolved': 'solved',
        'Waiting for support': 'open',
        'Escalated': 'open',
    }[status]

def custom_status_map(status:str) -> str:
    """map status to zendesk status"""
    return {
        'In Qualification': 28846894265627,
        'Waiting for Engineering': 26681758905106,
        'Waiting for Release': 26681790170898,
        'Waiting for customer': 28846894272923,
        'Provide more information': 28846894272923,
        'Resolved': 28846914468635,
        'Waiting for support': 28846894265627,
        'Escalated': 28846894265627,
    }[status]

def in_map(status:str) -> str:
    """map status to zendesk status"""
    return {
        'In Qualification': 'qualification',
        'Waiting for Engineering': 'engineering',
        'Waiting for Release': 'engineering',
        'Waiting for customer': 'in_support',
        'Provide more information': 'qualification',
        'Resolved': 'in_support',
        'Waiting for support': 'in_support',
        'Escalated': 'escalations',
    }[status]

def determine_requester_id(issue:dict, users_emails_ids:dict):
    reporter_email = reporter_email_from(issue)
    if reporter_email not in users_emails_ids.keys():
        raise UserNotInZendeskException("Reporter email not in Zendesk.")
    return users_emails_ids[reporter_email]

def reporter_email_from(issue:dict):
    return issue['fields']['reporter']['emailAddress']

def determine_custom_fields(issue:dict) -> list:
    custom_fields = [
        {'id': 25957829339154, 'value': sonarqube_version_from(issue)},
        {'id': 26347600929810, 'value': issue_type_from(issue)},
        {'id': 26871764069394, 'value': external_id_from(issue)},
        {'id': 28870891335451, 'value': product_from(issue)},
        {'id': 26662835854738, 'value': in_from(issue)},
        {'id': 24768873168914, 'value': priority_from(issue)},
        {'id': 27553563167506, 'value': assignee_email_from(issue)}
    ]
    return custom_fields

def determine_assignee_id(issue:dict, team_emails_ids:dict) -> str:
    """determine ticket assignee based on issue values"""
    default_assignee_id = team_emails_ids['austin.smith@sonarsource.com']
    issue_assignee_email = assignee_email_from(issue)
    if email_in(team_emails_ids, issue_assignee_email):
        return team_emails_ids[issue_assignee_email]
    else:
        return default_assignee_id

def determine_tags(issue:dict, team_emails_ids:dict) -> list:
    """determine ticket tags based on issue values"""
    tags = ["jsm_migrated", "no_csat"]
    issue_assignee_email = assignee_email_from(issue)
    if not issue_assignee_email:
        tags.append('jsm_assignee_none')
    elif not email_in(team_emails_ids, issue_assignee_email):
        tags.append('jsm_assignee_not_in_zd')
    return tags

def product_from(issue:dict) -> str:
    if 'SCSUPPORT' in issue['key']:
        return 'sq_cloud'
    else:
        return 'sq_server'

def assignee_email_from(issue:dict):
    """returns assignee email if it exists, else None"""
    if 'assignee' in issue['fields'].keys() and issue['fields']['assignee']:
        return issue['fields']['assignee']['emailAddress']

def sonarqube_version_from(issue:dict):
    # TODO: test replacing 9.9 with ""
    return issue['renderedFields']['customfield_10197'] if issue['fields']['customfield_10197'] else '9.9'

def priority_from(issue:dict):
    return issue['fields']['priority']['name'].lower()

def external_id_from(issue:dict):
    """returls url to issue"""
    return 'https://sonarsource.atlassian.net/browse/' + issue['key']

def issue_type_from(issue:dict):
    return issue['fields']['issuetype']['name'].lower()

def in_from(issue:dict):
    return in_map(issue['fields']['status']['name'])

def email_in(emails_ids:dict, email:str):
   if email in emails_ids.keys():
       return True
   return False

def build_ticket_comments(issue, issue_comments, users_emails_ids:dict, issue_url, team_emails_ids:dict):
    ticket_comments = []
    for c in issue_comments:
        # make attachment links work
        comment_html = replace_relative_urls(c["renderedBody"])
        # if there's an email address on the comment
        if 'emailAddress' in c['author'].keys():
            # if the email address is associated to a zd user
            if c['author']['emailAddress'] in users_emails_ids.keys():
                # set the author to the zd user
                ticket_comments.append(dict(
                    author_id = users_emails_ids[c['author']['emailAddress']],
                    created_at = c['created'],
                    html_body = comment_html,
                    public = c['jsdPublic'],
                ))
            else:
                # email is not associated to a zd user; don't set author
                ticket_comments.append(dict(
                    created_at = c['created'],
                    html_body = comment_html,
                    public = c['jsdPublic'],
                ))
        else:
            # no email address on comment; don't set author, make internal
            ticket_comments.append(dict(
                created_at = c['created'],
                html_body = comment_html,
                public = False,
            ))
    # comment link to issue and attachments
    ticket_comments.append(build_attachments_comment(issue, issue_url))
    return ticket_comments

def replace_relative_urls(html):
    replace_href = "href=\\\"/rest/api/3/"
    replace_src = "src=\\\"/"
    replace_src_with = "src=\\\"https://sonarsource.atlassian.net/"
    replace_href_with = "href=\\\"https://sonarsource.atlassian.net/rest/api/3/"
    html = html.replace(replace_href, replace_href_with)
    html = html.replace(replace_src, replace_src_with)
    return html

def build_attachments_comment(issue:dict, issue_url):
    return dict(
        html_body = build_attachments_comment_html(issue, issue_url),
        public = False,
    )

def build_attachments_comment_html(issue:dict, issue_url):
    html = f"<div>Migrated from: <a href='{issue_url}'>{issue['key']}</a></div>"
    if 'attachment' not in issue['fields'].keys():
        return html
    html += "<ul>"
    for a in issue["fields"]['attachment']:
        name = a['filename']
        href = a["content"]
        html += f"<li><a href='{href}'>{name}</a></li>"
    html += "</ul>"
    return html

def filter_issues_in_phase(issues, account_names, emails):
    issues_in_phase = []
    for i in issues:
        email = i["fields"]["customfield_10222"]
        account_name = i["fields"]["customfield_10223"]
        if email in emails or account_name in account_names:
            issues_in_phase.append(i)
    return issues_in_phase

def account_org(account_name:str, orgs_names_ids:dict):
    """get organization_id for account name"""
    alias = None
    if account_name in ACCOUNT_ALIAS.keys():
        alias = ACCOUNT_ALIAS[account_name]
    if account_name in orgs_names_ids.keys():
        return orgs_names_ids[account_name]
    elif alias and alias in orgs_names_ids.keys():
        return orgs_names_ids[alias]

def comments_without_users(issue_comments, users_emails_ids:dict):
    """return jira comments that have emails without user in ZD"""
    comments_without_users = []
    for comment in issue_comments:
        if 'emailAddress' not in comment['author'].keys():
            # no email, skip
            continue
        elif comment['author']['emailAddress'] in users_emails_ids.keys():
            # user exists, skip
            continue
        else:
            comments_without_users.append(comment)
    return comments_without_users

def comment_authors_to_create(issue_comments, users_emails_ids:dict) -> dict:
    """return issue comment authors that don't exist in zendesk """
    comment_authors = {}
    for comment in issue_comments:
        if 'emailAddress' not in comment['author'].keys():
            # no email, skip
            continue
        elif comment['author']['emailAddress'] in users_emails_ids.keys():
            # user exists, skip
            continue
        else:
            key = comment['author']['emailAddress']
            comment_authors[key] = comment['author']
    return comment_authors

if __name__ == "__main__":
    pass