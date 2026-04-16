"""script to get all of a ticket's attachments


Usage: 

```bash
python -m sonar.scripts.zendesk.dl [options]
```
"""
import sys,os, re, logging, requests, time, json
from re import match
from datetime import datetime
from concurrent.futures import as_completed
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import sonar.utils.zendesk as zd_utils
from sonar.utils.api import ZendeskWrapper


DONE = 0
TOTAL = 0
LOCK = Lock()
SHOW_PROGRESS = True

def main(args):
    """
    Usage: 
    
    `python -m sonar.scripts.zendesk.dl <type> <dl_dir> <flat?> <ticket_id>...`

    :param args[0]: tickets|views|search|sifs
    :param args[1]: the root download directory (path)
    :param args[2]: dl into a ticket dir or flatten (true/false)
    :param args[3]: regex file_name filter
    :param args[4:]: ticket_ids(s), view_id(s), or search query
    """
    logging.getLogger(__name__).debug(args)
    if len(args) < 4:
        logging.getLogger(__name__).debug("missing arg(s)")
        return
        
    zd = zd_utils.init_sonar_zendesk()
    downloads = []
    downloads.extend(download_args_for_tickets(zd, args))
    downloads.extend(download_args_for_views(zd, args))
    downloads.extend(download_args_for_search(zd, args))
    downloads.extend(download_args_for_sifs(zd, args))
    dl_attachments(zd, downloads)
    return 1

def download_args_for_search(zd:ZendeskWrapper, args):
    """return a list of download_args for search query(s)"""
    if args[0] != 'search':
        return []
    ticket_ids = []
    for query in args[4:]:
        results = zd.search(query)
        ticket_ids.extend([str(r['id']) for r in results if r['result_type'] == 'ticket'])
    ticket_args = ['tickets', args[1], args[2], args[3], *ticket_ids]
    return download_args_for_tickets(zd, ticket_args)

def download_args_for_sifs(zd:ZendeskWrapper, args):
    """return a list of download_args for search query(s)"""
    if args[0] != 'sifs':
        return []
    dl_args = []
    for org in args[4:]:
        results = zd.search(f"organization:\"{org}\" -tags:jsm_migrated")
        ticket_ids = [str(r['id']) for r in results if r['result_type'] == 'ticket']
        dl_dir = os.path.join(args[1], f'{org.replace(" ", "_").lower()}_sifs')
        flat = args[2]
        ticket_args = ['tickets', dl_dir, flat, ".*support-info.*", *ticket_ids]
        dl_args.extend(download_args_for_tickets(zd, ticket_args))
    return dl_args

def download_args_for_views(zd:ZendeskWrapper, args):
    """return a list of download_args for view(s)"""
    if args[0] != 'views':
        return []
    ticket_ids = []
    for view_id in args[4:]:
        results = zd.list_tickets_from_view(view_id)
        ticket_ids.extend([str(r['id']) for r in results])
    ticket_args = ['tickets', args[1], args[2], args[3], *ticket_ids]
    return download_args_for_tickets(zd, ticket_args)

def download_args_for_tickets(zd:ZendeskWrapper, args:list):
    """get ticket comments for each ticket ID and build a list of dl args"""
    logging.getLogger(__name__).debug(args)
    if args[0] != 'tickets':
        return []
    dl_dir = args[1]
    dl_flat = args[2] == 'True'
    dl_regex = args[3]
    dl_params = args[4:]

    downloads = []
    for ticket_id in dl_params:
        att_dir = ticket_id if not dl_flat else None
        # flush_print('gathering attatchments')
        comments = zd.all(f'/tickets/{ticket_id}/comments', list_key='comments')
        for comment in comments:
            for attachment in comment['attachments']:
                if dl_regex and not match(dl_regex, attachment['file_name']):
                    continue
                file_name = determine_filemame(attachment, comments)
                content_url = attachment['content_url']
                if not already_downloaded(full_path(final_dl_dir(dl_dir, att_dir), file_name)):
                    downloads.append(download_args(content_url, file_name, dl_dir=dl_dir, att_dir=att_dir))
    return downloads

def download_args(content_url:str, file_name:str, dl_dir:str='./', att_dir:str=None):
    is_sif = re.match('(.*support-info.*json|.*system-info.*json)', file_name)
    dl_dir = final_dl_dir(dl_dir, att_dir)
    file_path = full_path(dl_dir, file_name)
    dl_args = {
        "content_url": content_url,
        "file_name": file_name,
        "file_path": file_path,
        "dl_dir": dl_dir,
        "is_sif": is_sif
    }
    return dl_args

def determine_filemame(attachment:dict, comments:list):
    file_name = attachment["file_name"]
    if is_duplicate_file_name(file_name, comments):
        name, extension = os.path.splitext(file_name)
        return f"{name} ({attachment['id']}){extension}"
    return file_name

def is_duplicate_file_name(file_name:str, comments:list):
    file_names = [att['file_name'] for comment in comments for att in comment['attachments']]
    return file_names.count(file_name) > 1

def already_downloaded(file_path:str):
    return os.path.exists(file_path)

def final_dl_dir(dl_dir, att_dir):
    if att_dir:
        return os.path.join(os.path.expanduser(dl_dir), att_dir)
    return os.path.expanduser(dl_dir)

def full_path(dl_dir:str,  file_name:str):
    return os.path.join(dl_dir, file_name)

def dl_attachments(zd:ZendeskWrapper, downloads:list):
    """use ThreadPool to request a list of URLs concurrently"""
    logging.getLogger(__name__).info('started')
    start = datetime.now()
    responses = []
    global DONE
    global LOCK
    global TOTAL
    DONE = 0
    TOTAL = len(downloads)
    with ThreadPoolExecutor(max_workers=int(zd.config.max_workers)) as executor:
        futures = [executor.submit(dl_attachment, zd, d) for d in downloads]
        for future in as_completed(futures):
            if SHOW_PROGRESS:
                progress(LOCK, TOTAL, DONE)
            responses.append(future.result())
    logging.getLogger(__name__).info(f'done | count={len(responses)} | time={end(start)}')
    return responses

def end(start:datetime):
    end = datetime.now()-start
    return f'{end.seconds}.{str(end.microseconds)[:2]}'

def progress(lock:Lock, total:int, done:int):
    cursor_up = '\x1b[1A'
    global DONE
    with lock:
        DONE += 1
        print(f'Downloading attachments: {done}/{total}\r', sep='', end='\n', flush=True)
        print(cursor_up*2)

def flush_print(arg):
    cursor_up = '\x1b[1A'
    print(f'{arg}\r', sep='', end='\n', flush=True)
    print(cursor_up*2)

def dl_attachment(zd:ZendeskWrapper, download_args:dict):
    dl_dir = download_args['dl_dir']
    content_url = download_args['content_url']
    filepath = download_args['file_path']
    is_sif = download_args['is_sif']
    if not os.path.exists(dl_dir):
        try:
            os.makedirs(dl_dir)
        except FileExistsError:
            pass
    response = get(content_url, zd.session)
    if is_sif and response.status_code < 399:
        with open(f'{filepath}', 'w') as outfile:
            t = response.text
            try:
                j = json.loads(t, strict=False)
                outfile.write(json.dumps(j, indent=4))
            except json.decoder.JSONDecodeError as e:
                logging.getLogger(__name__).error(f'{e.msg} - {content_url}')
    else:
        response.raw.decode_content = True
        with open(f'{filepath}', 'wb') as outfile:
            outfile.write(response.content)
        return 1

def get(url, session: requests.Session, retries=0, retry_limit=3):
    """get request a url with python requests library"""
    try:
        start = datetime.now()
        r = session.get(url)
        stop = datetime.now()
    except requests.exceptions.SSLError as e:
        print(f'requests.exceptions.SSLError: {e.request.method} {e.request.url}\n')
        print('add --log to your command for more info')
        logging.getLogger(__name__).info(f'cert bundle used: {session.verify}')
        sys.exit(1)
    if r.status_code > 399 and retries < retry_limit:
        return handle_error(r, session, retries, retry_limit=retry_limit)
    else:
        logging.getLogger(__name__).debug(f'{r.request.method} {url} - {r.status_code} | ttfb={r.elapsed.total_seconds()} | total={(stop-start).total_seconds()}')
        return r
    
def handle_error(r: requests.Response, s: requests.Session, retries=0, retry_limit=3):
    if retries > retry_limit:
        logging.getLogger(__name__).warning(f'{r.request.method} {r.url} - {r.status_code} | retries exceeded')
        return r
    elif r.status_code == 429:
        retry_after = int(r.headers.get('Retry-After'))
        logging.getLogger(__name__).warning(f'{r.request.method} {r.url} - {r.status_code} response | retryAfter={retry_after}s | sleeping={retry_after}s')
        time.sleep(retry_after)
        retries+=1
        return get(r.url, s, retries)
    else:
        retries+=1
        time.sleep(1)
        logging.getLogger(__name__).warning(f'{r.request.method} {r.url} - {r.status_code} | retrying in {1}s | retries remaining: {retry_limit-retries}')
        return get(r.url, s, retries)

if __name__ == "__main__":
    ran = main(sys.argv[1:])
    if not ran:
        print("Usage: python -m sonar.scripts.zendesk.attachments <tickets|views> <dl_dir> <flat?> <regex> <ticket_id>...")
