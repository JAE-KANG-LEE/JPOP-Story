import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def main():
    items = json.loads(
        (BASE_DIR / "jpop_items.json").read_text(
            encoding="utf-8"
        )
    )

    keyword = input("찾을 곡 제목 또는 가수: ").strip().casefold()

    if not keyword:
        print("검색어를 입력해 주세요.")
        return

    matches = [
        item for item in items
        if keyword in item["title"].casefold()
        or any(
            keyword in artist.casefold()
            for artist in item["artists"]
        )
    ]

    if not matches:
        print("일치하는 곡이 없습니다.")
        return

    for number, item in enumerate(matches, start=1):
        print(
            f"{number}. {item['title']} "
            f"/ {', '.join(item['artists'])}"
        )

    try:
        number = int(input("\n곡 번호 선택: "))
        if not 1 <= number <= len(matches):
            raise ValueError
    except ValueError:
        print("목록에 있는 번호를 입력하세요.")
        return

    item = matches[number - 1]
    question = input("이 곡에 대한 질문: ").strip()

    if not question:
        print("질문을 입력해 주세요.")
        return

    key = os.getenv("GMS_KEY", "").strip()
    if not key:
        print(".env의 GMS_KEY를 확인하세요.")
        return

    model = ChatOpenAI(
        model="gpt-5.4-nano",
        api_key=key,
        base_url="https://gms.ssafy.io/gmsapi/api.openai.com/v1/",
    )

    messages = [
        (
            "system",
            """
너는 J-pop 자료 조사 전문가다.
선택한 곡과 사용자 질문을 바탕으로
위키백과에서 검색할 검색어를 최대 3개 생성한다.

규칙:
- 질문에 답하지 말고 검색어만 만든다.
- 곡, 아티스트, 질문과 관련된 개념을 검색 대상으로 삼는다.
- 확인되지 않은 관련 작품명이나 사실을 지어내지 않는다.
- 곡의 기존 한국어·영어·일본어 표기를 활용할 수 있다.
- language는 ko, en, ja 중 하나다.
- 코드 블록 없이 다음 형태의 JSON만 출력한다.
- 날짜·인물 등 질문에서 확인하려는 정답 후보를 검색어에 넣지 않는다.
- 발매일 질문이면 곡명·아티스트명·발매일이라는 검색 의도만 포함한다.

{"queries": [
  {"language": "ko", "query": "검색어"}
]}
""",
        ),
        (
            "human",
            json.dumps(
                {"song": item, "question": question},
                ensure_ascii=False,
            ),
        ),
    ]

    print("\n검색어 생성 중...")

    try:
        response = model.invoke(messages)
        result = json.loads(response.content)

        queries = result["queries"]
        if not isinstance(queries, list):
            raise ValueError

        valid_queries = []
        for query in queries[:3]:
            language = query.get("language")
            text = query.get("query")

            if (
                language in ("ko", "en", "ja")
                and isinstance(text, str)
                and text.strip()
            ):
                valid_queries.append({
                    "language": language,
                    "query": text.strip(),
                })

        if not valid_queries:
            raise ValueError

    except (ValueError, KeyError, TypeError, AttributeError):
        print("検索語の形式が不正です。もう一度実行してください。")
        return
    except Exception as error:
        print(f"AI 호출 실패: {type(error).__name__}")
        return

    plan = {
        "song_id": item["song_id"],
        "title": item["title"],
        "question": question,

        # 곡 자체 문서는 AI 선별과 별개로 확보할 대상
        "required_pages": item["wikipedia"],
        "queries": valid_queries,
    }

    (BASE_DIR / "wiki_search_plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\n생성된 검색어:")
    for query in valid_queries:
        print(f"[{query['language']}] {query['query']}")

    print("\n저장 완료: wiki_search_plan.json")


if __name__ == "__main__":
    main()