import itertools, json, os, re, subprocess, tempfile
from pathlib import Path
from PIL import Image
from deck import NS,readxml,require,target,content

def compact(t):
    return re.sub(r'\s+','',t)

def geometry(root,size):
    boxes=[]
    for shape in root.findall('p:cSld/p:spTree/*',NS):
        tr=shape.find('p:spPr/a:xfrm',NS)
        if tr is None:
            tr=shape.find('p:xfrm',NS)
        if tr is None:
            continue
        pos=tr.find('a:off',NS)
        ext=tr.find('a:ext',NS)
        if pos is None or ext is None:
            continue
        x,y=int(pos.get('x')),int(pos.get('y'))
        w,h=int(ext.get('cx')),int(ext.get('cy'))
        desc=content(shape).strip()[:18] or shape.tag.split('}')[-1]
        if min(x,y)<-9144 or x+w>size[0]+9144 or y+h>size[1]+9144:
            yield '越界 '+desc
        if w*h>0 and (content(shape).strip() or desc in ('pic','graphicFrame')):
            boxes.append((x,y,x+w,y+h,desc))
    for a,b in itertools.combinations(boxes,2):
        area=lambda box:(box[2]-box[0])*(box[3]-box[1])
        overlap=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
        if overlap>min(area(a),area(b))*.08:
            yield f'疑似遮挡 {a[4]} / {b[4]}'

def review(path,z,paths,size,out):
    native=Path(os.environ['PPT_RUNTIME'])/'native'
    office=native/'libreoffice-headless/libreoffice/LibreOfficeDev.app/Contents/MacOS/soffice'
    pop=native/'poppler'
    warnings=[]
    for name in z.namelist():
        if not name.endswith('.rels'):
            continue
        rels=readxml(z,name)
        for r in rels:
            kind=r.get('Type','').split('/')[-1]
            if r.get('TargetMode')=='External':
                require(kind=='hyperlink','含外联资源，请先嵌入或移除后再渲染')
            elif kind=='image':
                base=name.replace('_rels/','')[:-5]
                if target(base,r.get('Target')) not in z.namelist():
                    warnings.append('缺图 '+name)
    out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([office,'-env:UserInstallation='+Path(tmp).as_uri(),'--headless',
                        '--convert-to','pdf','--outdir',out,path],timeout=120,check=True)
    pdf=out/(path.stem+'.pdf')
    require(pdf.is_file(),'没有生成 PDF')
    subprocess.run([pop/'bin/pdftoppm','-scale-to','1440','-png',pdf,out/'slide'],timeout=180,check=True)
    pages=sorted(out.glob('slide-*.png'))
    require(len(paths)==len(pages),'渲染页数不符，请检查隐藏页')
    text=subprocess.check_output([pop/'poppler/bin/pdftotext','-raw',pdf,'-'],timeout=30).decode().split('\f')
    cols=2 if len(paths)>1 else 1
    board=Image.new('RGB',(cols*494,((len(paths)+cols-1)//cols)*284),'#ced3d4')
    for j,name in enumerate(paths):
        root=readxml(z,name)
        issues=list(geometry(root,size))
        for t in root.findall('.//a:t',NS):
            value=compact(t.text or '')
            if '{{' in value or '}}' in value:
                issues.append('疑似未填字段 '+value[:25])
            if len(value)>1 and value not in compact(text[j]):
                issues.append('请核对渲染文字 '+value[:25])
        with Image.open(pages[j]) as im:
            if im.convert('L').getextrema()[0]==im.convert('L').getextrema()[1]:
                issues.append('空白页')
            im.thumbnail((480,270))
            board.paste(im,(7+(j%cols)*494,7+j//cols*284))
        warnings.extend(f'第 {j+1} 页 {m}' for m in issues)
    board.save(out/'overview.png')
    report=json.dumps(dict(pages=len(paths),warnings=warnings),ensure_ascii=False,indent=2)
    (out/'report.json').write_text(report)
    print(report)
    if warnings:
        raise SystemExit(2)
