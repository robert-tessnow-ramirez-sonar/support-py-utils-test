"""This module contains static helper functions for interacting with Zendesk APIs.

Usage:

```python
zdesk_zendesk = init_zdesk_zendesk()
user_emails_ids = users_emails_ids(zdesk_zendesk)
```
"""
import os
from sonar.utils.api import load_from_dotenv, ZendeskWrapper, ApiConfig, load_dotenv, load_from_os
from zdesk import Zendesk as ZdeskZendesk
from sonar.utils.regex import findall_cves

# load_dotenv(os.path.expanduser('~/.nemo/.env'))

def init_zdesk_zendesk():
    """
    initialize a zdesk wrapper 
    docs: https://github.com/fprimex/zdesk
    """
    
    config = load_from_dotenv(prefix='ZENDESK')
    return ZdeskZendesk(config.origin, config.username, zdesk_api=config.password)

def init_sonar_zendesk():
    """init custom zd wrapper"""
    return ZendeskWrapper()

def users_emails_ids(zd:ZendeskWrapper) -> dict:
    """map zendesk user emails to IDs"""
    users = zd.list_users()
    return {u['email']: u['id'] for u in users}

def end_users_emails_ids(zd:ZendeskWrapper) -> dict:
    """map zendesk user emails to IDs"""
    users = zd.list_users()
    return {u['email']: u['id'] for u in users if u['role'] == "end-user"}

def users_emails_users(zd:ZendeskWrapper) -> dict:
    """map zendesk user emails to user objects"""
    users = zd.list_users()
    return {u['email']: u for u in users}

def orgs_names_ids(zd:ZendeskWrapper) -> dict:
    """map zendesk orgs to their ids"""
    orgs = zd.list_organizations()
    return {o['name']: o['id'] for o in orgs}

def orgs_names_orgs(zd:ZendeskWrapper) -> dict:
    """map zendesk orgs names to org objects"""
    orgs = zd.list_organizations()
    return {o['name']: o for o in orgs}

def team_emails_ids(zd:ZendeskWrapper) -> dict:
    """map team member emails to IDs"""
    users = zd.list_users()
    # 28968043845019 team member
    # 28846893979291 admin
    # 25385714508306 manager
    # 28968043861787 lead
    agent_roles = [28968043845019, 28846893979291, 25385714508306, 28968043861787]
    return {u['email']: u['id'] for u in users if u['custom_role_id'] in agent_roles }

def create_ticket(zd:ZdeskZendesk, ticket:dict):
    if 'ticket' not in ticket.keys():
        return zd.ticket_create(data={"ticket": ticket})
    return zd.ticket_create(data=ticket)

def import_ticket(zd:ZdeskZendesk, ticket:dict):
     if 'ticket' not in ticket.keys():
         return zd.imports_ticket(data={"ticket": ticket}, complete_response=True)
     return zd.imports_ticket(ticket)

def search_ticket_for_cves(zd: ZendeskWrapper, ticket_id:str):
    return search_ticket_text(zd, ticket_id, findall_cves)

def search_ticket_text(zd: ZendeskWrapper, ticket_id:str, search_func:callable):
    text = get_ticket_text(zd, ticket_id)
    return search_func(text)

def get_ticket_text(zd: ZendeskWrapper, ticket_id:str):
    text = ""
    ticket = zd.ticket_show(ticket_id)
    comments = zd.ticket_comments(ticket_id)
    text += ticket['subject']
    for c in comments:
        text += c['body']
    return text

if __name__ == "__main__":
    pass