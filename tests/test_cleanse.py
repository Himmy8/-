import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from cleanse import split_reply,MARKER,main

class CleanseTests(unittest.TestCase):
    def test_split(self): self.assertEqual(split_reply('Текст.\n'+MARKER+'\nЗаметка.'),('Текст.','Заметка.'))
    def test_missing(self):
        with self.assertRaises(ValueError): split_reply('Текст.')
    def test_multiple(self):
        with self.assertRaises(ValueError): split_reply('Текст.\n'+MARKER+'\n'+MARKER)
    def test_empty(self):
        with self.assertRaises(ValueError): split_reply(MARKER+'\nЗаметка.')
    def test_missing_cli(self):
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'draft'; f.write_text('Текст.',encoding='utf-8')
            with patch('cleanse.shutil.which',return_value=None) as which:
                self.assertEqual(main([str(f)]),127)
                which.assert_called_once_with('codex')
    def test_fake_codex(self):
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'draft'; f.write_text('Текст.',encoding='utf-8')
            exe=Path(td)/'codex'; exe.write_text('#!/bin/sh\nwhile [ "$1" != "--output-last-message" ]; do shift; done\nshift\ncat >/dev/null\nprintf "Текст.\\n'+MARKER+'\\nГотово.\\n" > "$1"\n',encoding='utf-8');exe.chmod(0o755)
            env=dict(os.environ,PATH=td+os.pathsep+os.environ.get('PATH',''))
            r=subprocess.run([sys.executable,str(ROOT/'tools/cleanse.py'),str(f)],env=env,text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout.strip(),'Текст.');self.assertIn('Готово.',r.stderr)
    def test_timeout(self):
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'draft';f.write_text('Текст.',encoding='utf-8')
            with patch('cleanse.shutil.which',return_value='/fake/codex'),patch('cleanse.subprocess.run',side_effect=subprocess.TimeoutExpired('codex',1)):
                self.assertEqual(main([str(f),'--timeout','1']),124)
