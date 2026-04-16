from argparse import Namespace
from argparse import RawTextHelpFormatter
from sonar.cli.nemo.parsers import nemo
from sonar.utils.mend import search_alerts_report
from sonar.utils.mend import results_to_csv_rows
from sonar.utils.mend import alerts_csv_headers
from sonar.utils.mend import default_report_file
from sonar.utils.regex import is_zendesk_ticket_id
from sonar.utils.zendesk import search_ticket_for_cves
from sonar.utils.zendesk import init_sonar_zendesk


cve = nemo.subparsers.add_parser('cve', 
    help='search mend alerts-report.json for CVEs', 
    description='search mend alerts-report.json for CVEs',
    usage='nemo cve [cves|ticket_ids|paths]', 
    formatter_class=RawTextHelpFormatter,
    parents=[]
)
cve.add_argument('params', nargs="+", help="cves,txt files, or tickets containing cves")
cve.add_argument('--report', default=default_report_file, help="mend alerts report json export file")

def cve_func(args:Namespace):
    zd = init_sonar_zendesk()
    cves = []
    for p in args.params:
        if is_zendesk_ticket_id(p):
            cves.extend(search_ticket_for_cves(zd, p))
        else:
            cves.append(p)
    results = search_alerts_report(args.report, cves)
    rows = results_to_csv_rows(results)
    print(*alerts_csv_headers(), sep=',')
    for row in rows:
         print(*row, sep=',')

cve.set_defaults(func=cve_func)
