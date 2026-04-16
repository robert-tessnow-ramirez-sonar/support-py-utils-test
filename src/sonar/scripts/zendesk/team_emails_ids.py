"""print mapping of team member emails to ids"""
import json
from sonar.utils.zendesk import team_emails_ids, init_sonar_zendesk


def main():
    zd = init_sonar_zendesk()
    print(json.dumps(team_emails_ids(zd), indent=2))

if __name__ == "__main__":
    main()