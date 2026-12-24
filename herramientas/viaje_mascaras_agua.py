import numpy as np, json
from PIL import Image, ImageDraw, ImageFilter
import os
V=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sitio','viaje')+'/'
W,H=512,288
P={  # polígonos de agua (x,y entre 0 y 1) y zonas a excluir
"01-arica":{"in":[[(0,.5),(.26,.5),(.24,.6),(.2,.63),(.05,.66),(0,.67)],[(0,.74),(.3,.74),(.33,.76),(.4,.8),(.48,.9),(.53,1),(0,1)]]},
"02-iquique":{"in":[[(0,.44),(.22,.44),(.3,.5),(.38,.53),(.44,.58),(.42,.65),(.35,.75),(.25,.83),(.1,.9),(0,.95)]]},
"03-antofagasta":{"in":[[(.52,.43),(1,.38),(1,.85),(.8,.95),(.6,.95),(.3,.9),(.22,.6),(.3,.52)]]},
"05-la-serena":{"in":[[(0,.5),(1,.5),(.75,.53),(.6,.58),(.3,.66),(0,.72)]],"out":[[(.37,.36),(.45,.36),(.45,.72),(.37,.72)]]},
"06-vina-del-mar":{"in":[[(0,.28),(.38,.28),(.3,.36),(.25,.42),(.15,.5),(.05,.58),(0,.62)]],"out":[[(.24,.29),(.33,.29),(.33,.38),(.24,.38)]]},
"08-talcahuano":{"in":[[(.03,.42),(.75,.38),(.9,.42),(.7,.5),(.68,.55),(.75,.65),(1,.7),(1,1),(.3,1),(.25,.95),(.1,.8),(.05,.6)]],"out":[[(.25,.55),(.64,.6),(.64,.87),(.3,.76)],[(.0,.48),(.24,.48),(.24,.6),(0,.6)],[(.02,.6),(.22,.6),(.22,.68),(.02,.68)],[(.17,.75),(.42,.75),(.42,.84),(.17,.84)]]},
"09-villarrica":{"in":[[(.14,.62),(.3,.54),(.65,.53),(.85,.57),(.9,.64),(.78,.72),(.6,.86),(.35,.87),(.18,.8)]]},
"10-valdivia":{"in":[[(.48,.6),(.62,.55),(.7,.5),(.85,.47),(.98,.49),(.8,.6),(.72,.66),(.75,.75),(.9,.85),(1,.95),(1,1),(.25,1),(.38,.85),(.45,.72)],[(0,.42),(.17,.41),(.15,.46),(0,.5)]],"out":[[(.41,.53),(.71,.53),(.71,.61),(.41,.61)],[(.29,.77),(.38,.77),(.38,.87),(.29,.87)]]},
"11-puerto-montt":{"in":[[(.1,.38),(1,.36),(1,.85),(.85,.8),(.6,.72),(.45,.66),(.3,.6),(.15,.5)]],"out":[[(.445,.515),(.5,.515),(.52,.57),(.565,.615),(.6,.67),(.62,1),(.36,1),(.41,.7),(.425,.6)]]},
"12-punta-arenas":{"in":[[(.45,.5),(1,.49),(1,1),(.25,1),(.4,.85),(.55,.75),(.6,.62),(.7,.6),(.78,.57)]],"out":[[(.4,.77),(.68,.77),(.68,.86),(.4,.86)],[(.58,.66),(.75,.66),(.75,.72),(.58,.72)]]},
"13-torres-del-paine":{"in":[[(.08,.69),(.3,.61),(.45,.61),(.6,.63),(.75,.63),(.92,.66),(.9,.7),(.6,.75),(.5,.79),(.35,.8),(.15,.8)]]},
"14-antartica":{"in":[[(0,.5),(.12,.5),(.12,.6),(.08,.66),(.15,.75),(.2,.9),(.15,1),(0,1)],[(.42,.52),(1,.5),(1,.72),(.8,.7),(.65,.68),(.55,.65),(.48,.6)]]},
"15-rapa-nui":{"in":[[(0,.5),(1,.5),(.86,.58),(.7,.6),(.5,.63),(.3,.65),(.1,.65),(0,.64)]],"out":[[(.372,.57),(.44,.56),(.52,.54),(.555,.54),(.6,.552),(.625,.556),(.685,.57),(.685,.8),(.372,.8)]]},
}
UMBRAL={"05-la-serena":75,"01-arica":75,"15-rapa-nui":75}
# Regla 557 (24-12-2026, Germán con captura de Puerto Montt: «hay algunos postes que se ven deformados... para el agua que tiene contacto
# directo con esos postes debes tener atenuado el efecto de movimiento»). Postes delante del mar, medidos en la foto de 1800 px:
# (x, y de la punta del farol, y donde el poste deja de tener agua detrás, medio ancho del farol). En el poste y su farol el agua queda
# quieta y el movimiento vuelve de a poco en unos 14 px a cada lado, así el mar sigue ondulando sin doblar los postes.
POSTES={"11-puerto-montt":[(252,434,500,9),(338,448,535,9),(471,472,575,11),(686,506,650,14),(1479,592,800,22)]}
def postes(lst):
    yy,xx=np.mgrid[0:H,0:W]; f=np.ones((H,W)); k=W/1800.
    for x,y0,y1,lamp in lst:
        x,y0,y1,lamp=x*k,y0*k,y1*k,lamp*k
        ancho=np.where(yy<y0+lamp*2.6,lamp,1.6*k)+2.6   # farol más ancho que el fuste; +2,6 px (9 px en la foto grande) = lo que más se mueve el agua
        dx=np.abs(xx-x)-ancho; dy=np.maximum(y0-3-yy,yy-y1)
        dist=np.sqrt(np.maximum(dx,0)**2+np.maximum(dy,0)**2)
        r=np.clip(dist/4.,0,1); f=np.minimum(f,r*r*(3-2*r))   # el movimiento vuelve en 4 px (14 px en la foto grande)
    return f
def poli(lst,blur=0):
    m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
    for pl in lst: d.polygon([(x*W,y*H) for x,y in pl],fill=255)
    if blur: m=m.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(m,float)/255
for a,c in P.items():
    im=np.asarray(Image.open(V+a+'-900.webp').convert('RGB').resize((W,H),Image.LANCZOS),float)
    r,g,b=im[...,0],im[...,1],im[...,2]; mx=im.max(-1); mn=im.min(-1)
    tierra=(r>b+UMBRAL.get(a,38))              # roca, arena, ladrillo
    blanco=(mn>205)&((mx-mn)<28) # barcos, edificios claros, torres
    m=poli(c["in"])*(1-poli(c.get("out",[]),4))
    m=m*(~tierra)*(~blanco)
    if a in POSTES: m=m*postes(POSTES[a])
    mi=Image.fromarray((m*255).astype('uint8')).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(2.2))
    if a in POSTES: mi=Image.fromarray((np.asarray(mi,float)*postes(POSTES[a])).astype('uint8'))
    mi.save(V+a+'-agua.png',optimize=True)
    # vista de control: agua teñida de rojo
    base=Image.open(V+a+'-900.webp').convert('RGB').resize((W,H))
    rojo=Image.new('RGB',(W,H),(255,0,0)); ver=Image.composite(rojo,base,mi.point(lambda v:int(v*.55)))
    pass
print(len(P))
