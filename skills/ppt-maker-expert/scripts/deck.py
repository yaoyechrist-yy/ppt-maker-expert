"""Read and patch a PPTX without round-tripping unrelated package parts."""
import json, posixpath, re, sys, zipfile
from pathlib import Path
from lxml import etree as ET

NS = dict(p='http://schemas.openxmlformats.org/presentationml/2006/main',
          a='http://schemas.openxmlformats.org/drawingml/2006/main',
          r='http://schemas.openxmlformats.org/officeDocument/2006/relationships')
S = Path(__file__).resolve().parent
THEMES = json.loads((S.parent/'templates/themes.json').read_text())

def require(condition, message):
    if not condition:
        raise ValueError(message)

def readxml(z, path):
    return ET.fromstring(z.read(path), ET.XMLParser(resolve_entities=False, no_network=True))

def target(base, value):
    return posixpath.normpath(posixpath.join(posixpath.dirname(base),value)).lstrip('/')

def pages(z):
    require(sum(i.file_size for i in z.infolist())<512*1024**2,'解压内容超过 512 MB')
    require(len(z.namelist())==len(set(z.namelist())),'包内重名')
    main='ppt/presentation.xml'
    pres=readxml(z,main)
    ids={r.get('Id'):target(main,r.get('Target')) for r in readxml(z,'ppt/_rels/presentation.xml.rels')}
    paths=[ids[i.get('{%(r)s}id'%NS)] for i in pres.findall('p:sldIdLst/p:sldId',NS)]
    require(paths and len(paths)==len(set(paths)),'页列表异常')
    size=pres.find('p:sldSz',NS)
    return paths, tuple(int(size.get(k)) for k in ('cx','cy'))

def objects(root):
    for shape in root.findall('.//p:sp',NS):
        meta=shape.find('p:nvSpPr/p:cNvPr',NS)
        ph=shape.find('p:nvSpPr/p:nvPr/p:ph',NS)
        yield shape,meta.get('id'),meta.get('name',''),ph

def content(sp):
    return '\n'.join(''.join(p.itertext()) for p in sp.findall('p:txBody/a:p',NS))

def inspect(root):
    return [dict(id=id_,name=name,placeholder=dict(ph.attrib) if ph is not None else None,
                 text=content(sp)) for sp,id_,name,ph in objects(root)]

def replace(sp,value):
    require(isinstance(value,str) and '\n' not in value and '\r' not in value,'每个字段限一段文字')
    body=sp.find('p:txBody',NS)
    require(body is not None and body.find('.//a:fld',NS) is None,'不能替换非文本或自动编号')
    ps=body.findall('a:p',NS)
    p=ps[0] if ps else ET.SubElement(body,'{%(a)s}p'%NS)
    for other in ps[1:]:
        body.remove(other)
    for item in p.findall('a:br',NS)+p.findall('a:r',NS)[1:]:
        p.remove(item)
    run=p.find('a:r',NS)
    if run is None:
        run=ET.Element('{%(a)s}r'%NS)
        p.insert(int(p.find('a:pPr',NS) is not None),run)
    t=run.find('a:t',NS)
    if t is None:
        t=ET.SubElement(run,'{%(a)s}t'%NS)
    t.text=value

def style(sp,title,colors,font,align):
    for p in sp.findall('p:txBody/a:p',NS):
        if align:
            pp=p.find('a:pPr',NS)
            if pp is None:
                pp=ET.Element('{%(a)s}pPr'%NS)
                p.insert(0,pp)
            pp.set('algn',align)
        for run in p.findall('a:r',NS):
            rp=run.find('a:rPr',NS)
            if rp is None:
                rp=ET.Element('{%(a)s}rPr'%NS)
                run.insert(0,rp)
            if title:
                rp.set('b','1')
                rp.set('sz',str(min(4400,max(2600,int(rp.get('sz',3000))))))
            for f in ['latin','ea']:
                old=rp.find('a:'+f,NS)
                if old is not None:
                    old.set('typeface',font)
                else:
                    idx=next((i for i,e in enumerate(rp) if ET.QName(e).localname in
                              (['ea'] if f=='latin' else [])+['cs','sym','hlinkClick','hlinkMouseOver','rtl','extLst']),len(rp))
                    rp.insert(idx,ET.Element('{'+NS['a']+'}'+f,typeface=font))
            if colors:
                for item in list(rp):
                    if ET.QName(item).localname in ('noFill','solidFill','gradFill','blipFill','pattFill','grpFill'):
                        rp.remove(item)
                fill=ET.Element('{%(a)s}solidFill'%NS)
                ET.SubElement(fill,'{%(a)s}srgbClr'%NS,val=colors['accent' if title else 'ink'])
                rp.insert(int(rp.find('a:ln',NS) is not None),fill)

def edit(z,paths,plan,out):
    wanted=set(plan.get('pages',range(1,len(paths)+1)))
    require(wanted and wanted<=set(range(1,len(paths)+1)),'页码越界')
    slots=plan.get('replace',{}).copy()
    tokens=plan.get('tokens',{})
    remaining=set(tokens)
    patches={}
    align=plan.get('align')
    require(align in (None,'l','ctr','r'),'对齐错误')
    require(plan.get('style') or slots or tokens,'缺少修改内容')
    colors=THEMES[plan['theme']] if 'theme' in plan else None
    for i in sorted(wanted):
        name=paths[i-1]
        root=readxml(z,name)
        if plan.get('style') and colors:
            cs=root.find('p:cSld',NS)
            old=cs.find('p:bg',NS)
            if old is not None:
                cs.remove(old)
            bg=ET.Element('{%(p)s}bg'%NS)
            pr=ET.SubElement(bg,'{%(p)s}bgPr'%NS)
            fill=ET.SubElement(pr,'{%(a)s}solidFill'%NS)
            ET.SubElement(fill,'{%(a)s}srgbClr'%NS,val=colors['bg'])
            cs.insert(0,bg)
        for sp,id_,label,ph in objects(root):
            key=f'{i}:{id_}'
            if key in slots:
                replace(sp,slots.pop(key))
            elif tokens and '{{' in content(sp):
                def subst(m):
                    k=m.group(1)
                    require(k in tokens,'模板缺值 '+k)
                    remaining.discard(k)
                    return tokens[k]
                replace(sp,re.sub(r'\{\{([^{}]+)\}\}',subst,content(sp)))
            if plan.get('style') and content(sp).strip():
                title=(ph is not None and ph.get('type') in ('title','ctrTitle')) or bool(re.match(r'^(title|标题)',label,re.I))
                style(sp,title,colors,plan.get('font','Hiragino Sans GB'),align)
        patches[name]=ET.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
    require(not slots and not remaining,f'未命中字段 {list(slots)+list(remaining)}')
    require(out.suffix.lower()=='.pptx','输出须为 .pptx')
    with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED) as result:
        for name in z.namelist():
            result.writestr(name,patches[name] if name in patches else z.read(name))

if __name__=='__main__':
    op,source,*args=sys.argv[1:]
    path=Path(source).resolve()
    require(path.suffix.lower()=='.pptx','只支持 PPTX')
    with zipfile.ZipFile(path) as z:
        paths,size=pages(z)
        if op=='inspect':
            print(json.dumps({i+1:inspect(readxml(z,n)) for i,n in enumerate(paths)},ensure_ascii=False,indent=2))
        elif op=='edit':
            edit(z,paths,json.loads(Path(args[0]).read_text()),Path(args[1]))
        elif op=='check':
            from review import review
            review(path,z,paths,size,Path(args[0]).resolve())
