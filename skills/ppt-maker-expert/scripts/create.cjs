'use strict';
const fs = require('node:fs');
const path = require('node:path');
const Pptx = require('pptxgenjs');
const themes = require('../templates/themes.json');
const assert = require('node:assert/strict');
const [src, out] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(src,'utf8'));
assert(out?.toLowerCase().endsWith('.pptx') && !fs.existsSync(out), '需要未占用的 .pptx 输出路径');
assert(Array.isArray(spec.slides) && spec.slides.length, '缺少页面');
const theme = spec.theme || 'business';
assert(Object.hasOwn(themes,theme),'未知主题');
const c = {...themes[theme], ...spec.colors};
assert(Object.values(c).every(v=>/^[0-9a-f]{6}$/i.test(v)), '颜色须为六位十六进制');
const ppt = new Pptx(), W = 13.33333, font = spec.font || 'Hiragino Sans GB';
ppt.layout = 'LAYOUT_WIDE';
ppt.title = spec.slides[0].title;
ppt.author = 'PPT 制作专家';
ppt.theme = {headFontFace:font,bodyFontFace:font,lang:'zh-CN'};
function width(t) {return [...t].reduce((n,a)=>n+(a.charCodeAt(0)>255?1:0.58),0)}
function draw(d,i) {
  const s = ppt.addSlide();
  s.background={color:c.bg};
  function txt(str,x,y,w,h,size,opts={}) {
    assert(typeof str==='string' && str.trim(), '第 '+(i+1)+' 页缺文字');
    const lines = str.split('\n').reduce((n,t)=>n+Math.max(1,Math.ceil(width(t)*size/(w*69))),0);
    assert(lines*size*1.28 <= h*72+3,'第 '+(i+1)+' 页文字过长，请缩写或拆页：'+str);
    s.addText(str,{x,y,w,h,fontFace:font,fontSize:size,color:c.ink,margin:0,
      paraSpaceAfter:0,paraSpaceBefore:0,valign:'middle',lang:'zh-CN',...opts});
  }
  const line=(x,y,w,color=c.rule)=>s.addShape(ppt.ShapeType.line,{x,y,w,h:0,line:{color,width:1.2}});
  const tag = {color:c.accent,bold:true};
  if (d.notes) s.addNotes(d.notes);
  if (d.kind==='cover' || d.kind==='statement'){
    txt(d.label||spec.label||'PRESENTATION',.82,.62,11.7,.47,16,tag);
    line(.82,1.36,11.65);
    txt(d.title,.78,2.03,11.8,2.16,49,{bold:true,objectName:'Title'});
    txt(d.body,.83,4.55,11.45,1.35,23,{color:c.detail});
    line(.82,6.64,2.2,c.accent);
    return;
  }
  txt(d.label||spec.label||'PRESENTATION',.76,.35,10,.45,14,tag);
  txt(String(i+1).padStart(2,'0'),11.6,.35,.95,.45,14,{align:'right',color:c.detail});
  txt(d.title,.72,.97,11.9,.85,33,{bold:true,objectName:'Title'});
  line(.76,2.06,11.8);
  if (d.source) txt(d.source,.78,6.88,11.72,.4,11,{color:c.detail});
  if (d.kind==='table') {
    const rows=d.rows, cols=rows[0].length;
    assert(cols>=2 && cols<=6 && rows.length>=2 && rows.length<=6);
    const data=rows.map((row,j)=>{
      assert(row.length===cols,'表格列数不一致');
      return row.map(t=>({text:String(t),options:{fill:j?(j%2?c.soft:c.bg):c.ink,
        bold:!j,color:j?c.ink:c.bg}}));
    });
    s.addTable(data,{x:.76,y:2.53,w:11.8,h:3.85,rowH:3.85/data.length,margin:.13,
      autoPage:false,fontFace:font,fontSize:17,valign:'middle',border:{type:'none'}});
  } else if(d.kind==='chart') {
    assert(d.labels.length>1 && d.labels.length===d.values.length && d.values.every(Number.isFinite));
    s.addChart(d.line?ppt.ChartType.line:ppt.ChartType.bar,[{name:d.unit,labels:d.labels,values:d.values}],
      {x:.8,y:2.45,w:7,h:4.08,barDir:'col',showValue:true,showLegend:false,
       chartColors:[c.accent],valAxisLabelColor:c.detail,catAxisLabelColor:c.detail,
       valAxisLabelFontFace:font,catAxisLabelFontFace:font,dataLabelColor:c.ink,
       dataLabelPosition:'outEnd',dataLabelFormatCode:d.format||'General',dataLabelFormatBold:true,
       dataLabelFormatFontSize:14,catAxisLabelFontSize:13,valGridLine:{color:c.rule,size:.6}});
    txt(d.unit,8.34,2.6,4.1,.82,18,tag);
    txt(d.body,8.34,3.54,4,2.58,21);
  } else if (d.kind==='photo') {
    const file=path.resolve(path.dirname(src),d.image);
    assert(/\.(png|jpe?g)$/i.test(file) && fs.statSync(file).isFile());
    s.addImage({path:file,x:.76,y:2.5,w:6.9,h:3.89,altText:d.alt||d.title});
    txt(d.body,8.12,2.52,4.24,3.8,21);
  } else {
    assert(['list','split'].includes(d.kind),'未知版式');
    const n=d.items.length;
    assert(n>0 && n<=4);
    const offset=d.kind==='split'?5.4:0, step=4.38/n;
    if(offset) txt(d.body,.74,2.59,4.55,3.43,31,{bold:true,color:c.accent});
    d.items.forEach(([a,b],j)=>{
      const y=2.27+step*j;
      if(j) line(.77+offset,y,11.77-offset);
      txt(String(j+1).padStart(2,'0'),.78+offset,y,.64,step,15,tag);
      txt(a,1.55+offset,y,2.71,step,20,{bold:true});
      txt(b,4.46+offset,y,8.02-offset,step,18,{color:c.detail});
    });
  }
}
spec.slides.forEach(draw);
ppt.write({outputType:'nodebuffer'}).then(buf=>fs.writeFileSync(out,buf,{flag:'wx'}));
