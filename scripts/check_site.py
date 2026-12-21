"""Check rendered navigation and self-hosted assets without network access."""
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1] / 'site/_site'
pages = {
    path: BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
    for path in sorted(ROOT.glob('*.html'))
}
assert pages, 'No rendered pages found'
anchors = {}
titles = set()
for path, soup in pages.items():
    title = soup.head.title.get_text(strip=True) if soup.head and soup.head.title else ''
    assert title and title not in titles, f'Missing or duplicate page title: {path.name}'
    assert title.count('Colombia Dengue Atlas') <= 1, f'Repeated site name: {path.name}'
    titles.add(title)
    assert len(soup.select('h1')) == 1, f'Expected one main heading: {path.name}'
    for image in soup.select('main figure img'):
        assert image.get('alt', '').strip(), f'Missing figure description: {path.name}'
    counts = Counter(tag['id'] for tag in soup.select('[id]'))
    duplicates = [key for key, count in counts.items() if count > 1]
    assert not duplicates, f'Duplicate IDs in {path.name}: {duplicates}'
    anchors[path] = set(counts)

checked = 0
fragments = 0
for path, soup in pages.items():
    for element in soup.select('a[href],script[src],img[src],link[href]'):
        value = element.get('href', element.get('src', ''))
        url = urlparse(value)
        if url.scheme or url.netloc:
            continue
        assert not url.path.startswith('/'), f'Root-relative asset breaks project hosting: {path.name}: {value}'
        target = (path.parent / unquote(url.path)).resolve() if url.path else path
        assert target.is_relative_to(ROOT) and target.exists(), f'Broken local link: {path.name}: {value}'
        if target in pages and url.fragment:
            assert unquote(url.fragment) in anchors[target], f'Missing fragment: {path.name}: {value}'
            fragments += 1
        checked += 1
    for script in soup.select('script[src]'):
        url = urlparse(script['src'])
        assert not url.scheme and not url.netloc, f'External script dependency: {path.name}'
print(f'Checked {checked} local references, {fragments} fragments, page titles, headings '
      f'and self-hosted scripts across {len(pages)} rendered pages.')
