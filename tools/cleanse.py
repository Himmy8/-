#!/usr/bin/env python3
"""Optional rival-family pass. No automatic fallback to paid APIs."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MARKER='<<<SLOPMONSTER-NOTES>>>'

def split_reply(raw):
    lines=raw.splitlines()
    if lines.count(MARKER)!=1:
        raise ValueError('Ожидался один маркер заметок; результат не принят.')
    i=lines.index(MARKER)
    body='\n'.join(lines[:i]).strip('\n')
    if not body.strip(): raise ValueError('Пустой ответ редактора.')
    return body,'\n'.join(lines[i+1:]).strip()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',nargs='?',default='-')
    p.add_argument('--writer',choices=['gpt','claude','gemini'],default=os.getenv('DESLOP_WRITER','gpt'))
    p.add_argument('--timeout',type=int,default=180)
    a=p.parse_args(argv)
    if a.timeout<=0: p.error('тайм-аут должен быть положительным')
    if a.writer not in ('gpt','claude','gemini'): p.error('неизвестное семейство модели')
    try: draft=sys.stdin.read() if a.file=='-' else Path(a.file).read_text(encoding='utf-8-sig')
    except (OSError,UnicodeError) as e: print(e,file=sys.stderr); return 66
    if not draft.strip(): print('Пустой черновик.',file=sys.stderr); return 66
    prompt=(Path(__file__).resolve().parents[1]/'prompts/cleanse.txt').read_text(encoding='utf-8')+'\n'+draft
    model='claude' if a.writer=='gpt' else 'codex'
    executable=shutil.which(model)
    if not executable: print(f'Не найден {model}. Независимый проход не выполнен.',file=sys.stderr); return 127
    try:
        with tempfile.TemporaryDirectory(prefix='anti-iishnik-') as td:
            out=Path(td)/'reply.txt'
            if model=='codex':
                cmd=[executable,'exec','--skip-git-repo-check','--sandbox','read-only','--output-last-message',str(out),'-']
            else:
                cmd=[executable,'-p','--tools','','--output-format','text']
            r=subprocess.run(cmd,input=prompt,text=True,encoding='utf-8',capture_output=True,timeout=a.timeout,cwd=td)
            if r.returncode:
                print(f'Редактор завершился с кодом {r.returncode}.',file=sys.stderr); return 70
            if model=='codex' and not out.is_file():
                print('Codex не создал итоговый файл.',file=sys.stderr); return 65
            body,notes=split_reply(out.read_text(encoding='utf-8') if model=='codex' else r.stdout)
    except subprocess.TimeoutExpired: print('Тайм-аут редактора.',file=sys.stderr); return 124
    except (OSError,UnicodeError,ValueError) as e: print(e,file=sys.stderr); return 65
    print(body)
    if notes: print(notes,file=sys.stderr)
    return 0

if __name__=='__main__': sys.exit(main())
