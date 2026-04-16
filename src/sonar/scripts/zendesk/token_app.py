"""flask app to create and manage Zendesk OAuth API tokens

Usage:

Add the following environment variables to your shell or .env file:

```configs
ZENDESK_ORIGIN="sonarsourcehelp"
TOKENAPP_REDIRECT_URI="http://localhost:5000/oauth"
TOKENAPP_SCOPES="read write"
TOKENAPP_TOKEN_FILE="~/.zendesk/.token"
```

Then run the app with:

```bash
python -m sonar.scripts.zendesk.token_app <path to .env file>
```
"""
import os, base64, hashlib, logging, json, sys
from argparse import Namespace
from flask import Flask, request
from dotenv import load_dotenv
import requests


CODE_VERIFIER = base64.urlsafe_b64encode(os.urandom(16)).rstrip(b'=').decode('utf-8')
HASHED_VERIFIER = hashlib.sha256(CODE_VERIFIER.encode('utf-8')).digest()
CODE_CHALLENGE = base64.urlsafe_b64encode(HASHED_VERIFIER).rstrip(b'=').decode('utf-8')

app = Flask(__name__)


def _mask_oauth_token(token: str) -> str:
    """Short preview only; never log or return full bearer tokens in HTML."""
    if not token:
        return ''
    t = token.strip()
    if len(t) <= 8:
        return '***'
    return f"{t[:4]}…*** ({len(t)} chars)"

def main(args):
    """
    Usage: 
    
    `python -m sonar.scripts.zendesk.token_app <path to .env file>`

    :param args[0]: path to .env file
    """
    setup(args)
    app.run()

def setup(args):
    """load os.environ values into app.config"""
    dotenv_file = args[0]
    logging.getLogger(__name__).info(dotenv_file)
    load_dotenv(dotenv_file)
    env_dir = os.path.expanduser("~/.tokenapp/")
    env_file_path = os.path.join(env_dir, '.zendesk_token')
    app.config['TOKENAPP_CLIENT_ID'] = os.environ.get('TOKENAPP_CLIENT_ID', 'sonar_support_app')
    app.config['TOKENAPP_REDIRECT_URI'] = os.environ.get('TOKENAPP_REDIRECT_URI', 'http://localhost:5000/oauth')
    app.config['TOKENAPP_SCOPES'] =  os.environ.get('TOKENAPP_SCOPES', 'read write')
    app.config['TOKENAPP_TOKEN_FILE'] = os.path.expanduser(os.environ.get('TOKENAPP_TOKEN_FILE', env_file_path))
    app.config['ZENDESK_ORIGIN'] = os.environ.get('ZENDESK_ORIGIN', 'https://sonarsourcehelp.zendesk.com')

@app.route("/")
def index():
    app.logger.info(f"token file: {app.config.get('TOKENAPP_TOKEN_FILE')}")
    details = request.args.get('details', None)
    token = load_token()
    if token and details:
        response = send_show_token_request(token)
        new_details = response.json()['token']
        return token_details_html(new_details)
    elif token:
       return token_html(token)
    return authorization_link_html()

@app.route("/oauth")
def oauth():
    token = load_token()
    code = request.args.get('code', None)
    if code and not token:
        response = send_create_token_request(code)
        if response.status_code == 200:
            token_data = response.json()
            save_token(token_data['access_token'])
            at = token_data['access_token']
            preview = _mask_oauth_token(at)
            return (
                "<p>Token created successfully and saved to the configured token file.</p>"
                f"<p><strong>Token (preview only):</strong> <code>{preview}</code></p>"
                "<p><a href='/'>back</a></p>"
            )
        else:
            return f"<p>{response.status_code} {response.text}</p>"
    elif not token:
        return f"<p>{request.args.get('error', 'unknown error')}: {request.args.get('error_description', 'unknown error')}</p>"
    else:
        return "<p>Token already exists.<a href='/'>Back</a></p>"

@app.route("/revoke")
def revoke():
    token = load_token()
    r = send_revoke_token_request(token)
    if r.status_code == 204:
        delete_token()
        return "<p>Token revoked successfully</p></p><a href='/'>Back</a>"
    else:
        return f"<p>Error revoking token: {r.status_code} {r.text}</p>"

def save_token(token:str):
    file = app.config['TOKENAPP_TOKEN_FILE']
    file_dir = file.replace(".zendesk_token", "")
    if not os.path.exists(file_dir):
        try:
            os.makedirs(file_dir)
        except FileExistsError:
            pass
    with open(file, "w") as f:
        f.write(token)

def shutdown_server():
    raise RuntimeError("Server going down")

def delete_token():
    file=app.config['TOKENAPP_TOKEN_FILE']
    with open(file, "w") as f:
        f.write('')

def load_token():
    file = app.config['TOKENAPP_TOKEN_FILE']
    try:
        with open(file, "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        app.logger.warning(f"Token file {file} not found")
        return None
    
def authorization_link_html():
    url = f"{app.config['ZENDESK_ORIGIN']}/oauth/authorizations/new"
    url += "?response_type=code"
    url += f"&redirect_uri={app.config['TOKENAPP_REDIRECT_URI']}"
    url += f"&client_id={app.config['TOKENAPP_CLIENT_ID']}"
    url += f"&scope={app.config['TOKENAPP_SCOPES']}"
    url += f"&code_challenge={CODE_CHALLENGE}"
    url += "&code_challenge_method=S256"
    return f"<a href='{url}'>Click here to authorize</a>"

def token_html(token:str):
    html = f"<p>Active token (preview): <code>{_mask_oauth_token(token)}</code></p>"
    html += "<br><a href='/revoke'><b>Revoke</b></a>"
    return html

def token_details_html(token_details:dict):
    html = f"<br>Client ID: {token_details['client_id']}"
    html += f"<br>Created At: {token_details['created_at']}"
    html += f"<br>Expires At: {token_details['expires_at']}"
    html += f"<br>ID: {token_details['id']}"
    html += f"<br>Scopes: {token_details['scopes']}"
    html += f"<br>Token: {_mask_oauth_token(token_details['token'])}"
    html += f"<br>URL: {token_details['url']}"
    html += f"<br>Used At: {token_details['used_at']}"
    html += f"<br>User ID: {token_details['user_id']}"
    html += "<br><a href='/revoke'><b>Revoke</b></a>"
    return html
    
def send_show_token_request(token) -> requests.Response:
    """Send a request to show the current token details"""
    return requests.get(
        f"{app.config['ZENDESK_ORIGIN']}/api/v2/oauth/tokens/current.json",
        headers={
            "Authorization": f"Bearer {token}",
        }
    )

def send_revoke_token_request(token) -> requests.Response:
    """Send a revoke token request to Zendesk API"""
    return requests.delete(
        f"{app.config['ZENDESK_ORIGIN']}/api/v2/oauth/tokens/current.json",
        headers={
            "Authorization": f"Bearer {token}",
        }
    )

def send_create_token_request(code:str) -> requests.Response:
    return requests.post(
        f"{app.config['ZENDESK_ORIGIN']}/oauth/tokens",
        headers={"Content-Type": "application/json"},
        data=json.dumps({
            "grant_type": "authorization_code",
            "code": code,
            "client_id": app.config['TOKENAPP_CLIENT_ID'],
            "redirect_uri": app.config['TOKENAPP_REDIRECT_URI'],
            "scope": app.config['TOKENAPP_SCOPES'],
            "code_verifier": CODE_VERIFIER
        })
    )

if __name__ == '__main__':
   if len(sys.argv) > 1:
       main(sys.argv[1:])
   else:
       print('Usage: python -m sonar.scripts.zendesk.token_app <path to .env file>')