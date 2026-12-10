# -*- coding: utf-8 -*-
"""10-1 보고양식·10-2 큐카드 hwpx 채우기 — 공통 부품.

양식 원본(assets/tpl_*.hwpx)을 열어 자리표시 문단(__TITLE__ 등)을 복제하고
첫 글자 자리에만 글을 넣는다. 서식(글꼴·크기·여백·줄간격)은 양식이 정한 그대로 남는다.
"""
import io, os, re, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")

_TAG = re.compile(r"</?hp:p[ >]")


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def split_paras(xml):
    """top-level 문단만 자른다 — 표 안의 중첩 <hp:p> 는 세어서 건너뛴다."""
    out, i = [], 0
    open_re = re.compile(r"<hp:p [^>]*>")
    while True:
        m = open_re.search(xml, i)
        if not m:
            return out
        start, depth, j = m.start(), 1, m.end()
        while depth > 0:
            n = _TAG.search(xml, j)
            if not n:
                raise ValueError("닫히지 않은 문단")
            if n.group(0).startswith("</"):
                depth -= 1
                j = xml.index(">", n.start()) + 1
            else:
                depth += 1
                j = n.start() + 5
        out.append(xml[start:j])
        i = j


def strip_lineseg(frag):
    return re.sub(r"<hp:linesegarray>[\s\S]*?</hp:linesegarray>", "", frag)


def text_of(frag):
    return "".join(re.findall(r"<hp:t>([^<]*)</hp:t>", frag))


def load(which):
    """which: 'report' | 'card' → {head, section, placeholders, zip}"""
    path = os.path.join(ASSETS, "tpl_%s.hwpx" % which)
    z = zipfile.ZipFile(path)
    sec = z.read("Contents/section0.xml").decode("utf-8")
    ps = split_paras(sec)
    pack = {"zip": z, "section": sec, "head": sec[: sec.find(ps[0])]}
    for p in ps:
        mk = re.search(r"__[A-Z0-9]+__", p)
        if mk and mk.group(0) not in pack:
            pack[mk.group(0)] = p
    return pack


def fill(proto, text):
    """서식 문단 하나를 복제해 첫 글자 자리에만 글을 넣는다."""
    state = {"first": True}

    def rep(_m):
        if state["first"]:
            state["first"] = False
            return "<hp:t>%s</hp:t>" % esc(text)
        return "<hp:t></hp:t>"

    return re.sub(r"<hp:t>[\s\S]*?</hp:t>", rep, proto)


def save(pack, new_section, out_path):
    """양식의 나머지 부품은 그대로 두고 section0 만 갈아 끼운다."""
    z = pack["zip"]
    buf = io.BytesIO()
    zo = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    for e in z.infolist():
        data = new_section.encode("utf-8") if e.filename == "Contents/section0.xml" else z.read(e.filename)
        zi = zipfile.ZipInfo(e.filename, date_time=(2026, 12, 2, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_STORED if e.filename == "mimetype" else zipfile.ZIP_DEFLATED
        zo.writestr(zi, data)
    zo.close()
    with open(out_path, "wb") as f:
        f.write(buf.getvalue())
    return out_path
