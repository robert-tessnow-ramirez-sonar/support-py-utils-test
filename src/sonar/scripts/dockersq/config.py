"""configure dockersq containers

Usage: 

```bash
python -m sonar.scripts.dockersq.config
```
"""
import sys, textwrap
from sonar.utils import sql
from sonar.utils.dockersq import exec_psql, exec_sqlcmd
from sonar.utils.dockersq import db_container_names


def main():
    exec = None
    schema = None
    if not len(db_container_names()) > 0:
        print('No supported DB container is running.')
        return
    db_name = db_container_names()[0]
    if "postgres" in db_name:
        exec = exec_psql
        schema = 'public'
    elif "mssql" in db_name:
        exec = exec_sqlcmd
        schema = 'dbo'
    if exec:
        # exec(sql.disable_admin_password_reset())
        exec(sql.set_admin_password(schema))
        print(f'Set password_reset=false for user "admin".')
        exec(sql.create_admin_api_token(schema))
        print(f'Inserted API token called "admin" for user "admin".')
    else:
        print('DB is not supported.')

if __name__ == '__main__':
    main()
