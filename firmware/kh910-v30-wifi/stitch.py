"""Stitch chart model. Top-down display, bottom-up passes, leftmost bit first."""
from dataclasses import dataclass
import json
from pathlib import Path

@dataclass(frozen=True)
class Chart:
    lines: tuple
    def __post_init__(self):
        if not isinstance(self.lines,tuple) or not 1<=len(self.lines)<=1024:
            raise ValueError('Use 1 to 1024 rows')
        if not isinstance(self.lines[0],str) or not 2<=self.width<=200:
            raise ValueError('Use 2 to 200 columns')
        for line in self.lines:
            if not isinstance(line,str) or len(line)!=self.width or set(line)-set('.#'):
                raise ValueError('Each row must have equal width and use . or #')

    @property
    def width(self):return len(self.lines[0])
    @property
    def height(self):return len(self.lines)
    @property
    def offset(self):return (200-self.width)//2
    @property
    def masks(self):
        return tuple((sum((c=='#')<<i for i,c in enumerate(line))<<self.offset).to_bytes(25,'little')
                     for line in reversed(self.lines))

    def save(self,path):
        Path(path).write_text(json.dumps({'format':'stitch/1','rows':self.lines},indent=2),encoding='utf8')

    @classmethod
    def read(cls,path):
        path=Path(path)
        if path.stat().st_size>16000000:raise ValueError('File exceeds 16 MB')
        if path.suffix.lower()=='.stitch':
            obj=json.loads(path.read_text(encoding='utf-8-sig'))
            if not isinstance(obj,dict) or obj.get('format')!='stitch/1' or not isinstance(obj.get('rows'),list):
                raise ValueError('Expected a stitch/1 file')
            return cls(tuple(obj['rows']))
        if path.suffix.lower()=='.txt':
            return cls(tuple(path.read_text(encoding='utf-8-sig').splitlines()))
        from PIL import Image,ImageOps
        with Image.open(path) as img:
            if img.width*img.height>20000000:raise ValueError('Image exceeds 20 megapixels')
            img=ImageOps.exif_transpose(img).convert('RGBA')
            base=Image.new('RGBA',img.size,'white')
            base.alpha_composite(img)
            grey=base.convert('L')
            grey.thumbnail((200,1024),Image.Resampling.LANCZOS)
            px=grey.load()
            return cls(tuple(''.join('#' if px[x,y]<128 else '.' for x in range(grey.width))
                             for y in range(grey.height)))

def sample(name='Diamonds',width=48,height=32):
    def on(x,y):
        u=abs((x%16)-7.5)
        v=abs((y%16)-7.5)
        if name=='Diamonds':return u+v in (3,7,8) or u+v>=14
        if name=='Herringbone':return (int(u)+y)%8<3
        if name=='Checker':return (x//4+y//4)%2
        if name=='Stars':return (u<2 or v<2 or u==v) and u+v<11
        if name=='Blank':return False
        raise ValueError('Unknown sample')
    return Chart(tuple(''.join('#' if on(x,y) else '.' for x in range(width)) for y in range(height)))

