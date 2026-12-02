# -*- coding: utf-8 -*-
"""按模版样式集重排 Word 文档（通用版）。

三个子命令：

  dump   只看分类结果，不写文件（先跑这个，确认角色判定对不对）
  apply  执行重排，写出新 docx（源文件不动）
  verify 机器核验产物：样式来源、非法 pStyle、残留直接格式、图表数量、XML 可解析

示例：
  python retypeset.py dump   --input 论文.docx
  python retypeset.py apply  --template style-template.docx --input 论文.docx \
                             --output 论文_模版样式版.docx --rules rules.json
  python retypeset.py verify --template style-template.docx --input 论文.docx \
                             --output 论文_模版样式版.docx

rules.json 里 roles 是按顺序匹配的规则列表，命中即停，见 references/rules.json 示例。
"""
import argparse
import copy
import json
import os
import re
import sys
import zipfile

from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'

q = lambda t: '{%s}%s' % (W, t)
NSMAP = {'w': W}
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'

# run 里必须清掉的直接字符格式（vertAlign 上下标保留）
STRIP_RPR = ['rFonts', 'b', 'bCs', 'color', 'sz', 'szCs', 'i', 'iCs', 'kern', 'spacing']

TABLE_GRID = '''<w:style xmlns:w="%(w)s" w:type="table" w:styleId="TableGrid">
  <w:name w:val="Table Grid"/>
  <w:basedOn w:val="%(base)s"/>
  <w:uiPriority w:val="59"/>
  <w:qFormat/>
  <w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>
  <w:tblPr>
    <w:tblInd w:w="0" w:type="dxa"/>
    <w:tblBorders>
      <w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      <w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      <w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      <w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      <w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/>
      <w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/>
    </w:tblBorders>
    <w:tblCellMar>
      <w:top w:w="0" w:type="dxa"/>
      <w:left w:w="108" w:type="dxa"/>
      <w:bottom w:w="0" w:type="dxa"/>
      <w:right w:w="108" w:type="dxa"/>
    </w:tblCellMar>
  </w:tblPr>
</w:style>'''

DEFAULT_RULES = {
    'table_style': 'Table Grid',
    'table_grid_based_on': None,      # None => 取模版里 Normal Table 的 styleId
    'table_font_half_points': '18',   # 9pt；None 则不动字号
    'table_header_bold': True,
    'table_cell_jc': 'left',          # None 则不动
    'drop_empty_paragraphs': True,
    'strip_runs': STRIP_RPR,
    'default': {'style': None, 'center': False, 'no_indent': False, 'keep_next': False},
    'roles': [],
}

# 不带 rules.json 时用的通用中文论文判定（可按需改）
BUILTIN_ROLES = [
    {'role': 'title', 'index': 0, 'style': 'Title', 'no_indent': True},
    {'role': 'figure', 'drawing_only': True, 'center': True, 'no_indent': True, 'keep_next': True},
    {'role': 'h1', 'text_equals': ['摘要', '参考文献', '目录', '致谢', '附录'], 'style': 'heading 1'},
    {'role': 'h2', 'regex': r'^\d+\.\d+\s*\S', 'max_len': 40, 'style': 'heading 2'},
    {'role': 'h1', 'regex': r'^\d+\s+\S', 'max_len': 40, 'style': 'heading 1'},
    {'role': 'caption', 'regex': r'^图\s?\d+([.\-－—]\d+)?\s', 'style': 'caption',
     'center': True, 'no_indent': True},
    {'role': 'tablecaption', 'regex': r'^表\s?\d+([.\-－—]\d+)?\s', 'style': 'caption',
     'center': True, 'no_indent': True, 'keep_next': True},
    {'role': 'ref', 'regex': r'^\[\d+\]', 'style': '参考文献'},
]


# --------------------------------------------------------------------- helpers
def text_of(p):
    return ''.join(t.text or '' for t in p.iter(q('t'))).strip()


def has_drawing(p):
    return p.find('.//' + q('drawing')) is not None


def load_rules(path):
    rules = copy.deepcopy(DEFAULT_RULES)
    rules['roles'] = copy.deepcopy(BUILTIN_ROLES)
    if path:
        with open(path, encoding='utf-8') as f:
            user = json.load(f)
        if 'roles' in user:                       # 用户给了 roles 就整套替换
            rules['roles'] = user.pop('roles')
        rules.update(user)
    return rules


def match(rule, p, idx, txt):
    if 'index' in rule and idx != rule['index']:
        return False
    if 'text_equals' in rule and txt not in rule['text_equals']:
        return False
    if 'drawing_only' in rule and has_drawing(p) != rule['drawing_only']:
        return False
    if rule.get('drawing_only') and txt:
        return False
    if 'empty' in rule and (not txt) != rule['empty']:
        return False
    if 'regex' in rule and not re.match(rule['regex'], txt):
        return False
    if 'max_len' in rule and len(txt) > rule['max_len']:
        return False
    return True


def classify(p, idx, rules):
    txt = text_of(p)
    for rule in rules['roles']:
        if match(rule, p, idx, txt):
            return rule
    if not txt and not has_drawing(p) and rules['drop_empty_paragraphs']:
        return {'role': 'empty'}
    return dict(rules['default'], role='body')


# --------------------------------------------------------------------- mutate
def clean_runs(p, strip):
    for rpr in list(p.iter(q('rPr'))):
        for child in list(rpr):
            if etree.QName(child).localname in strip:
                rpr.remove(child)
    # rPr 空了就删掉，减少噪声
    for rpr in list(p.iter(q('rPr'))):
        if len(rpr) == 0:
            rpr.getparent().remove(rpr)


def new_ppr(p, style=None, center=False, no_indent=False, keep_next=False):
    old = p.find(q('pPr'))
    if old is not None:
        p.remove(old)
    if not (style or center or no_indent or keep_next):
        return
    ppr = etree.Element(q('pPr'), nsmap=NSMAP)
    if style:
        etree.SubElement(ppr, q('pStyle')).set(q('val'), style)
    if keep_next:
        etree.SubElement(ppr, q('keepNext'))
    if no_indent:
        etree.SubElement(ppr, q('ind')).set(q('firstLine'), '0')
    if center:
        etree.SubElement(ppr, q('jc')).set(q('val'), 'center')
    p.insert(0, ppr)


def format_tables(root, rules):
    n = 0
    for tbl in root.iter(q('tbl')):
        n += 1
        for ri, tr in enumerate(tbl.findall(q('tr'))):
            for tc in tr.findall(q('tc')):
                for p in tc.findall(q('p')):
                    ppr = p.find(q('pPr'))
                    if rules['table_cell_jc']:
                        if ppr is None:
                            ppr = etree.Element(q('pPr'), nsmap=NSMAP)
                            p.insert(0, ppr)
                        for jc in ppr.findall(q('jc')):
                            ppr.remove(jc)
                        etree.SubElement(ppr, q('jc')).set(q('val'), rules['table_cell_jc'])
                    for r in p.findall(q('r')):
                        old = r.find(q('rPr'))
                        new = etree.Element(q('rPr'))
                        va = old.find(q('vertAlign')) if old is not None else None
                        if ri == 0 and rules['table_header_bold']:
                            etree.SubElement(new, q('b'))
                        if va is not None:
                            new.append(copy.deepcopy(va))
                        if rules['table_font_half_points']:
                            sz = etree.Element(q('sz'))
                            sz.set(q('val'), rules['table_font_half_points'])
                            if va is not None:
                                va.addprevious(sz)
                            else:
                                new.append(sz)
                        if len(new) == 0:
                            if old is not None:
                                r.remove(old)
                            continue
                        if old is not None:
                            r.replace(old, new)
                        else:
                            r.insert(0, new)
    return n


# --------------------------------------------------------------------- styles
def _norm(s):
    return re.sub(r'\s+', ' ', s or '').strip().casefold()


def style_index(styles_root):
    """返回 (by_id, by_name)；样式 id 是任意的，规则里写样式名更稳。"""
    by_id, by_name = {}, {}
    for st in styles_root.findall(q('style')):
        sid = st.get(q('styleId'))
        by_id[sid] = sid
        nm = st.find(q('name'))
        if nm is not None:
            by_name[_norm(nm.get(q('val')))] = sid
    return by_id, by_name


def resolve_style(ref, by_id, by_name, extra=()):
    """把规则里的 'Title' / 'heading 2' / '参考文献' / '2' 统一解析成 styleId。"""
    if ref in (None, '', 'Normal', 'normal'):
        return None
    if ref in by_id or ref in extra:
        return ref
    sid = by_name.get(_norm(ref))
    if sid:
        return sid
    names = ', '.join('%s(%s)' % (k, v) for k, v in sorted(by_name.items()))
    sys.exit('样式 %r 解析不到。模版里的样式：%s' % (ref, names))


def template_normal_table_id(styles_root):
    for st in styles_root.findall(q('style')):
        if st.get(q('type')) == 'table':
            name = st.find(q('name'))
            if name is not None and name.get(q('val')) in ('Normal Table', 'Table Normal'):
                return st.get(q('styleId'))
    for st in styles_root.findall(q('style')):
        if st.get(q('type')) == 'table':
            return st.get(q('styleId'))
    return '1'


def build_styles(tpl_zip, rules):
    """返回 (styles_bytes, styles_root, extra_style_ids)"""
    raw = tpl_zip.read('word/styles.xml')
    root = etree.fromstring(raw)
    tpl_ids = {st.get(q('styleId')) for st in root.findall(q('style'))}
    extra = set()
    tname = rules.get('table_style')
    names = {_norm(st.find(q('name')).get(q('val')) if st.find(q('name')) is not None else '')
             for st in root.findall(q('style'))}
    names |= {_norm(k).replace(' ', '') for k in names}
    if tname and _norm(tname) not in names and 'TableGrid' not in tpl_ids:
        base = rules.get('table_grid_based_on') or template_normal_table_id(root)
        root.append(etree.fromstring(
            (TABLE_GRID % {'w': W, 'base': base}).encode('utf-8')))
        extra.add('TableGrid')
        return (etree.tostring(root, xml_declaration=True, encoding='UTF-8',
                               standalone=True), root, extra, tpl_ids)
    return raw, root, extra, tpl_ids


# --------------------------------------------------------------------- package
def repack(src_zip, out_path, doc_xml, styles_xml):
    names = src_zip.namelist()
    data = {n: src_zip.read(n) for n in names}
    data['word/document.xml'] = doc_xml
    data['word/styles.xml'] = styles_xml
    data.pop('word/stylesWithEffects.xml', None)

    if 'word/_rels/document.xml.rels' in data:
        rels = etree.fromstring(data['word/_rels/document.xml.rels'])
        for rel in list(rels):
            if rel.get('Target') == 'stylesWithEffects.xml':
                rels.remove(rel)
        data['word/_rels/document.xml.rels'] = etree.tostring(
            rels, xml_declaration=True, encoding='UTF-8', standalone=True)

    if '[Content_Types].xml' in data:
        ct = etree.fromstring(data['[Content_Types].xml'])
        for ov in list(ct):
            if ov.get('PartName') == '/word/stylesWithEffects.xml':
                ct.remove(ov)
        data['[Content_Types].xml'] = etree.tostring(
            ct, xml_declaration=True, encoding='UTF-8', standalone=True)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in names:
            if n in data:
                z.writestr(n, data[n])


def iter_body_paras(root):
    body = root.find(q('body'))
    idx = -1
    for child in list(body):
        if etree.QName(child).localname != 'p':
            continue
        idx += 1
        yield idx, child


# --------------------------------------------------------------------- commands
def cmd_dump(args):
    rules = load_rules(args.rules)
    with zipfile.ZipFile(args.input) as z:
        root = etree.fromstring(z.read('word/document.xml'))
    stats = {}
    print('%-5s %-14s %-8s %s' % ('#', 'role', 'style', 'text'))
    for idx, p in iter_body_paras(root):
        rule = classify(p, idx, rules)
        role = rule.get('role')
        stats[role] = stats.get(role, 0) + 1
        t = text_of(p)
        t = (t[:46] + '…') if len(t) > 47 else t
        print('%-5d %-14s %-8s %s' % (idx, role, rule.get('style') or '-',
                                      t or ('[图]' if has_drawing(p) else '[空]')))
    print('\n合计：', stats)


def cmd_apply(args):
    rules = load_rules(args.rules)
    src = zipfile.ZipFile(args.input)
    tpl = zipfile.ZipFile(args.template)

    styles_xml, styles_root, extra, tpl_ids = build_styles(tpl, rules)
    by_id, by_name = style_index(styles_root)

    root = etree.fromstring(src.read('word/document.xml'))
    body = root.find(q('body'))
    drop = []
    stats = {}
    for idx, p in iter_body_paras(root):
        rule = classify(p, idx, rules)
        role = rule.get('role')
        stats[role] = stats.get(role, 0) + 1
        if role == 'empty':
            drop.append(p)
            continue
        clean_runs(p, set(rules['strip_runs']))
        style = resolve_style(rule.get('style'), by_id, by_name, extra)
        new_ppr(p, style=style, center=bool(rule.get('center')),
                no_indent=bool(rule.get('no_indent')),
                keep_next=bool(rule.get('keep_next')))
    for p in drop:
        body.remove(p)

    ntbl = format_tables(root, rules)
    doc_xml = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    repack(src, args.output, doc_xml, styles_xml)

    print('段落角色：', stats)
    print('表格数：', ntbl)
    print('新增样式：', sorted(extra) or '无')
    print('写出：%s（%d bytes）' % (args.output, os.path.getsize(args.output)))


def cmd_verify(args):
    rules = load_rules(args.rules)
    tpl = zipfile.ZipFile(args.template)
    out = zipfile.ZipFile(args.output)
    ok = True

    def check(name, cond, detail=''):
        nonlocal ok
        print('%s %s%s' % ('[OK]  ' if cond else '[FAIL]', name, ('：' + detail) if detail else ''))
        ok = ok and bool(cond)

    # 1) 所有 XML 部件可解析
    bad = []
    for n in out.namelist():
        if n.endswith(('.xml', '.rels')):
            try:
                etree.fromstring(out.read(n))
            except Exception as e:
                bad.append('%s (%s)' % (n, e))
    check('全部 XML 部件可解析', not bad, '; '.join(bad))

    # 2) 样式来源
    tpl_root = etree.fromstring(tpl.read('word/styles.xml'))
    out_root = etree.fromstring(out.read('word/styles.xml'))
    tpl_ids = {st.get(q('styleId')) for st in tpl_root.findall(q('style'))}
    out_ids = {st.get(q('styleId')) for st in out_root.findall(q('style'))}
    missing = tpl_ids - out_ids
    added = out_ids - tpl_ids
    check('模版样式全部保留', not missing, ', '.join(sorted(missing)))
    check('样式 id 无重复', len(out_ids) == len(out_root.findall(q('style'))),
          '%d 个 style 元素 / %d 个不同 id' % (len(out_root.findall(q('style'))), len(out_ids)))
    check('仅新增约定样式', added <= {'TableGrid'}, ', '.join(sorted(added)) or '无新增')
    same = all(etree.tostring(a) == etree.tostring(b)
               for a, b in zip(tpl_root.findall(q('style')),
                               [x for x in out_root.findall(q('style'))
                                if x.get(q('styleId')) in tpl_ids]))
    check('模版样式逐个一致', same)
    d_tpl, d_out = tpl_root.find(q('docDefaults')), out_root.find(q('docDefaults'))
    check('docDefaults 一致',
          (d_tpl is None and d_out is None) or
          (d_tpl is not None and d_out is not None and
           etree.tostring(d_tpl) == etree.tostring(d_out)))

    # 3) pStyle 合法性 + 残留直接格式
    doc = etree.fromstring(out.read('word/document.xml'))

    def in_table(node):
        p = node.getparent()
        while p is not None:
            if etree.QName(p).localname == 'tbl':
                return True
            p = p.getparent()
        return False

    illegal, dirty, bad_cell = set(), 0, 0
    for p in doc.iter(q('p')):
        ppr = p.find(q('pPr'))
        st = ppr.find(q('pStyle')) if ppr is not None else None
        if st is not None and st.get(q('val')) not in out_ids:
            illegal.add(st.get(q('val')))
    for rpr in doc.iter(q('rPr')):
        kids = {etree.QName(c).localname for c in rpr}
        if in_table(rpr):
            if kids - {'b', 'sz', 'vertAlign'}:
                bad_cell += 1
        elif kids & set(STRIP_RPR):
            dirty += 1
    check('pStyle 全部合法', not illegal, ', '.join(sorted(illegal)))
    check('正文无残留直接字符格式', dirty == 0, '%d 处' % dirty if dirty else '')
    check('表格单元格仅字号/加粗/上下标', bad_cell == 0,
          '%d 处' % bad_cell if bad_cell else '')

    # 3.5) 规则 5 与 规则 4：缩进单位与一级/二级标题缩进一致性
    styles = {st.get(q('styleId')): st for st in out_root.findall(q('style'))}

    def eff_first_line(sid, seen=None):
        seen = seen or set()
        if not sid or sid in seen or sid not in styles:
            return None
        seen.add(sid)
        st = styles[sid]
        ppr = st.find(q('pPr'))
        if ppr is not None:
            ind = ppr.find(q('ind'))
            if ind is not None and ind.get(q('firstLine')) is not None:
                return ind.get(q('firstLine'))
        bo = st.find(q('basedOn'))
        return eff_first_line(bo.get(q('val')) if bo is not None else None, seen)

    _, out_by_name = style_index(out_root)
    chars = sum(1 for e in doc.iter(q('ind'))
                if e.get(q('firstLineChars')) not in (None, '0'))
    check('正文段落未用字符单位首行缩进（firstLineChars）', chars == 0,
          '%d 处' % chars if chars else '')
    for e in out_root.iter(q('ind')):
        if e.get(q('hangingChars')) is not None or e.get(q('firstLineChars')) is not None:
            print('[INFO] 样式里仍有字符单位缩进：%s（Word 优先按字符解释，量值≈1~2 字，可接受）'
                  % {k.split('}')[1]: v for k, v in e.attrib.items()})

    h1, h2 = out_by_name.get('heading 1'), out_by_name.get('heading 2')
    if h1 and h2:
        v1, v2 = eff_first_line(h1), eff_first_line(h2)
        check('一级/二级标题首行缩进一致', v1 == v2, 'heading1=%s heading2=%s' % (v1, v2))
        for sid, v in ((h1, v1), (h2, v2)):
            bad = [p for p in doc.iter(q('p'))
                   if (p.find(q('pPr')) is not None
                       and p.find(q('pPr')).find(q('pStyle')) is not None
                       and p.find(q('pPr')).find(q('pStyle')).get(q('val')) == sid
                       and p.find(q('pPr')).find(q('ind')) is not None
                       and p.find(q('pPr')).find(q('ind')).get(q('firstLine')) not in (None, v))]
            check('标题段落未覆盖样式缩进（id=%s）' % sid, not bad, '%d 段' % len(bad) if bad else '')

    # 4) 结构性对比（图表数量、空段落）
    if args.input:
        src = zipfile.ZipFile(args.input)
        sdoc = etree.fromstring(src.read('word/document.xml'))
        for tag in ('tbl', 'drawing', 'pict'):
            a = len(list(sdoc.iter(q(tag))))
            b = len(list(doc.iter(q(tag))))
            check('%s 数量不变' % tag, a == b, '源 %d / 产物 %d' % (a, b))
        check('stylesWithEffects 已移除', 'word/stylesWithEffects.xml' not in out.namelist())

    print()
    print('结论：' + ('全部通过' if ok else '存在未通过项，需处理'))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description='按模版样式集重排 docx')
    sub = ap.add_subparsers(dest='cmd', required=True)

    d = sub.add_parser('dump', help='只看段落分类，不写文件')
    d.add_argument('--input', required=True)
    d.add_argument('--rules')
    d.set_defaults(func=cmd_dump)

    a = sub.add_parser('apply', help='执行重排')
    a.add_argument('--template', required=True)
    a.add_argument('--input', required=True)
    a.add_argument('--output', required=True)
    a.add_argument('--rules')
    a.set_defaults(func=cmd_apply)

    v = sub.add_parser('verify', help='核验产物')
    v.add_argument('--template', required=True)
    v.add_argument('--output', required=True)
    v.add_argument('--input')
    v.add_argument('--rules')
    v.set_defaults(func=cmd_verify)

    args = ap.parse_args()
    sys.exit(args.func(args) or 0)


if __name__ == '__main__':
    main()
