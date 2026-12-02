#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""清掉 .docx/.pptx 里的作者、公司、WPS 私有属性等元数据。

开源包不能带任何个人痕迹。处理三个部件：

- ``docProps/core.xml``：``dc:creator``、``cp:lastModifiedBy``、``cp:revision`` → 中性值
- ``docProps/app.xml``：``Company``、``Template``、``TotalTime``、``Manager`` → 中性值
- ``docProps/custom.xml``：整条删掉带本机身份的私有属性
  （WPS 的 ``KSOTemplateDocerSaveRecord`` 里是 base64 的 ``userId`` + ``hdid``，
  ``ICV`` 是 WPS 内部校验码，``ZOTERO_PREF_*`` 里带 Zotero 编辑会话 id）

用法：
    python tools/scrub_docx_meta.py <目录>            # 递归清洗
    python tools/scrub_docx_meta.py --check <目录>    # 只查不改，命中身份字段退出码 1
"""
from __future__ import annotations

import base64
import os
import re
import shutil
import sys
import zipfile

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

CORE_FIELDS = {
    "dc:creator": "paper-deck-pipeline",
    "cp:lastModifiedBy": "paper-deck-pipeline",
    "cp:revision": "1",
}
APP_FIELDS = {
    "Company": "",
    "Template": "",
    "TotalTime": "0",
    "Manager": "",
    "HyperlinksChanged": "false",
}
# custom.xml 里整条删掉的私有属性（ZOTERO_PREF 会被拆成 _1/_2/_3 多段，一并删，不留残片）
CUSTOM_DROP_RE = re.compile(r"^(?:KSOTemplateDocerSaveRecord|ICV|ZOTERO_PREF_\d+)$")
# custom.xml 里保留的无害属性（WPS 版本号之类）
CUSTOM_KEEP = ("KSOProductBuildVer",)
# 身份字段：出现即判失败
IDENTITY_KEYS = ("userId", "hdid")


def scrub_xml(xml: str, mapping: dict) -> str:
    for tag, val in mapping.items():
        # 自闭合标签先展开，避免正则漏掉 <x/>
        xml = re.sub(r"<%s\s*/>" % re.escape(tag),
                     "<%s>%s</%s>" % (tag, val, tag), xml)
        xml = re.sub(r"<%s>.*?</%s>" % (re.escape(tag), re.escape(tag)),
                     "<%s>%s</%s>" % (tag, val, tag), xml, flags=re.S)
    return xml


def scrub_custom_xml(xml: str) -> str:
    """删掉 custom.xml 里带本机身份的 <property>，其余原样保留。"""
    out, pos = [], 0
    for m in re.finditer(r"<property\b[^>]*>", xml):
        out.append(xml[pos:m.start()])
        head = m.group(0)
        name = re.search(r'\bname="([^"]+)"', head)
        if head.rstrip().endswith("/>"):
            end = m.end()
        else:
            j = xml.find("</property>", m.end())
            end = (j + len("</property>")) if j != -1 else m.end()
        block = xml[m.start():end]
        if not (name and CUSTOM_DROP_RE.match(name.group(1))):
            out.append(block)
        pos = end
    out.append(xml[pos:])
    return "".join(out)


def find_identity(path: str) -> list:
    """检查一个 Office 文件里是否还留着 userId / hdid / Zotero 会话 id。"""
    hits = []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.startswith("docProps/") and not name.endswith(".xml"):
                continue
            txt = z.read(name).decode("utf-8", errors="ignore")
            if '"ZOTERO_PREF' in txt or "ZOTERO_PREF_" in txt:
                if "session id" in txt or "session id=&quot;" in txt:
                    hits.append((name, "ZOTERO_PREF 会话 id"))
            for key in IDENTITY_KEYS:
                if '"%s"' % key in txt or "%s=&quot;" % key in txt:
                    hits.append((name, key))
            # WPS 把 JSON 塞进 base64，解出来再查一次
            for b64 in re.findall(r"[A-Za-z0-9+/]{24,}={0,2}", txt):
                try:
                    raw = base64.b64decode(b64 + "=" * (-len(b64) % 4)).decode("utf-8", "ignore")
                except Exception:
                    continue
                if re.search(r'"(userId|hdid)"\s*:', raw):
                    hits.append((name, "base64 里的 userId/hdid"))
    return hits


def scrub_one(path: str) -> list:
    changed = []
    with zipfile.ZipFile(path) as z:
        items = z.infolist()
        blobs = {i.filename: z.read(i.filename) for i in items}

    for name in list(blobs):
        if name == "docProps/core.xml":
            txt = blobs[name].decode("utf-8", errors="ignore")
            new = scrub_xml(txt, CORE_FIELDS)
        elif name == "docProps/app.xml":
            txt = blobs[name].decode("utf-8", errors="ignore")
            new = scrub_xml(txt, APP_FIELDS)
        elif name == "docProps/custom.xml":
            txt = blobs[name].decode("utf-8", errors="ignore")
            new = scrub_custom_xml(txt)
        else:
            continue
        if new != txt:
            blobs[name] = new.encode("utf-8")
            changed.append(name)

    if not changed:
        return []

    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for i in items:
            zi = zipfile.ZipInfo(i.filename, date_time=i.date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = i.external_attr
            z.writestr(zi, blobs[i.filename])
    shutil.move(tmp, path)
    return changed


def iter_office(root: str):
    for r, ds, fs in os.walk(root):
        ds[:] = [d for d in ds if d not in (".git", "__pycache__")]
        for f in fs:
            p = os.path.join(r, f)
            if not f.lower().endswith((".docx", ".pptx", ".xlsx")):
                continue
            if not zipfile.is_zipfile(p):
                continue
            yield p


def main():
    args = [a for a in sys.argv[1:] if a != "--check"]
    check_only = "--check" in sys.argv[1:]
    root = os.path.abspath(args[0] if args else
                           os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

    if check_only:
        bad = 0
        for p in iter_office(root):
            hits = find_identity(p)
            if hits:
                bad += 1
                print("  ✗ %s  %s" % (os.path.relpath(p, root).replace("\\", "/"),
                                     ", ".join("%s(%s)" % (k, n) for n, k in hits)))
        print("私有属性检查：%s" % ("发现 %d 个文件带身份字段" % bad if bad else "全部干净"))
        return 1 if bad else 0

    n = 0
    for p in iter_office(root):
        try:
            ch = scrub_one(p)
        except Exception as e:
            print("  ! %s 失败：%s" % (os.path.relpath(p, root), e))
            continue
        if ch:
            n += 1
            print("  ✔ %s  已清 %s" % (os.path.relpath(p, root).replace("\\", "/"), ", ".join(ch)))
    print("共清理 %d 个文件" % n)

    left = [p for p in iter_office(root) if find_identity(p)]
    if left:
        for p in left:
            print("  ✗ 仍有身份字段：%s" % os.path.relpath(p, root).replace("\\", "/"))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
