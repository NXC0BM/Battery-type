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
 'fixed':['Technical abstract and matching task lists','60 translated article terms','References in first-use order','Per-field storage estimate','Automatic read-only guest fallback','HTTPS reverse proxy and separate MinIO route','Reconstructed LR6 and LR7 branches','Dynamic native API address; ports 5400/5401/5402','Actual packaged WebView TCP source ports verified'],
 'frontend':json.loads((root/'evidence/lab8/frontend-finish.json').read_text(encoding='utf-8')),
 'stages':json.loads((root/'evidence/lab8/stage-branches.json').read_text(encoding='utf-8')),
 'nativeNetwork':json.loads((root/'evidence/lab8/native-live-network.json').read_text(encoding='utf-8-sig')),
 'notComplete':[
  {'item':'ZeroTier virtual LAN','evidence':'Client installation and network ID/owner authorization still required'},
  {'item':'Phone HTTPS/PWA session','evidence':'Desktop browser viewport and TLS tests passed; physical phone not tested'}],
 'manual':{'testvkr':'User screenshot of Desktop RPZ showed only the permitted title warning. Subsequent regenerated document requires a new manual check; title preserved.', 'nativeUi':'Current packaged executable exercised invisibly; screenshots of visible native UI are historical.'},
 'scopeNote':'LR6/7 branches are reconstructed stage snapshots, not claimed historical commits. Native packets were captured on VM eth0 and matched to packaged WebView ports; physical Ethernet and ZeroTier are not claimed verified.'}
(root/'evidence/lab8/lecture-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['Сверка с лекциями преподавателя — 03.12.2026',f'Источник: iu5git/Web, коммит {source_commit}',f'Проверено {len(lectures)} PDF лекций ({result["lecturePages"]} страниц).',f'РПЗ: {pages} с., 8 рисунков, 9 содержательных таблиц, 14 источников, 2 приложения.',
 'Исправлено: структура РПЗ, 13 совпадающих задач и результатов, 60 терминов, ссылки, расчёт хранения; гостевой fallback, HTTPS, прокси MinIO, снимки веток ЛР6 и ЛР7, адреса и порты.',
 'ЛР6/7 восстановлены как снимки этапов, а не представлены историей прежней разработки.',
 'Собранный Tauri: порты WebView2 64150 и 64161 → сервер 5400 подтверждены Windows. Linux AF_PACKET записал 204 пакета; 86 совпадают с этими соединениями, 40 содержат данные. Захват выполнен на eth0 виртуальной машины; физический Ethernet не проверялся.',
 'TestVKR: пользователь проверил предыдущий итоговый файл, осталось только допустимое замечание к названию. После нового формирования РПЗ нужна повторная ручная проверка.',
 'Осталось: ZeroTier (установка, Network ID, авторизация); проверка HTTPS/PWA на физическом телефоне.',
 'Окно новой exe-сборки не открывалось; старые снимки подписаны как исторические.',
 'Название работы сохранено. Лекция 14, слайд 2 допускает замечание к титулу.']
(root/'Сверка_с_лекциями.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
assert result['nativeNetwork']['PacketCaptureVerified'] and result['nativeNetwork']['MatchedNativePackets']>0
print(f'PASS: document structure, native capture and current evidence; {pages} pages. Two network/device checks remain explicit.')
