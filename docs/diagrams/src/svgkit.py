from xml.sax.saxutils import escape
INK='#1f2937'; QUIET='#6b7280'; EDGE='#555555'; GRID='#d1d5db'; ACC='#2f6fd0'; ACCF='#dce8fa'
class S:
    def __init__(s,w,h,title,desc=''):
        s.w,s.h=w,h; s.items=[]
        s.items.append(f'<title>{escape(title)}</title>')
    def rect(s,x,y,w,h,rx=8,fill='none',stroke=EDGE,sw=1.25,dash=None):
        d=f' stroke-dasharray="{dash}"' if dash else ''
        s.items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')
    def text(s,x,y,t,size=13,weight=400,anchor='start',fill=INK):
        s.items.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill}">{escape(t)}</text>')
    def path(s,d,arrow=False,both=False,dash=None,stroke=EDGE,sw=1.25):
        m=' marker-end="url(#a)"' if arrow else ''
        m+=' marker-start="url(#a)"' if both else ''
        da=f' stroke-dasharray="{dash}"' if dash else ''
        s.items.append(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}"{m}{da}/>')
    def ellipse(s,cx,cy,rx,ry):
        s.items.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="white" stroke="{EDGE}" stroke-width="1.25"/>')
    def box(s,x,y,w,h,name,sub=None,main=False,dash=None):
        s.rect(x,y,w,h,8,ACCF if main else 'white',ACC if main else EDGE,2 if main else 1.25,dash)
        cx=x+w/2
        if sub is None: s.text(cx,y+h/2+5,name,13,600,'middle')
        else:
            s.text(cx,y+h/2-3,name,13,600,'middle'); s.text(cx,y+h/2+14,sub,11.5,400,'middle',QUIET)
    def save(s,path):
        hdr=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" width="{s.w*1.5}" height="{s.h*1.5}" font-family="Helvetica, Arial, sans-serif">'
        defs='<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#555555"/></marker></defs>'
        bg=f'<rect width="{s.w}" height="{s.h}" fill="white"/>'
        open(path,'w').write(hdr+defs+bg+''.join(s.items)+'</svg>')
