#!/usr/bin/env python3
"""Анти ИИшник: локальный аудит стиля (RU/EN), без внешних API.
Port of the five-category SlopMonster checker by Jack Roberts (MIT).
"""
import argparse
import html as _html
import json
import re
import sys
from pathlib import Path

# English catalogue and root matcher adapted from upstream SlopMonster.
VOCAB = '''delve leverage seamless elevate robust unlock unleash empower streamline cutting-edge state-of-the-art game-changer game-changing revolutionize revolutionise transformative transformation innovate holistic synergy synergies paradigm bespoke meticulous tapestry testament beacon unparalleled supercharge turbocharge effortless next-level pivotal foster showcase compelling intuitive world-class best-in-class'''.split()
VOCAB_EXACT = ['crafted','curated','harnessing','harness the power','journey','realm','landscape','navigate the','in the world of',"in today's",'ever-evolving','fast-paced','look no further','dive in',"let's dive",'deep dive','embark','unlock the power','buckle up','the secret sauce','level up']

def _root_pattern(word):
    root = re.sub(r'(ed|ing|ly|e)$', '', word)
    if len(root) < 4:
        return rf'(?<!\w){re.escape(word)}(?!\w)'
    return rf'(?<!\w){re.escape(root)}(?:e|es|ed|ing|ion|ions|ional|ive|al|ally|s|ly|ness)?(?!\w)'

_NEG_JUST = r"(?:\bnot|n['’]t)\s+(?:just|only|merely|simply)\b"
_XY_TAIL = r'[^!?]{0,80}?[,.]\s*(?:it|this|that|they|we|you|he|she|i)\b'
PHRASES = [
    (_NEG_JUST+r'[^.!?]{0,80}\bbut\b','not just X, but Y'),
    (_NEG_JUST+_XY_TAIL,"not just X, it's Y"),
    (r"\bwhether you(?:'?re| are)\b[^.!?]{0,40}\bor\b",'whether you are X or Y'),
    (r'\bmore than just\b','more than just'),
    (r"\b(that|this)(?:'?s| is) where\b[^.!?]{0,30}\bcomes? in\b",'that is where X comes in'),
    (r'\bsay goodbye to\b','say goodbye to'),
    (r'\bimagine (a|an|the)\b','imagine a…'),
    (r'\bin conclusion\b|\bto sum up\b','essay-summary phrasing'),
    (r'\bwhen it comes to\b','when it comes to'),
    (r'\bat the end of the day\b','at the end of the day'),
    (r'\bthe key is\b|\bthe truth is\b','throat-clearing opener'),
    (r'\bhelps? you to\b|\bcan help you\b','hedged benefit'),
    (r'\bmay potentially\b|\bcould potentially\b|\bmight possibly\b','stacked hedging'),
    (r'\bvery unique\b|\bquite literally\b','intensifier padding'),
    (r"\bhere'?s the thing\b|\blet'?s break (it|this) down\b|\bthe best part\b",'throat-clearing opener'),
    (r"\bready to get started\b|\blet'?s get started\b",'boilerplate CTA'),
    (r'\bthe (result|answer|catch|kicker|upshot)\?\s','self-answering question'),
]
# Russian rules use explicit inflection patterns and contextual phrases. A bare
# word such as «инновационный», «важный», «ключевой» or «является» is not a hit.
RU_VOCAB = [
 (r'\bв\s+(?:современн\w+|динамично\s+меняющ\w+|стремительно\s+меняющ\w+)\s+мир\w*\b','в современном мире'),
 (r'\bв\s+условиях\s+(?:стремительн\w+|динамичн\w+)\s+(?:развития|изменений)\b','в условиях стремительного развития'),
 (r'\b(?:поистине|невероятно|абсолютно)\s+уникальн\w*\b','усиление уникальности'),
 (r'\b(?:беспрецедентн\w+|революционн\w+|прорывн\w+)\s+(?:решени\w+|возможност\w+|подход\w*)\b','рекламное превосходство'),
 (r'\b(?:раскры\w+|раскро\w+)\s+(?:весь\s+|полный\s+)?потенциал\w*\b','раскрыть потенциал'),
 (r'\bнов\w+\s+горизонт\w*\b','новые горизонты'),
 (r'\b(?:вывести|выводит|выведет|выход\w*)\s+(?:[^.!?\n]{1,35}\s+)?на\s+новый\s+уровень\b','на новый уровень'),
 (r'\b(?:переосмысл\w+|переворачива\w+)\s+(?:правила\s+игры|представление\s+о)\b','переосмыслить правила игры'),
 (r'\b(?:бесшовн\w+|безупречн\w+)\s+(?:опыт\w*|взаимодействи\w*|решени\w*)\b','бесшовный опыт'),
 (r'\bнеотъемлем\w+\s+част\w+\s+(?:нашей\s+)?жизн\w*\b','неотъемлемая часть жизни'),
 (r'\b(?:мощн\w+|уникальн\w+)\s+инструмент\w*\s+для\s+(?:достижения|реализации|раскрытия)\b','универсальное рекламное описание'),
 (r'\b(?:широк\w+|огромн\w+|неограниченн\w+)\s+спектр\w*\s+возможност\w*\b','широкий спектр возможностей'),
 (r'\bсимбиоз\s+(?:инноваций|технологий|креативности)\b','абстрактный симбиоз'),
 (r'\b(?:погрузимся|погрузитесь|окунемся)\s+в\s+(?:мир|увлекательн\w+)\b','погружение в мир'),
 (r'\b(?:представляет\s+собой|является)\s+(?:важн\w+|ключев\w+)\s+(?:аспект\w*|элемент\w*|фактор\w*)\b','абстрактная значимость'),
]
RU_PHRASES = [
 (r'\bне\s+(?:просто|только)\b[^.!?;]{1,85}?(?:,\s*(?:но\s+и|а\s+(?:еще|цел\w+|настоящ\w+|нечто|также|именно|это))|[—–]\s*это)\b','не просто X, а Y'),
 (r'\bэто\s+больше,?\s+чем\s+просто\b','больше, чем просто'),
 (r'\b(?:стоит|следует|важно|необходимо|нельзя\s+не)\s+(?:отметить|подчеркнуть|заметить|упомянуть)\s*,?\s*что\b','вводная формула значимости'),
 (r'\b(?:давайте|предлагаю)\s+(?:разберемся|разберем|погрузимся|рассмотрим\s+подробнее)\b','шаблонный переход'),
 (r'\b(?:вот\s+в\s+чем\s+суть|вот\s+что\s+важно|вот\s+где\s+начинается)\b','пустой переход'),
 (r'\bбудь\s+то\b[^.!?]{1,65}\b(?:или|либо)\b','будь то X или Y'),
 (r'\b(?:результат|ответ|секрет|главный\s+плюс|итог)\?\s+','вопрос с готовым ответом'),
 (r'\b(?:может|могут)\s+(?:потенциально|возможно)\b','двойная неопределенность'),
 (r'\b(?:подводя\s+итог|в\s+заключение\s+хочется\s+сказать|резюмируя\s+вышесказанное)\b','шаблонный вывод'),
 (r'\b(?:таким\s+образом|следовательно),?\s+(?:можно\s+сделать\s+вывод|можно\s+заключить)\b','дублирование вывода'),
 (r'\bне\s+секрет,?\s+что\b','пустой вводный оборот'),
 (r'\b(?:забудьте|попрощайтесь)\s+(?:о\s+|с\s+)?(?:рутин\w*|сложност\w*|проблем\w*)\b','рекламное обещание'),
]
COMPOUND = re.compile(r'\b[a-z]{2,}-[a-z]{2,}(?:-[a-z]{2,})*\b',re.I)
RU_COMPOUND = re.compile(r'\b[а-яё]{3,}-[а-яё]{3,}(?:-[а-яё]{3,})*\b',re.I)
PROOF = re.compile(r'([\d][\d,]*(?:\.\d+)?)\s*\+?\s*((?:happy|early|active|satisfied|verified|trusted|delighted)\s+)?(?:\w+\s+){0,1}(users?|customers?|learners?|students?|teams?|members?|companies|businesses|homeowners?|subscribers?|clients?|patients?|readers?|sites?|projects?)(?!\w)',re.I)
RU_PROOF = re.compile(r'(?<!\w)\d+(?:[ \u00a0\u202f]\d{3})*(?:[,.]\d+)?\s*(?:\+|тыс\.?|тысяч(?:а|и|у|ей|ам|ами|ах)?|млн\.?|миллион(?:а|ов|ы)?|млрд\.?)?\s*(?:(?:довольн|активн|постоянн|проверенн|зарегистрированн)\w+\s+)?(?:пользовател\w*|клиент(?:а|ов|ы|у|ам|ами|ах|е|ом)?|покупател(?:ь|я|ей|и|ю|ям|ями|ях|ем|е)|подписчик(?:а|ов|и|у|ам|ами|ах|е|ом)?|студент\w*|команд\w*|компани(?:я|и|й|ям|ями|ях)|проект\w*|пациент\w*|читател\w*)(?!\w)',re.I)
RU_PERCENT = re.compile(r'\b(?:рост\w*|увелич\w*|сокращ\w*|сниж\w*|эконом\w*|эффективност\w*)[^.!?;]{0,45}?\b\d+(?:[,.]\d+)?\s*%',re.I)
# Preserve upstream's narrow English rule-of-three. Russian does not use Oxford
# commas; check rhetorical adverb/adjective triples, not arbitrary noun lists.
EN_RHYTHM = [r'\b(\w{4,}),\s+(\w{4,}),\s+and\s+(\w{4,})\b',r'\b(\w{4,}),\s+(\w{4,})\s+and\s+((?:\w+\s+){1,2}\w+)\s*[.!?,;:]']
RU_RHYTHM = [r'\b(?:быстрее|проще|удобнее|лучше|эффективнее|надежнее|дешевле|умнее|точнее|легче),\s+(?:быстрее|проще|удобнее|лучше|эффективнее|надежнее|дешевле|умнее|точнее|легче)\s+и\s+(?:быстрее|проще|удобнее|лучше|эффективнее|надежнее|дешевле|умнее|точнее|легче)\b',r'\b[а-я]{3,}(?:чно|енно|ально|ивно|ительно|но),\s+[а-я]{3,}(?:чно|енно|ально|ивно|ительно|но)\s+и\s+[а-я]{3,}(?:чно|енно|ально|ивно|ительно|но)\s*(?=[.!?;:]|$)']
TITLES = {'vocab':'Лексика','phrases':'Конструкции','punctuation':'Пунктуация','rhythm':'Ритм','proof':'Утверждения на проверку'}

# Preserve the original normalisation and prose-extraction strategy.
def normalise(t):
    t = t.replace('‑','-').replace('\xa0',' ').replace('\u202f',' ').replace('’',"'")
    return re.sub(r'\s+',' ',t).strip()

def visible_text(html):
    t = re.sub(r'<(script|style|template)\b.*?</\1>',' ',html,flags=re.S|re.I)
    t = re.sub(r'<!--.*?-->',' ',t,flags=re.S)
    t = re.sub(r'</?(?:p|div|li|h[1-6]|tr|td|th|section|article|br)\b[^>]*>',' . ',t,flags=re.I)
    t = re.sub(r'<[^>]+>',' ',t)
    return normalise(_html.unescape(t))

def markdown_prose(md):
    md = re.sub(r'(?ms)^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]{0,3}\1[ \t]*$|\Z)',' ',md)
    md = re.sub(r'\A---[ \t]*\n.*?\n---[ \t]*(?:\n|$)',' ',md,flags=re.S)
    md = re.sub(r'!\[[^\]]*\]\([^)]*\)',' . ',md)
    md = re.sub(r'\[([^\]]*)\]\([^)]*\)',r'\1',md)
    md = re.sub(r'(`+)[^\n]*?\1',' · ',md)
    md = re.sub(r'~~.*?~~',' · ',md,flags=re.S)
    md = re.sub(r'^\s{0,3}#{1,6}\s*(.*)$',r' . \1 . ',md,flags=re.M)
    md = re.sub(r'\|',' . ',md)
    md = re.sub(r'^\s*(?:[-*+]|\d+\.)\s+',' . ',md,flags=re.M)
    md = re.sub(r'^\s*>\s?',' . ',md,flags=re.M)
    md = re.sub(r'[*_>]',' ',md)
    return normalise(md)

def language_of(t):
    ru = len(re.findall(r'[а-яё]',t,re.I)); en = len(re.findall(r'[a-z]',t,re.I))
    if not ru and not en: return 'unknown'
    if ru and en and min(ru,en)/(ru+en)>=.20: return 'mixed'
    return 'ru' if ru>=en else 'en'

def audit(text, lang='auto', profile='general'):
    text=normalise(text)
    if lang=='auto': lang=language_of(text)
    hits={k:[] for k in TITLES}; low=text.lower().replace('ё','е')
    en=lang in ('en','mixed'); ru=lang in ('ru','mixed')
    def add_patterns(group, rules):
        for pat,label in rules:
            found=list(re.finditer(pat,low,re.I))
            if found: hits[group].append((label,len(found)))
    if en:
        add_patterns('vocab',[(_root_pattern(w),w) for w in VOCAB]+[(rf'(?<!\w){re.escape(w)}(?!\w)',w) for w in VOCAB_EXACT])
        add_patterns('phrases',PHRASES)
    if ru:
        add_patterns('vocab',RU_VOCAB)
        add_patterns('phrases',RU_PHRASES)
    for sentence in re.split(r'(?<=[.!?])\s+',text):
        for i in range(0,max(1,len(sentence)),220):
            window=sentence[i:i+220]
            # Russian typography allows ordinary syntactic dashes; raise the floor
            # to 3 in Russian and keep upstream's floor of 2 in English.
            if window.count('—') >= (3 if ru else 2):
                hits['punctuation'].append(('скопление тире',window[:100])); break
        for i in range(0,max(1,len(sentence)),220):
            window=sentence[i:i+220]
            found=(COMPOUND.findall(window) if en else [])+(RU_COMPOUND.findall(window) if ru else [])
            if len(found)>=4:
                hits['punctuation'].append(('скопление сложных слов через дефис',', '.join(found[:4]))); break
    if text.count(';')>max(3 if profile!='academic' else 6,len(text)//1200):
        hits['punctuation'].append(('избыточная плотность точек с запятой',text.count(';')))
    for pat in (EN_RHYTHM if en else [])+(RU_RHYTHM if ru else []):
        for m in re.finditer(pat,low): hits['rhythm'].append(('риторическая тройка',m.group(0)[:100]))
    for pat in ([PROOF] if en else [])+([RU_PROOF,RU_PERCENT] if ru else []):
        for m in pat.finditer(text): hits['proof'].append(m.group(0).strip())
    return hits

def score(hits,allow_proof=False):
    return 5-sum(bool(v) for k,v in hits.items() if not (k=='proof' and allow_proof))

def report(hits, label='', allow_proof=False):
    if label: print(f'— {label}')
    for k in ('proof','phrases','vocab','punctuation','rhythm'):
        if hits[k]:
            print(f'  {TITLES[k]}:')
            for item in hits[k][:8]:
                print('    · '+(f'{item[0]} ({item[1]})' if isinstance(item,tuple) else item))
            if len(hits[k])>8: print(f'    … ещё {len(hits[k])-8}')
    result=score(hits,allow_proof)
    print(f'\n  Оценка {result}/5. '+('Нет штрафуемых совпадений.' if result==5 else 'Нужна редакторская проверка.'))
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',nargs='?',help='Путь или - для stdin')
    p.add_argument('--text',help='Текст вместо файла')
    p.add_argument('--markdown',action='store_true'); p.add_argument('--html',action='store_true')
    p.add_argument('--view',help='ID HTML-фрагмента (до следующего view-*)')
    p.add_argument('--allow-proof',action='store_true',help='Сохранить предупреждения о цифрах без штрафа; только после проверки')
    p.add_argument('--lang',choices=['auto','ru','en','mixed'],default='auto')
    p.add_argument('--profile',choices=['general','academic','business','slides','chat','technical'],default='general')
    p.add_argument('--json',action='store_true',help='Компактный машинный отчёт')
    a=p.parse_args(argv)
    if (a.file is None)==(a.text is None): p.error('укажите файл, - или --text, но только один источник')
    try:
        raw=a.text if a.text is not None else (sys.stdin.read() if a.file=='-' else Path(a.file).read_text(encoding='utf-8-sig'))
    except (OSError,UnicodeError) as e: p.exit(2,f'Ошибка чтения: {e}\n')
    suffix=Path(a.file or '').suffix.lower()
    if a.markdown or suffix in ('.md','.markdown'): text=markdown_prose(raw)
    elif a.html or a.view or suffix in ('.html','.htm'):
        if a.view:
            match=re.search(r'\bid\s*=\s*[\"\']'+re.escape(a.view)+r'[\"\']',raw)
            if not match: p.exit(2,'HTML ID не найден\n')
            start=raw.rfind('<',0,match.start()); start=max(start,0)
            nxt=re.search(r'\bid\s*=\s*[\"\']view-',raw[match.end():]); end=match.end()+nxt.start() if nxt else len(raw)
            raw=raw[start:end]
        text=visible_text(raw)
    else: text=normalise(raw)
    lang=language_of(text) if a.lang=='auto' else a.lang
    if not text or language_of(text)=='unknown': p.exit(2,'Нет поддерживаемого текста для оценки.\n')
    hits=audit(text,lang,a.profile); result=score(hits,a.allow_proof)
    if a.json: print(json.dumps({'score':result,'max_score':5,'language':lang,'profile':a.profile,'words':len(text.split()),'hits':hits,'allow_proof':a.allow_proof},ensure_ascii=False))
    else: report(hits,f'{len(text.split())} слов · {lang}',a.allow_proof)
    return 0 if result==5 else 1

if __name__=='__main__':
    try: sys.stdout.reconfigure(errors='replace')
    except (AttributeError,ValueError): pass
    sys.exit(main())
