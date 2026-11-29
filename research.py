#!/usr/bin/env python3
"""Read-only, on-demand research source finder for approved Reddit API clients.

Does not fetch comment bodies, train models, or automatically scrape pages.
"""
import argparse
import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests

API = 'https://oauth.reddit.com'
TOKEN = 'https://www.reddit.com/api/v1/access_token'
MIN_DELAY = 0.64

class RedditClient:
    def __init__(self):
        self.client_id = os.getenv('REDDIT_CLIENT_ID', '').strip()
        self.client_secret = os.getenv('REDDIT_CLIENT_SECRET', '').strip()
        self.user_agent = os.getenv('REDDIT_USER_AGENT', '').strip()
        self.approved = os.getenv('REDDIT_API_APPROVED', '').lower() == 'yes'
        if not self.approved:
            raise RuntimeError('Reddit API access is disabled. Only set REDDIT_API_APPROVED=yes after explicit Reddit approval.')
        if not all((self.client_id, self.client_secret, self.user_agent)):
            raise RuntimeError('Missing REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, or REDDIT_USER_AGENT in your environment.')
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': self.user_agent})
        self._last_request = None
        self.token = None

    def _throttle(self):
        if self._last_request is not None:
            time.sleep(max(0, MIN_DELAY - (time.monotonic() - self._last_request)))
        self._last_request = time.monotonic()

    def _request(self, method, url, **kwargs):
        self._throttle()
        response = self.session.request(method, url, timeout=30, **kwargs)
        # Respect real API limits rather than trying to maximize request volume.
        remaining = response.headers.get('x-ratelimit-remaining')
        reset = response.headers.get('x-ratelimit-reset')
        if response.status_code == 429:
            retry = response.headers.get('Retry-After', reset or '60')
            raise RuntimeError(f'Rate-limited by Reddit. Stop and retry after ~{retry} seconds.')
        if remaining is not None and reset is not None:
            try:
                if float(remaining) < 5:
                    delay = min(max(float(reset), MIN_DELAY), 900)
                    print(f'Reddit API nearly at limit; waiting {delay:.1f}s', file=sys.stderr)
                    time.sleep(delay)
            except ValueError:
                pass
        response.raise_for_status()
        return response

    def authenticate(self):
        response = self._request('POST', TOKEN, auth=(self.client_id, self.client_secret),
            data={'grant_type': 'client_credentials'})
        data = response.json()
        self.token = data.get('access_token')
        if not self.token:
            raise RuntimeError('OAuth token not returned. Verify Reddit approval and credentials.')
        self.session.headers['Authorization'] = f'bearer {self.token}'

    def search(self, query, subreddit=None, limit=10):
        if self.token is None:
            self.authenticate()
        if subreddit:
            if not subreddit.replace('_','').isalnum():
                raise ValueError('Invalid subreddit name')
            url = f'{API}/r/{quote(subreddit)}/search'
            params = {'q':query,'restrict_sr':'on','sort':'relevance','limit':limit,'type':'link','raw_json':1}
        else:
            url = f'{API}/search'
            params = {'q':query,'sort':'relevance','limit':limit,'type':'link','raw_json':1}
        data = self._request('GET',url,params=params).json()
        items = []
        for child in data.get('data',{}).get('children',[]):
            post = child.get('data',{})
            # Store only minimal link metadata. No post body or comments retained.
            if not post.get('id') or not post.get('permalink'):
                continue
            items.append({'id':str(post['id']), 'subreddit':str(post.get('subreddit','')),
                'url':'https://www.reddit.com'+str(post['permalink']),
                'created_utc':post.get('created_utc'), 'score':post.get('score')})
        return items


def write_results(items, db_path):
    path = Path(db_path).expanduser()
    path.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(path) as con:
        con.execute('''CREATE TABLE IF NOT EXISTS sources (
            id TEXT PRIMARY KEY, subreddit TEXT, url TEXT NOT NULL,
            created_utc REAL, last_found TEXT NOT NULL, note TEXT DEFAULT '')''')
        today = datetime.now(timezone.utc).isoformat()
        for item in items:
            con.execute('''INSERT INTO sources (id, subreddit, url, created_utc, last_found)
                VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET
                last_found=excluded.last_found''',
                (item['id'],item['subreddit'],item['url'],item['created_utc'],today))


def main():
    parser=argparse.ArgumentParser(description='On-demand, read-only Reddit source search (approval required)')
    parser.add_argument('query',help='Search words')
    parser.add_argument('--subreddit',help='Limit to one subreddit, e.g. raspberry_pi')
    parser.add_argument('--limit',type=int,default=10,help='Results (1–25)')
    parser.add_argument('--db',default=os.getenv('RESEARCH_DB','./data/sources.sqlite3'))
    args=parser.parse_args()
    if not 1 <= args.limit <= 25:
        parser.error('--limit must be 1–25')
    try:
        items=RedditClient().search(args.query,args.subreddit,args.limit)
        write_results(items,args.db)
        print(json.dumps({'count':len(items),'db':args.db,'sources':items},indent=2))
    except (RuntimeError,requests.RequestException,ValueError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr)
        return 1
    return 0

if __name__=='__main__':
    raise SystemExit(main())
