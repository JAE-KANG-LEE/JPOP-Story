import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "jpop_with_wikipedia.json"
OUTPUT_FILE = BASE_DIR / "jpop_items.json"


def format_date(value):
    """위키데이터의 날짜 정밀도에 맞게 표현."""
    raw = value.get("time", "")
    precision = value.get("precision") or 0
    match = re.match(r"^\+(\d+)-(\d{2})-(\d{2})T", raw)

    if not match:
        return None

    year, month, day = match.groups()

    if precision >= 11 and month != "00" and day != "00":
        return f"{year}-{month}-{day}"
    if precision >= 10 and month != "00":
        return f"{year}-{month}"
    if precision >= 9:
        return year

    return None


def main():
    records = json.loads(INPUT_FILE.read_text(encoding="utf-8"))

    items = []
    seen = set()
    skipped = 0

    for record in records:
        song_id = record["song_id"]
        title = record.get("title", "").strip()
        artists = record.get("artists", [])
        wikipedia = record.get("wikipedia", {})

        # 이름 대신 Q번호만 있는 항목 등은 제외
        if (
            not title
            or re.fullmatch(r"Q\d+", title)
            or not artists
            or not wikipedia
        ):
            skipped += 1
            continue

        if song_id in seen:
            continue

        dates = sorted({
            date
            for value in record.get("publication_dates", [])
            if (date := format_date(value))
        })

        text = (
            f"곡 제목: {title}\n"
            f"아티스트: {', '.join(artists)}\n"
            f"위키데이터에 등록된 발매일: "
            f"{', '.join(dates) if dates else '확인되지 않음'}"
        )

        items.append({
            "song_id": song_id,
            "title": title,
            "artists": artists,
            "publication_dates": dates,
            "text": text,
            "source_type": "곡 메타데이터",
            "source_url": record["source_url"],
            "wikipedia": wikipedia,
        })
        seen.add(song_id)

    OUTPUT_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"읽은 항목: {len(records)}개")
    print(f"사용 가능한 항목: {len(items)}개")
    print(f"정보 부족으로 제외: {skipped}개")

    if items:
        print("\n첫 번째 항목의 검색용 텍스트:")
        print(items[0]["text"])

    if len(items) < 100:
        print("\n주의: 약 100건 이상 확보 조건을 추가 확인해야 합니다.")

    print(f"\n저장 완료: {OUTPUT_FILE.name}")


if __name__ == "__main__":
    main()