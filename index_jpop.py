import hashlib
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

INPUT_FILE = BASE_DIR / "jpop_items.json"
DB_DIR = BASE_DIR / "chroma_db"

GMS_BASE_URL = "https://gms.ssafy.io/gmsapi/api.openai.com/v1/"
COLLECTION_NAME = "jpop_meta"


def main():
    key = os.getenv("GMS_KEY", "").strip()
    model = os.getenv("EMBEDDING_MODEL", "").strip()

    if not key:
        raise SystemExit(".env의 GMS_KEY를 확인하세요.")

    if not model:
        raise SystemExit(".env의 EMBEDDING_MODEL을 설정하세요.")

    items = json.loads(
        INPUT_FILE.read_text(encoding="utf-8")
    )

    if not items:
        raise SystemExit("색인할 곡 정보가 없습니다.")

    embeddings = OpenAIEmbeddings(
        model=model,
        api_key=key,
        base_url=GMS_BASE_URL,
        check_embedding_ctx_length=False,
    )

    db = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(DB_DIR),
    )

    existing = db.get(include=["metadatas"])

    stored = dict(zip(
        existing["ids"],
        existing["metadatas"],
    ))

    # 같은 컬렉션에서 임베딩 모델이 섞이지 않도록 확인
    for metadata in stored.values():
        if (metadata or {}).get("embedding_model") != model:
            raise SystemExit(
                "기존 DB의 임베딩 모델이 다릅니다. "
                "기존 모델 설정을 확인하세요."
            )

    documents = []
    ids = []

    for item in items:
        song_id = item["song_id"]
        text = item["text"]

        metadata = {
            "song_id": song_id,
            "title": item["title"],
            "artists": ", ".join(item["artists"]),
            "source_type": item["source_type"],
            "source_url": item["source_url"],
            "wikipedia_json": json.dumps(
                item["wikipedia"], ensure_ascii=False
            ),
            "embedding_model": model,
        }

        # 텍스트와 출처 정보가 같으면 재색인하지 않음
        fingerprint = hashlib.sha256(
            json.dumps(
                {"text": text, "metadata": metadata},
                ensure_ascii=False,
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()

        if (
            (stored.get(song_id) or {}).get("fingerprint")
            == fingerprint
        ):
            continue

        metadata["fingerprint"] = fingerprint

        documents.append(
            Document(
                page_content=text,
                metadata=metadata,
            )
        )
        ids.append(song_id)

    print(f"입력 곡 수: {len(items)}개")
    print(f"기존 색인 수: {len(stored)}개")
    print(f"추가·갱신 대상: {len(documents)}개")

    for start in range(0, len(documents), 32):
        batch = documents[start:start + 32]
        batch_ids = ids[start:start + 32]

        db.add_documents(
            documents=batch,
            ids=batch_ids,
        )

        completed = min(start + 32, len(documents))
        print(f"색인 중: {completed}/{len(documents)}")

    saved = db.get(include=["metadatas"])
    print(f"\n저장된 총 항목: {len(saved['ids'])}개")
    print("완료: chroma_db 폴더에 저장했습니다.")


if __name__ == "__main__":
    main()