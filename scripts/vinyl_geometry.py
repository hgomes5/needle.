"""Conservative full-record detection. Return normalized square crop only;
never rewrite or persist a provider's image. Visual evidence is heuristic.
"""
import io, math
import cv2
import numpy as np
from PIL import Image, ImageOps


def inspect_record(raw, *, ambiguous=False):
    try:
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ('PNG','WEBP','JPEG') or min(im.size)<350 or max(im.size)>4096: return None
            # Browser applies EXIF orientation too; only use ordinary orientations.
            im=ImageOps.exif_transpose(im).convert('RGBA')
            ow,oh=im.size
            scale=min(1.,640/max(ow,oh)); im=im.resize((round(ow*scale),round(oh*scale)))
            data=np.asarray(im)
    except (OSError,ValueError,Image.DecompressionBombError): return None
    h,w=data.shape[:2]; gray=cv2.cvtColor(data[:,:,:3],cv2.COLOR_RGB2GRAY)
    alpha=data[:,:,3]; transparent=np.mean(alpha<32)>.025
    gray=cv2.GaussianBlur(gray,(3,3),0.65)
    gx=cv2.Sobel(gray,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(gray,cv2.CV_32F,0,1,ksize=3)
    mag=cv2.magnitude(gx,gy)
    edges=cv2.Canny(gray,25,80)
    masks=[edges]
    if transparent:masks.insert(0,(alpha>40).astype('uint8')*255)
    else:
        _,binary=cv2.threshold(gray,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
        masks.extend([binary,255-binary])
    circles=[]
    for mask in masks:
        contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        for c in sorted(contours,key=cv2.contourArea,reverse=True)[:30]:
            if len(c)<5:continue
            (x,y),(a,b),_=cv2.fitEllipse(c);r=(a+b)/4
            if min(a,b)/max(a,b,1)<.94 or cv2.contourArea(c)<.78*math.pi*r*r:continue
            circles.append((x,y,r))
    # Hough can locate a complete outer rim even when the background is uneven.
    if not transparent:
        found=cv2.HoughCircles(gray,cv2.HOUGH_GRADIENT,dp=1.4,minDist=max(25,min(w,h)//5),param1=85,param2=48,minRadius=int(.27*min(w,h)),maxRadius=int(.51*min(w,h)))
        if found is not None:circles.extend(map(tuple,found[0][:12]))
    angles=np.linspace(0,2*np.pi,144,endpoint=False);cs=np.cos(angles);sn=np.sin(angles)
    def samples(arr,x,y,radii):
        rs=np.asarray(radii,dtype=np.float32)[:,None]
        xx=np.clip(np.rint(x+rs*cs).astype(int),0,w-1); yy=np.clip(np.rint(y+rs*sn).astype(int),0,h-1)
        return arr[yy,xx]
    seen=[]
    for x,y,r in sorted(circles,key=lambda c:-c[2]):
        x,y,r=map(float,(x,y,r))
        if r<.28*min(w,h) or 2*r/scale<350 or x-r<-.5 or y-r<-.5 or x+r>w+.5 or y+r>h+.5:continue
        if any(abs(x-X)+abs(y-Y)+abs(r-R)<7 for X,Y,R in seen):continue
        seen.append((x,y,r))
        if transparent:
            ring=samples(alpha,x,y,[.88*r,.95*r]);outer=samples(alpha,x,y,[1.035*r,1.055*r])
            # For a full-frame circle the samples outside image clip to edge;
            # tolerate those points, but require most outside points transparent.
            if np.mean(ring>35)<.88 or np.mean(outer<40)<.70:continue
        else:
            band=np.linspace(.965*r,1.035*r,9)
            rad=np.abs(samples(gx,x,y,band)*cs+samples(gy,x,y,band)*sn)
            rim=np.max(rad,axis=0)>max(25,float(np.percentile(mag,65)))
            if np.mean(rim)<.84 or min(np.mean(s) for s in np.split(rim,12))<.58:continue
        # Multiple concentric groove transitions around the centre are much
        # stronger evidence than roundness. A label must be much smaller than
        # the disc; unknown media additionally require a small spindle hole.
        rr=np.linspace(.14*r,.87*r,max(70,int(.73*r)))
        g=np.abs(samples(gx,x,y,rr)*cs+samples(gy,x,y,rr)*sn)
        coverage=np.mean(g>22,axis=1); peaks=(coverage[1:-1]>=coverage[:-2])&(coverage[1:-1]>coverage[2:])
        label=bool(np.any(peaks & (coverage[1:-1]>.62)&(rr[1:-1]>.21*r)&(rr[1:-1]<.41*r)))
        grooves=int(np.sum(peaks & (coverage[1:-1]>.48)&(rr[1:-1]>.44*r)&(rr[1:-1]<.85*r)))
        if ambiguous:
            if not (label and grooves>=4):continue
            if transparent:
                inner=samples(alpha,x,y,[.009*r,.022*r,.055*r,.08*r])
                if np.mean(inner[0]<50)<.65 or np.mean(inner[2:]>180)<.9:continue
            else:
                # For ambiguous scans require a visible small central hole and
                # not the large clear hub of a CD. Contrast may be either sign.
                inner=samples(gray,x,y,[.008*r,.025*r,.065*r,.095*r])
                if abs(float(np.median(inner[0]))-float(np.median(inner[2:])))<18:continue
                if abs(float(np.median(inner[2]))-float(np.median(inner[3])))>24:continue
        elif not transparent and not (label or grooves>=3):continue
        # Never stretch a rectangular photograph. Crop in original image
        # proportions; clamp a tiny fit error to the image boundary.
        # Refine the opaque rim using radial edge positions instead of the
        # approximate Hough radius; guard against background slivers.
        if not transparent:
            rrim=np.linspace(.965*r,1.035*r,17)
            rad=np.abs(samples(gx,x,y,rrim)*cs+samples(gy,x,y,rrim)*sn)
            best=rrim[np.argmax(rad,axis=0)];good=np.max(rad,axis=0)>max(25,float(np.percentile(mag,65)))
            if np.mean(good)>.8:
                pts=np.column_stack((x+best[good]*cs[good],y+best[good]*sn[good]));xx,yy=pts.T
                sol=np.linalg.lstsq(np.column_stack((2*xx,2*yy,np.ones(len(xx)))),xx*xx+yy*yy,rcond=None)[0]
                nx,ny,z=sol;nr=math.sqrt(max(0,z+nx*nx+ny*ny))
                if abs(nx-x)<.025*r and abs(ny-y)<.025*r and abs(nr-r)<.035*r:
                    x,y,r=nx,ny,nr
            r*=.985
        d=min(2*r,w,h);left=max(0,min(w-d,x-d/2));top=max(0,min(h-d,y-d/2))
        crop={'x':round(left/w,6),'y':round(top/h,6),'w':round(d/w,6),'h':round(d/h,6)}
        return {'crop':crop,'method':'alpha-circle' if transparent else 'photo-circle','grooves':grooves,'label':label}
    return None
