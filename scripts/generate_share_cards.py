#!/usr/bin/env python3
"""Design-time share-card helper; committed PNGs keep site builds dependency-free."""
import io
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parents[1]
FACES={'head':'barlow-condensed-latin-700-normal.woff2','body':'public-sans-latin-wght-normal.woff2'}
def font(size,face='body'):
    """Decode the site's own WOFF2 fonts (needs fonttools and brotli)."""
    if face not in _DECODED:
        from fontTools.ttLib import TTFont
        source=TTFont(ROOT/'site/assets/fonts'/FACES[face]);source.flavor=None
        buffer=io.BytesIO();source.save(buffer);_DECODED[face]=buffer.getvalue()
    result=ImageFont.truetype(io.BytesIO(_DECODED[face]),size)
    if face=='body':result.set_variation_by_axes([600])
    return result
_DECODED={}
def lines(draw,text,face,width):
    result=[];line=''
    for word in text.split():
        candidate=(line+' '+word).strip()
        if draw.textlength(candidate,font=face)>width and line:result.append(line);line=word
        else:line=candidate
    if line:result.append(line)
    return result

def card(name,title,label,media):
    canvas=Image.new('RGB',(1200,630),'#121416')
    d=ImageDraw.Draw(canvas)
    if media:
        photo=Image.open(ROOT/'site'/media['path']).convert('RGB')
        fit=ImageOps.contain if name=='F002' else ImageOps.fit
        fitted=fit(photo,(520,630));canvas.paste(fitted,(680+(520-fitted.width)//2,(630-fitted.height)//2))
    width=600 if media else 1100
    d.rectangle((0,0,1200,10),fill='#ffc61a')
    d.text((44,44),'DOOMSDAY WATCH',font=font(48,'head'),fill='#ffffff')
    d.text((44,118),label,font=font(22),fill='#ffc61a')
    face=font(76 if media else 104,'head')
    while len(lines(d,title,face,width))*face.size>380:face=font(face.size-2,'head')
    y=164
    for line in lines(d,title,face,width):
        d.text((44,y),line,font=face,fill='#ffffff');y+=face.size
    if media:
        credit='Photo: '+media['credit']
        while d.textlength(credit,font=font(15))>600:credit=credit[:-2]
        d.text((44,588),credit,font=font(15),fill='#b9c0c4')
    canvas.save(ROOT/'site/assets'/f'{name}.png')

if __name__=='__main__':
    media=json.loads((ROOT/'site/media.json').read_text())
    card('share','What raised the risk today, and what is still unproven.','Updated twice daily',None)
    for f in json.loads((ROOT/'site/findings.json').read_text()):
        if f['publication_status']=='published':card(f['id'],f['title'],f['kicker'],media[f['image_id']])
