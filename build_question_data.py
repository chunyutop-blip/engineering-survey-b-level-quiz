from pypdf import PdfReader
from pathlib import Path
import re, json

source = Path(__file__).resolve().parent / '042022A11.pdf'
out = Path(__file__).resolve().parent / 'questions.js'
text = '\n'.join(page.extract_text() or '' for page in PdfReader(str(source)).pages)
text = text.replace('\ufffd', ' ')
qmarks = list(re.finditer(r'(?m)^\s*(\d+)\.\s*\((\d{1,4})\)\s*', text))
sections = list(re.finditer(r'工作項目\s*0?(\d+)\s*[：:]\s*([^\r\n]+)', text))
labels = ['①','②','③','④']
questions = []
for idx, mark in enumerate(qmarks):
    end = qmarks[idx+1].start() if idx+1 < len(qmarks) else len(text)
    body = text[mark.end():end]
    body = re.sub(r'Page\s+\d+\s+of\s+\d+', ' ', body, flags=re.I)
    body = re.sub(r'\s+', ' ', body).strip(' \n\r\t')
    chosen = None
    for m in re.finditer('①', body):
        positions = [m.start()]
        cursor = m.end()
        ok = True
        for lab in labels[1:]:
            pos = body.find(lab, cursor)
            if pos < 0:
                ok = False; break
            positions.append(pos); cursor = pos + len(lab)
        if ok:
            chosen = positions
    if not chosen:
        continue
    stem = body[:chosen[0]].strip(' ：:。；;，,')
    options = []
    for j, pos in enumerate(chosen):
        start = pos + 1
        stop = chosen[j+1] if j < 3 else len(body)
        options.append(body[start:stop].strip(' ：:。；;，,'))
    # Skip damaged or image-only prompts/options that cannot be presented faithfully.
    if not stem or any(not option for option in options):
        continue
    code = mark.group(2)
    answer = sorted(set(int(c)-1 for c in code if c in '1234'))
    if not answer:
        continue
    section = '綜合題庫'
    group = 0
    for h in sections:
        if h.start() < mark.start():
            group = int(h.group(1))
            section = re.sub(r'\s+', ' ', h.group(2)).strip()
        else:
            break
    questions.append({
      'id': f'{group:02d}-{mark.group(1)}',
      'section': f'工作項目 {group:02d}｜{section}' if group else section,
      'number': int(mark.group(1)),
      'type': 'multiple' if len(answer) > 1 else 'single',
      'prompt': stem,
      'options': options,
      'answer': answer,
    })
out.write_text('window.QUESTION_BANK = ' + json.dumps(questions, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')
print(f'parsed={len(questions)} single={sum(q["type"]=="single" for q in questions)} multiple={sum(q["type"]=="multiple" for q in questions)} omitted={len(qmarks)-len(questions)}')

