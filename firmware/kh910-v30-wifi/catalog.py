"""Build the private Stitch World index from a local ayab-patterns checkout."""
from pathlib import Path
import sys,json,gzip
from PIL import Image

def build(source,dest):
    records=[]
    for b,suffix in enumerate(['','2','3','Extras']):
        directory=source/('StitchWorld'+suffix)
        files=sorted(directory.glob('*.png'),key=lambda p:int(p.stem))
        if not files:raise ValueError(f'Missing {directory}')
        for f in files:
            number=int(f.stem)
            image=Image.open(f).convert('RGB')
            if image.width>200 or image.height>1024:raise ValueError(f.name)
            colors=sorted((c for n,c in image.getcolors()),key=lambda c:(-sum(c),c))
            palette=['#%02x%02x%02x'%c for c in colors]
            if len(colors)>10:raise ValueError(f.name)
            data=''.join(str(colors.index(c)) for c in image.get_flattened_data())
            if bytes(v for i in data for v in colors[int(i)])!=image.tobytes():raise ValueError(f.name)
            group=''
            records.append([b,number,image.width,image.height,palette,data,group])
        print(suffix or '1',len(files))
    if len(set((r[0],r[1]) for r in records))!=len(records):raise ValueError('Duplicate IDs')
    if [r[1] for r in records if not r[0]]!=list(range(1,556)):raise ValueError('Book I incomplete')
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes(gzip.compress(json.dumps(records,separators=(',',':')).encode(),mtime=0))
    print('Verified',len(records),'entries and',sum(len(r[5]) for r in records),'pixels')
if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).parent/'work/catalog.json.gz')

