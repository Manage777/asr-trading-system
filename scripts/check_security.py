"""Static security regression checks. Run from the repository root with Python 3.
These checks do not replace browser testing or a security assessment.
"""
import hashlib
import base64
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

digest = 'sha384-' + base64.b64encode(hashlib.sha384((ROOT / 'website.js').read_bytes()).digest()).decode()

for path in ROOT.glob('*.html'):
    page = Page()
    source = path.read_text()
    # Reduce plain-text harvesting, while preserving direct email links.
    assert 'support@asrtradingsystem.com' not in source.lower(), path
    page.feed(source)
    policies = [a['content'] for t, a in page.tags if t == 'meta' and a.get('http-equiv', '').lower() == 'content-security-policy']
    assert len(policies) == 1, path
    policy = policies[0]
    home = path.name == 'index.html'
    scripts = [a for t,a in page.tags if t == 'script']
    assert len(scripts) == int(home), path
    assert not any(t == 'form' for t,a in page.tags), path
    if home:
        actions = [a for t,a in page.tags if t == 'a' and 'join' in a.get('class','').split()]
        assert len(actions) == 1 and actions[0]['href'].startswith('mailto:support@asrtradingsystem.com'), path
    for rule in ["default-src 'none'", f"script-src '{digest}'" if home else "script-src 'none'", "style-src 'self'", "object-src 'none'", "base-uri 'none'", "connect-src 'none'", "frame-src 'none'", "form-action 'none'"]:
        assert rule in policy.split('; '), (path, rule)
    assert 'unsafe-inline' not in policy and 'unsafe-eval' not in policy, path
    for tag, attrs in page.tags:
        assert tag != 'style' and 'style' not in attrs, (path, 'inline style')
        assert not any(k.startswith('on') for k in attrs), (path, 'inline event handler')
        if tag == 'script':
            assert attrs.get('integrity') == digest, 'Update the JS integrity and CSP hashes'
            assert urlsplit(attrs['src']).path == 'website.js' and not urlsplit(attrs['src']).netloc, (path, 'unexpected script')
        if tag == 'a' and attrs.get('href', '').startswith('mailto:'):
            assert urlsplit(attrs['href']).path == 'support@asrtradingsystem.com', path
        for key in ['src', 'href', 'action']:
            value = attrs.get(key, '')
            assert not value.lower().startswith(('http:', 'javascript:', '//')), (path, key)
        if tag == 'link' and attrs.get('rel') == 'stylesheet':
            href = attrs['href']
            assert not urlsplit(href).netloc and (ROOT / urlsplit(href).path).is_file(), (path, href)
    print('PASS', path.name)
