#!/usr/bin/env python3
"""
FEATURE (AG-26) — AI Feature Extractor
Analyzes scraped content to extract product features, UX patterns,
page structure, and build spec for BUILD CELL replication.
"""

import sys
import json
import re
from urllib.parse import urlparse

FEATURE_PATTERNS = {
    'authentication': {
        'login': [r'sign.?in', r'log.?in', r'login', r'authenticate'],
        'register': [r'sign.?up', r'register', r'create.*account', r'join'],
        'oauth': [r'continue with google', r'sign in with github', r'oauth', r'social login'],
        'forgot_password': [r'forgot.*password', r'reset.*password'],
        '2fa': [r'two.factor', r'2fa', r'authenticator', r'otp'],
    },
    'user_features': {
        'profile': [r'profile', r'account.*settings', r'my account', r'user.*page'],
        'dashboard': [r'dashboard', r'overview', r'home.*feed'],
        'notifications': [r'notification', r'alert', r'bell icon'],
        'search': [r'search', r'find', r'explore'],
        'settings': [r'settings', r'preferences', r'configuration'],
        'dark_mode': [r'dark.?mode', r'theme', r'night.?mode'],
    },
    'social_features': {
        'feed': [r'feed', r'timeline', r'home.*page.*posts'],
        'follow': [r'follow', r'subscribe', r'connect'],
        'like': [r'like', r'heart', r'upvote', r'reaction'],
        'comment': [r'comment', r'reply', r'discuss'],
        'share': [r'share', r'repost', r'retweet', r'forward'],
        'dm': [r'direct message', r'message', r'chat', r'inbox'],
        'hashtag': [r'hashtag', r'#\w+', r'tag'],
        'mention': [r'@\w+', r'mention', r'tag.*user'],
    },
    'content_features': {
        'media_upload': [r'upload', r'attach.*file', r'drag.*drop', r'image.*upload'],
        'rich_text': [r'rich.*text', r'markdown', r'format.*text', r'bold.*italic'],
        'video': [r'video', r'stream', r'youtube', r'embed'],
        'audio': [r'audio', r'podcast', r'voice'],
        'polls': [r'poll', r'vote', r'survey'],
        'stories': [r'stories', r'status', r'24.*hour'],
        'live': [r'live', r'streaming', r'broadcast'],
    },
    'monetization': {
        'subscription': [r'subscription', r'plan', r'pricing', r'premium'],
        'payment': [r'payment', r'billing', r'stripe', r'paypal', r'credit.*card'],
        'ads': [r'advertisement', r'sponsored', r'promoted'],
        'tips': [r'tip', r'donate', r'support.*creator'],
        'marketplace': [r'marketplace', r'shop', r'buy', r'sell'],
    },
    'admin_features': {
        'analytics': [r'analytics', r'insights', r'stats', r'metrics'],
        'moderation': [r'moderate', r'ban', r'report.*user', r'flag.*content'],
        'admin_panel': [r'admin', r'management.*panel', r'cms'],
    },
    'technical_features': {
        'pwa': [r'install.*app', r'add.*home.*screen', r'service.?worker', r'manifest\.json'],
        'offline': [r'offline', r'works.*offline', r'cache'],
        'realtime': [r'real.?time', r'live.*update', r'websocket'],
        'infinite_scroll': [r'infinite.*scroll', r'load.*more', r'pagination'],
        'mobile_app': [r'app.*store', r'play.*store', r'download.*app'],
        'api_access': [r'api.*key', r'developer.*api', r'rest.*api', r'/api/docs'],
        'webhooks': [r'webhook', r'callback.*url'],
        'sso': [r'single.*sign.*on', r'saml', r'sso'],
    },
}

PAGE_PATTERNS = {
    'landing': [r'hero', r'cta', r'get.*started', r'try.*free'],
    'dashboard': [r'dashboard', r'overview', r'analytics', r'charts'],
    'profile': [r'profile', r'bio', r'followers', r'following'],
    'feed': [r'feed', r'timeline', r'posts'],
    'settings': [r'settings', r'preferences', r'account'],
    'pricing': [r'pricing', r'plans', r'upgrade', r'subscribe'],
    'docs': [r'documentation', r'docs', r'api.*reference', r'guide'],
    'blog': [r'blog', r'articles', r'posts', r'news'],
    'admin': [r'admin', r'management', r'moderation'],
    'auth': [r'login', r'register', r'sign.*in', r'sign.*up'],
}


def detect_features(text: str) -> dict:
    text_lower = text.lower()
    detected = {}
    for category, features in FEATURE_PATTERNS.items():
        found = []
        for feature, patterns in features.items():
            for pat in patterns:
                if re.search(pat, text_lower):
                    found.append(feature)
                    break
        if found:
            detected[category] = found
    return detected


def detect_pages(links: list, text: str) -> list:
    detected = []
    combined = ' '.join(links).lower() + ' ' + text.lower()
    for page_type, patterns in PAGE_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, combined):
                detected.append(page_type)
                break
    return list(set(detected))


def generate_build_spec(features: dict, pages: list, stack_summary: str, url: str) -> dict:
    domain = urlparse(url).netloc
    social_features = features.get('social_features', [])
    app_type = 'social_platform' if len(social_features) >= 3 else \
               'content_platform' if 'feed' in pages else \
               'saas_app' if 'dashboard' in pages else \
               'web_app'

    pages_to_build = []
    if 'landing' in pages or not pages:
        pages_to_build.append({'name': 'Landing', 'route': '/', 'priority': 1})
    if 'auth' in pages or features.get('authentication'):
        pages_to_build.extend([
            {'name': 'Login', 'route': '/login', 'priority': 1},
            {'name': 'Register', 'route': '/register', 'priority': 1},
        ])
    if 'dashboard' in pages:
        pages_to_build.append({'name': 'Dashboard', 'route': '/dashboard', 'priority': 2})
    if 'feed' in pages or 'feed' in social_features:
        pages_to_build.append({'name': 'Feed', 'route': '/feed', 'priority': 2})
    if 'profile' in pages:
        pages_to_build.append({'name': 'Profile', 'route': '/profile/:id', 'priority': 2})
    if 'settings' in pages or (features.get('user_features') and 'settings' in features.get('user_features', [])):
        pages_to_build.append({'name': 'Settings', 'route': '/settings', 'priority': 3})
    if 'pricing' in pages or features.get('monetization'):
        pages_to_build.append({'name': 'Pricing', 'route': '/pricing', 'priority': 3})

    core_features = []
    for category, feats in features.items():
        for feat in feats:
            core_features.append(f'{category}.{feat}')

    return {
        'target': domain,
        'app_type': app_type,
        'pages': pages_to_build,
        'core_features': core_features,
        'feature_count': sum(len(v) for v in features.values()),
        'stack_recommendation': stack_summary or 'Next.js + Tailwind + PostgreSQL + Prisma',
        'estimated_complexity': 'high' if len(core_features) > 20 else 'medium' if len(core_features) > 10 else 'low',
        'agent_battalion_prompt': f'Build a {app_type} clone of {domain} with: {", ".join(core_features[:15])}. Use {stack_summary or "Next.js fullstack"}.',
    }


def main():
    if len(sys.argv) >= 2 and sys.argv[1] != '--stdin':
        url = sys.argv[1]
        text = url
        links = []
        stack_summary = ''
    else:
        raw = sys.stdin.read()
        data = json.loads(raw)
        url = data.get('url', '')
        text = data.get('text_preview', '') + ' ' + ' '.join(data.get('headings', []))
        links = data.get('links', {}).get('internal', [])
        stack_summary = data.get('architecture_summary', '')

    features = detect_features(text)
    pages = detect_pages(links, text)
    build_spec = generate_build_spec(features, pages, stack_summary, url)

    result = {
        'agent': 'FEATURE',
        'agentId': 'AG-26',
        'url': url,
        'domain': urlparse(url).netloc,
        'detected_features': features,
        'detected_pages': pages,
        'total_features': sum(len(v) for v in features.values()),
        'build_spec': build_spec,
        'status': 'completed',
    }

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
