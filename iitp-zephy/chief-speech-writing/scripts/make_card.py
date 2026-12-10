# -*- coding: utf-8 -*-
"""10-2 말씀자료 큐카드 hwpx 를 만든다. 시간은 목표가 아니라 **이 원고의 실제 발화시간**.

사용:
  python3 scripts/make_card.py 원고.txt -o 큐카드.hwpx \
      --event "2027 AI·ICT 기술전망 컨퍼런스" --type "개회사" \
      --speaker "정보통신기획평가원장 ○○○" --when "2026. 12. 2.(수) 14:00" \
      --place "서울 코엑스 3층" --team "정책기획팀"
"""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hwpxlib as H


def mmss(sec):
    sec = int(round(sec))
    return "%02d:%02d" % (sec // 60, sec % 60), "%d분 %02d초" % (sec // 60, sec % 60)


def build(text, event, tname, speaker, when, place, team):
    P = H.load("card")
    n = len(re.sub(r"\s", "", text))
    total = int(round(n / 280 * 60))
    mm, hh = mmss(total)

    lines = []
    for para in re.split(r"\n\s*\n", text):
        for x in para.split("\n"):
            if x.strip():
                lines.append(x.strip())

    out = P["section"]
    out = out.replace("__EVENT__", H.esc(event))
    out = out.replace("__TYPE__", H.esc(tname))
    out = out.replace("__SPEAKER__", H.esc(speaker))
    out = out.replace("__WHEN__", H.esc(when or "0000. 0. 0.(○)"))
    out = out.replace("__TYPETIME__", H.esc((tname or "") + " 00:00~" + mm))
    out = out.replace("__DUR__", H.esc("(" + hh + ")"))
    out = out.replace("__WHERE__", H.esc(place or "장소 확인 필요"))
    out = out.replace("__TEAM__", H.esc(team))
    out = out.replace(P["__BODY__"], "".join(H.fill(P["__BODY__"], L) for L in lines))
    left = re.findall(r"__[A-Z0-9]+__", out)
    if left:
        raise SystemExit("자리표시가 남았다: %s" % left)
    return P, out, hh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--event", default="기관장 말씀자료")
    ap.add_argument("--type", dest="tname", default="")
    ap.add_argument("--speaker", default="")
    ap.add_argument("--when", default="")
    ap.add_argument("--place", default="")
    ap.add_argument("--team", default="")
    a = ap.parse_args()
    text = open(a.text, encoding="utf-8").read()
    P, sec, hh = build(text, a.event, a.tname, a.speaker, a.when, a.place, a.team)
    H.save(P, sec, a.out)
    print("만들었다: %s (실제 발화 %s)" % (a.out, hh))


if __name__ == "__main__":
    main()
