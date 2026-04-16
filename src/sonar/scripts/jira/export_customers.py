"""get all customers from suppport jsm projects

usage: 
python -m sonar.scripts.jira.customers "jql"
"""
import sys, json, logging
import sonar.utils.jira as jira_utils
from sonar.utils.file import save_csv_row
from sonar.utils.zendesk import users_emails_ids
from sonar.utils.zendesk import init_zdesk_zendesk

LOG = logging.getLogger(__name__)

def main():
    export_customers_not_in_zendesk()

def export_customers_all():
    customers = get_all_customers()
    for customer in customers:
        export_customer(customer)

def export_customers_not_in_zendesk():
    """create csv of customers not in zendesk"""
    zd_end_users = get_zd_end_users()
    customers_all = get_all_customers()
    customers_not_in_zd = [c for c in customers_all if c['emailAddress'] not in zd_end_users.keys()]
    LOG.info(f"customers_all={len(customers_all)} customers_not_in_zd={len(customers_not_in_zd)}")
    save_csv_row('export_customers.csv', 'email', 'name', 'external_id', 'ticket_restriction', 'notes', 'tags')
    for customer in customers_not_in_zd:
        export_customer(customer)

def export_customer(customer:dict):
    tags = ['jsm_migrated', 'imported']
    if 'sonarsource.com' in customer['emailAddress']:
        tags.append('sonarsourcer')
    save_csv_row(
        'export_customers.csv',
        customer['emailAddress'],
        customer['displayName'],
        customer['accountId'],
        'requested',
        'USER CREATED FOR TICKET MIGRATION',
        f"\"{','.join(tags)}\""
    )

def get_zd_end_users():
    zd = init_zdesk_zendesk()
    return users_emails_ids(zd)

def get_all_customers():
    customers = []
    sd = jira_utils.init_sonar_sd()
    customers.extend(sd.get_customers('SUPPORT'))
    customers.extend(sd.get_customers('SCSUPPORT'))
    customers.extend(sd.get_customers('PREMSUPP'))
    LOG.info(f"all customers={len(customers)}")
    unique_customer_dict = {c['emailAddress']: c for c in customers}
    LOG.info(f"unique customers={len(unique_customer_dict.items())}")
    return [v for k,v in unique_customer_dict.items()]
    
if __name__ == "__main__":
    main()