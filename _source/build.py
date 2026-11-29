import json, re, sys, os
src = open(sys.argv[1], encoding='utf-8').read()
m = re.search(r'<script>window\.DATA=(.*?);</script>', src, re.S)
D = json.loads(m.group(1).replace('<\\/', '</'))
keep = ['id', 'i', 'pt', 't', 'q', 'o', 'a', 'e', 'p', 'ph']
qs = [{k: q[k] for k in keep if k in q} for q in D['questions']]
data = dict(questions=qs, sets=D['sets'], vocab=D['vocab'])
js = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
t = open('template.html', encoding='utf-8').read()
assert '__DATA__' in t
open(sys.argv[2], 'w', encoding='utf-8').write(t.replace('__DATA__', js))
print('ok', len(qs), os.path.getsize(sys.argv[2]))
