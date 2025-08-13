import datetime
from enum import Enum
import os
import requests


class LogLevel(Enum):
    DEBUG = 'DEBUG'
    INFO = 'INFO'
    WARNING = 'WARNING'
    ERROR = 'ERROR'
    CRITICAL = 'CRITICAL'


class LokiLogger:
    BASE_URL = 'https://loki.thenewmoonteam.com'
    QUERY_PATH = '/loki/api/v1/query_range'
    PUSH_PATH = '/loki/api/v1/push'
    AUTH = ("toan", "Newmoon@dev")

    def __init__(self):
        self.determine_environment()

    def determine_environment(self):
        django_settings_module = os.getenv('DJANGO_SETTINGS_MODULE')
        if django_settings_module == 'newmoon.settings.local':
            self.environment = 'local'
        elif django_settings_module == 'newmoon.settings.staging':
            self.environment = 'staging'
        elif django_settings_module == 'newmoon.settings.production':
            self.environment = 'production'
        else:
            self.environment = 'unknown'

    def query_range(self, query, start_timestamp, end_timestamp, limit=1000000):
        url = self.BASE_URL + self.QUERY_PATH
        params = {
            'query': query,
            'start': start_timestamp,
            'end': end_timestamp,
            'limit': limit
        }
        response = requests.get(url, params=params, auth=self.AUTH)
        response.raise_for_status()
        return response.json()

    def get_total_entries_returned(self, query, start_timestamp, end_timestamp, limit=1000000):
        result = self.query_range(query, start_timestamp, end_timestamp, limit)
        return result['data']['stats']['summary']['totalEntriesReturned']

    def push(self, log_message, tags=None):
        if tags is None:
            tags = {}

        # Ensure required tags are present
        default_tags = {
            "application": "eoffice",
            "environment": self.environment,
        }

        # Merge default tags with provided tags, prioritizing provided tags
        all_tags = {**default_tags, **tags}

        log_entry = {
            "stream": all_tags,
            "values": [
                [str(int(datetime.datetime.now().timestamp() * 1e9)), log_message]
            ]
        }

        payload = {
            "streams": [log_entry]
        }

        url = self.BASE_URL + self.PUSH_PATH
        headers = {
            "Content-Type": "application/json"
        }

        response = requests.post(url, headers=headers, auth=self.AUTH, json=payload)
        response.raise_for_status()
        
        return payload
