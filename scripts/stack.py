#!/usr/bin/env python3
"""
STACK (AG-25) — Tech Stack Fingerprinter
Consumes REAPER output from KG, produces detailed tech profile.
"""

import sys
import json
import re
import asyncio
from urllib.parse import urlparse

try:
    import httpx
    HTTPX_OK = True
except ImportError:
    HTTPX_OK = False

try:
    from Wappalyzer import Wappalyzer, WebPage
    WAPPALYZER_OK = True
except ImportError:
    WAPPALYZER_OK = False


SIGNATURES = {
    'frontend_framework': {
        'React': {'html': [r'data-reactroot', r'__REACT_DEVTOOLS', r'react-dom'], 'scripts': [r'react(?:\.min)?\.js', r'react-dom']},
        'Vue.js': {'html': [r'__vue__', r'data-v-[a-f0-9]+'], 'scripts': [r'vue(?:\.min)?\.js']},
        'Angular': {'html': [r'ng-version=', r'_nghost-', r'ng-app='], 'scripts': [r'angular(?:\.min)?\.js']},
        'Next.js': {'html': [r'__NEXT_DATA__', r'<div id="__next"'], 'scripts': [r'/_next/static/chunks/']},
        'Nuxt.js': {'html': [r'__NUXT__', r'<div id="__nuxt"'], 'scripts': [r'/_nuxt/']},
        'Svelte': {'html': [r'svelte-[a-z0-9]+'], 'scripts': [r'svelte(?:\.min)?\.js']},
        'Remix': {'html': [r'__remixContext', r'__remixManifest'], 'scripts': []},
        'Gatsby': {'html': [r'gatsby-image', r'___gatsby'], 'scripts': [r'/gatsby-']},
        'SvelteKit': {'html': [r'__sveltekit'], 'scripts': [r'_app/immutable/']},
    },
    'css_framework': {
        'Tailwind CSS': {'html': [r'class="[^"]*(?:flex|grid|px-|py-|text-|bg-)[^"]*"'], 'links': [r'tailwind']},
        'Bootstrap': {'html': [r'class="[^"]*(?:btn|navbar|container|row|col-)[^"]*"'], 'links': [r'bootstrap']},
        'Material UI': {'html': [r'MuiButton-', r'MuiBox-', r'makeStyles'], 'links': []},
        'Chakra UI': {'html': [r'chakra-', r'css-[a-z0-9]+ chakra'], 'links': []},
        'Ant Design': {'html': [r'ant-', r'anticon'], 'links': [r'antd']},
        'Shadcn/ui': {'html': [r'radix-ui', r'data-radix'], 'links': []},
    },
    'backend_framework': {
        'Next.js API': {'headers': [r'x-powered-by.*next'], 'html': [r'/_next/data/']},
        'Express.js': {'headers': [r'x-powered-by.*express']},
        'Django': {'html': [r'csrfmiddlewaretoken', r'__django'], 'headers': [r'x-frame-options.*sameorigin']},
        'Laravel': {'html': [r'laravel_session', r'_token.*[a-zA-Z0-9]{40}'], 'headers': [r'set-cookie.*laravel']},
        'FastAPI': {'html': [r'/openapi.json', r'/docs#/', r'redoc'], 'headers': []},
        'Ruby on Rails': {'html': [r'authenticity_token', r'data-turbo'], 'headers': [r'x-powered-by.*phusion']},
        'Spring Boot': {'headers': [r'x-application-context'], 'html': [r'spring']},
        'ASP.NET': {'headers': [r'x-aspnet', r'x-powered-by.*asp\.net'], 'html': [r'__VIEWSTATE']},
    },
    'database': {
        'PostgreSQL': {'html': [r'postgres(?:ql)?'], 'scripts': [r'pg(?:\.min)?\.js', r'prisma']},
        'MySQL': {'html': [r'mysql'], 'scripts': [r'mysql(?:\.min)?\.js']},
        'MongoDB': {'html': [r'mongodb', r'mongoose'], 'scripts': [r'mongo(?:db)?(?:\.min)?\.js']},
        'Redis': {'html': [r'redis', r'ioredis'], 'scripts': []},
        'Supabase': {'html': [r'supabase', r'\.supabase\.co'], 'scripts': [r'@supabase']},
        'Firebase': {'html': [r'firebase', r'firebaseapp\.com'], 'scripts': [r'firebase(?:\.min)?\.js']},
        'PlanetScale': {'html': [r'planetscale'], 'scripts': []},
        'Prisma': {'html': [], 'scripts': [r'@prisma/client', r'prisma']},
    },
    'api_style': {
        'REST': {'html': [r'/api/v\d+/', r'application/json'], 'scripts': []},
        'GraphQL': {'html': [r'__typename', r'/graphql', r'ApolloClient'], 'scripts': [r'apollo', r'graphql']},
        'tRPC': {'html': [r'trpc', r'createTRPCNext'], 'scripts': [r'@trpc']},
        'gRPC': {'html': [r'grpc', r'proto-'], 'scripts': []},
    },
    'auth': {
        'NextAuth': {'html': [r'next-auth', r'/api/auth/'], 'scripts': [r'next-auth']},
        'Auth0': {'html': [r'auth0\.com', r'auth0-js'], 'scripts': [r'auth0']},
        'Firebase Auth': {'html': [r'firebase.*auth', r'signInWithPopup'], 'scripts': []},
        'Supabase Auth': {'html': [r'supabase.*auth', r'supabase\.auth\.'], 'scripts': []},
        'JWT': {'html': [r'jwt', r'bearer'], 'scripts': [r'jsonwebtoken', r'jwt']},
        'Clerk': {'html': [r'clerk', r'@clerk/'], 'scripts': [r'clerk']},
    },
    'hosting': {
        'Vercel': {'headers': [r'x-vercel', r'server.*vercel'], 'html': [r'vercel\.app']},
        'Netlify': {'headers': [r'x-nf-', r'server.*netlify'], 'html': [r'netlify\.app']},
        'AWS': {'headers': [r'x-amz-', r'server.*amazon'], 'html': [r'amazonaws\.com']},
        'Cloudflare': {'headers': [r'cf-ray', r'server.*cloudflare'], 'html': []},
        'GitHub Pages': {'headers': [], 'html': [r'github\.io']},
        'Railway': {'html': [r'railway\.app'], 'headers': []},
        'Render': {'html': [r'render\.com', r'onrender\.com'], 'headers': []},
        'DigitalOcean': {'html': [r'digitalocean', r'\.do\.co'], 'headers': []},
    },
    'analytics': {
        'Google Analytics': {'html': [r'gtag\(', r'google-analytics\.com', r'UA-\d+-\d+', r'G-[A-Z0-9]+']},
        'Mixpanel': {'html': [r'mixpanel\.com', r'mixpanel\.track']},
        'Amplitude': {'html': [r'amplitude\.com', r'amplitude\.getInstance']},
        'Plausible': {'html': [r'plausible\.io']},
        'PostHog': {'html': [r'posthog\.com', r'posthog\.capture']},
        'Segment': {'html': [r'segment\.com', r'analytics\.track']},
        'Hotjar': {'html': [r'hotjar\.com', r'hj\(']},
    },
    'cdn': {
        'Cloudflare CDN': {'headers': [r'cf-cache-status']},
        'Fastly': {'headers': [r'x-fastly', r'fastly']},
        'AWS CloudFront': {'headers': [r'x-amz-cf-']},
        'jsDelivr': {'html': [r'cdn\.jsdelivr\.net']},
        'cdnjs': {'html': [r'cdnjs\.cloudflare\.com']},
        'unpkg': {'html': [r'unpkg\.com']},
    },
}


def fingerprint(html: str, headers: dict, scripts: list, links: list) -> dict:
    results = {}
    all_html = html.lower()
    all_headers = str(headers).lower()
    all_scripts = ' '.join(scripts).lower()
    all_links = ' '.join(links).lower()

    for category, techs in SIGNATURES.items():
        found = []
        for tech, sigs in techs.items():
            matched = False
            for html_pat in sigs.get('html', []):
                if re.search(html_pat, all_html, re.IGNORECASE):
                    matched = True
                    break
            if not matched:
                for hdr_pat in sigs.get('headers', []):
                    if re.search(hdr_pat, all_headers, re.IGNORECASE):
                        matched = True
                        break
            if not matched:
                for script_pat in sigs.get('scripts', []):
                    if re.search(script_pat, all_scripts, re.IGNORECASE):
                        matched = True
                        break
            if not matched:
                for link_pat in sigs.get('links', []):
                    if re.search(link_pat, all_links, re.IGNORECASE):
                        matched = True
                        break
            if matched:
                found.append(tech)
        if found:
            results[category] = found

    return results


def infer_architecture(stack: dict) -> str:
    parts = []
    fe = stack.get('frontend_framework', [])
    css = stack.get('css_framework', [])
    be = stack.get('backend_framework', [])
    db = stack.get('database', [])
    api = stack.get('api_style', [])
    auth = stack.get('auth', [])
    host = stack.get('hosting', [])

    if 'Next.js' in fe:
        parts.append('Next.js fullstack (SSR/SSG)')
    elif fe:
        parts.append(f'{fe[0]} SPA')
    if css:
        parts.append(f'styled with {css[0]}')
    if be and 'Next.js API' not in be:
        parts.append(f'{be[0]} backend')
    if api:
        parts.append(f'{api[0]} API')
    if db:
        parts.append(f'{db[0]} database')
    if auth:
        parts.append(f'{auth[0]} authentication')
    if host:
        parts.append(f'hosted on {host[0]}')

    return ' -> '.join(parts) if parts else 'Architecture unclear - needs deeper analysis'


async def main():
    if len(sys.argv) >= 2 and sys.argv[1] != '--stdin':
        url = sys.argv[1]
        if HTTPX_OK:
            async with httpx.AsyncClient(follow_redirects=True, timeout=15,
                                          headers={'User-Agent': 'Mozilla/5.0'}) as client:
                resp = await client.get(url)
                html = resp.text
                headers = dict(resp.headers)
        else:
            html, headers = '', {}
        scripts, links = [], []
    else:
        raw = sys.stdin.read()
        data = json.loads(raw)
        url = data.get('url', '')
        html = data.get('text_preview', '') + ' ' + ' '.join(data.get('scripts', []))
        headers = {}
        scripts = data.get('scripts', [])
        links = data.get('links', {}).get('internal', [])

    stack = fingerprint(html, headers, scripts, links)
    architecture = infer_architecture(stack)

    result = {
        'agent': 'STACK',
        'agentId': 'AG-25',
        'url': url,
        'domain': urlparse(url).netloc,
        'tech_stack': stack,
        'architecture_summary': architecture,
        'confidence': 'medium',
        'status': 'completed',
        'note': 'Run REAPER first and pipe output for higher confidence results',
    }

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    asyncio.run(main())
