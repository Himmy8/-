import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import deslop as d

class CheckerTests(unittest.TestCase):
    def groups(self,text,lang='ru',profile='general'):
        return {k for k,v in d.audit(text,lang,profile).items() if v}
    def test_vocabulary(self):
        for s in ['В современном мире всё меняется.','Это беспрецедентное решение.','Мы раскроем потенциал команды.','Откроем новые горизонты.','Погрузимся в мир дизайна.']:
            with self.subTest(s=s): self.assertIn('vocab',self.groups(s))
    def test_phrases(self):
        for s in ['Это не просто инструмент, а настоящий прорыв.','Стоит отметить, что сроки изменились.','Результат? Готовый отчёт.','Давайте разберёмся в вопросе.','Таким образом, можно сделать вывод.','Это может потенциально улучшить процесс.']:
            with self.subTest(s=s): self.assertIn('phrases',self.groups(s))
    def test_ordinary_russian(self):
        for s in ['Ключевой показатель — чистая прибыль.','Проект предусматривает закупку, монтаж и обслуживание оборудования.','Не только студенты, но и преподаватели могут участвовать.', 'В результате анализа выявлено снижение спроса.','Математическое моделирование является методом исследования.','Москва — столица России; Казань — столица Татарстана.','Это научно-исследовательский проект.']:
            with self.subTest(s=s):
                groups=self.groups(s)
                if 'Не только' in s: self.assertEqual(groups,{'phrases'}) # legitimate contrast may be flagged, not banned
                else: self.assertEqual(groups,set())
    def test_rhythm(self): self.assertIn('rhythm',self.groups('Быстрее, проще и эффективнее.'))
    def test_punctuation(self):
        self.assertIn('punctuation',self.groups('Это — проект — сложный — и важный.'))
        self.assertNotIn('punctuation',self.groups('Москва — столица, Петербург — город.'))
        self.assertIn('punctuation',self.groups('Научно-технический, социально-экономический, культурно-исторический, организационно-правовой подход.'))
    def test_proof(self):
        for s in ['У нас 1 200 пользователей.','У нас 10 тысяч пользователей.','Сокращение затрат на 35%.','Проект охватил 12 студентов.']:
            with self.subTest(s=s):
                self.assertIn('proof',self.groups(s))
        self.assertNotIn('proof',self.groups('В отчёте 12 страниц.'))
        self.assertNotIn('proof',self.groups('Мы купили 12 клиентских лицензий.'))
    def test_score(self):
        h=d.audit('В современном мире. Стоит отметить, что это — проект — сложный — и важный. Быстрее, проще и лучше. 12 клиентов.','ru')
        self.assertEqual(d.score(h),0); self.assertEqual(d.score(h,True),1); self.assertTrue(h['proof'])
    def test_english_original(self):
        for s,k in [('We leverage seamless tools.','vocab'),("It isn't just a tool, it's a journey.",'phrases'),('Faster, smarter, and better.','rhythm'),('We serve 200 happy customers.','proof'),('A — B — C.','punctuation')]:
            with self.subTest(s=s): self.assertIn(k,self.groups(s,'en'))
    def test_languages(self):
        self.assertEqual(d.language_of('Русский текст'),'ru'); self.assertEqual(d.language_of('Plain English'),'en'); self.assertEqual(d.language_of('Привет world'),'mixed'); self.assertEqual(d.language_of('123 !!!'),'unknown')
    def test_markdown_extraction(self):
        md='---\nname: В современном мире\n---\n# Проект\n`В современном мире`\n~~новые горизонты~~\n```python\nВ современном мире\n```\n![новые горизонты](x.png)\n- Москва — столица\n- Казань — город\nТекст.'
        self.assertEqual(self.groups(d.markdown_prose(md)),set())
        self.assertNotIn('vocab',self.groups(d.markdown_prose('~~~\nновые горизонты\n~~~\nТекст.')))
        self.assertIn('vocab',self.groups(d.markdown_prose('**В современном мире**.')))
    def test_html_extraction(self):
        t=d.visible_text('<style>В современном мире</style><script>новые горизонты</script><p>Это текст &amp; данные.</p>')
        self.assertIn('&',t); self.assertEqual(self.groups(t),set())
    def test_academic_semicolons(self):
        s='а; б; в; г; д; е.'
        self.assertIn('punctuation',self.groups(s)); self.assertNotIn('punctuation',self.groups(s,profile='academic'))
    def test_cli_json_and_status(self):
        def run(*a,stdin=None): return subprocess.run([sys.executable,str(ROOT/'tools/deslop.py'),*a],input=stdin,text=True,capture_output=True)
        r=run('--text','В современном мире.','--json'); self.assertEqual(r.returncode,1); self.assertEqual(json.loads(r.stdout)['score'],4)
        r=run('--text','12 клиентов.','--allow-proof','--json'); self.assertEqual(r.returncode,0); self.assertTrue(json.loads(r.stdout)['hits']['proof'])
        self.assertEqual(run('--text','').returncode,2); self.assertEqual(run('--text','123').returncode,2)
        self.assertEqual(run('--text','`код`','--markdown').returncode,2)
        self.assertEqual(run('-',stdin='Готовый текст.').returncode,0)
        self.assertEqual(run('nonexistent-2939.md').returncode,2)
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'test.txt'; f.write_text('В современном мире.',encoding='utf-8-sig'); self.assertEqual(run(str(f)).returncode,1)

if __name__=='__main__': unittest.main()
