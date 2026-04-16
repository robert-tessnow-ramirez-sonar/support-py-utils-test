"""hello world flask app for zendesk"""
from flask import Flask, request
from dotenv import load_dotenv
from sonar.utils.zendesk import init_sonar_zendesk


app = Flask(__name__)

def main():
    """
    Usage: 
    
    `python -m sonar.scripts.zendesk.flask_hello_world`
    """
    app.run()

# tell flask what to do when user requests /
@app.route("/")
def index():
    # grab ?view= query param value
    view = request.args.get('view', None)

    # initialize zendesk API client
    zd = init_sonar_zendesk()
    html = ""

    # if view has a value...
    if view:
        # get tickets in view from zendesk
        tickets = zd.list_tickets_from_view(int(view))

        # create some html for each ticket
        for ticket in tickets:
            html += f"<div>{ticket['id']}: {ticket['subject']}</div>"
    else: 
        # othwerwise...show a list of view links
        html += "<h2>Views</h2>"
        html += "<div><a href='?view=28846894424859'>My tickets: open</a></div>"
        html += "<div><a href='?view=28870625114395'>Unassigned</a></div>"
        html += "<div><a href='?view=27995723352466'>Created last 24</a></div>"
    
    # return html to browser
    return html

if __name__ == '__main__':
       main()