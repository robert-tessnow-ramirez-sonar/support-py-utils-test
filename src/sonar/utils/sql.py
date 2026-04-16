"""This module contains helpers for common SQL queries"""
import textwrap


def set_admin_password(schema='public'):
    """sql to set admin password to test123 """
    p = '100000$EA/2v/W3UmhjAncqjQZvqW0exsEUcM6B6YDuvC3RA3qiK2EuoGWHa8vih9a4sHWGdLd7FkezY7FPIBJ+FuB+9Q=='
    s = 'QAUgyyMrYdqEOQtIQcZ7U2P4jfQ'
    bool_val = '0' if schema == 'dbo' else 'false'
    return f"UPDATE {schema}.users SET reset_password={bool_val}, crypted_password='{p}', salt='{s}' WHERE login='admin';"

def create_admin_api_token(schema='public'):
    """sql to create an admin test123 api token"""
    sql = f"""
        INSERT INTO {schema}.user_tokens
        (
        uuid,
        user_uuid,
        name,
        token_hash,
        last_connection_date,
        created_at,
        type,
        expiration_date,
        project_uuid)
        VALUES(
        '79da5423-7dd5-4ee2-bf28-be9c01e4874c',
        (SELECT uuid FROM {schema}.users WHERE login='admin'),
        'nemo token',
        'c51dcc4e0deaee00fa5af30e29b6e1acbf32fcb3cea8c4b5cdeaecece8e248df439b2da1b834cb67bbafd2fa07d02f49',
        1767890288964,
        1767887330272,
        'USER_TOKEN',
        null,
        null
        );"""
    sql = textwrap.dedent(sql)
    sql = sql.replace('\n', '')
    return sql
