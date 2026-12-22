"""Index the private library without replacing chart data or source identifiers."""
from collections import Counter
from pathlib import Path
import gzip,json,csv,sys

# Book I section labels only. Digital charts remain the AYAB versions.
sections={1:'Textures',5:'Fair Isle',43:'Multicolor Fair Isle',85:'Single motifs',
103:'Lace',183:'Fine lace',223:'Tuck',293:'Multicolor tuck',313:'Plated tuck',
323:'Skip',368:'Multicolor skip',395:'Thread lace',422:'Weaving',
467:'Automatic carriage',512:'KHC color changer',522:'KRC color changer',532:'G-carriage'}
def classify(r):
    book,n,w,h,p,data,_=r[:7]
    if not p:return ['Photo references']
    if len(set(data))==1:return ['Solid or blank']
    rows=[data[i:i+w] for i in range(0,len(data),w)]
    cols=[''.join(c) for c in zip(*rows)]
    tags=[]
    if book==0:
        tags.append(sections[max(k for k in sections if k<=n)])
    if len(p)>2:tags.append('Multicolor charts')
    if len(set(rows))==1:tags.append('Vertical stripes')
    elif len(set(cols))==1:tags.append('Horizontal stripes')
    elif len(set(rows))==2 and len(p)==2 and all(len(set(c))==2 for c in cols):
        tags.append('Checks')
    else:
        def changes(s):return sum(a!=b for a,b in zip(s,s[1:]))
        hor=sum(map(changes,rows))
        ver=sum(map(changes,cols))
        if hor>ver*2.4:tags.append('Vertical emphasis')
        if ver>hor*2.4:tags.append('Horizontal emphasis')
        if w>=4 and h>=4:
            pairs=list(zip(rows,rows[1:]))
            slope=max(sum(sum(x!=y for x,y in zip(a,b)) for a,b in pairs),1)
            left=sum(sum(x!=y for x,y in zip(a[1:],b[:-1])) for a,b in pairs)
            right=sum(sum(x!=y for x,y in zip(a[:-1],b[1:])) for a,b in pairs)
            if min(left,right)<slope*.38:tags.append('Diagonals')
        if max(Counter(data).values())>=w*h*.84:tags.append('Sparse motifs')
    if w>=2*h:tags.append('Wide bands')
    if h>=2*w:tags.append('Tall repeats')
    if w>2 and all(s==s[::-1] for s in rows):tags.append('Mirror symmetry')
    if h>2 and rows==rows[::-1]:tags.append('Top-bottom symmetry')
    if w<=12 and h<=12:tags.append('Small repeats')
    elif w<=24 and h<=48:tags.append('Medium repeats')
    else:tags.append('Large charts')
    if 24%w==0:tags.append('Fits 24 stitches')
    return tags

if __name__=='__main__':
    path=Path(__file__).parent/'work/catalog.json.gz'
    data=json.loads(gzip.decompress(path.read_bytes()))
    counts=Counter()
    for r in data:
        r[7:]=[classify(r)]
        counts.update(r[7])
    print(len(data),counts)
    if len(sys.argv)>1:
        with open(sys.argv[1],'w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['Primary type','Collection','Pattern','Width','Height','Matching pattern','All filters'])
            for r in sorted(data,key=lambda r:(r[7][0],r[0],r[1])):
                writer.writerow([r[7][0],['Book I','Book II','Book III','Extras','KH910','Superba'][r[0]],r[1],r[2],r[3],r[6],', '.join(r[7])])
    tmp=path.with_suffix('.indexed')
    tmp.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
    assert [r[:7] for r in json.loads(gzip.decompress(tmp.read_bytes()))]==[r[:7] for r in json.loads(gzip.decompress(path.read_bytes()))]
    tmp.replace(path)

