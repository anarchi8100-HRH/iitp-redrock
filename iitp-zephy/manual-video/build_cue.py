# 사용법: python3 build_cue.py <출력.html>  (슬라이드노트.md → 큐카드 HTML; PDF는 인쇄 미디어로 A4 가로 출력)
import re, math, html, json, sys
import os
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=os.path.join(HERE,'슬라이드노트.md')
OUT=sys.argv[1]
txt=open(SRC,encoding='utf-8').read()
secs=re.split(r'\n## ',txt)[1:]
STOP={3:'보안 문의 대비 — 인터넷 연결 없이도 동작함을 한 번 더 강조',
5:'확인되지 않은 수치는 "약 ○○억 원"처럼 흐리게도 넣지 않음',
6:'골격 초안(뼈대)과 AI 원고의 차이 설명',
8:"'보완'인데 줄일 곳이 없으면 '통과+확인 필요' / 15분 이상은 판정 보류(정상)",
9:'docx는 로고 없음 → 기관 양식 제출용은 반드시 hwpx'}
slides=[]
for s in secs:
    m=re.match(r'슬라이드 (\d+)\. (.+)',s)
    if not m: continue
    n=int(m.group(1)); title=m.group(2).strip()
    if n>11: continue
    vid=re.search(r'- 영상: (.+)',s).group(1).strip()
    body=s.split('**발표 노트**')[1]
    body=re.split(r'\n\*\*멈춤\*\*|\n---',body)[0].strip()
    paras=[[x.strip() for x in p.split('\n') if x.strip()] for p in re.split(r'\n\s*\n',body)]
    slides.append(dict(n=n,title=title,vid=vid,paras=paras,stop=STOP.get(n)))
EMPH=['1,400자','1,120자','1,366자','280자','v1\\.1s','10-1','10-2','7장','30자에서 50자','60자','15분 이상','index\\.html','hwpx','docx','큐카드','○○○\\(확인 필요\\)','확인 필요','첫째','둘째','셋째','다섯 가지','다섯 단계','다섯 개','네 가지','세 가지','HY헤드라인M','휴먼명조','맑은 고딕','manual\\.html','guide\\.html','04_예시','01_도구','금칙 표현','충족','보완','통과 후 확인 필요','미달','판정 생략']
ER=re.compile('('+'|'.join(sorted(EMPH,key=len,reverse=True))+')')
def fmt(sent):
    e=html.escape(sent)
    e=ER.sub(lambda m:'<b>'+m.group(1)+'</b>',e)
    e=re.sub(r',(?=\s)',r',<i class="br">／</i>',e)
    return e
CPL=27; MAXL=9.0
cards=[]
for sl in slides:
    cur=[];used=0.0;parts=[]
    def flush():
        global cur,used
        if cur: parts.append(cur)
        cur=[];used=0.0
    for pi,p in enumerate(sl['paras']):
        if pi>0 and cur: used+=0.5
        for line in p:
            # one line may hold several sentences; split to sentences
            sents=re.findall(r'.+?(?:[.?!](?=\s|$)|$)',line)
            sents=[x.strip() for x in sents if x.strip()]
            for st in sents:
                h=math.ceil(len(st)/CPL)
                if cur and used+h>MAXL: flush()
                cur.append((st,pi,h)); used+=h
    flush()
    def tot(pc): return sum(h for _,_,h in pc)
    while len(parts)>1 and tot(parts[-1])<3 and len(parts[-2])>2:
        parts[-1].insert(0,parts[-2].pop())
    k=len(parts)
    for i,pc in enumerate(parts):
        cards.append(dict(sl=sl,i=i+1,k=k,sents=pc,last=(i==k-1),first=(i==0)))
N=len(cards)
def card_html(idx,c):
    sl=c['sl']; out=[]
    prev=None
    for st,pi,h in c['sents']:
        cls='s'+(' pg' if prev is not None and pi!=prev else '')
        out.append(f'<p class="{cls}">{fmt(st)}</p>'); prev=pi
    if sl['n']==1: vid='<span class="vid pre">영상 재생 전</span>'
    elif sl['n']==2: vid='<span class="vid">▶ 영상 재생 시작 · '+html.escape(sl['vid'])+'</span>'
    else: vid='<span class="vid">▶ 영상 '+html.escape(sl['vid'])+'</span>'
    stop=''
    if c['last'] and sl['stop']:
        stop='<div class="stop">⏸ 영상 정지 후 보충 가능 — '+html.escape(sl['stop'])+'</div>'
    cont=f' <em>({c["i"]}/{c["k"]})</em>' if c['k']>1 else ''
    return f'''<section class="card" data-i="{idx}">
<header><span class="no">슬라이드 {sl['n']}</span><span class="tt">{html.escape(sl['title'])}{cont}</span>{vid}</header>
<div class="txt">{''.join(out)}</div>
{stop}
<footer><span>기관장 말씀자료 작성 도구 사용 안내 · 발표자 큐카드</span><span>{idx+1} / {N}</span></footer>
</section>'''
cards_html='\n'.join(card_html(i,c) for i,c in enumerate(cards))
CSS=open(os.path.join(HERE,'cue.css'),encoding='utf-8').read()
JS=open(os.path.join(HERE,'cue.js'),encoding='utf-8').read()
doc=f'''<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>기관장 말씀자료 작성 도구 사용 안내 — 발표자 큐카드(A4 가로)</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>{CSS}</style></head><body>
<div id="bar"><b>큐카드</b><button id="prev">◀ 이전</button><span id="pos"></span><button id="next">다음 ▶</button><span class="sp"></span>
<button id="fm">글자 −</button><span id="fs"></span><button id="fp">글자 +</button><button id="all">전체 보기</button><button id="pr">인쇄 / PDF</button><span class="hint">← → 이동 · +/− 글자 크기 · 인쇄 시 A4 가로</span></div>
<main id="deck">
{cards_html}
</main>
<script>{JS}</script></body></html>'''
open(OUT,'w',encoding='utf-8').write(doc)
print(N,'cards',[ (c['sl']['n'],c['i'],c['k']) for c in cards])
