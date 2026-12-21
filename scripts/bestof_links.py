"""Public info-page URLs for best-of master-list titles.

Each category maps to a search page that a reader can open without an
account. Queries keep the work title and, when it helps, the creator or
place. Display titles stay unchanged.
"""
import re
from urllib.parse import quote, quote_plus

BOOKS = {
    'Books', 'Kids & YA Books', 'Comics & Graphic Novels', 'Cookbooks',
}
SCREEN = {'Movies', 'TV', 'Documentaries', 'Anime'}
PLACES = {
    'Hotels', 'Destinations', 'Travel & Hotels', 'Restaurants & Food',
    'Bars & Cocktails',
}
STREAMERS = {
    'hulu', 'hbo', 'hbo max', 'max', 'apple tv', 'apple tv+', 'netflix', 'fx',
    'fxx', 'prime video', 'amazon', 'amazon prime', 'disney+', 'disney plus',
    'paramount+', 'paramount plus', 'peacock', 'showtime', 'starz', 'amc',
    'amc+', 'bbc', 'bbc iplayer', 'itvx', 'channel 4', 'pbs', 'criterion',
    'mubi', 'youtube', 'tubi', 'roku', 'adult swim', 'cartoon network',
    'comedy central', 'fx on hulu', 'hulu on disney+',
}
SKIP_CREATORS = {
    'various artists', 'various', 'soundtrack', 'original soundtrack', 'ost',
    'cast', 'original cast', 'runner-up', 'runner up', 'top new shows',
    'top series', 'top video shows', 'most followed shows', 'most shared shows',
    'top shows', 'smartphone', 'wearables', 'audio', 'gaming',
    'laptops and desktops', 'phones, tablets, and e-readers',
    'smart home and home entertainment', 'home entertainment device',
}
TECH_LABELS = {
    'smartphone', 'smartphones', 'wearable', 'wearables', 'audio', 'gaming',
    'laptop', 'laptops', 'headphones', 'coolest headphones',
    'laptops and desktops', 'phones, tablets, and e-readers',
    'smart home and home entertainment', 'home entertainment device',
}
PLATFORM_TAIL = re.compile(
    r'\s*[\(\[](?:hbo(?:\s*max)?|max|netflix|hulu|apple\s*tv\+?|disney\+|fx|'
    r'prime video|amazon|paramount\+|peacock|showtime|membership edition|'
    r'early access|closed alpha)[\)\]]\s*$',
    re.I,
)
NETWORKISH = re.compile(
    r'\b(hbo|max|netflix|hulu|apple\s*tv|disney|prime video|amazon|paramount|'
    r'peacock|showtime|fx|bbc|sky|channel\s*\d|itv|pbs|amc|starz|mubi|'
    r'criterion|membership edition)\b',
    re.I,
)
TRAILING_PAREN = re.compile(r'\s*[\(\[]([^)\]]+)[\)\]]\s*$')
RANK_PREFIX = re.compile(r'^\d{1,3}[\.\)]\s+|^\d{1,3}\s+(?=[A-Za-z])')
BY_AUTHOR = re.compile(r'^(?P<title>.+?)\s+by\s+(?P<author>.+)$', re.I)
ARTIST_ALBUM = re.compile(r'^(?P<artist>.+?)\s+[—–-]\s+(?P<title>.+)$')
COMMA_QUOTE = re.compile(r"^(?P<artist>.+?),\s*[‘'\"“](?P<title>.+?)[’'\"”]?\s*$")
COLON_QUOTE = re.compile(r'^(?P<artist>.+?):\s*[“"‘\'](?P<title>.+?)[”"’\']?\s*$')
COLON_PLAIN = re.compile(r'^(?P<artist>.+?):\s+(?P<title>.+)$')
SPACE_COMMA = re.compile(r'^(?P<title>.+?)\s+,\s+(?P<creator>.+)$')
COMMA_CREATOR = re.compile(r'^(?P<title>.+?),\s+(?P<creator>[A-ZÀ-ÖØ-Þ][^,]{1,60})$')
LABEL_TAIL = re.compile(r'\s*\([^)]*(?:records|recordings|music|inc\.?|ltd\.?)\)\s*$', re.I)
PERSONISH = re.compile(
    r"^[A-ZÀ-ÖØ-Þ][\w'’.\-]+(?:\s+(?:[A-ZÀ-ÖØ-Þ][\w'’.\-]+|and|of|the|de|da|van|von|&)){0,5}$"
)
HOTELISH = re.compile(
    r'\b(hotel|hôtel|inn|resort|lodge|palace|riad|ryokan|suites?)\b', re.I,
)


def _clean(text):
    s = (text or '').replace('\xa0', ' ')
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def _strip_credit_notes(creator):
    s = _clean(creator)
    s = re.split(r'\s*;\s*(?:illustrated|translated|trans\.)\b', s, maxsplit=1, flags=re.I)[0]
    s = re.sub(r'\s*\([^)]*\)\s*$', '', s).strip()
    return s


def _useful_creator(category, creator):
    s = _strip_credit_notes(creator)
    if not s:
        return ''
    key = s.casefold()
    if key in SKIP_CREATORS or key in STREAMERS or key in TECH_LABELS:
        return ''
    if category in SCREEN and key in STREAMERS:
        return ''
    if category == 'Tech & Gadgets' and key in TECH_LABELS:
        return ''
    if category == 'Science' and key.startswith('runner'):
        return ''
    if len(s) >= 80:
        return ''
    return s


def _query_title(title, category):
    s = _clean(title)
    s = PLATFORM_TAIL.sub('', s).strip()
    if category in SCREEN or category == 'Podcasts':
        while True:
            m = TRAILING_PAREN.search(s)
            if not m or not NETWORKISH.search(m.group(1)):
                break
            s = s[:m.start()].strip()
    if category == 'Anime':
        s = RANK_PREFIX.sub('', s).strip() or s
    return s


def _looks_person(text):
    s = _clean(text)
    if not s or len(s) > 60:
        return False
    if s.casefold() in {'inc', 'inc.', 'ltd', 'vol. 1'}:
        return False
    return bool(PERSONISH.match(s))


def _split_embedded(title, category):
    """Pull a creator out of messy extracted titles when the creator field is empty."""
    s = _clean(title)
    if category in BOOKS:
        m = SPACE_COMMA.match(s) or COMMA_CREATOR.match(s)
        if m and _looks_person(m.group('creator')):
            return m.group('title').strip(' ,'), m.group('creator').strip()
        m = BY_AUTHOR.match(s)
        if m:
            return m.group('title').strip(), m.group('author').strip()
    if category in {'Albums', 'Songs', 'Music'}:
        m = COMMA_QUOTE.match(s) or COLON_QUOTE.match(s)
        if m:
            return m.group('title').strip(' ‘’\'"“”'), m.group('artist').strip()
        m = ARTIST_ALBUM.match(s)
        if m and len(m.group('artist')) < 60:
            title_q = LABEL_TAIL.sub('', m.group('title')).strip()
            return title_q, m.group('artist').strip()
        m = COLON_PLAIN.match(s)
        if m and len(m.group('artist')) < 50:
            return m.group('title').strip(' “"‘\''), m.group('artist').strip()
    if category in PLACES | {'Travel & Hotels'}:
        m = re.match(r'^(?P<title>.+?)\s+[—–]\s+(?P<place>.+)$', s)
        if m:
            return m.group('title').strip(), m.group('place').strip()
    return s, ''


def search_query(title, creator='', category=''):
    """Build a clean search string for one master-list work."""
    category = _clean(category)
    title_q = _query_title(title, category)
    creator_q = _useful_creator(category, creator)

    if not creator_q:
        split_title, split_creator = _split_embedded(title_q, category)
        if split_creator:
            title_q, creator_q = split_title, split_creator
        else:
            m = BY_AUTHOR.match(title_q)
            if m and category in BOOKS | {'Theater', 'Board Games'}:
                title_q, creator_q = m.group('title').strip(), m.group('author').strip()
            elif category in {'Albums', 'Songs', 'Music'}:
                m = ARTIST_ALBUM.match(title_q)
                if m and len(m.group('artist')) < 60:
                    creator_q, title_q = m.group('artist').strip(), m.group('title').strip()

    parts = [title_q]
    if category in BOOKS:
        if creator_q:
            parts.append(creator_q)
    elif category in {'Albums', 'Songs', 'Music'}:
        if creator_q:
            parts = [creator_q, title_q]
    elif category in SCREEN:
        if creator_q:
            parts.append(creator_q)
    elif category == 'Podcasts':
        parts.append('podcast')
        if creator_q:
            parts.append(creator_q)
    elif category == 'Video Games':
        if creator_q:
            parts.append(creator_q)
    elif category == 'Board Games':
        if creator_q:
            parts.append(creator_q)
    elif category in {'Hotels', 'Travel & Hotels'}:
        if creator_q or HOTELISH.search(title_q):
            if not HOTELISH.search(title_q):
                parts.append('hotel')
            if creator_q:
                parts.append(creator_q)
    elif category == 'Restaurants & Food':
        parts.append('restaurant')
        if creator_q:
            parts.append(creator_q)
    elif category == 'Bars & Cocktails':
        parts.append('bar')
        if creator_q:
            parts.append(creator_q)
    elif category == 'Destinations':
        if creator_q:
            parts.append(creator_q)
    elif category == 'Theater':
        parts.append('theater')
        if creator_q:
            parts.append(creator_q)
    elif category == 'Apps':
        parts.append('app')
    elif category == 'Tech & Gadgets':
        if creator_q:
            parts.append(creator_q)
    elif category == 'Wine & Spirits':
        parts.append('wine')
    elif category == 'Beauty':
        if creator_q:
            parts.append(creator_q)
    elif category == 'City Guides':
        if creator_q:
            parts.append(creator_q)
    else:
        if creator_q:
            parts.append(creator_q)
        if category:
            parts.append(category)
    return _clean(' '.join(p for p in parts if p))


def _allmusic_path(query):
    return quote(query, safe='').replace('%20', '+')


def info_url(title, creator='', category=''):
    """Return a public info/search URL for one master-list title."""
    query = search_query(title, creator, category)
    if not query:
        query = _clean(title) or 'best of'
    category = _clean(category)
    if category in SCREEN:
        return 'https://www.imdb.com/find/?q=' + quote_plus(query) + '&s=tt'
    if category == 'Albums':
        return 'https://www.allmusic.com/search/albums/' + _allmusic_path(query)
    if category == 'Songs':
        return 'https://www.allmusic.com/search/songs/' + _allmusic_path(query)
    if category == 'Music':
        return 'https://www.allmusic.com/search/all/' + _allmusic_path(query)
    if category in BOOKS:
        return 'https://www.goodreads.com/search?q=' + quote_plus(query)
    if category == 'Podcasts':
        return 'https://podcasts.apple.com/us/search?term=' + quote_plus(query)
    if category == 'Video Games':
        return 'https://www.metacritic.com/search/' + quote(query) + '/'
    if category == 'Board Games':
        return (
            'https://boardgamegeek.com/geeksearch.php?action=search'
            '&objecttype=boardgame&q=' + quote_plus(query)
        )
    return 'https://www.google.com/search?q=' + quote_plus(query)


def md_escape(text):
    return re.sub(r'([\\`*_\[\]<>|#])', r'\\\1', text or '')


def md_title_link(title, creator='', category=''):
    """Markdown link for a MASTER.md title."""
    label = md_escape(title)
    url = info_url(title, creator, category)
    return f'[{label}]({url})'


def md_unescape(text):
    return re.sub(r'\\([\\`*_\[\]<>|#])', r'\1', text or '')


_ITEM = re.compile(r'^(\d+\.|-) (.*)$')
_OVERLAP = re.compile(r'^- \*\*(.+?)\*\*(?: \((.+)\))? — (\d+ lists: .*)$')
_SKIP_HEADINGS = {'Contents', 'Overlap across lists'}


def linkify_master_markdown(text):
    """Turn MASTER.md titles into Markdown links, leaving the rest unchanged."""
    out = []
    category = ''
    in_overlap = False
    for line in text.splitlines():
        if line.startswith('## '):
            heading = line[3:].strip()
            in_overlap = heading == 'Overlap across lists'
            category = '' if heading in _SKIP_HEADINGS else heading
            out.append(line)
            continue
        if in_overlap and line.startswith('### '):
            category = line[4:].strip()
            out.append(line)
            continue
        if '](https://' in line or line.startswith('- [') and '](#' in line:
            out.append(line)
            continue
        overlap = _OVERLAP.match(line)
        if overlap and category:
            title = md_unescape(overlap.group(1))
            creator = md_unescape(overlap.group(2) or '')
            out.append(
                f'- **{md_title_link(title, creator, category)}**'
                + (f' ({overlap.group(2)})' if overlap.group(2) else '')
                + f' — {overlap.group(3)}'
            )
            continue
        item = _ITEM.match(line)
        if item and category and not line.startswith('- ['):
            body = item.group(2)
            if body.startswith('*') or body.startswith('['):
                out.append(line)
                continue
            title_part, creator_part = body, ''
            if ' — ' in body:
                title_part, creator_part = body.split(' — ', 1)
            title = md_unescape(title_part)
            creator = md_unescape(creator_part)
            linked = md_title_link(title, creator, category)
            if creator_part:
                linked += f' — {creator_part}'
            out.append(f'{item.group(1)} {linked}')
            continue
        out.append(line)
    ending = '\n' if text.endswith('\n') else ''
    return '\n'.join(out) + ending
