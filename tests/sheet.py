"""لوحة معاينة للمطوّر: ترسم كل الأماكن أو الأنماط أو الشخصيات في صورة واحدة."""
import sys,json,base64,io,math,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from PIL import Image
from studio.render import Stage
def sheet(films,out,cols=4,w=480):
    ims=[]
    for f,t in films:
        with Stage(f) as s:
            ims.append(Image.open(io.BytesIO(s.shot(t))).convert('RGB'))
            for e in s.errors: print('ERR',e)
    h=round(w*ims[0].height/ims[0].width);rows=math.ceil(len(ims)/cols);S=Image.new('RGB',(cols*w,rows*h))
    for i,m in enumerate(ims):S.paste(m.resize((w,h)),((i%cols)*w,(i//cols)*h))
    S.save(out,quality=88)
