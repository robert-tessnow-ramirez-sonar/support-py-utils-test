# support-py-utils

Python utilities for the support team.

## Usage

### Configure environment

Create or edit your `~/.zendesk/.env` and `~/.jira/.env` files and define the following (be sure to replace `email` and `token` with your zendesk and jira credentials; replace `cert_path` with the path to your system's certs<sup>1</sup>).

```properties
ZENDESK_ORIGIN="https://help.sonarsource.com"
ZENDESK_API_PATH="/api/v2"
ZENDESK_USERNAME="email/token"
ZENDESK_PASSWORD="token"
ZENDESK_AUTH_TYPE='basic'
ZENDESK_VERIFY="cert_path"

JIRA_ORIGIN="https://sonarsource.atlassian.net"
JIRA_API_PATH="/rest/api/3"
JIRA_USERNAME="email"
JIRA_PASSWORD="token"
JIRA_AUTH_TYPE='basic'
JIRA_VERIFY="cert_path"
```

> 1. The path to your system certificates depends on your operating system.
> 
> * Ubuntu: `/etc/ssl/certs/ca-certificates.crt`
> * OS X: `/System/Library/Keychains/SystemRootCertificates.keychain`
> * Windows: `???`

### Run from src dir

After cloning the repo, you can execute utilities from `src/` without installing.

```bash
cd support-py-utils/src/
python -m sonar.scripts.zendesk_migration.migrate
```

### Installation

To run from anywhere in the file system, install with pip.

```bash
cd support-py-utils
pip install .
python -m sonar.scripts.zendesk_migration.migrate
```

Or, if you prefer, install into a python virtual environment.

```bash
cd support-py-utils
python -m venv .venv
source .venv/bin/activate
pip install .
python -m sonar.scripts.zendesk_migration.migrate
```


## Contents

* `scripts.zendesk_migration.migrate` - migrate tickets from jira to zendesk.
* `scripts.zendesk.team_emails_ids` - print a mapping of team member emails to IDs.
* `scripts.zendesk.user_emails_ids` - print a mapping of end user emails to IDs.

## scripts.zendesk_migration.migrate

### Args

The `migrate` script accepts a mix of `filename`, `issue_key`, `account_id`, and `account_name` arguments and decides what to do with each arg based on the string's contents.

```python
for arg in args:
    if '.txt' in arg:
        args = migration_utils.load_list_from_txt(arg)
        main(args)
    elif '@' in arg or arg.startswith('qm:'):
        migrate_issues_by_reporter(arg)
    elif arg.startswith('SUPPORT') or arg.startswith('PREMSUPP') or arg.startswith('SCSUPPORT'):
        migrate_issue_by_key(arg)
    else:
        print(f"MIGRATE ACCOUNT: {arg}")
        input(f"PRESS ENTER TO CONTINUE> ")
        migrate_issues_by_account_name(arg)
```

### Supply args from .txt

If you pass the script a filename containg `.txt`, it will load the file into a list and run a migration against each line.

```bash
cat to_import.txt
tomigrate@example.com
SUPPORT-1234
qm:9a1b379f-a856-4aad-a61b-4f9cefc64241:3606bb13-7051-458e-bf01-b2258ffd7471
"ACME Company"

python -m sonar.scripts.zendesk_migration.migrate to_import.txt
```

### Dry run

You can perform a dry-run by passing 'test' as the first argument.

```bash
python -m sonar.scripts.zendesk_migration.migrate test "account name"
```

This sets `DRY_RUN` to `True`, which forces the `migrate_issue` function to return before the `IMPORT TICKET` step.

```python
if DRY_RUN:
    return

STEP = 'IMPORT TICKET'
```


### Migrate by issue(s)

Migrate issue(s) by `issue_key`.

```bash
python -m sonar.scripts.zendesk_migration.migrate SUPPORT-1234
```


### Migrate by reporter(s)

Migrate all issues for a reporter using the reporter's `account_id` or `email`.

```bash
python -m sonar.scripts.zendesk_migration.migrate qm:9a1b379f-...
python -m sonar.scripts.zendesk_migration.migrate migrate@example.com
```

### Migrate by account name(s)
Migrate all issues associated to an account name.

```bash
python -m sonar.scripts.zendesk_migration.migrate "ACME Company"
```

**Note**: uses this JQL: `Account Name[Short text] ~ "ACME Company"` -- this means that if `Account Name[Short text]` is not set on the issue, or the account name has changed, the issue will not be apart of the migration.

### Migration results

Migration results for each issue are logged to `zendesk_migration.csv` with the following schema.


| jira_url                                               | zendesk_url                                     | step               | error     | error_message |
|--------------------------------------------------------|-------------------------------------------------|--------------------|-----------|---------------|
| https://sonarsource.atlassian.net/browse/SUPPORT-54707 | https://help.sonarsource.com/agent/tickets/1234 | COMPLETE MIGRATION |           |               |
| https://sonarsource.atlassian.net/browse/SUPPORT-54708 |                                                 | GET ISSUE          | HTTPError | 404 not found |

### Column description

| column        | description                                |
|---------------|--------------------------------------------|
| jira_url      | jira issue url                             |
| zendesk_url   | zendesk ticket url (if import successful)  |
| step          | the migration step progress                |
| error         | error type (if error)                      |
| error_message | error message (if error)                   |


### Troubleshooting errors

If migration fails for a particular issue, use the stacktrace logged to console to troubleshoot. After the issue is resolved, re-run the migration. If needed, re-run the migration for a single issue to confirm the error is resolved. 

```bash
python -m sonar.scripts.zendesk_migration.migrate SUPPORT-54708
```

`zd-migrated` is added to the labels of succesfully migrated issues and the issue search filters out issues with the `zd-migrated` label. So, you can re-run the full migration to retry any issues that failed to migrate previously.

```bash
python -m sonar.scripts.zendesk_migration.migrate account_emails_to_migrate.txt
```

## Directory structure

```bash
.
├── sonar                           # namespace
│   ├── cli                         # command-line interfaces
│   ├── scripts                     # ad-hoc scripts
│   │   ├── zendesk                 # zendesk api scripts
│   │   └── zendesk_migration       # zendesk migration lib
│   │       ├── migrate.py          # zendesk migration script
│   │       └── utils.py            # zendesk migration helpers
│   └── utils                       # helper module for use by clis and scripts
```