"""nemo specific helpers"""
import os
from argparse import Namespace
from sonar.utils.api import certifi_where

# Names of argparse attributes that must never appear in debug logs.
_SENSITIVE_ARG_NAMES = frozenset(
    {
        'jfrog_token',
        'keycloak_admin_password',
    }
)


def redact_args_for_logging(args) -> str:
    """Safe representation of parsed CLI args for debug logging (secrets redacted)."""
    if args is None:
        return str(args)
    d = vars(args).copy()
    for k in _SENSITIVE_ARG_NAMES:
        if d.get(k):
            d[k] = '***REDACTED***'
    return repr(Namespace(**d))


def cli_print(message):
    print(f"[NEMO]: {message}")

def cli_input(message):
    return input(f"[NEMO]: {message}")

def prep_args_for_dl(args:Namespace):
    """used to prepare args before passing to dl.main"""
    if args.params:
        return [args.type, args.dir, str(args.flat), args.regex, *args.params]

def dotenv_file_exists():
    return os.path.exists(dotenv_file())

def dotenv_file():
    return os.path.join(dotdir(), '.env')

def dotdir() -> str:
    return os.path.expanduser('~/.nemo')

def example_vars():
    return {
        "ZENDESK_PASSWORD": "zendesk_password",
        "ZENDESK_AUTH_TYPE": "bearer",
        "# ZENDESK_USERNAME": "email@sonarsource.com/token",
        "# ZENDESK_PASSWORD": "zendesk_api_token",
        "# ZENDESK_AUTH_TYPE": "basic",
        "ZENDESK_VERIFY": certifi_where(),
        "ZENDESK_ORIGIN": "https://help.sonarsource.com",
        "ZENDESK_API_PATH": "/api/v2",
        "ZENDESK_MAX_WORKERS": "10",
        "TOKENAPP_REDIRECT_URI": "http://localhost:5000/oauth",
        "TOKENAPP_SCOPES": "read write",
        "TOKENAPP_TOKEN_FILE" :"~/.nemo/.zendesk_token",
    }

def token_file_exists():
    return os.path.exists(token_file())

def token_file():
    return os.path.expanduser(os.environ.get('TOKENAPP_TOKEN_FILE', '~/.nemo/.zendesk_token'))
