#!/usr/bin/env python3
"""
REAPER (AG-24) — Web Scraper + DOM Analyzer
LEGION Intel Cell — Mode 1 Upgrade
"""

import sys
import json
import asyncio
import re
from urllib.parse import urljoin, urlparse

try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_OK = True
except ImportError:
    PLAYWRIGHT_OK = False

try:
    from bs4 import BeautifulSoup
    BS4_OK = True
except ImportError:
    BS4_OK = False

try:
    import httpx
    HTTPX_OK = True
except ImportError:
    HTTPX_OK = False


def extract_api_hints(html: str, base_url: str) -> list:
    patterns = [
        r'["\'/](/api/[^"\'>\s]{2,100})',
        r'["\']((https?://[^"\'>\s]+/api/[^"\'>\s]+))',
        r'fetch\(["\'](([^"\']{2,100}))["\']',
        r'axios\.[a-z]+\(["\'](([^"\']{2,100}))["\']',
        r'endpoint["\s:=]+["\'](([^"\']{2,100}))["\']',
        r'baseURL["\s:=]+["\'](([^"\']{2,100}))["\']',
        r'graphql["\s:=]+["\'](([^"\']{2,100}))["\']',
    ]
    found = set()
    for pattern in patterns:
        for m in re.findall(pattern, html, re.IGNORECASE):
            val = m if isinstance(m, str) else m[0]
            if 2 < len(val) < 200:
                found.add(val)
    return list(found)[:50]


def extract_meta(soup) -> dict:
    meta = {}
    for tag in soup.find_all('meta'):
        name = tag.get('name') or tag.get('property') or tag.get('http-equiv')
        content = tag.get('content')
        if name and content:
            meta[name] = content[:200]
    return meta


def extract_links(soup, base_url: str) -> dict:
    internal, external, assets = [], [], []
    base_domain = urlparse(base_url).netloc
    for tag in soup.find_all(['a', 'link', 'script', 'img']):
        href = tag.get('href') or tag.get('src') or ''
        if not href or href.startswith('#') or href.startswith('javascript'):
            continue
        full = urljoin(base_url, href)
        parsed = urlparse(full)
        if parsed.netloc == base_domain:
            if href.endswith(('.js', '.css', '.png', '.jpg', '.svg', '.woff')):
                assets.append(full)
            else:
                internal.append(full)
        elif parsed.scheme in ('http', 'https'):
            external.append(full)
    return {
        'internal': list(set(internal))[:30],
        'external': list(set(external))[:20],
        'assets': list(set(assets))[:20],
    }


def extract_forms(soup) -> list:
    forms = []
    for form in soup.find_all('form'):
        fields = [{'name': i.get('name',''), 'type': i.get('type','text'), 'placeholder': i.get('placeholder','')}
                  for i in form.find_all(['input','textarea','select'])]
        forms.append({'action': form.get('action',''), 'method': form.get('method','get').upper(), 'fields': fields})
    return forms


def extract_tech_hints(html: str, headers: dict) -> list:
    patterns = {
        'React': [r'react(?:\.min)?\.js', r'__REACT', r'data-reactroot'],
        'Vue.js': [r'vue(?:\.min)?\.js', r'__vue__', r'v-bind:'],
        'Angular': [r'angular(?:\.min)?\.js', r'ng-app='],
        'Next.js': [r'__NEXT_DATA__', r'/_next/static/'],
        'Nuxt.js': [r'__nuxt', r'/_nuxt/'],
        'Svelte': [r'__svelte'],
        'jQuery': [r'jquery(?:\.min)?\.js', r'\$\.ajax'],
        'Bootstrap': [r'bootstrap(?:\.min)?\.css'],
        'Tailwind': [r'tailwind(?:\.min)?\.css'],
        'GraphQL': [r'graphql', r'/graphql', r'__typename'],
        'WebSocket': [r'new WebSocket\(', r'socket\.io'],
        'WordPress': [r'/wp-content/', r'/wp-includes/'],
        'Django': [r'csrfmiddlewaretoken'],
        'Laravel': [r'_token.*csrf', r'X-CSRF-TOKEN'],
        'FastAPI': [r'openapi\.json', r'/docs#/'],
        'PostgreSQL': [r'postgres'],
        'MongoDB': [r'mongodb', r'mongoose'],
        'Redis': [r'redis'],
        'AWS': [r'amazonaws\.com', r'cognito'],
        'Cloudflare': [r'cloudflare', r'__cf_bm'],
        'Vercel': [r'vercel'],
        'TypeScript': [r'\.tsx?["\']', r'tsconfig'],
    }
    hints = []
    content = html + ' ' + str(headers)
    for tech, pats in patterns.items():
        for pat in pats:
            if re.search(pat, content, re.IGNORECASE):
                hints.append(tech)
                break
    server = headers.get('server', '')
    if server:
        hints.append(f'Server:{server}')
    powered = headers.get('x-powered-by', '')
    if powered:
        hints.append(f'X-Powered-By:{powered}')
    return list(set(hints))


async def scrape_playwright(url: str) -> dict:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        page = await ctx.new_page()
        network_reqs = []
        page.on('request', lambda req: network_reqs.append({'url': req.url, 'method': req.method, 'type': req.resource_type})
                if req.resource_type in ('xhr', 'fetch', 'websocket') else None)
        resp = await page.goto(url, wait_until='networkidle', timeout=30000)
        await asyncio.sleep(2)
        html = await page.content()
        title = await page.title()
        headers = dict(resp.headers) if resp else {}
        status = resp.status if resp else 0
        await browser.close()
        return {'html': html, 'title': title, 'headers': headers, 'network_requests': network_reqs[:50], 'status': status}


async def scrape_httpx(url: str) -> dict:
    async with httpx.AsyncClient(follow_redirects=True, timeout=15,
                                  headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}) as client:
        resp = await client.get(url)
        return {'html': resp.text, 'title': '', 'headers': dict(resp.headers), 'network_requests': [], 'status': resp.status_code}


async def main():
    if len(sys.argv) < 2:
        print(json.dumps({'error': 'Usage: reaper.py <url> [--shallow]'}))
        sys.exit(1)

    url = sys.argv[1]
    shallow = '--shallow' in sys.argv
    result = {'agent': 'REAPER', 'agentId': 'AG-24', 'url': url, 'domain': urlparse(url).netloc, 'shallow': shallow}

    try:
        if PLAYWRIGHT_OK and not shallow:
            data = await scrape_playwright(url)
        elif HTTPX_OK:
            data = await scrape_httpx(url)
        else:
            result['error'] = 'No scraping library available'
            print(json.dumps(result))
            return

        html = data['html']
        headers = data['headers']
        result.update({'status_code': data['status'], 'title': data['title'], 'network_requests': data['network_requests']})

        if BS4_OK:
            soup = BeautifulSoup(html, 'lxml')
            result['meta'] = extract_meta(soup)
            result['links'] = extract_links(soup, url)
            result['forms'] = extract_forms(soup)
            result['headings'] = [h.get_text(strip=True)[:100] for h in soup.find_all(['h1','h2','h3'])[:20]]
            result['text_preview'] = ' '.join(soup.get_text().split())[:600]
            result['scripts'] = [s.get('src','') for s in soup.find_all('script') if s.get('src')][:20]
            inline_js = ' '.join([s.string or '' for s in soup.find_all('script') if not s.get('src')])
        else:
            inline_js = html

        result['api_hints'] = extract_api_hints(inline_js + html, url)
        result['tech_stack'] = extract_tech_hints(html, headers)
        result['html_size_kb'] = round(len(html) / 1024, 1)
        result['status'] = 'completed'

    except Exception as e:
        result['error'] = str(e)
        result['status'] = 'failed'

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    asyncio.run(main())
