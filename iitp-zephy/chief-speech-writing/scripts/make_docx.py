# -*- coding: utf-8 -*-
"""10-1 양식의 서식(글꼴·크기·여백·줄간격)을 옮긴 docx 를 만든다.

⚠ 양식 원본(hwpx)을 복제한 것이 아니라 서식을 옮긴 **변환본**이다. 로고는 들어가지 않는다.
   기관 양식 그대로 내야 하는 문서는 make_report.py(hwpx)를 쓴다.

사용:
  python3 scripts/make_docx.py 원고.txt -o 원고.docx --event "..." --type "개회사" --org "..." --name "..."
"""
import argparse, datetime, os, re, zipfile, io

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def run(text, font, sz, bold=False):
    return ('<w:r><w:rPr><w:rFonts w:ascii="%s" w:eastAsia="%s" w:hAnsi="%s"/>%s'
            '<w:sz w:val="%d"/><w:szCs w:val="%d"/></w:rPr><w:t xml:space="preserve">%s</w:t></w:r>'
            % (font, font, font, "<w:b/>" if bold else "", sz, sz, esc(text)))


def para(text, font="휴먼명조", sz=30, bold=False, center=False, indent=None, line=384):
    return ('<w:p><w:pPr><w:spacing w:after="0" w:line="%d" w:lineRule="auto"/>%s%s</w:pPr>%s</w:p>'
            % (line,
               '<w:jc w:val="center"/>' if center else "",
               '<w:ind w:left="%d"/>' % indent if indent else "",
               run(text, font, sz, bold)))


def build(text, event, tname, org, name, date_tag):
    P = [para(event + (" " + tname if tname else ""), "HY헤드라인M", 40, True, True, None, 400),
         para("(" + date_tag + ", " + ((org + " ") if org else "") + (name or "성명 ○○○(확인 필요)"),
              "맑은 고딕", 24, False, True),
         para("", "휴먼명조", 30)]
    for line in text.split("\n"):
        L = line.strip()
        if not L:
            continue
        if L.startswith("【"):
            P.append(para("□ " + re.sub(r"^【(\d+)】\s*", r"\1. ", L).strip(), "HY헤드라인M", 30, True))
        elif re.match(r"^[○·•]\s", L):
            P.append(para("○ " + re.sub(r"^[○·•]\s+", "", L), "휴먼명조", 30, indent=1000))
        elif L[0] in "※*":
            P.append(para("* " + re.sub(r"^[※*]\s*", "", L), "맑은 고딕", 26))
        else:
            P.append(para(L, "휴먼명조", 30))
    n = len(re.sub(r"\s", "", text))
    for t in ["* 이 문서는 기관장 말씀자료 통합 작성 스킬 기준본 v1.1s 로 작성되었습니다.",
              "* 생성 %s · 공백 제외 %s자 · 약 %.1f분(280자/분 기준)"
              % (datetime.datetime.now().strftime("%Y. %m. %d. %H:%M"), format(n, ","), n / 280),
              "* 기준본이 개정되면 이 문서의 판정도 달라질 수 있습니다."]:
        P.append(para(t, "맑은 고딕", 26))

    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document %s><w:body>%s'
           '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
           '<w:pgMar w:top="567" w:right="1134" w:bottom="850" w:left="1134" w:header="850" w:footer="567" w:gutter="0"/>'
           '</w:sectPr></w:body></w:document>' % (W, "".join(P)))
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles %s>'
              '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="휴먼명조" w:eastAsia="휴먼명조" w:hAnsi="휴먼명조"/>'
              '<w:sz w:val="30"/><w:szCs w:val="30"/></w:rPr></w:rPrDefault>'
              '<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="384" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
              '</w:docDefaults></w:styles>' % W)
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
          '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>')
    drels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
             '</Relationships>')
    buf = io.BytesIO()
    z = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    for name_, data in (("[Content_Types].xml", ct), ("_rels/.rels", rels),
                        ("word/document.xml", doc), ("word/styles.xml", styles),
                        ("word/_rels/document.xml.rels", drels)):
        z.writestr(zipfile.ZipInfo(name_, date_time=(2026, 12, 2, 0, 0, 0)), data.encode("utf-8"))
    z.close()
    return buf.getvalue()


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
    open(a.out, "wb").write(build(text, a.event, a.tname, a.org, a.name, d))
    print("만들었다: %s" % a.out)


if __name__ == "__main__":
    main()
