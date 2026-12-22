"""Goes through the first-run setup like a new owner would, and checks that no page needs the internet."""

import http.cookiejar
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

SITE = 'http://localhost:8000'
browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def fetch(address, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    with browser.open(address, body, timeout=20) as response:
        return response.url, response.read()


def open_page(path, data=None):
    url, page = fetch(SITE + path, data)
    return url, page.decode()


def compose(*command):
    done = subprocess.run(['docker', 'compose', *command], check=True, capture_output=True, text=True)
    return done.stdout + done.stderr


def check_files(path):
    """Loads every style, script and font a page asks for, and fails if one lives on another site."""
    url, page = open_page(path)
    links = re.findall(r'<(?:script|link|img)[^>]*?(?:src|href)="([^"]+)"', page)
    assert links, path
    for link in links:
        address = urllib.parse.urljoin(url, link)
        assert address.startswith(SITE + '/'), address
        content = fetch(address)[1]
        assert content, address
        if address.endswith('.css'):
            text = content.decode()
            assert not re.search(r'(?:url\(|@import)[^;)]*https?:', text), address
            for font in re.findall(r'url\(([^)]+\.woff2)\)', text):
                if 'lato' in address:
                    assert fetch(urllib.parse.urljoin(address, font))[1]
    return len(links)


def set_up(read_log):
    check_files('/setup')
    url, page = open_page('/')
    assert url.endswith('/setup'), url
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page)[1]
    code = re.findall(r'Setup code: (\S+)', read_log())[-1]
    answers = {
        'csrfmiddlewaretoken': token, 'name': 'Sakura Inn', 'country': 'JP', 'currency': 'JPY', 'time_zone': 'Asia/Tokyo', 'language': 'en',
        'tax_name': 'Tax', 'tax_rate': '10', 'prices_include_tax': 'on', 'email': 'owner@example.com',
        'password1': 'made-up-for-this-check', 'password2': 'made-up-for-this-check',
    }
    url, page = open_page('/setup', {**answers, 'code': 'wrong'})
    assert url.endswith('/setup') and 'That is not the setup code.' in page, url
    url, page = open_page('/setup', {**answers, 'code': code})
    assert url.endswith('/menu_items') and 'Sakura Inn' in page, url


if sys.argv[1] == 'docker':
    set_up(lambda: compose('logs', 'app'))
    compose('down')
    compose('up', '--wait')
    url, page = open_page('/admin/settings')
    assert url.endswith('/admin/settings') and 'Sakura Inn' in page, url
    print('The setup works, and the hotel and login were kept.')
else:
    set_up(Path(sys.argv[1]).read_text)
    pages = ['/orders', '/orders/new', '/menu_items', '/admin', '/admin/earnings', '/admin/analytics', '/admin/popular_items', '/admin/planner']
    print('The setup works, and', sum(map(check_files, pages)), 'files loaded from this machine only.')
