"""print mapping of zendesk end users emails to ids"""
import json
from sonar.utils.zendesk import end_users_emails_ids, init_zdesk_zendesk


def main():
    zd = init_zdesk_zendesk()
    print(json.dumps(end_users_emails_ids(zd), indent=2))

if __name__ == "__main__":
    main()