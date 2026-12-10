# -*- coding: utf-8 -*-
"""원고 판정 — 기준본 v1.1s 1.4(분량)·7(금칙)·5(문장)을 그대로 계산한다.

사용:
  python3 scripts/check.py 원고.txt --minutes 5
  python3 scripts/check.py 원고.txt --minutes 5 --kind interview
  python3 scripts/check.py 원고.txt --minutes 30          # 개회식 전체 시간 → 판정 보류
  python3 scripts/check.py 원고.txt --minutes 5 --cant-cut "호명 12명, 6줄"
  python3 scripts/check.py 원고.txt --minutes 5 --json
"""
import argparse, json, re, sys

CPM = 280          # 기준 환산값 (공백 제외)
LOW, HIGH = 0.80, 1.00

# 기준본 7장 금칙·상투 표현 (G-01~G-15)
BANNED = [
    ("A", "delivery-review", "도입·예우", ["바쁘신 가운데", "귀한 시간을 내어", "자리를 빛내주신", "내외 귀빈 여러분"]),
    ("B", "risk-review", "권한 밖 약속", ["약속드립니다", "전폭적으로 지원하겠습니다", "반드시 추진하겠습니다",
                                    "차질 없이 시행하겠습니다", "확대하겠습니다", "보장하겠습니다"]),
    ("C", "message-design", "시의성 대체재", ["인류 역사상 가장 빠른", "기술의 변곡점", "AI 대전환", "패러다임 전환"]),
    ("D", "risk-review", "최상급", ["세계 최초", "세계 최고", "유일", "가장 빠른"]),
]


def ns(t):
    return len(re.sub(r"\s", "", t))


def mmss(sec):
    sec = int(round(sec))
    return "%d분 %02d초" % (sec // 60, sec % 60)


def paras_of(t):
    return [p.strip() for p in re.split(r"\n\s*\n", t) if p.strip()]


def sentences_of(t):
    return [s.strip() for s in re.split(r"[.!?。？！\n]+", t) if s.strip()]


def run(text, minutes=None, kind="speech", cant_cut=None):
    n = ns(text)
    out = {"chars": n, "chars_with_space": len(text),
           "estimate": {"300": round(n / 300 * 60), "280": round(n / 280 * 60), "260": round(n / 260 * 60)},
           "kind": kind, "minutes": minutes, "verdict": None, "reasons": [], "warnings": []}

    # ── 분량 판정 (1.4) ──────────────────────────────
    if kind == "interview":
        out["verdict"] = "① 인터뷰 — 분량 판정 없음"
        out["reasons"].append("인터뷰 답변에는 분량 판정을 적용하지 않는다(기준본 1.4 예외). 세 열은 참고값.")
    elif minutes is None:
        out["verdict"] = "⑤ 판정 생략"
        out["reasons"].append("목표 발표시간이 지정되지 않았다. humanizer 권장 길이로 대신 판정하지 않는다(1.4 ⑤).")
    elif minutes >= 15:
        out["verdict"] = "⑤ 판정 생략"
        out["warnings"].append("입력한 %g분은 개회식 전체 시간일 수 있다. 개회사 목표로 바꿔 읽지 않고 보류한다(1.4 ⑤)."
                               % minutes)
    else:
        target = minutes * CPM
        low, ratio = target * LOW, n / (minutes * CPM) * 100
        out.update({"target_chars": round(target), "low": round(low), "ratio": round(ratio, 1)})
        if ratio > 100:
            over = round(n - target)
            if cant_cut:
                out["verdict"] = "③ 통과 + 확인 필요"
                out["reasons"].append("상한을 %s자 넘었다. 축약 불가 사유: %s" % (format(over, ","), cant_cut))
            else:
                out["verdict"] = "② 보완 (되돌이)"
                out["reasons"].append("상한을 %s자 넘었다. 우선순위가 낮은 문장부터 줄이고 다시 재라." % format(over, ","))
        elif ratio >= 80:
            out["verdict"] = "① 충족 → 통과"
            out["reasons"].append("목표의 %.1f%% — 80~100%% 구간 안에 있다." % ratio)
        else:
            out["verdict"] = "④ 미달 → 확인 필요"
            out["reasons"].append("하한에 %s자 모자란다. 채울 사실이 있는지 확인한다. 지어내지 않는다."
                                  % format(round(low - n), ","))

    # ── 문장 길이 ────────────────────────────────────
    ss = sentences_of(text)
    lens = [ns(s) for s in ss]
    hard, soft = (50, 40) if kind == "interview" else (60, 50)
    out["sentences"] = {
        "count": len(ss), "avg": round(sum(lens) / len(lens), 1) if lens else 0,
        "max": max(lens) if lens else 0, "hard": hard, "soft": soft,
        "over_hard": [{"n": ns(s), "s": s} for s in ss if ns(s) > hard],
        "over_soft": [{"n": ns(s), "s": s} for s in ss if soft < ns(s) <= hard],
    }

    # ── 금칙 표현 (7장) ───────────────────────────────
    hits = []
    for grade, place, group, words in BANNED:
        for w in words:
            c = text.count(w)
            if c:
                hits.append({"grade": grade, "place": place, "group": group, "word": w, "count": c})
    out["banned"] = hits

    # ── 문단 ─────────────────────────────────────────
    ps = paras_of(text)
    out["paragraphs"] = [{"no": i + 1, "chars": ns(p), "share": round(ns(p) / n * 100, 1) if n else 0,
                          "head": p.split("\n")[0][:40]} for i, p in enumerate(ps)]
    return out


def show(r):
    L = []
    L.append("글자수  %s자 (공백 제외) · 공백 포함 %s자"
             % (format(r["chars"], ","), format(r["chars_with_space"], ",")))
    e = r["estimate"]
    L.append("예상시간 300자/분 %s · 280자/분 %s · 260자/분 %s"
             % (mmss(e["300"]), mmss(e["280"]), mmss(e["260"])))
    L.append("판정     %s" % r["verdict"])
    for x in r["reasons"]:
        L.append("         · %s" % x)
    for w in r["warnings"]:
        L.append("         ! %s" % w)
    if r.get("ratio") is not None:
        L.append("         목표 %g분 %s자 · 하한 %s자 · 목표 대비 %.1f%%"
                 % (r["minutes"], format(r["target_chars"], ","), format(r["low"], ","), r["ratio"]))
    s = r["sentences"]
    L.append("")
    L.append("문장 %d개 · 평균 %.1f자 · 최장 %d자 (기준 %d자 권장 / %d자 초과는 분리 후보)"
             % (s["count"], s["avg"], s["max"], s["soft"], s["hard"]))
    for o in s["over_hard"]:
        L.append("   [%d자] %s" % (o["n"], o["s"][:80] + ("…" if len(o["s"]) > 80 else "")))
    if len(s["over_soft"]) and not s["over_hard"]:
        L.append("   권장 범위 밖 %d문장 (경고)" % len(s["over_soft"]))
    L.append("")
    if r["banned"]:
        L.append("금칙 표현 %d건" % sum(h["count"] for h in r["banned"]))
        for h in r["banned"]:
            L.append("   [%s등급·%s] %s ×%d" % (h["grade"], h["place"], h["word"], h["count"]))
    else:
        L.append("금칙 표현  없음 (G-01~G-15 전수 확인)")
    L.append("")
    L.append("문단 %d개" % len(r["paragraphs"]))
    for p in r["paragraphs"]:
        L.append("   %2d. %4s자  %5.1f%%  %s" % (p["no"], format(p["chars"], ","), p["share"], p["head"]))
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("--minutes", type=float, default=None)
    ap.add_argument("--kind", choices=["speech", "interview"], default="speech")
    ap.add_argument("--cant-cut", dest="cant_cut", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    text = open(a.text, encoding="utf-8").read()
    r = run(text, a.minutes, a.kind, a.cant_cut)
    print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else show(r))


if __name__ == "__main__":
    main()
