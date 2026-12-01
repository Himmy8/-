from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from compare import compare

class CompareTests(unittest.TestCase):
    def test_same(self): self.assertEqual(compare('Встреча в 12:30. 5 участников.','5 участников. Встреча в 12:30.'),{})
    def test_numeric(self): self.assertIn('numbers',compare('12 клиентов.','13 клиентов.'))
    def test_spaces(self): self.assertEqual(compare('1 200 клиентов.','1200 клиентов.'),{})
    def test_url(self): self.assertIn('urls',compare('https://example.com/a','https://example.com/b'))
    def test_code(self): self.assertIn('inline_code',compare('Запусти `git status`.','Запусти `git reset`.'))
    def test_code_fence(self): self.assertIn('code_fences',compare('```python\na=1\n```','```python\na=2\n```'))
    def test_placeholders(self): self.assertIn('placeholders',compare('Срок: {{date}}.','Срок: завтра.'))
    def test_quotes(self): self.assertIn('quotes',compare('«Точный текст».','«Иной текст».'))
    def test_math(self): self.assertIn('math',compare('$a+b$','$a-b$'))
    def test_relative_link(self): self.assertIn('markdown_links',compare('[Ссылка](doc.md)','[Ссылка](doc2.md)'))
