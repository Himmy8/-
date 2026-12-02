#!/usr/bin/env python3
"""Optional second editing pass through the Codex CLI."""
import argparse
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
    p.add_argument('--timeout',type=int,default=180)
    a=p.parse_args(argv)
    if a.timeout<=0: p.error('тайм-аут должен быть положительным')
    try: draft=sys.stdin.read() if a.file=='-' else Path(a.file).read_text(encoding='utf-8-sig')
    except (OSError,UnicodeError) as e: print(e,file=sys.stderr); return 66
    if not draft.strip(): print('Пустой черновик.',file=sys.stderr); return 66
    prompt=(Path(__file__).resolve().parents[1]/'prompts/cleanse.txt').read_text(encoding='utf-8')+'\n'+draft
    executable=shutil.which('codex')
    if not executable: print('Не найден Codex CLI. Повторный проход не выполнен.',file=sys.stderr); return 127
    try:
        with tempfile.TemporaryDirectory(prefix='anti-iishnik-') as td:
            out=Path(td)/'reply.txt'
            cmd=[executable,'exec','--skip-git-repo-check','--sandbox','read-only','--output-last-message',str(out),'-']
            r=subprocess.run(cmd,input=prompt,text=True,encoding='utf-8',capture_output=True,timeout=a.timeout,cwd=td)
            if r.returncode:
                print(f'Редактор завершился с кодом {r.returncode}.',file=sys.stderr); return 70
            if not out.is_file():
                print('Codex не создал итоговый файл.',file=sys.stderr); return 65
            body,notes=split_reply(out.read_text(encoding='utf-8'))
    except subprocess.TimeoutExpired: print('Тайм-аут редактора.',file=sys.stderr); return 124
    except (OSError,UnicodeError,ValueError) as e: print(e,file=sys.stderr); return 65
    print(body)
    if notes: print(notes,file=sys.stderr)
    return 0

if __name__=='__main__': sys.exit(main())
