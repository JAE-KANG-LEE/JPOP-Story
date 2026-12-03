"""J-pop Listening Room · 실행: python -m streamlit run app.py"""
from pathlib import Path
from html import escape
from urllib.parse import urlencode
import logging
import unicodedata
import streamlit as st
from jpop_service import JpopService, ServiceError, cited_sources
from youtube_links import load_links, save_link, normalize_youtube_url
from discovery_features import pick_random, fact_check

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='J-pop Listening Room',page_icon='🎧',layout='wide',initial_sidebar_state='expanded')
st.markdown('''
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap');
:root{color-scheme:light;--paper:#f7f8f2;--ink:#253b33;--muted:#66786e;--green:#34634e;--line:#e2e8de;--mint:#e9f1e7;--lemon:#f1f2bd;--white:#fffefa;}
html,body,.stApp{background:var(--paper);color:var(--ink);font-family:'DM Sans','Noto Sans KR',sans-serif;}
[data-testid="stHeader"]{background:rgba(247,248,242,.94);}
.block-container{max-width:1510px;padding:2rem 2.4rem 3rem;}
[data-testid="stSidebar"]{background:#fffefa;border-right:1px solid var(--line);}
[data-testid="stSidebar"]>div:first-child{padding-top:1.9rem;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.85rem;}
p,li,label{color:var(--ink);}
.room-logo{display:flex;gap:10px;align-items:center;margin:0 0 25px;}
.logo-mark{width:40px;height:40px;display:grid;place-items:center;background:var(--green);color:#f2f2c5;border-radius:14px;font-size:24px;}
.logo-name{font-size:18px;font-weight:800;letter-spacing:-.7px;line-height:1.2;}.logo-sub{font-size:10px;color:var(--muted);letter-spacing:1.5px;margin-top:4px;}
.overline{font-size:10px;font-weight:700;letter-spacing:2px;color:#6a7c69;margin-bottom:7px;}
.sidebar-title{font-size:23px;letter-spacing:-1px;font-weight:800;line-height:1.5;margin:0 0 6px;}
.sidebar-copy{font-size:12px;color:var(--muted);line-height:1.8;margin:0 0 12px;}
.library-count{display:flex;justify-content:space-between;gap:12px;border-top:1px solid var(--line);padding-top:16px;margin-top:10px;font-size:11px;color:#6b7b6d;}
.library-count b{display:block;font-family:'DM Sans',sans-serif;font-size:25px;color:var(--ink);font-weight:600;margin-bottom:2px;}
.topline{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:20px;font-size:11px;color:#6b7b6d;letter-spacing:.7px;}
.topline strong{color:var(--green);font-weight:700;}.topline .dot{display:inline-block;width:6px;height:6px;border-radius:50%;background:#749675;margin-right:6px;}
.welcome{position:relative;overflow:hidden;border-radius:24px;background:#e9efdf;border:1px solid #e2e9d9;padding:25px 30px;margin-bottom:27px;min-height:147px;}
.welcome h1{font-size:30px!important;letter-spacing:-1.5px;line-height:1.42;font-weight:800;padding:0;margin:0;position:relative;z-index:1;color:#294534;}
.welcome p{position:relative;z-index:1;font-size:12px;color:#60745f;margin:11px 0 0;line-height:1.7;}
.welcome .orb{position:absolute;right:20px;top:-53px;width:270px;height:270px;border-radius:50%;background:#d4e1c8;border:40px solid #e0e8cc;transform:rotate(-18deg);}
.welcome .orb:before{content:'';position:absolute;inset:40px;border:1px solid #adbf9f;border-radius:50%;}
.welcome .orb:after{content:'♪';position:absolute;inset:53px;background:#f6f2bf;border-radius:50%;display:grid;place-items:center;font-size:35px;color:#647c54;}
.welcome .sticker{position:absolute;right:205px;bottom:26px;transform:rotate(-8deg);background:#fffdf1;padding:10px 16px;border-radius:9px;font-size:10px;color:#667659;box-shadow:0 7px 16px #5669490a;}
.track-head{margin:0 0 19px;}.track-title{font-size:34px;font-weight:800;letter-spacing:-1.1px;line-height:1.3;overflow-wrap:anywhere;margin-bottom:9px;}
.track-artists{display:flex;flex-wrap:wrap;gap:6px;}.pill{font-size:11px;color:#49634e;background:#eaf0e5;padding:5px 11px;border-radius:50px;display:inline-block;}
.panel-heading{display:flex;align-items:center;justify-content:space-between;margin:0 0 8px;}.panel-heading strong{font-size:15px;font-weight:700;letter-spacing:-.3px;}.panel-heading span{font-size:10px;color:#7b897d;letter-spacing:1px;}
.panel-desc{font-size:12px;color:#708074;line-height:1.8;margin:0 0 17px;}
.listen-note{font-size:11px;line-height:1.8;color:#7a857b;margin:5px 0 12px;}
.empty-player{min-height:240px;background:linear-gradient(140deg,#edf1e3,#f5f0d5);border-radius:15px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:25px;margin-bottom:12px;}
.empty-disc{width:98px;height:98px;border-radius:50%;background:repeating-radial-gradient(#567462 0px,#567462 2px,#658370 3px,#658370 4px);display:grid;place-items:center;margin-bottom:20px;box-shadow:7px 8px 0 #e0e5cb;}
.empty-disc:after{content:'♪';width:36px;height:36px;border-radius:50%;background:#f0edb9;color:#48654e;display:grid;place-items:center;}
.empty-player strong{font-size:15px;color:#456148;}.empty-player p{font-size:12px;color:#76816b;margin:8px 0 0;}
.empty-talk{padding:25px 22px;margin:5px 0 16px;border-radius:17px;background:#f3f5ec;border:1px solid #e8ecdf;}
.empty-talk .spark{color:#698363;font-size:21px;margin-bottom:10px;}.empty-talk strong{font-size:16px;display:block;letter-spacing:-.4px;margin-bottom:8px;}.empty-talk p{font-size:12px;color:#71806e;line-height:1.8;margin:0;}
.source-box{background:#f2f5ed;border-left:3px solid #92a983;padding:11px 14px;border-radius:0 9px 9px 0;margin:8px 0;font-size:12px;color:#5b705a;line-height:1.8;white-space:pre-wrap;overflow-wrap:anywhere;}
.fact-status{padding:17px 20px;border-radius:14px;background:#edf3e6;border:1px solid #dce7cf;margin:18px 0 12px;}.fact-status.unknown{background:#f7f2df;border-color:#ece3be;}.fact-status.false{background:#f8ede6;border-color:#eddcd2;}.fact-status span{display:block;font-size:10px;letter-spacing:1px;color:#6a7b61;margin-bottom:6px;}.fact-status strong{font-size:21px;}
.small-note{font-size:11px;color:#7e897d;line-height:1.7;}.room-footer{margin-top:27px;border-top:1px solid var(--line);padding-top:15px;display:flex;justify-content:space-between;font-size:10px;letter-spacing:.8px;color:#7e8c7f;}
[data-testid="stVerticalBlockBorderWrapper"]>div{border-color:var(--line)!important;border-radius:19px!important;}
[data-testid="stForm"]{border:1px solid var(--line);border-radius:15px;padding:16px;background:#fffefa;}
[data-testid="stExpander"]{background:#fffefa;border-radius:13px;border-color:var(--line)!important;}
[data-testid="stExpander"] summary p{font-size:12px;color:#5d745f;}
[data-testid="stTextInput"] [data-baseweb="input"],[data-testid="stTextArea"] [data-baseweb="textarea"],[data-testid="stSelectbox"] [data-baseweb="select"]>div{background:#fffefa;border:1px solid #dce4d6;border-radius:11px;color:var(--ink);}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea{color:var(--ink);font-size:13px;}
[data-testid="stTextArea"] textarea{line-height:1.7;}
[data-testid="stWidgetLabel"] p{font-size:12px;font-weight:500;color:#526a56;}
[data-testid="stCaptionContainer"] p{font-size:11px;color:#71816f;line-height:1.7;}
.stButton button,.stFormSubmitButton button,.stLinkButton a{border-radius:11px;min-height:39px;background:#fffefa;border:1px solid #dfe6d8;color:#48644d;font-size:12px;transition:background .15s,border-color .15s;box-shadow:none;}
.stButton button p,.stFormSubmitButton button p,.stLinkButton a p{font-size:12px;color:inherit;}
.stButton button:hover,.stFormSubmitButton button:hover,.stLinkButton a:hover{background:#edf2e6;border-color:#95ae87;color:#35593a;}
.stButton button[kind="primary"],.stFormSubmitButton button[kind="primary"]{background:#34634e;color:white;border-color:#34634e;}
.stButton button[kind="primary"]:hover,.stFormSubmitButton button[kind="primary"]:hover{background:#284f3d;border-color:#284f3d;}
button:focus-visible,a:focus-visible{outline:3px solid #99b68d!important;outline-offset:3px;}
[data-testid="stTabs"] [data-baseweb="tab-list"]{gap:22px;border-bottom:1px solid var(--line);margin-bottom:18px;}
[data-testid="stTabs"] [data-baseweb="tab"]{padding:0 0 13px;height:auto;color:#74816e;background:transparent;font-size:13px;}
[data-testid="stTabs"] [aria-selected="true"]{color:#345a3d;font-weight:700;}
[data-testid="stTabs"] [data-baseweb="tab-highlight"]{background:#426d49;height:3px;border-radius:8px;}
[data-testid="stChatMessage"]{background:#fffefa;border:1px solid #e5ebdf;border-radius:15px;padding:16px;margin-bottom:12px;}
[data-testid="stChatMessage"] p{font-size:13px;line-height:1.85;}
[data-testid="stChatMessageAvatarAssistant"]{background:#dfe9d5;color:#456548;}
[data-testid="stVideo"]{overflow:hidden;border-radius:15px;}
a{color:#416e4b;}hr{border-color:var(--line);margin:15px 0;}
@media(max-width:1100px){.block-container{padding-left:1.5rem;padding-right:1.5rem;}.welcome .orb{right:-75px;opacity:.65;}.welcome .sticker{display:none;}.track-title{font-size:29px;}}
@media(max-width:760px){.block-container{padding:1.2rem 1rem 2rem;}.welcome{padding:22px;min-height:138px;margin-bottom:21px;}.welcome h1{font-size:25px!important;}.welcome p{max-width:230px;}.welcome .orb{right:-125px;opacity:.35;}.topline .top-note{display:none;}.track-title{font-size:28px;}.room-footer{gap:15px;}}
@media(prefers-reduced-motion:reduce){*{transition:none!important;}}
</style>
''',unsafe_allow_html=True)


def show_error(error):
    if isinstance(error,ServiceError):
        st.error(str(error));return
    kind=type(error).__name__
    logging.getLogger('jpop_app').error('작업 실패 유형: %s',kind)
    if type(error).__module__.startswith('chromadb') or kind=='InternalError':
        st.error('검색 DB를 읽거나 갱신하지 못했습니다. DB를 삭제하지 말고 오류 유형과 발생 단계를 확인해 주세요.')
    elif kind in ('AuthenticationError','PermissionDeniedError'):
        st.error('AI 서비스 인증 또는 접근 권한을 확인해 주세요.')
    elif kind=='RateLimitError':
        st.error('AI 서비스의 요청 한도에 도달했습니다. 잠시 후 다시 시도해 주세요.')
    else:st.error('요청을 완료하지 못했습니다. 잠시 후 다시 시도해 주세요.')
    st.caption(f'오류 유형: {kind}')


@st.cache_resource
def get_service(settings_version):return JpopService(ROOT)


def normalized(text):return unicodedata.normalize('NFKC',text).casefold().strip()


def go_to_song(sid):
    st.session_state['artist_filter']='전체'
    st.session_state['library_search']=''
    st.session_state['song_id']=sid


def random_song(ids):
    st.session_state['song_id']=pick_random(ids,st.session_state.get('song_id'))


def clear_chat(sid):st.session_state['chats'][sid]=[]


def show_sources(answer,sources):
    used=cited_sources(answer,sources)
    if not used:st.caption('이 답변에 인용된 근거가 없습니다.');return
    with st.expander(f'출처 확인 · {len(used)}건'):
        for n,source in used:
            st.write(f"[{n}] {source['title']}")
            st.caption(source.get('source_type','문서'))
            st.link_button('원문 열기',source['url'])
            st.caption(source.get('text','')[:350])


try:
    service=get_service((ROOT/'.env').stat().st_mtime_ns if (ROOT/'.env').exists() else 0)
    items=service.items
    if not items:raise ServiceError('표시할 곡이 없습니다. jpop_items.json을 확인해 주세요.')
except Exception as error:
    show_error(error);st.stop()

refresh_sid=st.session_state.pop('video_refresh',None)
if refresh_sid:st.session_state.pop('video_url_'+refresh_sid,None)
st.session_state.setdefault('chats',{})
st.session_state.setdefault('song_fact_checks',{})
st.session_state.setdefault('explore_results',None)
artists=sorted({a for x in items for a in x['artists']})

with st.sidebar:
    st.markdown('<div class="room-logo"><div class="logo-mark">♫</div><div><div class="logo-name">Listening Room</div><div class="logo-sub">J-POP · WIKI GUIDE</div></div></div><div class="overline">YOUR COLLECTION</div><div class="sidebar-title">오늘의 한 곡을<br>찾아보세요.</div><p class="sidebar-copy">익숙한 노래도, 처음 만나는 노래도.</p>',unsafe_allow_html=True)
    search=st.text_input('곡·가수 검색',placeholder='제목이나 아티스트를 입력하세요',key='library_search')
    if st.session_state.get('artist_filter') not in ['전체',*artists]:st.session_state['artist_filter']='전체'
    artist=st.selectbox('아티스트',['전체',*artists],key='artist_filter')
    visible=[x for x in items if (artist=='전체' or artist in x['artists']) and (not search.strip() or normalized(search) in normalized(x['title']+' '+' '.join(x['artists'])))]
    ids=[x['song_id'] for x in visible]
    st.caption(f'검색된 곡 {len(ids):,}개')
    if ids:
        if st.session_state.get('song_id') not in ids:st.session_state['song_id']=ids[0]
        sid=st.selectbox('감상할 곡',ids,key='song_id',format_func=lambda x:service.by_id[x]['title']+' · '+', '.join(service.by_id[x]['artists']))
        st.button('다른 곡 발견하기 ↗',on_click=random_song,args=(ids,),disabled=len(ids)<2,use_container_width=True,type='primary',help='현재 검색 범위에서 지금 곡을 제외하고 무작위로 고릅니다.')
    else:
        st.info('검색 결과가 없어요. 검색어나 아티스트를 바꿔보세요.')
        sid=st.session_state.get('song_id')
        if sid not in service.by_id:sid=items[0]['song_id']
    st.markdown(f'<div class="library-count"><div><b>{len(items):,}</b>수록 곡</div><div><b>{len(artists):,}</b>아티스트</div></div>',unsafe_allow_html=True)
    st.caption('랜덤 발견은 현재 검색 범위에서 골라줘요.')
    with st.expander('조건으로 곡 찾기'):
        st.caption('가수·발매 연도 등 수집된 정보로 찾습니다.')
        with st.form('explore_form'):
            condition=st.text_input('찾고 싶은 곡',placeholder='예: 2020년 이후 YOASOBI 곡')
            explore_clicked=st.form_submit_button('조건 검색',use_container_width=True)
        if explore_clicked:
            if not condition.strip():st.info('검색할 조건을 입력해 주세요.')
            else:
                try:
                    with st.spinner('조건을 확인하고 있어요…'):matches=service.explore(condition.strip())
                    st.session_state['explore_results']=matches
                    st.session_state['explore_condition']=condition.strip()
                except Exception as error:
                    st.session_state['explore_results']=None;show_error(error)
        results=st.session_state['explore_results']
        if results is not None:
            st.caption('검색 조건: '+st.session_state.get('explore_condition',''))
            if not results:st.info('수집한 정보로 조건에 맞는 곡을 확인하지 못했어요.')
            for result in results:
                x=result['item']
                if x['song_id'] not in service.by_id:continue
                st.write(x['title']);st.caption(result['reason'])
                st.button('이 곡 선택',key='choose_'+x['song_id'],on_click=go_to_song,args=(x['song_id'],),use_container_width=True)
    st.caption('질문·사실 확인·조건 검색은 AI를 사용합니다.')

item=service.by_id[sid]
st.markdown('<div class="topline"><strong>음악과 이야기 사이</strong><span class="top-note"><span class="dot"></span>나만의 J-pop 탐색 공간</span></div><div class="welcome"><div class="overline">PRESS PLAY. DISCOVER MORE.</div><h1>좋아하는 음악에,<br>이야기를 더하다.</h1><p>한 곡을 듣고, 궁금한 이야기를 근거와 함께 찾아보세요.</p><div class="orb" aria-hidden="true"></div><div class="sticker" aria-hidden="true">a little music, a new story ♫</div></div>',unsafe_allow_html=True)
st.markdown('<div class="track-head"><div class="overline">SELECTED TRACK</div><div class="track-title">'+escape(item['title'])+'</div><div class="track-artists">'+''.join('<span class="pill">'+escape(a)+'</span>' for a in item['artists'])+'</div></div>',unsafe_allow_html=True)

left,right=st.columns([1,1.16],gap='large')
with left:
    with st.container(border=True):
        st.markdown('<div class="panel-heading"><strong>감상하기</strong><span>LISTEN</span></div>',unsafe_allow_html=True)
        try:
            saved=load_links(ROOT).get(sid,'');links_ready=True
        except (ValueError,OSError):
            saved='';links_ready=False
            st.warning('영상 주소 파일을 읽지 못했습니다. youtube_links.json을 확인해 주세요.')
        player=st.empty()
        def draw_player(url):
            with player.container():
                if url:
                    try:st.video(normalize_youtube_url(url))
                    except ValueError:st.warning('저장된 주소를 확인해 주세요. 아래에서 수정할 수 있어요.')
                else:st.markdown('<div class="empty-player"><div class="empty-disc" aria-hidden="true"></div><strong>이 곡의 영상을 연결해 보세요.</strong><p>유튜브 공유 주소를 한 번 저장하면<br>다음에도 이곳에서 감상할 수 있어요.</p></div>',unsafe_allow_html=True)
        draw_player(saved)
        search_url='https://www.youtube.com/results?'+urlencode({'search_query':' '.join([*item['artists'],item['title'],'official'])})
        video_actions=st.columns(2)
        with video_actions[0]:
            try:direct_url=normalize_youtube_url(saved) if saved else search_url
            except ValueError:direct_url=search_url
            st.link_button('YouTube에서 열기 ↗',direct_url,use_container_width=True)
        with video_actions[1]:st.link_button('다른 영상 찾기',search_url,use_container_width=True)
        st.markdown('<div class="listen-note">재생이 제한된 영상은 YouTube에서 열어 감상해 주세요.</div>',unsafe_allow_html=True)
        with st.expander('영상 주소 관리'):
            st.caption('저장한 주소는 이 곡에만 적용됩니다.')
            with st.form('video_form_'+sid):
                url_input=st.text_input('유튜브 영상 URL',value=saved,key='video_url_'+sid,placeholder='https://youtu.be/…')
                a,b=st.columns(2)
                with a:save=st.form_submit_button('주소 저장',disabled=not links_ready,use_container_width=True)
                with b:remove=st.form_submit_button('연결 해제',disabled=not links_ready,use_container_width=True)
            if save or remove:
                try:
                    if save and not url_input.strip():raise ValueError('저장할 영상 주소를 입력해 주세요.')
                    save_link(ROOT,sid,'' if remove else url_input)
                    # 다음 rerun에서 입력란과 플레이어, 외부 링크를 함께 갱신.
                    st.session_state['video_refresh']=sid
                    st.rerun()
                except ValueError as error:st.error(str(error))
                except OSError:st.error('영상 주소를 저장하지 못했습니다. 폴더의 쓰기 권한을 확인해 주세요.')
    with st.container(border=True):
        st.markdown('<div class="panel-heading"><strong>곡의 기본 정보</strong><span>TRACK NOTES</span></div>',unsafe_allow_html=True)
        st.caption('등록된 정보를 바탕으로 표시합니다.')
        with st.expander('기본 정보 펼쳐보기'):
            st.text(item['text'])
            st.link_button('위키데이터 원문 ↗',item['source_url'])
        st.markdown('<p class="small-note">발매일·제작 배경·관련 작품이 궁금하다면<br>오른쪽에서 자유롭게 질문해 보세요.</p>',unsafe_allow_html=True)

with right:
    with st.container(border=True):
        talk_tab,fact_tab=st.tabs(['곡 이야기','사실 확인'])
        with talk_tab:
            st.markdown('<div class="panel-heading"><strong>이 노래, 더 알고 싶다면</strong><span>ASK & DISCOVER</span></div><p class="panel-desc">궁금한 내용을 직접 물어보세요. 문서에서 찾은 근거와 함께 답해드려요.</p>',unsafe_allow_html=True)
            messages=st.session_state['chats'].setdefault(sid,[])
            with st.form('free_question_'+sid,clear_on_submit=True):
                typed=st.text_area('직접 질문하기',height=100,placeholder='이 곡이 만들어진 계기는 뭐야?\n어떤 작품의 주제가로 사용됐어?',key='question_text_'+sid)
                submit=st.form_submit_button('이 곡에 질문하기 →',type='primary',use_container_width=True)
            if submit and not typed.strip():st.info('궁금한 내용을 입력해 주세요.')
            prompts=[('곡 해설','이 곡의 발매 정보, 제작 참여자, 관련 작품, 제작 배경을 근거에서 확인되는 범위로 정리해 줘.'),('발매 정보','이 곡은 언제 발매되었어? 문서에서 확인되는 발매 정보를 알려줘.'),('관련 작품','이 곡은 어떤 작품과 관련이 있어? 문서에서 확인되는 연결 관계를 알려줘.')]
            st.caption('질문이 떠오르지 않는다면')
            question=typed.strip() if submit else ''
            for col,(label,prompt) in zip(st.columns(3),prompts):
                with col:
                    if st.button(label,key='prompt_'+label+'_'+sid,use_container_width=True):question=prompt
            if question:
                try:
                    with st.status('문서에서 이야기를 찾고 있어요…',expanded=True) as status:
                        result=service.answer(item,question,[{'role':m['role'],'content':m['content']} for m in messages],lambda text:status.update(label=text))
                        status.update(label='답변 준비 완료',state='complete',expanded=False)
                    messages.extend([{'role':'user','content':question},{'role':'assistant',**result}])
                except Exception as error:show_error(error)
            if not messages:
                st.markdown('<div class="empty-talk"><div class="spark">✦</div><strong>한 곡에는 여러 이야기가 담겨 있어요.</strong><p>처음 발표된 날부터 곡이 탄생한 배경까지.<br>궁금한 한 가지로 대화를 시작해 보세요.</p></div>',unsafe_allow_html=True)
            else:
                heading,clear=st.columns([3,1])
                with heading:st.caption(f'이 곡과 나눈 대화 · {len(messages)//2}회')
                with clear:st.button('대화 비우기',key='clear_'+sid,on_click=clear_chat,args=(sid,),use_container_width=True)
                # 최신 대화를 위에 두어 긴 스크롤 없이 새 답변을 확인.
                for i in range(len(messages)-2,-1,-2):
                    for message in messages[i:i+2]:
                        with st.chat_message(message['role'],avatar='🎧' if message['role']=='assistant' else '🙂'):
                            st.markdown(message['content'])
                            if message['role']=='assistant':
                                show_sources(message['content'],message.get('sources',[]))
                                if message.get('audit'):
                                    with st.expander('자료 확인 과정'):
                                        for row in message['audit']:st.caption(row)
        with fact_tab:
            st.markdown('<div class="panel-heading"><strong>들은 이야기가 사실일까요?</strong><span>FACT CHECK</span></div><p class="panel-desc">이 곡에 대한 주장을 입력하면, 문서 근거와 비교해 확인해드려요.</p>',unsafe_allow_html=True)
            with st.form('fact_form_'+sid):
                claim=st.text_area('확인할 주장',height=100,placeholder='예: 이 곡은 영화의 주제가로 사용되었다.',key='fact_claim_'+sid)
                check=st.form_submit_button('근거로 확인하기 →',type='primary',use_container_width=True)
            if check:
                if not claim.strip():st.info('확인할 주장을 입력해 주세요.')
                else:
                    try:
                        with st.status('주장과 원문을 비교하고 있어요…') as status:
                            result=fact_check(service,item,claim.strip(),lambda text:status.update(label=text))
                            status.update(label='사실 확인 완료',state='complete',expanded=False)
                        st.session_state['song_fact_checks'][sid]=result
                    except Exception as error:show_error(error)
            result=st.session_state['song_fact_checks'].get(sid)
            if result:
                verdict=result['verdict'];style='unknown' if verdict=='확인 불가' else 'false' if verdict=='사실과 다름' else ''
                st.markdown('<div class="fact-status '+style+'"><span>DOCUMENT-BASED RESULT</span><strong>'+escape(verdict)+'</strong></div>',unsafe_allow_html=True)
                st.caption('확인한 주장');st.write(result['claim']);st.write(result['explanation'])
                for ref in result['refs']:
                    source=result['sources'][ref['source']-1]
                    st.markdown('<div class="source-box">'+escape(ref['quote'])+'</div>',unsafe_allow_html=True)
                    st.link_button(source['title']+' ↗',source['url'])
            else:
                st.markdown('<div class="empty-talk"><div class="spark">⌕</div><strong>추측보다 근거를 먼저.</strong><p>문서가 뒷받침하면 ‘확인됨’, 반박하면 ‘사실과 다름’.<br>근거가 부족한 내용은 ‘확인 불가’로 안내해요.</p></div>',unsafe_allow_html=True)
            st.caption('AI의 판단이므로 제시된 출처도 함께 확인해 주세요.')
st.markdown('<div class="room-footer"><span>J-POP LISTENING ROOM</span><span>좋아하는 음악을 조금 더 깊이.</span></div>',unsafe_allow_html=True)
