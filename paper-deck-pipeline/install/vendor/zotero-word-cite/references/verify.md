# 生成后的核查脚本

把下面存成 `verify_zotero_docx.py`，对生成的 docx 逐项核对。字段判据见 `SKILL.md` 的「交付前核查清单」。

```python
# -*- coding: utf-8 -*-
"""核查带 Zotero 域的 docx。用法: python verify_zotero_docx.py 论文.docx"""
import re
import sys

from docx import Document
from docx.oxml.ns import qn

path = sys.argv[1] if len(sys.argv) > 1 else "论文.docx"
doc = Document(path)

VA = {"subscript": "sub", "superscript": "sup"}


def texts_of(p):
    """把段落还原成文本，上下标标成 <sub>/<sup>，域结构标成 {begin}/{INSTR}/{end}。"""
    out = []
    for ch in p._element.iterchildren():
        if ch.tag.split("}")[-1] != "r":
            continue
        rPr = ch.find(qn("w:rPr"))
        va = None
        if rPr is not None:
            v = rPr.find(qn("w:vertAlign"))
            if v is not None:
                va = VA.get(v.get(qn("w:val")))
        instr = "".join(t.text or "" for t in ch.iter(qn("w:instrText")))
        fld = [f.get(qn("w:fldCharType")) for f in ch.iter(qn("w:fldChar"))]
        txt = "".join(t.text or "" for t in ch.iter(qn("w:t")))
        if instr:
            out.append("{INSTR}")
        if fld:
            out.append("{" + fld[0] + "}")
        if txt:
            out.append(f"<{va}>{txt}</{va}>" if va else txt)
    return "".join(out)


xml = doc.element.xml
n_cit = len(re.findall(r"ADDIN ZOTERO_ITEM CSL_CITATION", xml))
n_bib = len(re.findall(r"ADDIN ZOTERO_BIBL", xml))
b = xml.count('<w:fldChar w:fldCharType="begin"')
s = xml.count('<w:fldChar w:fldCharType="separate"')
e = xml.count('<w:fldChar w:fldCharType="end"')

print(f"CITATION 域 : {n_cit}")
print(f"BIBL 域     : {n_bib}  (应为 1)")
print(f"begin/sep/end: {b}/{s}/{e}  {'平衡' if b == s == e else '不平衡!'}")

sv = doc.settings.element.xml
print("docVars     :", re.findall(r"ZOTERO_PREF_\d", sv) or "缺失!")

ids = re.findall(r'\\?"id\\?":(\d+)', xml)
zero = ids.count("0")
print(f"条目 id     : 共 {len(ids)} 个，其中 0 有 {zero} 个" + ("（见 SKILL.md 症状 A）" if zero else ""))

body = "".join(texts_of(p) for p in doc.paragraphs)
for tb in doc.tables:
    for row in tb.rows:
        for c in row.cells:
            body += texts_of(c.paragraphs[0])

leftover = re.findall(r"\[\d{1,2},\s*[A-Z][a-z]+", body)
print("旧引注残留  :", len(leftover), leftover[:3] if leftover else "")

# 正文里非上标的 [数字]，通常是化合物编号，列出来人工确认
plain = re.findall(r"(?<!<sup>)\[\d+\](?!</sup>)", body)
print("非上标[数字]:", len(plain), "（化合物编号属正常，需与正文核对）")

print("\n参考文献：")
started = False
for p in doc.paragraphs:
    t = p.text.strip()
    if t == "参考文献":
        started = True
        continue
    if started and t:
        print("  ", t[:100])
```

## 判读

- `begin/separate/end` 不相等 → 域没闭合，Word 打开会弹「文档已损坏」，必须重新生成。
- 条目 `id` 大量为 0 → 见 `SKILL.md` 症状 A，Refresh 可能解析不到条目。
- `docVars` 缺失 → Zotero 认不出这是自己的文档，Refresh 会把引注当普通文本。
- 非上标 `[数字]` 出现多且集中在正文 → 可能把化合物编号误当引注，或反过来漏转。
