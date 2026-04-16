"""This module contains custom api wrappers for Jira, Zendesk, etc.

Usage:

```python
sonar_jira = JiraWrapper()
results = sonar_jira.get_issue_comments('SUPPORT-1234')
```
"""
import json, logging, math, sys, os, json, urllib, platform
from concurrent.futures import ThreadPoolExecutor
from dotenv import dotenv_values, load_dotenv
from requests import Session, Request, HTTPError
from requests.auth import HTTPBasicAuth
from requests.adapters import HTTPAdapter
from certifi import where as certifi_where
from certifi import contents as certifi_contents


class Config(object):

    def from_dotenv(self, prefix:str=None, dotenv_path:str='.env'):
        """loads configuration from a .env file

        :param prefix: the prefix for the env vars
        :param dotenv_path: the path to the .env file
        """
        if not prefix:
            raise ValueError("prefix must be set")
        dotenv_path = os.path.expanduser(dotenv_path)
        return self._load(prefix, dotenv_values(dotenv_path=dotenv_path).get)
        
    def from_os_environ(self, prefix):
        """loads configuration from os.environ

        :param dotenv_path: the path to the .env file
        """
        return self._load(prefix, os.environ.get)

    def _load(self, prefix:str, getter:callable, prop=None):
            """load config values using a specified method
        
            :param prefix: the prefix for the env vars
            :param getter: the method to use to get the env vars
            :param prop: the property to set
            """
            for a,v in self.__dict__.items():
                key = f"{prefix}_{a.upper()}"
                self.__setattr__(a, getter(key))
            return self


class ApiConfig(Config):
    """generic api client config"""

    def __init__(self, origin:str = None, api_path:str = None, username:str = None, 
                 password:str = None, verify:str = None, max_workers:int = 10, auth_type:str='basic'):
        """
        :param origin: the http origin
        :param api_path: the api path prefix
        :param username: the username for auth
        :param password: the password or token for auth
        :param auth_type: the authentication method
        :param verify: ssl verification path
        :param max_worker: threadpool max workers
        """

        self.origin = origin
        self.api_path = api_path        
        self.username = username
        self.password = password
        self.verify = verify
        self.max_workers = max_workers
        self.auth_type = auth_type


class ApiWrapper(object):

    def __init__(self, config:ApiConfig=None):
        self.config = config
        self.session = self._init_session(config)

    def _init_session(self, config:ApiConfig = None):
        session = Session()
        pool_maxsize = 10
        if config:
            session.auth = self._init_auth(config)
            session.verify = config.verify if config.verify else os.environ.get('REQUESTS_CA_BUNDLE', True)
            pool_maxsize=int(config.max_workers) if config.max_workers else 10
        adapter = HTTPAdapter(pool_connections=10, pool_maxsize=pool_maxsize)
        session.mount('https://', adapter)
        if self.config and self.config.auth_type and self.config.auth_type.lower() == 'bearer':
            session.headers["Authorization"] = f"Bearer {self.config.password}"
        password = config.password[0:3] if config and config.password else None
        logging.getLogger(__name__).debug(f"session.verify={session.verify} | pool_maxsize={pool_maxsize} | pass={password if config else None}")
        return session
    
    def _init_auth(self, config:ApiConfig):
        if config and config.auth_type and config.auth_type.lower() == 'basic':
            username = config.username
            password = config.password
            return HTTPBasicAuth(username, password)
        
    
    def load_config(self, prefix:str=' ', dotenv_path:str=None, config:ApiConfig=None) -> ApiConfig:
        """
        load config from os env or dotenv; fallback os env

        :param prefix: the prefix of the env var
        :param dotenv_path: the path to a .env file 
        """
        if config:
            return config
        config = ApiConfig()
        if dotenv_path and len(dotenv_values(dotenv_path).items()) > 0:
            logging.getLogger(__name__).debug("loading from dotenv")
            return config.from_dotenv(prefix=prefix, dotenv_path=dotenv_path)
        logging.getLogger(__name__).debug("loading from os_environ")
        return config.from_os_environ(prefix)
    
    def all(self, endpoint:str,list_key:str='issues',total_key:str='total',
             max_key:str=None, per_page:int=100, path_params:dict={}, query_params:dict={}):
        """paginate and return all of a listable resource"""
        # get first page
        r = self.send(self.prepare(
            'get',
            endpoint,
            path_params=path_params,
            query_params=query_params
        ))
        json = r.json()
        fp = json[list_key]

        # calculate num pages
        if max_key:
            per_page = json[max_key]
        pages = math.ceil(json[total_key]/per_page)
        # get remaining pages
        if pages > 1:
            requests = self.prepare_many('get', endpoint, pages=pages, per_page=per_page, query_params=query_params, path_params=path_params)
            res = self.send_many(requests=requests[1:])
            logging.getLogger(__name__).debug(f"preppred requests = {len(requests)}")
            object_list = []
            object_list.extend(fp)
            error = False
            for result in res:
                try:
                    object_list.extend((result.json()[list_key]))
                except Exception:
                    error = True
                    logging.getLogger(__name__).debug(f"", exc_info=1)
                    continue
            if error:
                logging.getLogger(__name__).info(f"errors decoding some results")
            return object_list
            # return fp + [f for fs in [r.json()[list_key] for r in res] for f in fs]
        return fp
    
    def send_many(self, requests=list[Request], max_workers=10):
        """use ThreadPoolExecutor to run send on list of Requests concurrently"""
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            responses = list(executor.map(self.send, requests))
        executor.shutdown()
        return responses
    
    def send(self, request:Request):
        """use requests.session to send prepared request"""
        settings = self.session.merge_environment_settings(request.url, {}, None, self.config.verify, None)
        logging.getLogger(__name__).debug(f"prepped.url={request.url} auth_type={self.config.auth_type}")
        response = self.session.send(request, **settings)
        if response.status_code == 401:
            logging.getLogger(__name__).error(f"{response.url} returned 401 Unauthorized -- are credentials correct?")
            raise HTTPError(401)
        return response
    
    def prepare(self, method:str, endpoint:str, query_params:dict={}, path_params:dict={}):
        """creates a prepared request"""
        return self.session.prepare_request(Request(
            method=method,
            url=f"{self.config.origin}{self.config.api_path}{endpoint.format(**path_params)}",
            params=query_params,
        ))

    def prepare_many(self, method:str, endpoint:str, pages:int=0, per_page:int=100, path_params:dict=None, query_params:dict={}):
        """return a list of prepared requests for range of pages
        :param op: the api operation
        :param pages: the total number of pages
        :param per_page: the number of results per page
        """
        return [self.prepare(
            method,
            endpoint,
            path_params=path_params,
            query_params=dict(startAt = p*per_page, maxResults=per_page, **query_params)
        ) for p in range(pages)]


class JiraWrapper(ApiWrapper):
    """
    Usage

    jira = JiraWrapper()

    results = jira.get_issue_comments('SUPPORT-1234')
    """

    def __init__(self, config:ApiConfig=None):
        self.config = self.load_config(prefix='JIRA', dotenv_path='~/.jira/.env', config=config)
        self.session = self._init_session(self.config)

    def get_issue_comments(self, issue_id_or_key):
        return self.all('/issue/{id}/comment', list_key='comments', path_params=dict(id=issue_id_or_key), max_key='maxResults')
    
    def search(self, **query_params):
        """search issues using jql and return all results
        
        :param jql: the jira query language string
        :param fields: fields to return
        :param per_page: value passed to maxResults
        :param expand: fields to expand
        """
        return self.all('/search', list_key='issues', query_params=query_params, max_key='maxResults')
        

class ServiceDeskWrapper(ApiWrapper):

    def __init__(self, config:ApiConfig=None):
        self.config = self.load_config(prefix='JIRA', dotenv_path='~/.jira/.env', config=config)
        self.config.api_path = "/rest/servicedeskapi"
        self.session = self._init_session(self.config)
        self.session.headers = {
            "X-ExperimentalApi": "opt-in"
        }

    def all(self, endpoint, start:int=0, limit:int=100, path_params:dict={}, query_params:dict={}, all:list=[]):
        r = self.send(self.prepare(
            'get',
            endpoint,
            path_params=path_params,
            query_params=dict(start=start, limit=limit, **query_params)
        ))
        json = r.json()
        all.extend(json['values'])
        if not json['isLastPage']:
            return self.all(endpoint, start+json['limit'], json['limit'], query_params=query_params, path_params=path_params, all=all)
        else:
            return all

    def get_customers(self, serviceDeskId:str):
      return self.all('/servicedesk/{id}/customer', path_params=dict(id=serviceDeskId))
    
    def prepare_many(self, method:str, endpoint:str, pages:int=0, per_page:int=100, path_params:dict=None, query_params:dict={}):
        """return a list of prepared requests for range of pages
        :param op: the api operation
        :param pages: the total number of pages
        :param per_page: the number of results per page
        """
        return [self.prepare(
            method,
            endpoint,
            path_params=path_params,
            query_params=dict(start = p*per_page, limit=per_page, **query_params)
        ) for p in range(pages)]


class ZendeskWrapper(ApiWrapper):
    """
    Usage

    zd = ZendeskWrapper()
    
    results = zd.list_users()
    """

    def __init__(self, config:ApiConfig=None):
        self.config = self.load_config(prefix='ZENDESK', dotenv_path='~/.zendesk/.env', config=config)
        self.session = self._init_session(self.config)

    def list_users(self, query_params:dict={}):
        return self.all('/users', list_key='users', total_key='count', query_params=query_params)
    
    def list_organizations(self, query_params:dict={}):
        return self.all('/organizations', list_key='organizations', total_key='count', query_params=query_params)
    
    def list_tickets_from_view(self, view_id, query_params:dict={}):
        """returns a list of all tickets in a view"""
        path_params = {'view_id': str(view_id)}
        return self.all('/views/{view_id}/tickets', list_key='tickets', total_key='count', path_params=path_params, query_params=query_params)
    
    def ticket_comments(self, ticket_id, query_params:dict={}):
        return self.all(f'/tickets/{ticket_id}/comments', list_key='comments', query_params=query_params)
    
    def ticket_show(self, ticket_id, query_params:dict={}):
        r = self.send(self.prepare(
            'get',
            f'/tickets/{ticket_id}',
            query_params=query_params
        ))
        json = r.json()
        return json['ticket']

    def search(self, query, query_params:dict={}):
        """returns a list of all search results for a query"""
        query_params['query'] = query
        return self.all('/search.json', list_key='results', total_key='count', query_params=query_params)

    def view_show(self, view_id, query_params:dict={}):
        r = self.send(self.prepare(
            'get',
            f'/views/{view_id}',
            query_params=query_params
        ))
        json = r.json()
        return json['view']

    def request(self, method:str, endpoint:str, query_params:dict={}, path_params:dict={}):
        return Request(
            method=method,
            url=f"{self.config.origin}{self.config.prefix}{endpoint.format(**path_params)}",
            params=query_params
        )
    
    def all(self, endpoint:str,list_key:str,total_key:str='count',
             max_key:str=None, per_page:int=100, path_params:dict={}, query_params:dict={}):
        """paginate and return all of a listable resource"""
        # get first page
        logging.getLogger(__name__).debug(f"config auth_type={self.config.auth_type}")
        r = self.send(self.prepare(
            'get',
            endpoint,
            path_params=path_params,
            query_params=query_params
        ))
        json = r.json()

        fp = json[list_key]

        # calculate num pages
        if max_key:
            per_page = json[max_key]
        pages = math.ceil(json[total_key]/per_page)
        
        # get remaining pages
        if pages > 1:
            requests = self.prepare_many('get', endpoint, pages=pages, per_page=per_page, query_params=query_params, path_params=path_params)
            res = self.send_many(requests=requests[1:])
            logging.getLogger(__name__).debug(f"preppred requests = {len(requests)}")
            return fp + [f for fs in [r.json()[list_key] for r in res] for f in fs]
        return fp
    
    def prepare_many(self, method:str, endpoint:str, pages:int=0, per_page:int=100, path_params:dict=None, query_params:dict={}):
        """return a list of prepared requests for range of pages
        :param op: the api operation
        :param pages: the total number of pages
        :param per_page: the number of results per page
        """
        return [self.prepare(
            method,
            endpoint,
            path_params=path_params,
            query_params=dict(page = p+1, **query_params)
        ) for p in range(pages)]


class DockerHubWrapper(ApiWrapper):


    def __init__(self, config:ApiConfig=None):
        self.config = self.load_config(config=ApiConfig(
            origin='https://hub.docker.com',
            api_path='/v2',
            verify=certifi_where()
        ))
        self.session = self._init_session(self.config)


    def list_respository_tags(self, namespace:str='library', repository:str='sonarqube', query_params:dict={}):
        return self.all(f'/repositories/{namespace}/{repository}/tags', list_key='results', total_key='count', query_params=query_params)
    

    def all(self, endpoint:str,list_key:str, total_key:str='count', max_key:str=None, per_page:int=100, path_params:dict={}, query_params:dict={}):
        """paginate and return all of a listable resource"""
        # get first page
        logging.getLogger(__name__).debug(f"config auth_type={self.config.auth_type}")
        r = self.send(self.prepare(
            'get',
            endpoint,
            path_params=path_params,
            query_params=query_params
        ))
        json = r.json()

        fp = json[list_key]

        # calculate num pages
        if max_key:
            per_page = json[max_key]
        pages = math.ceil(json[total_key]/per_page)
        
        # get remaining pages
        if pages > 1:
            requests = self.prepare_many('get', endpoint, pages=pages, per_page=per_page, query_params=query_params, path_params=path_params)
            res = self.send_many(requests=requests[1:])
            logging.getLogger(__name__).debug(f"preppred requests = {len(requests)}")
            return fp + [f for fs in [r.json()[list_key] for r in res] for f in fs]
        return fp


    def prepare_many(self, method:str, endpoint:str, pages:int=0, per_page:int=100, path_params:dict=None, query_params:dict={}):
        """return a list of prepared requests for range of pages
        :param op: the api operation
        :param pages: the total number of pages
        :param per_page: the number of results per page
        """
        return [self.prepare(
            method,
            endpoint,
            path_params=path_params,
            query_params=dict(page = p+1, page_size=per_page, **query_params)
        ) for p in range(pages)]


def load_from_dotenv(prefix, path):
    """load an API config from an .env file"""
    config = ApiConfig()
    config.from_dotenv(prefix=prefix, dotenv_path=path)
    return config

def load_from_os(prefix):
    config = ApiConfig()
    config.from_os_environ(prefix)
    return config
    
def dump(response):
    print(json.dumps(response, indent=2))

if __name__ == "__main__":
    pass
