import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def main():
    key = os.getenv("GMS_KEY", "").strip()
    model = os.getenv("EMBEDDING_MODEL", "").strip()

    if not key or not model:
        raise SystemExit(".env의 키와 임베딩 모델을 확인하세요.")

    if not (BASE_DIR / "chroma_db").exists():
        raise SystemExit("먼저 index_jpop.py를 실행하세요.")

    embeddings = OpenAIEmbeddings(
        model=model,
        api_key=key,
        base_url="https://gms.ssafy.io/gmsapi/api.openai.com/v1/",
        check_embedding_ctx_length=False,
    )

    db = Chroma(
        collection_name="jpop_meta",
        embedding_function=embeddings,
        persist_directory=str(BASE_DIR / "chroma_db"),
    )

    count = len(db.get(include=["metadatas"])["ids"])
    print(f"저장된 곡: {count}개")

    if count == 0:
        raise SystemExit("색인이 비어 있습니다.")

    while True:
        question = input("\n검색어 입력 (종료: q): ").strip()

        if question.lower() == "q":
            break

        if not question:
            continue

        results = db.similarity_search(
            question,
            k=min(5, count),
        )

        for number, document in enumerate(results, start=1):
            print(f"\n[{number}]")
            print(document.page_content)
            print("출처:", document.metadata.get("source_url"))


if __name__ == "__main__":
    main()