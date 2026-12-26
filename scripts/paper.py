"""scan DOCX workdir | apply DOCX mapping.json new.docx. Use explicit paragraph IDs."""
import sys,io,json,posixpath,hashlib,re
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from copy import deepcopy
from datetime import datetime,timezone
from lxml import etree as E
from PIL import Image
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
WP='http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
w=lambda tag:'{'+W+'}'+tag
emb='{'+R+'}embed'
S=E.SubElement
def check(cond,msg):
    if not cond: raise ValueError(msg)
def xml(data):
    return E.fromstring(data,E.XMLParser(resolve_entities=False,no_network=True))
def resolve(part,target):
    return posixpath.normpath(posixpath.join(posixpath.dirname(part),target)).lstrip('/')
def digest(data):return hashlib.sha256(data).hexdigest()
def text(p):return ''.join(t.text or '' for t in p.iter(w('t')))
def picture_size(run,width,sz):
    for tag in ['{'+WP+'}extent','{'+A+'}xfrm/{'+A+'}ext']:
        item=run.find('.//'+tag)
        check(item is not None,'Missing extent')
        item.set('cx',str(width));item.set('cy',str(round(width*sz[1]/sz[0])))
mode,src,config,*args=sys.argv[1:]
source=Path(src).read_bytes()
z=ZipFile(io.BytesIO(source))
docname='word/document.xml';relname='word/_rels/document.xml.rels'
doc=xml(z.read(docname));rel=xml(z.read(relname))
ps=list(doc.iter(w('p')))
def imagepath(blip):
    rid=blip.get(emb)
    rr=next(x for x in rel if x.get('Id')==rid)
    check(rr.get('TargetMode')!='External','External picture')
    return resolve(docname,rr.get('Target'))
def blips(p):return list(p.iter('{'+A+'}blip'))
base=Path(config)
if mode=='scan':
    base.mkdir(parents=True,exist_ok=True)
    records=[]
    with (base/'text.txt').open('w',encoding='utf8') as f:
        for i,p in enumerate(ps):
            print(i,text(p),file=f)
            if not blips(p) and not any(p.iter(w('pict'))):continue
            above=next((text(x) for x in reversed(ps[max(i-4,0):i]) if text(x).strip()),'')
            below=next((text(x) for x in ps[i+1:i+5] if text(x).strip()),'')
            print(i,len(blips(p)),above[-40:],below[:55])
            for j,b in enumerate(blips(p)):
                if not b.get(emb):continue
                name=imagepath(b)
                (base/f'original-{i}-{j}{Path(name).suffix}').write_bytes(z.read(name))
            records.append(dict(p=i,caption=below[:100],png=''))
    (base/'map.json').write_text(json.dumps(dict(sha256=digest(source),figures=records),ensure_ascii=False,indent=2),encoding='utf8')
    sys.exit()
check(mode=='apply' and len(args)==1,'apply DOCX map.json new.docx')
out=Path(args[0])
check(not out.exists() and out.suffix.lower()=='.docx','Use a fresh DOCX filename')
mapping=json.loads(base.read_text(encoding='utf8'))
check(mapping['sha256']==digest(source),'Source changed. Rescan latest file.')
ct=xml(z.read('[Content_Types].xml'))
names=set(z.namelist())
parts={}
def addrel(root,kind,target):
    rid='rId'+str(max([int(a.get('Id')[3:]) for a in root if re.fullmatch('rId[0-9]+',a.get('Id',''))]+[0])+1)
    S(root,root.tag.replace('}Relationships','}Relationship'),Id=rid,Type=R+'/'+kind,Target=target)
    return rid
cname='word/comments.xml';crname='word/_rels/comments.xml.rels'
if cname in names:
    cs=xml(z.read(cname))
    check(any(x.get('Type')==R+'/comments' and resolve(docname,x.get('Target'))==cname for x in rel),'Check comment relationships')
else:
    check(not any(x.get('Type')==R+'/comments' for x in rel),'Nonstandard comments part')
    cs=E.Element(w('comments'),nsmap={'w':W,'r':R,'wp':WP})
    addrel(rel,'comments','comments.xml')
    S(ct,'{'+ct.nsmap[None]+'}Override',PartName='/word/comments.xml',ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml')
cr=xml(z.read(crname)) if crname in names else E.Element(rel.tag,nsmap=rel.nsmap)
if not any(x.get('Extension','').lower()=='png' for x in ct):
    ct.insert(0,E.Element('{'+ct.nsmap[None]+'}Default',Extension='png',ContentType='image/png'))
cid=max([int(x.get(w('id'))) for x in cs.iter(w('comment'))]+[-1])
picid=max([int(x.get('id')) for tree in [doc,cs] for x in tree.iter('{'+WP+'}docPr')]+[0])
checks={}
for row in mapping['figures']:
    if not row.get('png'):continue
    i=row['p'];check(0<=i<len(ps) and i not in checks,'Invalid paragraph index')
    p=ps[i];caption=row['caption'].strip()
    check(caption and any(caption in text(a) for a in ps[max(0,i-4):i+5]),f'Caption mismatch at {i}')
    check(len(blips(p))==1 and len(list(p.iter(w('drawing'))))==1,'Handle grouped, fallback or multiple drawings separately')
    b=blips(p)[0];run=next(b.iterancestors(w('r')))
    check(run.getparent()==p and len(run.findall(w('drawing')))==1 and not text(run) and run.find('.//{*}inline') is not None,'Handle anchored or mixed content separately')
    check(not len(b) and not run.findall('.//{*}hlinkClick'),'Inspect alternate images, effects or links')
    original=imagepath(b);raw=z.read(original);old=deepcopy(run)
    with Image.open(io.BytesIO(raw)) as im:sz=im.size
    path=base.parent/row['png'];data=path.read_bytes()
    with Image.open(io.BytesIO(data)) as im:
        check(im.format=='PNG' and im.width>0,'Expected PNG')
        size=im.size;im.verify()
    media='media/diagram-'+digest(data)[:24]+'.png'
    check('word/'+media not in names or z.read('word/'+media)==data,'Media name collision')
    parts['word/'+media]=data
    b.set(emb,addrel(rel,'image',media))
    for crop in run.findall('.//{*}srcRect'):crop.getparent().remove(crop)
    width=int(run.find('.//{*}extent').get('cx'))
    if row.get('width_cm'):width=round(float(row['width_cm'])*360000)
    picture_size(run,width,size)
    # Keep the original from the first pass when revising our own annotated figure.
    previous=None
    begin,finish=run.getprevious(),run.getnext()
    if begin is not None and finish is not None and begin.tag==w('commentRangeStart') and finish.tag==w('commentRangeEnd') and begin.get(w('id'))==finish.get(w('id')):
        previous=next((c for c in cs.iter(w('comment')) if c.get(w('id'))==begin.get(w('id')) and c.get(w('author'))=='Codex' and text(c)==caption+'原图' and len(blips(c))==1),None)
    if previous is not None:
        oldrid=blips(previous)[0].get(emb)
        target=next(x.get('Target') for x in cr if x.get('Id')==oldrid)
        checks[i]=(previous.get(w('id')),z.read(resolve(cname,target)),data)
        continue
    cid+=1;picid+=1
    old.find('.//{*}blip').set(emb,addrel(cr,'image',posixpath.relpath(original,'word')))
    for tag in ['docPr','cNvPr']:
        item=old.find('.//{*}'+tag)
        if item is not None:item.set('id',str(picid));item.set('name',caption+'原图')
    for x in old.iter():
        for key in list(x.attrib):
            if key.endswith(('}anchorId','}editId')):del x.attrib[key]
    for crop in old.findall('.//{*}srcRect'):crop.getparent().remove(crop)
    picture_size(old,min(2052000,int(2880000*sz[0]/sz[1])),sz)
    attrs={w('id'):str(cid)}
    c=S(cs,w('comment'),{**attrs,w('author'):'Codex',w('initials'):'C',w('date'):datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')})
    cp=S(c,w('p'));S(S(cp,w('r')),w('annotationRef'))
    t=S(cp,w('r'));pr=S(t,w('rPr'));S(pr,w('rFonts'),{w('eastAsia'):'宋体'});S(pr,w('sz'),{w('val'):'20'})
    S(t,w('t')).text=caption+'原图'
    pic=S(c,w('p'));S(S(pic,w('pPr')),w('spacing'),{w('line'):'240',w('lineRule'):'auto'});pic.append(old)
    start=E.Element(w('commentRangeStart'),attrs);end=E.Element(w('commentRangeEnd'),attrs)
    run.addprevious(start);run.addnext(end)
    ref=E.Element(w('r'));S(ref,w('commentReference'),attrs);end.addnext(ref)
    checks[i]=(str(cid),raw,data)
check(checks,'No figures selected')
for key,tree in [(docname,doc),(relname,rel),(cname,cs),(crname,cr),('[Content_Types].xml',ct)]:
    parts[key]=E.tostring(tree,encoding='UTF-8',xml_declaration=True,standalone=True)
buf=io.BytesIO()
with ZipFile(buf,'w',ZIP_DEFLATED) as dest:
    for name in z.namelist():
        if name not in parts:dest.writestr(name,z.read(name))
    for name,data in parts.items():dest.writestr(name,data)
with ZipFile(buf) as result:
    check(result.testzip() is None,'Invalid archive')
    body=xml(result.read(docname));comments=xml(result.read(cname))
    check(text(body)==text(xml(z.read(docname))),'Body text changed')
    for i,(ident,raw,data) in checks.items():
        p=list(body.iter(w('p')))[i]
        c=next(c for c in comments if c.get(w('id'))==ident)
        for tag in ['commentRangeStart','commentRangeEnd','commentReference']:
            check(any(t.get(w('id'))==ident for t in p.iter(w(tag))),'Bad anchor')
        for obj,rels,binary in [(p,relname,data),(c,crname,raw)]:
            rid=blips(obj)[0].get(emb)
            target=next(x.get('Target') for x in xml(result.read(rels)) if x.get('Id')==rid)
            check(result.read(resolve(docname,target))==binary,'Picture mismatch')
check(digest(Path(src).read_bytes())==mapping['sha256'],'Source changed during editing')
with out.open('xb') as handle:handle.write(buf.getvalue())
print('Verified replacements and original-image comments:',len(checks))
