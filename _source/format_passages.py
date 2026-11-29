"""Turn the plain-text Part 6/7 documents into structured HTML (headers, paragraphs, lists, chats, tables).
Usage: python format_passages.py <TOEIC-Island _source/data folder> passages.json"""
import importlib.util, html, json, re, sys, os

def load(folder, name):
    s = importlib.util.spec_from_file_location(name, os.path.join(folder, name + '.py'))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'\[\[(\d)\]\]', r'<span class="blank">(\1)</span>', t)
    t = re.sub(r'— \[(\d)\] —', r'<b class="ins">[\1]</b>', t)
    t = re.sub(r' {2,}', '<span class="gap"></span>', t)
    t = t.replace('☑', '<span class="cb on">✓</span>').replace('☐', '<span class="cb"></span>')
    return t

KV = re.compile(r'^([A-Za-z][A-Za-z0-9 ()/#&.\'-]{0,30}):\s*(.*)$')
CHAT = re.compile(r'^(.{2,30}?) \[(\d{1,2}:\d{2} [AP]\.M\.)\]:?\s*(.*)$')
MAILKEYS = {'to', 'from', 'subject', 'date', 're', 'cc'}

def is_title(line, first):
    if len(line) > 95 or KV.match(line): return False
    if line.endswith('.') and not (first and ' — ' in line): return False
    letters = [c for c in line if c.isalpha()]
    if len(letters) >= 3 and sum(c.isupper() for c in letters) / len(letters) >= .7: return True
    return first and ' — ' in line

def kv_pairs(line):
    parts = re.split(r'\s{3,}', line)
    if len(parts) > 1 and KV.match(parts[0]) and sum(bool(KV.match(p)) for p in parts) >= 2:
        out = []
        for p in parts:
            m = KV.match(p); out.append((m.group(1), m.group(2)) if m else ('', p))
        return out
    m = KV.match(line)
    return [(m.group(1), m.group(2))] if m and m.group(2) else None

def fmt(text):
    lines = text.strip('\n').split('\n')
    out = []; i = 0; first = True; para = []
    def flush():
        nonlocal para
        if para: out.append('<p>' + '<br>'.join(inline(x) for x in para) + '</p>'); para = []
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip(): flush(); i += 1; continue
        # chat
        m = CHAT.match(ln)
        if m:
            flush(); items = []
            while i < len(lines) and CHAT.match(lines[i].rstrip()):
                n, t, msg = CHAT.match(lines[i].rstrip()).groups(); i += 1
                if not msg:
                    buf = []
                    while i < len(lines) and lines[i].strip() and not CHAT.match(lines[i].rstrip()): buf.append(lines[i].strip()); i += 1
                    msg = ' '.join(buf)
                while i < len(lines) and not lines[i].strip(): i += 1
                items.append((n, f'<div class="ch"><div class="ch-h"><b>{inline(n)}</b><span>{t}</span></div><div class="ch-m">{inline(msg)}</div></div>'))
            names = list(dict.fromkeys(n for n, _ in items))
            out.append('<div class="chat">' + ''.join(h.replace('class="ch"', 'class="ch r"', 1) if len(names) == 2 and n == names[1] else h for n, h in items) + '</div>'); first = False; continue
        if ln.startswith('★'):
            flush(); out.append(f'<div class="rv-h">{inline(ln)}</div>'); i += 1; first = False; continue
        if is_title(ln.strip(), first) and not para:
            out.append(f'<div class="d-title">{inline(ln.strip())}</div>'); i += 1; first = False; continue
        first = False
        # bullets (optionally preceded by a "Heading:" line already handled as label)
        if ln.startswith('• '):
            flush(); items = []
            while i < len(lines) and lines[i].startswith('• '): items.append('<li>' + inline(lines[i][2:].strip()) + '</li>'); i += 1
            out.append('<ul>' + ''.join(items) + '</ul>'); continue
        if re.match(r'^[A-Z][A-Za-z ]{2,30}:$', ln.strip()):
            flush(); out.append(f'<div class="d-sub">{inline(ln.strip()[:-1])}</div>'); i += 1; continue
        # key-value run
        kv = kv_pairs(ln.strip()) if not para else None
        if kv:
            rows = []
            while i < len(lines) and lines[i].strip() and kv_pairs(lines[i].strip()):
                rows.extend(kv_pairs(lines[i].strip())); i += 1
            mail = all(k.lower() in MAILKEYS or not k for k, _ in rows) and len(rows) >= 2
            cls = 'mailhead' if mail else 'kv'
            if out and out[-1].startswith(f'<table class="{cls}">'):
                out[-1] = out[-1][:-8]; out[-1] += ''.join(f'<tr><th>{inline(k)}</th><td>{inline(v)}</td></tr>' if k else f'<tr><td colspan="2">{inline(v)}</td></tr>' for k, v in rows) + '</table>'; continue
            out.append(f'<table class="{cls}">' + ''.join(f'<tr><th>{inline(k)}</th><td>{inline(v)}</td></tr>' if k else f'<tr><td colspan="2">{inline(v)}</td></tr>' for k, v in rows) + '</table>')
            continue
        para.append(ln.strip()); i += 1
    flush()
    return ''.join(out)

def table(head, rows, foot=None, cls='', raw=False):
    h = f'<table class="dt-tab {cls}">'
    if head: h += '<thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head) + '</tr></thead>'
    h += '<tbody>' + ''.join('<tr>' + ''.join(f'<td>{c if raw else inline(c)}</td>' for c in r) + '</tr>' for r in rows) + '</tbody>'
    if foot: h += '<tfoot>' + ''.join(f'<tr><td colspan="{len(head) - 1}">{inline(a)}</td><td>{inline(b)}</td></tr>' for a, b in foot) + '</tfoot>'
    return h + '</table>'

MANUAL = {
 ('S7-05', 0): '<div class="d-title">GREEN LEAF OFFICE SUPPLIES</div>'
   + '<table class="kv"><tr><th>Invoice #</th><td>20931</td></tr><tr><th>Date</th><td>November 4</td></tr><tr><th>Bill to</th><td>Harmon &amp; Price Accounting</td></tr></table>'
   + table(['Item', 'Qty', 'Unit Price', 'Total'], [['Printer paper (box)', '10', '$25.00', '$250.00'], ['Black ink cartridges', '6', '$30.00', '$180.00'], ['Desk organizers', '4', '$15.00', '$60.00']],
           [('Subtotal', '$490.00'), ('Discount (10%, orders over $400)', '-$49.00'), ('TOTAL', '$441.00')], 'num')
   + '<p>Payment due within 30 days. Late payments are subject to a 2% monthly fee.<br>Thank you for your business!</p>',
 ('S7-13', 0): '<div class="d-title">NORTHSIDE COMMUNITY COLLEGE — Evening Courses for Professionals (Spring Term)</div>'
   + table(['Course', 'Day', 'Time', 'Fee'], [['Business Writing', 'Mondays', '7–9 P.M.', '$180'], ['Presentation Skills', 'Tuesdays', '7–9 P.M.', '$200'], ['Excel for Beginners', 'Wednesdays', '6–8 P.M.', '$160'], ['Project Management', 'Thursdays', '7–9 P.M.', '$240']])
   + '<p>All courses run for eight weeks starting March 3. Register before February 15 to receive a 15% early registration discount.</p>',
 ('S7-14', 0): '<div class="d-title">TRAVEL ITINERARY — Daniel Okafor, Sales Director</div>'
   + table(['Date', 'Schedule'], [[d, f'<b>{a}</b><br><small>{b}</small>'] for d, a, b in [['Mon, May 12', 'Flight TP 318', 'Taipei → Osaka・Departs 8:20 A.M.・Arrives 11:50 A.M.'], ['Mon, May 12', 'Meeting with Hanshin Retail', '3:00 P.M.'], ['Tue, May 13', 'Trade fair', 'Osaka International Exhibition Center (all day)'], ['Wed, May 14', 'Flight TP 321', 'Osaka → Taipei・Departs 6:10 P.M.']]], raw=True),}

def main(folder, out):
    res = {}
    for n, S in enumerate(load(folder, 'p6').S, 1):
        res[f'S6-{n:02d}'] = [[S['t'].split('：')[0], fmt(S['h'])]]
    for n, S in enumerate(load(folder, 'p7').S, 1):
        sid = f'S7-{n:02d}'
        res[sid] = [[t, MANUAL.get((sid, j)) or fmt(x)] for j, (t, x) in enumerate(S['docs'])]
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('formatted', len(res), 'sets')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
