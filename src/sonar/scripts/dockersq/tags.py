"""list sonarqube dockerhub tags

Usage: 

```bash
python -m sonar.scripts.dockersq.tags 2025
```
"""
from sonar.utils.api import DockerHubWrapper


def main(filter:str=None):
    tags = get_active_tags_from_dockerhub()
    for t in tags:
        if not filter or filter.lower() in t:
            print(t)

def get_active_tags_from_dockerhub():
    dh = DockerHubWrapper()
    tags = dh.list_respository_tags()
    active_tags = []
    for obj in tags:
        if 'tag_status' in obj.keys() and obj['tag_status'] != 'inactive':
            active_tags.append(obj['name'])
    return active_tags

      
if __name__ == '__main__':
    main()