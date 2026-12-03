# J-POP 스토리

좋아하는 곡의 발매 배경을 묻고, 답변에 쓰인 원문까지 확인하는 음악 탐색 앱입니다. 예를 들어 YOASOBI의 「Haruka」를 선택하고 “이 곡은 어떤 작품에서 영감을 받았어?”라고 물으면, 앱이 선택한 곡에 연결된 자료를 검색해 답변과 출처를 함께 보여줍니다.

## 질문 한 건이 처리되는 과정

1. Wikidata ID로 곡을 구분합니다. 저장소에는 제목·아티스트·발매 정보와 출처를 담은 곡 및 싱글 항목 798개가 있습니다.
2. 질문에 맞춰 위키 문서 후보를 찾고 관련 본문을 분할해 Chroma에 색인합니다. 검색 범위를 선택한 곡 ID로 좁혀 다른 곡의 설명이 섞일 가능성을 줄입니다.
3. LangGraph가 검색 결과를 답변 생성 단계로 전달합니다. Streamlit 화면에서 인용 번호와 원문을 대조할 수 있고, 다른 곡으로 이동해도 현재 세션의 대화는 곡별로 구분됩니다.

검색 결과는 위키 문서의 범위와 모델의 자료 선택에 영향을 받습니다. 답변을 읽을 때 인용한 문장이 실제로 주장을 뒷받침하는지 확인할 수 있도록 출처 링크를 제공합니다.

## 실행

가상환경에서 아래 명령을 실행합니다. 첫 색인과 답변 생성에는 SSAFY GMS 접근 권한이 필요합니다.

```bash
python -m pip install -r requirements.txt
python -c "import shutil; shutil.copyfile('.env.example', '.env')"
```

로컬 .env에 GMS_KEY와 위키 요청에 사용할 본인의 WIKI_CONTACT를 입력한 뒤 실행합니다.

```bash
python index_jpop.py
python -m streamlit run app.py
```

## 코드 살펴보기

| 파일 | 확인할 내용 |
|---|---|
| collect_wikidata.py · prepare_jpop.py | 아티스트·곡 메타데이터 수집과 날짜 정규화 |
| index_jpop.py | 곡 메타데이터 임베딩 및 색인 |
| jpop_service.py | 문서 수집, 곡별 검색, 답변과 인용 처리 |
| app.py · discovery_features.py | 곡 선택, 대화, 조건 검색과 사실 확인 화면 |
