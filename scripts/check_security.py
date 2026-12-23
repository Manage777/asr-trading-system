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
    # Reduce plain-text harvesting, while preserving the decoded form destination.
    assert 'support@asrtradingsystem.com' not in source.lower(), path
    page.feed(source)
    policies = [a['content'] for t, a in page.tags if t == 'meta' and a.get('http-equiv', '').lower() == 'content-security-policy']
    assert len(policies) == 1, path
    policy = policies[0]
    home = path.name == 'index.html'
    scripts = [a for t,a in page.tags if t == 'script']
    assert len(scripts) == int(home), path
    assert sum(t == 'form' for t,a in page.tags) == (3 if home else 0), path
    for rule in ["default-src 'none'", f"script-src '{digest}'" if home else "script-src 'none'", "style-src 'self'", "object-src 'none'", "base-uri 'none'", "connect-src 'none'", "frame-src 'none'", "form-action 'self' https://formsubmit.co/support@asrtradingsystem.com" if home else "form-action 'none'"]:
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
        if tag == 'form':
            assert attrs.get('action') == 'https://formsubmit.co/support@asrtradingsystem.com'
            assert attrs.get('method', '').upper() == 'POST'
        for key in ['src', 'href', 'action']:
            value = attrs.get(key, '')
            assert not value.lower().startswith(('http:', 'javascript:', '//')), (path, key)
        if tag == 'link' and attrs.get('rel') == 'stylesheet':
            href = attrs['href']
            assert not urlsplit(href).netloc and (ROOT / href).is_file(), (path, href)
    if path.name == 'index.html':
        destinations = {'launch': 'launch-thanks.html', 'beta': 'thank-you.html', 'contact': 'contact-thanks.html'}
        seen = set()
        subjects = set()
        fields = None
        for tag, attrs in page.tags:
            if tag == 'section':
                section = attrs.get('id')
            if tag == 'form':
                assert section in destinations and section not in seen
                seen.add(section)
                fields = {}
            if fields is not None and tag == 'input':
                assert attrs['name'] not in fields
                fields[attrs['name']] = attrs
            if tag == 'button' and attrs.get('type') == 'submit':
                assert fields['_captcha']['value'] == 'true'
                assert fields['_honey'].get('tabindex') == '-1'
                assert fields['_next']['value'] == 'https://asrtradingsystem.com/' + destinations[section]
                assert (ROOT / destinations[section]).is_file()
                assert fields['Consent']['type'] == 'checkbox'
                assert 'checked' not in fields['Consent'] and 'required' in fields['Consent']
                assert fields['email']['type'] == 'email' and 'required' in fields['email']
                subjects.add(fields['_subject']['value'])
                fields = None
        assert seen == set(destinations) and len(subjects) == len(seen)
    print('PASS', path.name)
print('Static checks passed; browser interactions and email delivery need separate verification.')
