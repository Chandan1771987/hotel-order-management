"""Goes through the first-run setup like a new owner would, then checks the data survives a new container."""

import http.cookiejar
import re
import subprocess
import urllib.parse
import urllib.request

SITE = 'http://localhost:8000'
browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def open_page(path, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    with browser.open(SITE + path, body) as response:
        return response.url, response.read().decode()


def compose(*command):
    done = subprocess.run(['docker', 'compose', *command], check=True, capture_output=True, text=True)
    return done.stdout + done.stderr


url, page = open_page('/')
assert url.endswith('/setup'), url
token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page)[1]
code = re.findall(r'Setup code: (\S+)', compose('logs', 'app'))[-1]
answers = {
    'csrfmiddlewaretoken': token, 'name': 'Sakura Inn', 'country': 'JP', 'currency': 'JPY', 'time_zone': 'Asia/Tokyo', 'language': 'en',
    'tax_name': 'Tax', 'tax_rate': '10', 'prices_include_tax': 'on', 'email': 'owner@example.com',
    'password1': 'made-up-for-this-check', 'password2': 'made-up-for-this-check',
}
url, page = open_page('/setup', {**answers, 'code': 'wrong'})
assert url.endswith('/setup') and 'That is not the setup code.' in page, url
url, page = open_page('/setup', {**answers, 'code': code})
assert url.endswith('/menu_items') and 'Sakura Inn' in page, url

compose('down')
compose('up', '--wait')
url, page = open_page('/admin/settings')
assert url.endswith('/admin/settings') and 'Sakura Inn' in page, url
print('The setup works, and the hotel and login were kept.')
