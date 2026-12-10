# -*- coding: utf-8 -*-
"""10-1 표준 보고양식 hwpx 를 만든다.

사용:
  python3 scripts/make_report.py 원고.txt -o 결과.hwpx \
      --event "2027 AI·ICT 기술전망 컨퍼런스" --type "개회사" \
      --org "정보통신기획평가원" --name "○○○" [--date 2026.12.2]
"""
import argparse, datetime, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hwpxlib as H


def tail_note(text, stamp):
    ns = len(re.sub(r"\s", "", text))
    return [
        "* 이 문서는 기관장 말씀자료 통합 작성 스킬 기준본 v1.1s 로 작성되었습니다.",
        "* 생성 %s · 공백 제외 %s자 · 약 %.1f분(280자/분 기준)" % (stamp, format(ns, ","), ns / 280),
        "* 기준본이 개정되면 이 문서의 판정도 달라질 수 있습니다. 발화 전 최신 판을 확인하십시오.",
    ]


def build(text, event, tname, org, name, date_tag):
    P = H.load("report")
    who = ((org + " ") if org else "") + (name or "성명 ○○○(확인 필요)")
    out = P["__TITLE__"].replace("__TITLE__", H.esc(event + (" " + tname if tname else "")))
    out += P["__SUB__"].replace("__SUB__", H.esc("(" + date_tag + ", " + who + ")"))
    for line in text.split("\n"):
        L = line.strip()
        if not L:
            continue
        if L.startswith("【"):
            out += H.fill(P["__H1__"], "□ " + re.sub(r"^【(\d+)】\s*", r"\1. ", L).strip())
            continue
        if re.match(r"^[○·•]\s", L):
            out += H.fill(P["__BODY__"], "○ " + re.sub(r"^[○·•]\s+", "", L))
            continue
        if L[0] in "※*":
            out += H.fill(P["__NOTE__"], "* " + re.sub(r"^[※*]\s*", "", L))
            continue
        if L.startswith("- "):
            out += H.fill(P["__DASH__"], L)
            continue
        out += H.fill(P["__BODY__"], L)
    for n in tail_note(text, datetime.datetime.now().strftime("%Y. %m. %d. %H:%M")):
        out += H.fill(P["__NOTE__"], n)
    return P, P["head"] + out + "</hs:sec>"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--event", default="기관장 말씀자료")
    ap.add_argument("--type", dest="tname", default="")
    ap.add_argument("--org", default="")
    ap.add_argument("--name", default="")
    ap.add_argument("--date", dest="date_tag", default="")
    a = ap.parse_args()
    text = open(a.text, encoding="utf-8").read()
    d = a.date_tag or datetime.date.today().strftime("'%y.%m.%d")
    P, sec = build(text, a.event, a.tname, a.org, a.name, d)
    H.save(P, sec, a.out)
    ns = len(re.sub(r"\s", "", text))
    print("만들었다: %s (%s자 공백제외 · 약 %.1f분 · %d문단)"
          % (a.out, format(ns, ","), ns / 280,
             len([p for p in text.split("\n\n") if p.strip()])))


if __name__ == "__main__":
    main()
