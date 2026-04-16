"""run psql command on running docker sq db

Usage: 

```bash
python -m sonar.scripts.dockersq.psql \\l
```
"""
import sys
from sonar.utils.dockersq import exec_psql


def main(c:str=None):
    if c:
        print(exec_psql(c))
    else:
        print("Usage: python -m sonar.scripts.dockersq.psql <command>")
      
if __name__ == '__main__':
    if len(sys.argv) > 1:
        main(*sys.argv[1:])
    else:
        print("Usage: python -m sonar.scripts.dockersq.psql <command>")
        