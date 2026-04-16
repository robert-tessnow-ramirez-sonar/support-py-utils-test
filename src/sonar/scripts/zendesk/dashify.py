"""create a simple dashboard for zendesk views"""
import sys
from flask import Flask, request
from dotenv import load_dotenv
from sonar.utils.zendesk import init_sonar_zendesk
from sonar.utils.zendesk import init_zdesk_zendesk
from sonar.utils.zendesk import users_emails_ids


app = Flask(__name__)

def main(*args, **kwargs):
    """
    Usage: 
    
    `Usage: nemo run zendesk.dashify [view_ids...]`
    """
    if len(args) > 1:
        app.config['VIEW_IDS'] = args
        app.run()
    else:
       print('Usage: nemo run zendesk.dashify [view_ids...]')
       print('example: nemo run zendesk.dashify 27995723352466 27445120314898 28074398060050 28074427346194 28074546879506')

@app.route("/")
def index():
    sonar_zd = init_sonar_zendesk()
    html = ""
    base_url = "https://sonarsourcehelp.zendesk.com/agent/tickets"
    view_ids = app.config.get('VIEW_IDS', [])
    for view_id in view_ids:
        tickets = sonar_zd.list_tickets_from_view(int(view_id))
        view = sonar_zd.view_show(view_id)
        html += f"<br><b>{view['title']} ({len(tickets)})</b>"
        for t in tickets:
            html += f"<div><a href=\"{base_url}/{t['id']}\" target=\"_blank\">{t['id']} {t['subject']}</a></div>"
    return html

if __name__ == '__main__':
    main(sys.argv[1:])