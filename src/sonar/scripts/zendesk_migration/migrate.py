"""This script is used to migate Jira issues to Zendesk tickets.

Usage:

```bash
python -m sonar.scripts.zendesk_migration.migrate [email, accout_id...]
```
"""
import logging, sys, time, logging.config
import sonar.scripts.zendesk_migration.utils as migration_utils
import sonar.utils.jira as jira_utils
import sonar.utils.zendesk as zd_utils
from dotenv import load_dotenv
import os

ENV_PATH = os.environ.get("NEMO_ENV", os.path.expanduser('~/.nemo/.env'))

load_dotenv(ENV_PATH)


loggerformat = '%(asctime)s %(levelname)s [%(name)s][%(funcName)s] %(message)s'
# logging.config.dictConfig({'version': 1,'disable_existing_loggers': True})
LOG = logging.getLogger(__name__)
logging.basicConfig(level=logging.WARN, filemode='a', format=loggerformat, filename=f"{__name__}.log")

ATLASSIAN_JIRA = jira_utils.init_atlassian_jira()
ZDESK_ZENDESK = zd_utils.init_zdesk_zendesk()
SONAR_JIRA = jira_utils.init_sonar_jira()
SONAR_ZENDESK = zd_utils.init_sonar_zendesk()

USERS = None
ORGS = None
TEAM = None

JIRA_ORIGIN = SONAR_JIRA.config.origin
ZENDESK_ORIGIN = SONAR_ZENDESK.config.origin
CSV = 'zendesk_migration.csv'
DRY_RUN = False

def migrate_issue_by_key(issue_keys:str|list):
    if type(issue_keys) is str:
        issue_keys = [issue_keys]
    for issue_key in issue_keys:
        issue_url = f'{JIRA_ORIGIN}/browse/{issue_key}'
        STEP = 'GET ISSUE'
        try:
            issue = ATLASSIAN_JIRA.get_issue(issue_key, fields='*navigable,customfield_10197,attachment', expand='renderedFields')
            LOG.info(f"{STEP} {issue_url}")
            if 'labels' in issue['fields'].keys() and 'zd-migrated' in issue['fields']['labels']:
                raise Exception(f"{issue['key']} labeled 'zd-migrated' which indicates it has already been migrated; remove label to re-migrate.")
        except Exception as e: 
            LOG.error(f"{STEP} {issue_key}", exc_info=1)
            migration_utils.save_csv_row(CSV, issue_url, "", type(e).__name__, str(e))
            return
        migrate_issue(issue)

def migrate_issues_by_reporter(reporter_to_migrate):
    STEP = 'START MIGRATION'
    LOG.info(f"{STEP} for {reporter_to_migrate}")
    jql = f"reporter in (\'{reporter_to_migrate}\') and (labels = EMPTY or labels not in (zd-migrated, zd-dont-migrate)) and project in (SUPPORT)"
    migrate_by_jql(jql)

def migrate_issues_by_account_name(account_name):
    STEP = 'START MIGRATION'
    LOG.info(f"{STEP} for {account_name}")
    jql = f"\"Account Name[Short text]\" ~ \"{account_name}\" and (labels = EMPTY or labels not in (zd-migrated, zd-dont-migrate)) and project in (SUPPORT)"
    migrate_by_jql(jql)

def migrate_by_jql(jql):
    STEP = 'GET ISSUES'
    try:
        issues = jira_utils.jql(SONAR_JIRA, jql)
        LOG.info(f"{STEP} {len(issues)}")
        print(f"found {len(issues)} issues for {jql}")
        # if len(issues) > 0:
            # input(f"continue?> ")
        # if choice.lower() != 'yes':
        #     raise Exception('migration cancelled by user')
    except Exception as e:
        LOG.error(f"failed to get issues to migrate", exc_info=1)
        return

    STEP = 'MIGRATE ISSUES'
    LOG.info(f"{STEP} {len(issues)}")
    # migration_utils.thread(issues, migrate_issue, 20)
    for i in issues:
        migrate_issue(i)

def migrate_issue(i):
    global USERS
    issue_key = i['key']
    issue_url = f'{JIRA_ORIGIN}/browse/{issue_key}'
    ticket_url = ''
    
    reporter = i['fields']['reporter']

    if 'emailAddress' not in reporter.keys():
        LOG.error(f"MIGRATE ISSUE failed (reporter has no email): {issue_url}", exc_info=1)
        migration_utils.save_csv_row(CSV, issue_url, ticket_url,'CHECK REPORTER EMAIL', 'reporter has no email', 'reporter has no email')
        return
    
    if reporter['emailAddress'] not in USERS.keys():
        STEP = 'GET END-USER ORG'
        account_name = i["renderedFields"]["customfield_10223"]
        reporter_org_id = migration_utils.account_org(account_name, ORGS)
        # try:
        #     account_name = i["renderedFields"]["customfield_10223"]
        #     reporter_org_id = migration_utils.account_org(account_name, ORGS)
            # if not reporter_org_id:
            #     raise migration_utils.OrgNotInZendeskException(f"org with name '{account_name}' does not exist.")                
        # except Exception as e:
        #     LOG.error(f"{STEP} {issue_url} {reporter_name} {result}", exc_info=1)
        #     migration_utils.save_csv_row(CSV, issue_url, ticket_url, type(e).__name__, str(e))
        #     return
            
        STEP = 'CREATE END-USER' # FOR REPORTER
        try:
            reporter_email = reporter['emailAddress']
            reporter_name =  reporter["displayName"]
            new_user = dict(
                email=reporter_email,
                name=reporter_name,
                skip_verify_email=True,
                tags=['jsm_migrated'],
                notes=f'OLD USER CREATED DURING MIGRATION [{issue_key}]',
                external_id=reporter['accountId']
            )

            # TODO: tag?
            if reporter_org_id:
                new_user['organization_id'] = reporter_org_id

            result = ZDESK_ZENDESK.user_create(dict(user=new_user), complete_response=True)

            user_id = result['content']['user']['id']
            user_email = result['content']['user']['email']
            USERS[user_email] = user_id
            LOG.info(f"{STEP} {issue_key} {reporter_email} {user_id}", exc_info=1)
        except migration_utils.ZendeskError as e:
            LOG.error(f"{STEP} {issue_url} {reporter_name}", exc_info=1)
            migration_utils.save_csv_row(CSV, issue_url, ticket_url, type(e).__name__, str(e))
            return
        except Exception as e:
            LOG.error(f"{STEP} {issue_url} {reporter_name}", exc_info=1)
            migration_utils.save_csv_row(CSV, issue_url, ticket_url, type(e).__name__, str(e))
            return

    STEP = 'BUILD TICKET'
    try:
        zendesk_ticket = migration_utils.build_ticket_from_jira_issue_for_import(i, USERS, TEAM)
        LOG.info(f"{STEP} {issue_url}", exc_info=1)
    except Exception as e:
        LOG.error(f"{STEP} failed {issue_url}", exc_info=1)
        migration_utils.save_csv_row(CSV, issue_url, ticket_url, type(e).__name__, str(e))
        return

    STEP = 'GET ISSUE COMMENTS'
    try:
        issue_comments = jira_utils.issue_comments_get(SONAR_JIRA, i['key'])
        LOG.info(f"{STEP} {issue_url} {len(issue_comments)}")
    except Exception as e:
        LOG.error(f"{STEP} {issue_url}", exc_info=1)
        migration_utils.save_csv_row(CSV, issue_url, ticket_url, STEP, type(e).__name__, str(e))
        return
    
    STEP = 'CREATE END-USER FOR COMMENTS'
    # comments_without_users = migration_utils.comments_without_users(issue_comments, USERS)
    users_to_create = migration_utils.comment_authors_to_create(issue_comments, USERS)
    for email,author in users_to_create.items():
        try:
            author_email = author['emailAddress']
            author_name =  author["displayName"]
            if author_email in USERS.keys():
                # user may have been created by other thread already
                # if so, skip creating user, but continue with ticket import
                LOG.debug(f'{STEP}: skipping {author_email} because it exists already')
                continue
            new_user = dict(
                email=author_email,
                name=author_name,
                skip_verify_email=True,
                tags=['jsm_migrated'],
                notes=f'OLD USER CREATED DURING MIGRATION [{issue_key}]',
                external_id=author['accountId']
            )

            result = ZDESK_ZENDESK.user_create(dict(user=new_user), complete_response=True)
            status = result['status']

            if status == 201:
                # user created succesfully, add it to the global user dict
                user_id = result['content']['user']['id']
                user_email = result['content']['user']['email']
                USERS[user_email] = user_id
                LOG.info(f"{STEP} {issue_key} {author_email} {user_id}", exc_info=1)
            # elif result.status == 409:
            #     # multiple threads trying to create same user
            #     # wait and try again
            #     time.sleep(.5)
            #     if author_email in USERS.keys():
            #         # user may have been created by other thread already
            #         # if so, skip creating user, but continue with ticket import
            #         LOG.debug(f'{STEP}: skipping {author_email} because it exists already')
            #         continue

            #     # user still not created, try again
            #     result = ZDESK_ZENDESK.user_create(dict(user=new_user), complete_response=True)
            #     if result.status == 201:
            #         # user created succesfully, add it to the global user dict
            #         user_id = result['content']['user']['id']
            #         user_email = result['content']['user']['email']
            #         USERS[user_email] = user_id
            #         LOG.info(f"{STEP} {issue_key} {author_email} {user_id}", exc_info=1)
            else:
                # user not created, raise exception
                raise Exception(f"CREATE END-USER FOR COMMENTS status {status}")
        except migration_utils.ZendeskError as e:
            LOG.error(f"{STEP} {issue_url} {reporter_name}", exc_info=1)
            migration_utils.save_csv_row(CSV, issue_url, ticket_url, type(e).__name__, str(e))
            return
        except Exception as e:
            # @TODO: handle 409 DB collision
            LOG.error(f"{STEP} {issue_url} {author_name}", exc_info=1)
            migration_utils.save_csv_row(CSV, issue_url, ticket_url, type(e).__name__, str(e))
            return
        
    STEP = 'BUILD TICKET COMMENTS'
    try:
        zendesk_ticket['comments'] = migration_utils.build_ticket_comments(i, issue_comments, USERS, issue_url, TEAM)
        LOG.info(f"{STEP} {ticket_url} {len(zendesk_ticket['comments'])}")
    except Exception as e:
        LOG.error(f"{STEP} {issue_url}", exc_info=1)
        migration_utils.save_csv_row(CSV, issue_url, ticket_url, STEP, type(e).__name__, str(e))
        return

    if DRY_RUN:
        return

    STEP = 'IMPORT TICKET'
    try:
        result = zd_utils.import_ticket(ZDESK_ZENDESK, zendesk_ticket)
        status_code = result['response'].status_code
        if status_code > 300:
            raise Exception(f"error status code {status_code} {result}")
        LOG.info(f"{STEP} {issue_url}")
    except Exception as e:
        LOG.error(f"{STEP} {issue_url}  {zendesk_ticket}", exc_info=1)
        migration_utils.save_csv_row(CSV, issue_url, ticket_url, type(e).__name__, str(e))
        return
    
    ticket_id = result['content']['ticket']['id']
    ticket_url = f"{ZENDESK_ORIGIN}/agent/tickets/{ticket_id}"
    
    STEP = 'LABEL ISSUE zd-migrated'
    try:
        result = jira_utils.issue_labels_add(ATLASSIAN_JIRA, issue_key, ['zd-migrated'])
        LOG.info(f"{STEP} {issue_url}")
    except Exception as e:
        LOG.error(f"{STEP} {issue_url}")
        migration_utils.save_csv_row(CSV, issue_url, ticket_url, type(e).__name__, str(e))
        return

    STEP = "COMPLETE"
    LOG.debug(f"{STEP} {issue_url} {ticket_url}")
    migration_utils.save_csv_row(CSV, issue_url, ticket_url, STEP, "", "")

def setup():
    LOG.debug("START PRE-MIGRATION SETUP")
    STEP = 'SETUP'
    try:
        global USERS
        global ORGS
        global TEAM
        USERS = zd_utils.users_emails_ids(SONAR_ZENDESK)
        ORGS = zd_utils.orgs_names_ids(SONAR_ZENDESK)
        TEAM = zd_utils.team_emails_ids(SONAR_ZENDESK)
        LOG.debug(f"SETUP COMPLETE users={len(USERS.items())} orgs={len(ORGS.items())} team={len(TEAM.items())}")
        return True
    except Exception: 
        LOG.error(f"{STEP}", exc_info=1)

def main(args, recursed=False):
    if not recursed and not setup():
        return
    
    for arg in args:
        if '.txt' in arg:
            args = migration_utils.load_list_from_txt(arg)
            migration_utils.thread(args, migrate_issues_by_reporter, 10)
            # migration_utils.thread(args, migrate_issues_by_account_name, 10)
            # main(args, recursed=True)
        elif '@' in arg or arg.startswith('qm:'):
            migrate_issues_by_reporter(arg)
        elif arg.startswith('SUPPORT') or arg.startswith('PREMSUPP') or arg.startswith('SCSUPPORT'):
            migrate_issue_by_key(arg)
        elif "all_open" in arg:
            print(f"MIGRATE ALL OPEN ISSUES")
            # input(f"PRESS ENTER TO CONTINUE> ")
            jql = "project in (SUPPORT, PREMSUPP, SCSUPPORT) and (labels = EMPTY or labels not in (zd-migrated)) and status not in (resolved, closed)"
            migrate_by_jql(jql)
        else:
            print('migrating account name...')
            print(f"MIGRATE ACCOUNT: {arg}")
            # input(f"PRESS ENTER TO CONTINUE> ")
            migrate_issues_by_account_name(arg)
        

if __name__ == "__main__":
    if len(sys.argv) <= 1:
        print('enter arguments to run migration')
    else:
        if sys.argv[1] == 'test':
            DRY_RUN = True
            main(sys.argv[2:])
        else:
            main(sys.argv[1:])