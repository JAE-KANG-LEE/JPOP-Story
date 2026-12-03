import hashlib
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def main():
    key = os.getenv("GMS_KEY", "").strip()
    model = os.getenv("EMBEDDING_MODEL", "").strip()

    if not key or not model:
        raise SystemExit(".env의 키와 임베딩 모델을 확인하세요.")

    chunk_size = int(os.getenv("CHUNK_SIZE", "1000"))
    overlap = int(os.getenv("CHUNK_OVERLAP", "200"))

    if not 0 <= overlap < chunk_size:
        raise SystemExit(
            "CHUNK_SIZE는 양수이고, "
            "CHUNK_OVERLAP은 0 이상 CHUNK_SIZE 미만이어야 합니다."
        )

    store = json.loads(
        (BASE_DIR / "wiki_collection.json").read_text(
            encoding="utf-8"
        )
    )

    if not store["documents"]:
        raise SystemExit("먼저 위키백과 문서를 수집하세요.")

    embeddings = OpenAIEmbeddings(
        model=model,
        api_key=key,
        base_url="https://gms.ssafy.io/gmsapi/api.openai.com/v1/",
        check_embedding_ctx_length=False,
    )

    # 기본 정보와 같은 DB 폴더, 다른 컬렉션 사용
    db = Chroma(
        collection_name="jpop_docs",
        embedding_function=embeddings,
        persist_directory=str(BASE_DIR / "chroma_db"),
    )

    existing = db.get(include=["metadatas"])
    stored = dict(zip(
        existing["ids"],
        existing["metadatas"],
    ))

    for metadata in stored.values():
        if (metadata or {}).get("embedding_model") != model:
            raise SystemExit(
                "기존 문서 색인의 임베딩 모델이 다릅니다."
            )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", "。", ". ", " ", ""],
    )

    pending_documents = []
    pending_ids = []
    expected_ids = set()
    processed_doc_ids = set()
    chunk_count = 0

    for doc_id, source in store["documents"].items():
        parts = splitter.split_text(source["text"])

        if not parts:
            continue

        processed_doc_ids.add(doc_id)

        for number, text in enumerate(parts):
            chunk_id = f"{doc_id}:{number}"
            expected_ids.add(chunk_id)
            chunk_count += 1

            metadata = {
                "doc_id": doc_id,
                "song_id": source["song_id"],
                "song_title": source["song_title"],
                "title": source["title"],
                "url": source["url"],
                "language": source["language"],
                "source_type": "위키백과",
                "chunk_index": number,
                "chunk_size": chunk_size,
                "chunk_overlap": overlap,
                "embedding_model": model,
            }

            fingerprint = hashlib.sha256(
                json.dumps(
                    {"text": text, "metadata": metadata},
                    ensure_ascii=False,
                    sort_keys=True,
                ).encode("utf-8")
            ).hexdigest()

            if (
                (stored.get(chunk_id) or {}).get("fingerprint")
                == fingerprint
            ):
                continue

            metadata["fingerprint"] = fingerprint

            pending_documents.append(
                Document(page_content=text, metadata=metadata)
            )
            pending_ids.append(chunk_id)

    print(f"원본 문서: {len(processed_doc_ids)}개")
    print(f"분할된 청크: {chunk_count}개")
    print(f"추가·갱신 대상: {len(pending_ids)}개")

    for start in range(0, len(pending_documents), 32):
        db.add_documents(
            documents=pending_documents[start:start + 32],
            ids=pending_ids[start:start + 32],
        )

        completed = min(start + 32, len(pending_documents))
        print(f"색인 중: {completed}/{len(pending_documents)}")

    # 청킹 설정 변경 등으로 남은 이전 청크 정리
    # 새 청크 저장이 모두 성공한 다음에만 수행
    obsolete_ids = [
        chunk_id
        for chunk_id, metadata in stored.items()
        if (metadata or {}).get("doc_id") in processed_doc_ids
        and chunk_id not in expected_ids
    ]

    if obsolete_ids:
        db.delete(ids=obsolete_ids)

    total = len(db.get(include=["metadatas"])["ids"])
    print(f"\njpop_docs 컬렉션의 총 청크: {total}개")
    print("문서 색인 완료")


if __name__ == "__main__":
    main()