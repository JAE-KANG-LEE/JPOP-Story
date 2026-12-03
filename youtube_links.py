"""곡별 영상 URL 검증 및 영구 저장. 추가 API 키 불필요."""
import json
import os
import re
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlparse, parse_qs

_LOCK = threading.RLock()
# 공식 MV 검색 결과 확인: https://www.youtube.com/watch?v=vd3IlOjSUGQ
_DEFAULTS = {"Q104552917": "https://www.youtube.com/watch?v=vd3IlOjSUGQ"}


def normalize_youtube_url(value):
    value = value.strip()
    if not value:
        raise ValueError("유튜브 영상 주소를 입력해 주세요.")
    if '://' not in value:
        value = 'https://' + value
    p = urlparse(value)
    if p.scheme not in ('http', 'https') or p.username or p.password or p.port:
        raise ValueError("올바른 유튜브 영상 주소를 입력해 주세요.")
    host = (p.hostname or '').lower()
    parts = p.path.strip('/').split('/')
    video_id = ''
    if host in ('youtu.be', 'www.youtu.be') and len(parts) == 1:
        video_id = parts[0]
    elif host in ('youtube.com', 'www.youtube.com', 'm.youtube.com', 'music.youtube.com'):
        if p.path == '/watch':
            video_id = parse_qs(p.query).get('v', [''])[0]
        elif len(parts) == 2 and parts[0] in ('shorts', 'embed', 'live'):
            video_id = parts[1]
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
        raise ValueError("검색 결과·채널 주소가 아닌 개별 영상의 공유 주소를 넣어 주세요.")
    return 'https://www.youtube.com/watch?v=' + video_id


def load_links(root):
    path = Path(root) / 'youtube_links.json'
    if not path.exists():
        return dict(_DEFAULTS)
    links = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(links, dict) or not all(isinstance(k, str) and isinstance(v, str) for k,v in links.items()):
        raise ValueError('youtube_links.json 형식을 확인해 주세요. 기존 파일은 덮어쓰지 않았습니다.')
    return {**_DEFAULTS, **links}


def save_link(root, song_id, url):
    # 빈 문자열을 저장하면 기본 제공 URL도 숨김. 다른 곡의 URL은 보존.
    normalized = normalize_youtube_url(url) if url.strip() else ''
    path = Path(root) / 'youtube_links.json'
    with _LOCK:
        links = load_links(root)
        links[song_id] = normalized
        fd, name = tempfile.mkstemp(prefix='youtube_', suffix='.tmp', dir=path.parent)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(links, f, ensure_ascii=False, indent=2)
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)
    return normalized
