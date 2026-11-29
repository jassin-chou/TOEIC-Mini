import json, re, sys, os
src = open(sys.argv[1], encoding='utf-8').read()
m = re.search(r'<script>window\.DATA=(.*?);</script>', src, re.S)
D = json.loads(m.group(1).replace('<\\/', '</'))
keep = ['id', 'i', 'pt', 't', 'q', 'o', 'a', 'e', 'p', 'ph']
DET = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'detail.json'), encoding='utf-8'))
qs = []
for q in D['questions']:
    d = {k: q[k] for k in keep if k in q}
    x = DET.get(q['id'])
    if x:
        assert set(x['on']) == set(q['o']), q['id']
        d['x'] = {'zh': x['zh'], 'n': [x['on'][o] for o in q['o']]}
    qs.append(d)
PSG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'passages.json'), encoding='utf-8'))
for sid, docs in PSG.items():
    s = D['sets'][sid]
    assert len(s['docs']) == len(docs), sid
    s['docs'] = [[old[0], new[1]] for old, new in zip(s['docs'], docs)]
data = dict(questions=qs, sets=D['sets'], vocab=D['vocab'])
js = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
t = open('template.html', encoding='utf-8').read()
assert '__DATA__' in t
open(sys.argv[2], 'w', encoding='utf-8').write(t.replace('__DATA__', js))
print('ok', len(qs), os.path.getsize(sys.argv[2]))
