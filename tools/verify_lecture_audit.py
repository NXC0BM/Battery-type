"""Check the final RPZ against the explicitly applicable lecture requirements."""
from pathlib import Path
from docx import Document
import json, re, hashlib, subprocess, pdfplumber

root=Path('submission');qa=root/'qa/lecture-audit';doc=Document(root/'РПЗ_ЛР8_готово.docx')
sections={};current=None
for paragraph in doc.paragraphs:
    if paragraph.style.name=='Heading 1':
        current=paragraph.text;sections[current]=[]
    elif current:sections[current].append(paragraph.text)
intro=sections['ВВЕДЕНИЕ'];tz=sections['ПРИЛОЖЕНИЕ А ТЕХНИЧЕСКОЕ ЗАДАНИЕ'];end=sections['ЗАКЛЮЧЕНИЕ']
intro_tasks=[t for t in intro if re.match(r'^\d+\. ',t)]
tz_tasks=[t for t in tz if re.match(r'^3\.\d+ ',t)]
results=[t for t in end if re.match(r'^\d+\. ',t)]
assert len(intro_tasks)==len(tz_tasks)==len(results)==13
assert [re.sub(r'^\d+\. ','',t) for t in intro_tasks]==[re.sub(r'^3\.\d+ ','',t) for t in tz_tasks]
assert not re.search(r'\[\d+\]',' '.join(intro))
words={k:len(re.findall(r'\S+',' '.join(v))) for k,v in sections.items()}
for name,minimum in [('1 ПРЕДМЕТНАЯ ОБЛАСТЬ',500),('2 АРХИТЕКТУРА',300),('3 АЛГОРИТМЫ',300),('4 ОПИСАНИЕ ИНТЕРФЕЙСА',300)]:assert words[name]>=minimum,(name,words[name])
order=[]
for name,paragraphs in sections.items():
    if name=='СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ':break
    for text in paragraphs:
        for value in re.findall(r'\[(\d+)\]',text):
            if int(value) not in order:order.append(int(value))
assert order==list(range(1,15)),order
captions=[p.text for p in doc.paragraphs if p.text.startswith('Рисунок ')]
glossary=' '.join(cell.text for table in doc.tables for row in table.rows for cell in row.cells)
terms=json.loads((root/'Для_печати/Термины_по_страницам.json').read_text(encoding='utf-8'))
assert all(item['term'] in glossary and item['translation'] in glossary for items in terms.values() for item in items)
assert len(captions)==8 and len(doc.inline_shapes)==9 # Includes the institutional logo.
assert len(doc.tables)-2==9 # Excludes two title/approval layouts.
assert doc.sections[0].different_first_page_header_footer
normal=doc.styles['Normal'];assert normal.font.size.pt==14
assert normal.paragraph_format.line_spacing==1.5
assert abs(normal.paragraph_format.first_line_indent.cm-1.25)<.01
for section in doc.sections:
    assert abs(section.left_margin.cm-3)<.01 and abs(section.right_margin.cm-1)<.01
with pdfplumber.open(root/'qa/background-final/report.pdf') as pdf:pages=len(pdf.pages)
abstract=' '.join(sections['РЕФЕРАТ'])
assert f'{pages} с.' in abstract,(pages,abstract[:160])
assert 'рисунков — 8' in abstract and 'таблиц — 9' in abstract
source_commit=subprocess.check_output(['git','-C','C:/Web/course-reference','-c','safe.directory=C:/Web/course-reference','rev-parse','HEAD'],text=True).strip()
lectures=[]
for lecture in Path('C:/Web/course-reference/lectures').glob('*.pdf'):
 with pdfplumber.open(lecture) as pdf:lectures.append({'file':lecture.name,'pages':len(pdf.pages)})
result={'date':'2026-12-03','teacherRepository':'https://github.com/iu5git/Web','teacherCommit':source_commit,
 'lectureFiles':len(lectures),'lecturePages':sum(l['pages'] for l in lectures),
 'document':{'pages':pages,'figures':8,'tables':9,'firstPageNumberHidden':True,'sources':14,'appendices':2,'tasks':13,'conclusionResults':13,'sectionWordCounts':words,'citationFirstMentionOrder':order,'introductionHasCitations':False,'bytes':(root/'РПЗ_ЛР8_готово.docx').stat().st_size},
 'fixed':['Redis guest batch now prepared on initial catalogue load and tested on port5400','All 60 translated article terms included in the subject section','Technical abstract with actual counts','No references in introduction','13 identical tasks in introduction and TZ, 13 corresponding results','Native and asynchronous services in goal','References numbered by first use','Subject section exceeds 500 words','HTTP methods and user roles named for each TZ window','Per-field battery_type storage estimate'],
 'network':json.loads((root/'evidence/lab8/network-audit.json').read_text(encoding='utf-8')),'feedBootstrap':json.loads((root/'evidence/lab8/feed-bootstrap.json').read_text(encoding='utf-8-sig')),
 'notComplete':[
  {'item':'Automatic guest mock fallback on API failure','source':'README LR6','evidence':'batteryApi.ts only switches via VITE_BATTERY_TYPE_MOCK; API failures propagate'},
  {'item':'Second reverse proxy route for MinIO','source':'README LR6','evidence':'vite.config.ts proxies /api only'},
  {'item':'Local HTTPS reverse proxy','source':'Lecture_PWA.pdf p.3 / README LR7','evidence':'No server.https or certificate setup in frontend configuration'},
  {'item':'Virtual LAN and native client source-port proof','source':'Lecture_PWA.pdf p.16 / README Tauri','evidence':'No ZeroTier service found; deployment must show physical devices; PCAP is a Docker relay, not native source port. Windows currently reserves TCP 52990-53089, including configured 53000/53001; regression test used port5400.'},
  {'item':'Separate LR6 and LR7 branches','source':'README general requirements','evidence':'Frontend has lab5/lab8 and extra branches; no separate LR6/LR7 snapshots verified'}],
 'notRechecked':['Current document in TestVKR (no-screen instruction; title warning allowed by Lecture_AI p.2)','Phone HTTPS/PWA session','Current compiled exe UI; shared CLIP source was tested 2026-11-25'],
 'scopeNote':'Lecture/homework activity and state diagrams are explanatory examples; current LR6-8 require use cases, deployment, ER, one class diagram and two sequences for the async extra. No extra moderator/QR/media/WebLLM tasks were assigned to this user.'}
(root/'evidence/lab8/lecture-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['Сверка с лекциями преподавателя — 03.12.2026',f'Источник: iu5git/Web, коммит {source_commit}',f'Проверено {len(lectures)} PDF лекций ({result["lecturePages"]} страниц).',
 f'РПЗ: {pages} с., 8 рисунков, 9 содержательных таблиц, 14 источников, 2 приложения.',
 'Исправлено: технический реферат; отсутствие ссылок во введении; 13 совпадающих задач и результатов; цель с Tauri и asyncio; порядок ссылок; объём предметной области; методы и роли в ТЗ; побайтовый расчёт.',
 'Название работы на титуле сохранено; номер первой страницы скрыт. Лекция 14, слайд 2 разрешает оставить замечание к титулу.',
 '', 'Не считать выполненным или полностью подтверждённым:']
for i,item in enumerate(result['notComplete'],1):lines.append(f'{i}. '+{'Automatic guest mock fallback on API failure':'Автоматический гостевой mock при недоступном API — есть только ручной режим переменной окружения.','Second reverse proxy route for MinIO':'Отдельный маршрут reverse proxy для MinIO — сейчас настроен только /api.','Local HTTPS reverse proxy':'Локальный HTTPS-прокси для ЛР7 — в текущем Vite не настроен.','Virtual LAN and native client source-port proof':'Виртуальная LAN (ZeroTier), схема развёртывания трёх физических устройств с IP и захват исходящего порта Tauri не подтверждены: имеющийся PCAP относится только к Docker-прокси → API.','Separate LR6 and LR7 branches':'Отдельные снимки-ветки ЛР6 и ЛР7: не обнаружены. Финальная ЛР8 не доказывает историю этапов.'}[item['item']])
lines+=['','Без экрана не перепроверены: текущий DOCX в TestVKR, телефон через HTTPS/PWA, окно новой exe-сборки.', 'Прогоны Postman и CLIP от 25.11 остаются историческими доказательствами, а не новым запуском 03.12.', 'Дополнительно исправлено создание гостевой ленты при первом GET каталога: проверены 100 уникальных id и сохранение курсора.','Текущая Windows резервирует TCP 52990–53089, включая штатные порты 53000 и 53001. API-тест выполнен на временном порту 5400. Постоянные адреса в коде и настройки Windows не менялись.','Файл evidence/lab8/lecture-audit.json содержит машинную сверку и источники требований.']
(root/'Сверка_с_лекциями.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(f'PASS: document structure, references, word counts and 13 matching tasks; {pages} pages. Five implementation/delivery gaps recorded explicitly.')
