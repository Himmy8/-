#!/usr/bin/env python3
"""Flag potential loss/addition of protected details. Does not verify meaning."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

RULES={
 'numbers':r'(?<!\w)\d+(?:[ \u00a0\u202f]\d{3})*(?:[.,:/–-]\d+)*(?:\s*%)?',
 'urls':r'https?://[^\s<>\])\"»]+',
 'markdown_links':r'(?<!!)\[[^\]\n]+\]\(([^)\n]+)\)',
 'code_fences':r'(?ms)^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n(.*?)(?:^[ \t]{0,3}\1[ \t]*$|\Z)',
 'inline_code':r'(?<!`)`[^`\n]+`(?!`)',
 'placeholders':r'\{\{[^{}\n]+\}\}|\$\{[^{}\n]+\}|\[(?:уточнить|нужн\w*|needs?)[^\]\n]*\]',
 'quotes':r'«[^»\n]+»|“[^”\n]+”',
 'math':r'\$\$.*?\$\$|(?<!\$)\$[^$\n]+\$(?!\$)',
}

def inventory(text,kind):
    out=Counter()
    for m in re.finditer(RULES[kind],text,re.S if kind in ('math','code_fences') else 0):
        item=m.group(1) if kind=='markdown_links' else m.group(0)
        if kind=='numbers': item=re.sub(r'\s+','',item)
        if kind=='urls': item=item.rstrip('.,;:!?')
        out[item]+=1
    return out

def compare(before,after):
    changes={}
    for k in RULES:
        b,a=inventory(before,k),inventory(after,k)
        if b!=a: changes[k]={'removed':dict(b-a),'added':dict(a-b)}
    return changes

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('before');p.add_argument('after');p.add_argument('--json',action='store_true'); a=p.parse_args(argv)
    try: b=Path(a.before).read_text(encoding='utf-8-sig'); c=Path(a.after).read_text(encoding='utf-8-sig')
    except (OSError,UnicodeError) as e: p.exit(2,str(e)+'\n')
    if not b.strip() or not c.strip(): p.exit(2,'Пустой входной текст.\n')
    changes=compare(b,c)
    if a.json: print(json.dumps({'changes':changes,'requires_review':bool(changes)},ensure_ascii=False))
    else:
        print('Проверьте различия:' if changes else 'Отслеживаемые детали совпадают; смысл требует отдельной проверки.')
        for k,v in changes.items(): print(k,json.dumps(v,ensure_ascii=False))
    return int(bool(changes))
if __name__=='__main__': sys.exit(main())
