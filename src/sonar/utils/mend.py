"""This module contains static helpers for interacting with mend alerts-report.json exports.

Usage:

```python
results = search_alerts_report(report_file, cvefiles_or_cves)
rows = results_to_csv_rows(results)
for row in rows:
    print(*row, sep=',')
```
"""

import os
from sonar.utils.file import load_txt, load_json

default_report_file = os.path.expanduser('~/Downloads/SonarSource-alerts-report.json')

def search_alerts_report(report_file:str, cvefiles_or_cves:list) -> list[list]:
    """search a mend alerts-report.json for specified cves"""
    cves_to_search = get_cves_to_search(cvefiles_or_cves)
    all_alerts = load_json(os.path.expanduser(report_file))['alerts']
    cves_with_alerts = {a['vulnerabilityId'] for a in all_alerts if a['vulnerabilityId'] in cves_to_search}
    cves_without_alerts = set(cves_to_search) - cves_with_alerts
    results = [a for a in all_alerts if a['vulnerabilityId'] in cves_to_search]
    results.extend([{'vulnerabilityId':cve} for cve in cves_without_alerts])
    return results

def get_cves_to_search(files_or_cves:list) -> list:
    """given a list of cves (or files containg cves) return a list of cves"""
    cves_to_search = []
    for arg in files_or_cves:
        if os.path.exists(arg):
            cves_to_search.extend(load_txt(arg))
        else:
            cves_to_search.append(arg)
    return cves_to_search

def results_to_csv_rows(results:list[dict]) -> list[list]:
    """convert a list of mend alert dicts to csv rows"""
    return [alert_to_csv_row(r) for r in results]

def alert_to_csv_row(alert:dict) -> list:
    """convert a single mend alert dict to a csv row"""
    comment = f"\"{alert.get('changedStatus', {}).get('comment', '')}\""
    resolution = f"\"{alert.get('topFix', {}).get('fixResolution', '')}\""
    return [
        alert.get('vulnerabilityId', ''),
        alert.get('project', ''),
        alert.get('libraryName', ''),
        alert.get('status', ''),
        alert.get('severity', ''),
        comment.replace('\n',''),
        resolution.replace('\n',''),
    ]

def alerts_csv_headers():
    """return headers for mend alerts csv"""
    return [
        'vulnerabilityId',
        'project',
        'libraryName',
        'status',
        'severity',
        'comment',
        'fixResolution',
    ]