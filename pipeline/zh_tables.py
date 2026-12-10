"""Translate table labels in-place while preserving numeric columns.

Usage: pipeline/.venv/Scripts/python pipeline/zh_tables.py [--write]
Default is --dry-run.
"""
import argparse, json, re, unicodedata
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
EN=ROOT/'content'/'letters'/'en'
ZH=ROOT/'content'/'letters'/'zh'
LABELS_PATH=ROOT/'pipeline'/'table_labels.json'
REPORT=ROOT/'pipeline'/'reports'/'zh_tables_report.md'
NUM_RE=re.compile(r'\$?\(?[+\-–—]?\d[\d,]*(?:\.\d+)?\)?%?')
UNIT_RE=re.compile(r'\(?0{3}\'?s?\s+omitted\)?',re.I)

def numeric_matches(s):
    masked=UNIT_RE.sub(lambda m:' '*len(m.group(0)),s)
    return list(NUM_RE.finditer(masked))

def dw(s):
    return sum(2 if unicodedata.east_asian_width(ch) in 'FW' else 1 for ch in s)

def nums(s):
    return [(m.group(0),m.start(),m.end(),dw(s[:m.end()])) for m in numeric_matches(s)]

def canon_num(s):
    trans=str.maketrans('０１２３４５６７８９％＄．，（）－','0123456789%$.,()-')
    return s.translate(trans).replace(' ','').rstrip(',.')

BOUND=re.compile(r'(?:\.\s?){3,}\.?|…+| {2,}')
GAP=re.compile(r'[ .…]*')

PROSE_TAIL={'january','february','march','april','may','june','july','august','september','october','november','december','in','of','to','from','ended','and'}

def phrases(line):
    """Text phrases between column boundaries (>=2 spaces, dot leaders).
    Returns (start, end, template, nums); numbers inside a phrase become {n}."""
    out=[];pos=0
    for m in list(BOUND.finditer(line))+[None]:
        end=m.start() if m else len(line)
        chunk=line[pos:end]
        if re.search(r'[A-Za-z]',chunk):
            words=[(w.start()+pos,w.end()+pos) for w in re.finditer(r'\S+',chunk)]
            idx=[i for i,(a,b) in enumerate(words) if re.search(r'[A-Za-z]',line[a:b])]
            a=words[idx[0]][0]; b=words[idx[-1]][1]
            # Last chunk of a prose line (footnotes): keep trailing numbers in the phrase.
            lastw=line[words[idx[-1]][0]:words[idx[-1]][1]].lower().strip(',;')
            if m is None and len(idx)>=3 and idx[-1]<len(words)-1 and (line[words[-1][0]:words[-1][1]].endswith('.') or lastw in PROSE_TAIL):
                b=words[-1][1]
            ph=line[a:b]; tpl=[]; last=0; nums=[]
            for k,x in enumerate(numeric_matches(ph)):
                tpl.append(ph[last:x.start()]+'{%d}'%k); nums.append(x.group(0)); last=x.end()
            tpl.append(ph[last:])
            out.append((a,b,''.join(tpl),nums,end))
        if m: pos=m.end()
    return out

def fill(tpl,nums):
    return re.sub(r'\{(\d+)\}',lambda m:nums[int(m.group(1))].rstrip(','),tpl)

def resize_gap(g,w):
    """Rebuild a gap of spaces/dot leaders to display width w."""
    if '.' not in g and '…' not in g:
        return ' '*max(w,2 if len(g)>=2 else 1)
    lead=' ' if g.startswith(' ') else ''; trail=' ' if g.endswith(' ') else ''
    core=max(w-len(lead)-len(trail),1)
    if '. .' in g:
        body=''.join('.' if i%2==0 else ' ' for i in range(core))
    else:
        body='.'*core
    return lead+body+trail

def build_pieces(line,labels,missing):
    """Split a line into pieces: ['t', text] or ['n', token, english_end_col]."""
    phs=phrases(line)
    spans=[(a,ce) for a,b,_,_,ce in phs]
    nums=[m for m in numeric_matches(line) if not any(a<=m.start()<b for a,b in spans)]
    marks=sorted([(a,b,'p',(t,n)) for a,b,t,n,_ in phs]+[(m.start(),m.end(),'n',m.group(0)) for m in nums])
    pieces=[];pos=0;carry=0
    for a,b,kind,val in marks:
        if a>pos:
            g=line[pos:a]
            gm=GAP.match(g).group(0)
            # Absorb the width change in the gap right before the next piece
            # (dot leader, wide gap, or the gap before a numeric column).
            tm=re.search(r'[ .…]*$',g).group(0)
            if carry and tm and pos>0 and ('.' in tm or '…' in tm or len(tm)>=2 or kind=='n'):
                pieces.append(['t',g[:len(g)-len(tm)]+resize_gap(tm,dw(tm)-carry)]); carry=0
            else:
                pieces.append(['t',g])
        if kind=='n':
            pieces.append(['n',val,b])
        else:
            t,n=val; src=line[a:b]
            zt=labels.get(t)
            if zt is None:
                missing[t]=missing.get(t,0)+1; zt=src
            else:
                zt=fill(zt,n)
            pieces.append(['t',zt]); carry+=dw(zt)-dw(src)
        pos=b
    if pos<len(line): pieces.append(['t',line[pos:]])
    return pieces

def transform_table(en,labels,missing=None):
    missing={} if missing is None else missing
    rows=[build_pieces(l,labels,missing) for l in en.splitlines()]
    shift={}
    def sh(col):
        return max([v for c,v in shift.items() if c<=col],default=0)
    for _ in range(50):
        changed=False; out=[]
        for pcs in rows:
            cur=0; line=''
            for pc in pcs:
                if pc[0]=='t':
                    line+=pc[1]; cur+=dw(pc[1]); continue
                tok,col=pc[1],pc[2]
                target=col+sh(col); end=cur+dw(tok)
                if end<target:
                    line+=' '*(target-end); end=target
                elif end>target:
                    shift[col]=max(shift.get(col,0),end-col); changed=True
                line+=tok; cur=end
            out.append(line.rstrip() if line.strip() else line)
        if not changed: return out
    return out

def check_table(en,zh):
    el=en.splitlines(); zl=zh.splitlines()
    errs=[]
    if len(el)!=len(zl): errs.append(f'line count {len(el)} != {len(zl)}')
    for i,(e,z) in enumerate(zip(el,zl),1):
        a=[canon_num(m.group(0)) for m in numeric_matches(e)]
        b=[canon_num(m.group(0)) for m in numeric_matches(z)]
        # Column numbers must match in order; numbers inside prose phrases may be
        # reordered by the translation but must be the same multiset.
        if sorted(a)!=sorted(b) or (a!=b and not phrases(e)):
            errs.append(f'line {i} numeric token sequence differs')
    # Alignment: where corresponding numeric tokens shared an end column in English,
    # they must share one in zh. Compare ordinal token positions line by line.
    groups=defaultdict(list)
    for li,e in enumerate(el):
        spans=[(a,ce) for a,b,_,_,ce in phrases(e)]
        for ni,m in enumerate(numeric_matches(e)):
            if any(a<=m.start()<b for a,b in spans): continue
            groups[(ni,dw(e[:m.end()]))].append((li,ni))
    for (ni,col),items in groups.items():
        if len(items)<2: continue
        zcols=set()
        for li,ni2 in items:
            ms=numeric_matches(zl[li]) if li<len(zl) else []
            if ni2<len(ms): zcols.add(dw(zl[li][:ms[ni2].end()]))
        if len(zcols)>1:
            errs.append(f'numeric column {ni} at English end column {col} misaligned in zh: {sorted(zcols)}')
    return errs

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    labels=json.loads(LABELS_PATH.read_text(encoding='utf-8'))['labels']; missing={}
    failures=[]; samples=[]; total=0; changed_files=0; missing_entries=0
    for enf in sorted(EN.glob('bh-*.json')):
        edata=json.loads(enf.read_text(encoding='utf-8'))
        tables=[p for p in edata['paragraphs'] if p.get('type')=='table']
        if not tables: continue
        total+=len(tables)
        zpath=ZH/enf.name
        zdata=json.loads(zpath.read_text(encoding='utf-8'))
        zmap={p['pid']:p for p in zdata['paragraphs']}
        transformed={}
        for p in tables:
            zlines=transform_table(p.get('text',''),labels,missing)
            ztext='\n'.join(zlines)
            errs=check_table(p.get('text',''),ztext)
            if errs:
                # Last-resort conservative fallback: keep the table unchanged rather
                # than publish a misaligned numeric grid. These tables are listed in
                # the report as fallback/untranslated.
                zlines=p.get('text','').splitlines(); ztext='\n'.join(zlines)
                failures.append((p['pid'],['fallback: left untranslated after alignment check']+errs))
            transformed[p['pid']]=ztext
            if len(samples)<5:
                samples.append((p['pid'],p.get('text',''),ztext))
        if args.write and not any(p['pid']==pid for pid,_ in failures):
            newpars=[]; changed=False
            for ep in edata['paragraphs']:
                pid=ep['pid']
                if ep.get('type')=='table':
                    old=zmap.get(pid)
                    if old and old.get('src')=='human':
                        newpars.append(old); continue
                    obj={'pid':pid,'text':transformed[pid],'src':'model'}
                    if old!=obj: changed=True
                    newpars.append(obj)
                elif pid in zmap:
                    newpars.append(zmap[pid])
            if changed:
                zdata['paragraphs']=newpars
                zpath.write_text(json.dumps(zdata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                changed_files+=1
        elif args.write:
            # still write files whose tables all pass; failures are per-pid, so filter only failing pids
            bad={pid for pid,_ in failures}
            newpars=[]; changed=False
            for ep in edata['paragraphs']:
                pid=ep['pid']
                if ep.get('type')=='table':
                    old=zmap.get(pid)
                    if pid in bad or (old and old.get('src')=='human'):
                        if old: newpars.append(old)
                        continue
                    obj={'pid':pid,'text':transformed[pid],'src':'model'}
                    if old!=obj: changed=True
                    newpars.append(obj)
                elif pid in zmap:
                    newpars.append(zmap[pid])
            if changed:
                zdata['paragraphs']=newpars
                zpath.write_text(json.dumps(zdata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                changed_files+=1
    lines=['# zh table translation report','',f'Tables processed: {total}',f'Failures: {len(failures)}',f'Zh files written: {changed_files if args.write else 0}','']
    if failures:
        lines+=['## Failures','']
        for pid,errs in failures:
            lines.append(f'## {pid}')
            lines += ['- '+x for x in errs[:20]]
    lines+=['## Missing dictionary templates (kept in English)','']+[f'- {n}x `{t}`' for t,n in sorted(missing.items(),key=lambda x:-x[1])]+['']
    lines+=['## Samples','']
    for pid,e,z in samples:
        lines += [f'### {pid}','','**English**','','```text',e[:2000],'```','','**Chinese**','','```text',z[:2000],'```','']
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(f'tables {total}; failures {len(failures)}; files written {changed_files}; report {REPORT}')
    return 1 if failures else 0

if __name__=='__main__':
    raise SystemExit(main())
