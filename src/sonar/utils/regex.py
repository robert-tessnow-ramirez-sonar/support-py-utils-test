from re import findall, match


class Patterns(object):
    cve = r'CVE-\d{4}-\d{4,}'
    zendesk_ticket = r'\d{4,}'

def is_zendesk_ticket_id(string:str):
    return bool(match(Patterns.zendesk_ticket, string))

def findall_cves(text:str) -> list[str]:    
    """find all cves in a given text"""
    return list(set(findall(Patterns.cve, text)))