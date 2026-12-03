import json
import os
import time
from collections import deque
from pathlib import Path

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TARGET_COUNT = 1000

# 실제 위키데이터에서 확인한 아티스트 식별자
ARTISTS = {
    "YOASOBI": "Q95688943",
    "요네즈 켄시": "Q11604296",
    "Ado": "Q104012678",
    "아이묭": "Q20038377",
    "요루시카": "Q55525789",
    "오피셜히게단디즘": "Q48748934",
    "Mrs. GREEN APPLE": "Q22129461",
    "King Gnu": "Q48760263",
    "Vaundy": "Q97031297",
    "RADWIMPS": "Q1196122",
    "우타다 히카루": "Q234598",
    "후지이 카제": "Q84803821",
    "back number": "Q1960142",
    "스피츠": "Q1366445",
    "미스터 칠드런": "Q686915",
    "BUMP OF CHICKEN": "Q1062152",
    "ONE OK ROCK": "Q1072736",
    "SEKAI NO OWARI": "Q11221340",
    "YUI": "Q249719",
    "Perfume": "Q494703",
    "이키모노가카리": "Q166883",
    "스키마스위치": "Q1141242",
    "King & Prince": "Q20970362",
    "하마사키 아유미": "Q188111",
    "쿠라키 마이": "Q236799",
    "오오츠카 아이": "Q231479",
    "나카시마 미카": "Q270652",
    "니시노 카나": "Q256924",
    "포르노그라피티": "Q1156513",
    "ASIAN KUNG-FU GENERATION": "Q512076",
    "슈퍼셀": "Q306260",
}

CONTACT = os.getenv("WIKI_CONTACT", "").strip()

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": (
        f"JpopKnowledgeProject/0.1 ({CONTACT}) python-requests"
    ),
})

API_URL = "https://www.wikidata.org/w/api.php"
QUERY_URL = "https://query.wikidata.org/sparql"


def save_json(filename, data):
    path = BASE_DIR / filename
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def get_json(url, params):
    for attempt in range(4):
        response = SESSION.get(
            url,
            params=params,
            timeout=45,
        )

        if response.status_code in (429, 502, 503, 504):
            if attempt == 3:
                response.raise_for_status()

            wait = 2 ** (attempt + 1)
            try:
                wait = float(
                    response.headers.get("Retry-After", wait)
                )
            except ValueError:
                pass

            print(f"  서버 대기: {wait}초")
            time.sleep(wait)
            continue

        response.raise_for_status()
        data = response.json()

        if "error" in data:
            raise RuntimeError(str(data["error"]))

        time.sleep(1)
        return data

    raise RuntimeError("API 요청 실패")


def find_songs(artist_id):
    # 해당 아티스트가 가수로 연결된 곡 또는 싱글 검색
    query = f"""
    SELECT DISTINCT ?song WHERE {{
        ?song wdt:P175 wd:{artist_id} .
        VALUES ?type {{ wd:Q7366 wd:Q134556 }}
        ?song wdt:P31/wdt:P279* ?type .
    }}
    ORDER BY ?song
    LIMIT 5000
    """

    data = get_json(
        QUERY_URL,
        {
            "query": query,
            "format": "json",
        },
    )

    return [
        row["song"]["value"].rsplit("/", 1)[-1]
        for row in data["results"]["bindings"]
    ]


def fetch_song_metadata(song_ids):
    result = {}

    for start in range(0, len(song_ids), 50):
        batch = song_ids[start:start + 50]

        data = get_json(
            API_URL,
            {
                "action": "wbgetentities",
                "ids": "|".join(batch),
                "props": "labels|claims|sitelinks",
                "languages": "ko|en|ja",
                "sitefilter": "kowiki|enwiki|jawiki",
                "format": "json",
            },
        )

        for song_id, entity in data["entities"].items():
            if "missing" in entity:
                continue

            labels = entity.get("labels", {})
            title = next(
                (
                    labels[language]["value"]
                    for language in ("ko", "en", "ja")
                    if language in labels
                ),
                song_id,
            )

            wikipedia = {}

            for site, link in entity.get("sitelinks", {}).items():
                language = site.removesuffix("wiki")
                wikipedia[language] = {
                    "title": link["title"],
                    "url": (
                        f"https://{language}.wikipedia.org/wiki/"
                        + requests.utils.quote(
                            link["title"].replace(" ", "_"),
                            safe="",
                        )
                    ),
                }

            dates = set()

            for claim in entity.get("claims", {}).get("P577", []):
                if claim.get("rank") == "deprecated":
                    continue

                value = (
                    claim.get("mainsnak", {})
                    .get("datavalue", {})
                    .get("value", {})
                )

                if "time" in value:
                    dates.add((
                        value["time"],
                        value.get("precision"),
                    ))

            result[song_id] = {
                "song_id": song_id,
                "title": title,
                "artists": [],
                # 日付精度を保持。00月・00日を実際の日付と扱わない
                "publication_dates": [
                    {"time": date, "precision": precision}
                    for date, precision in sorted(dates)
                ],
                "source_url": (
                    f"https://www.wikidata.org/wiki/{song_id}"
                ),
                "wikipedia": wikipedia,
                "has_wikipedia": bool(wikipedia),
            }

    return result


def main():
    if not CONTACT:
        raise SystemExit(
            ".env の WIKI_CONTACT にメールアドレスを設定してください。"
        )

    artist_results = {}
    report = []

    for number, (artist, artist_id) in enumerate(
        ARTISTS.items(), start=1
    ):
        print(f"\n[{number}/{len(ARTISTS)}] {artist}")

        try:
            song_ids = find_songs(artist_id)
            artist_results[artist] = song_ids

            report.append({
                "artist": artist,
                "count": len(song_ids),
                "status": "ok",
            })
            print(f"  → {len(song_ids)}개")

        except Exception as error:
            report.append({
                "artist": artist,
                "count": None,
                "status": "failed",
                "error": str(error),
            })
            print(f"  → 실패: {error}")

        save_json("wikidata_artist_results.json", artist_results)
        save_json("wikidata_collection_report.json", report)

    # 가수별 한 곡씩 번갈아 선택
    queues = {
        artist: deque(song_ids)
        for artist, song_ids in artist_results.items()
    }

    selected = {}

    while any(queues.values()) and len(selected) < TARGET_COUNT:
        for artist, queue in queues.items():
            while queue:
                song_id = queue.popleft()

                if song_id not in selected:
                    selected[song_id] = None
                    break

            if len(selected) >= TARGET_COUNT:
                break

    if not selected:
        print("\n수집된 항목이 없습니다. 보고서를 확인하세요.")
        return

    print(f"\n기본 정보 조회 중: {len(selected)}개")
    metadata = fetch_song_metadata(list(selected))

    for artist, song_ids in artist_results.items():
        for song_id in song_ids:
            if song_id in metadata:
                metadata[song_id]["artists"].append(artist)

    records = list(metadata.values())
    linked = [r for r in records if r["has_wikipedia"]]

    save_json("jpop_wikidata_metadata.json", records)
    save_json("jpop_with_wikipedia.json", linked)

    print("\n========== 결과 ==========")
    print(f"기본 정보 저장: {len(records)}개")
    print(f"위키백과 문서 연결 있음: {len(linked)}개")
    print("저장 완료")


if __name__ == "__main__":
    main()