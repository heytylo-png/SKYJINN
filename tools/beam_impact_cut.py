import numpy as np, sys, json
from PIL import Image
from scipy import ndimage
U='/mnt/user-data/uploads/'
SRC={'spirit':'1f11b04c','frost':'ed71a7c8','holy':'26633256','hellfire':'d61a6c49','hellfire2':'eb4f767d','electric':'74ec5906'}
CW,CH,AX,AY=256,192,104,96   # output cell, anchor (contact point) position in the cell
meta={}
for el,f in SRC.items():
    a=np.asarray(Image.open(U+f+'-image.png').convert('RGB')).astype(int); H,W,_=a.shape
    r,g,b=a[...,0],a[...,1],a[...,2]
    bg=(np.minimum(r,b)-g>60)&(r>130)&(b>130)
    fg=~bg; lab,n=ndimage.label(fg); sz=ndimage.sum(fg,lab,range(1,n+1)); fg=np.isin(lab,1+np.nonzero(sz>=30)[0])
    near=ndimage.binary_dilation(bg,iterations=2)&fg
    m=near&(np.minimum(r,b)-g>20); rgb=a.copy(); rgb[m,0]=np.minimum(r[m],(g[m]+b[m])//2+30)
    rgba=np.dstack([rgb,fg*255]).astype(np.uint8)
    white=(np.minimum(np.minimum(r,g),b)>225)&fg
    cw=W/4; frames=[];anch=[]
    # beam centre row: most white pixels in the leftmost 40px of frame 4
    x4=int(3*cw)
    rows=white[:,x4+5:x4+45].sum(1); cy=int(np.argmax(ndimage.uniform_filter1d(rows.astype(float),9)))
    for i in range(4):
        x0=int(i*cw); x1=int((i+1)*cw)
        band=white[cy-70:cy+70,x0:x1].sum(0).astype(float); band=ndimage.uniform_filter1d(band,25)
        cx=x0+int(np.argmax(band)); anch.append(cx-x0)
        frames.append((x0,x1,cx))
    # one scale for all frames: fit the largest extent around the anchor into the cell
    ext=[]
    for x0,x1,cx in frames:
        sub=fg[:,x0:x1]; ys,xs=np.nonzero(sub); xs=xs+x0
        ext.append(((cx-xs.min())/AX,(xs.max()-cx)/(CW-AX),(cy-ys.min())/AY,(ys.max()-cy)/(CH-AY)))
    s=1/max(max(e[1:]) for e in ext)   # left side (beam tail) may be cut by the cell edge
    out=Image.new('RGBA',(CW*4,CH))
    for i,(x0,x1,cx) in enumerate(frames):
        R=rgba[:,x0:x1].copy(); col=(R[...,3]>0).sum(0); z=np.nonzero(col==0)[0]
        if len(z) and z[-1]<R.shape[1]-1 and i<3: R[:,z[-1]:,3]=0   # drop the next frame's beam start leaking in on the right
        crop=Image.fromarray(R); crop=crop.resize((round(crop.width*s),round(crop.height*s)),Image.LANCZOS)
        A=np.array(crop); A[...,3]=np.where(A[...,3]>110,255,0)
        # fade the beam tail toward the cell's left edge so it blends into the shot
        cell=Image.new('RGBA',(CW,CH)); cell.paste(Image.fromarray(A),(round(AX-(cx-x0)*s),round(AY-cy*s)),Image.fromarray(A))
        C=np.array(cell).astype(float); ramp=np.clip(np.arange(CW)/70.0,0,1); C[...,3]*=ramp[None,:]; 
        out.paste(Image.fromarray(C.astype(np.uint8)),(i*CW,0))
    out.save(f'beam_impact_{el}.png'); meta[el]=dict(scale=round(s,3),cy=cy,anchors=anch)
print(json.dumps(meta))
