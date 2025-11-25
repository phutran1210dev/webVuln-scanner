import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import json
import logging

logger = logging.getLogger(__name__)

class BaseScanner:
    def __init__(self, target_url, timeout=10):
        self.target_url = target_url
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'WebVuln-Scanner/1.0'
        })
        
    def make_request(self, url, method='GET', **kwargs):
        """Make HTTP request with error handling"""
        try:
            response = self.session.request(method, url, timeout=self.timeout, **kwargs)
            return response
        except requests.RequestException as e:
            logger.error(f"Request failed for {url}: {e}")
            return None