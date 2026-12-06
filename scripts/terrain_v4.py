from pathlib import Path
import math, io, requests, numpy as np
from PIL import Image
# Reproject Terrarium tiles from Web Mercator into the exact linear lon/lat bounds of the atlas SVG.
z=8;n=2**z
west,east,south,north=79.5,82,5.8,10
def tx(lon):return (lon+180)/360*n
def ty(lat):return (1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
x0,x1=math.floor(tx(west)),math.floor(tx(east));y0,y1=math.floor(ty(north)),math.floor(ty(south))
mosaic=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256),dtype=np.float32)
session=requests.Session()
for y in range(y0,y1+1):
    for x in range(x0,x1+1):
        url=f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
        r=session.get(url,timeout=25);r.raise_for_status()
        a=np.array(Image.open(io.BytesIO(r.content)).convert("RGB"),dtype=np.float32)
        assert a.shape==(256,256,3)
        mosaic[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
w,h=540,900
xs=np.linspace(tx(west)*256-x0*256,tx(east)*256-x0*256,w)
lats=np.linspace(north,south,h)
ys=np.array([ty(v)*256-y0*256 for v in lats])
ix=np.clip(xs.astype(int),0,mosaic.shape[1]-2);iy=np.clip(ys.astype(int),0,mosaic.shape[0]-2)
fx=xs-ix;fy=ys-iy
a=mosaic[iy[:,None],ix[None,:]];b=mosaic[iy[:,None],ix[None,:]+1];c=mosaic[iy[:,None]+1,ix[None,:]];d=mosaic[iy[:,None]+1,ix[None,:]+1]
elev=(a*(1-fx)+b*fx)*(1-fy[:,None])+(c*(1-fx)+d*fx)*fy[:,None]
assert np.nanmax(elev)>1700, "No mountain elevations found"
# Muted hypsometric colors and physically derived hillshade.
stops=[0,50,200,500,900,1400,2000,2600]
colors=np.array([[224,234,201],[212,224,185],[190,211,167],[161,187,144],[143,168,127],[171,171,133],[193,179,148],[228,218,191]])
rgb=np.stack([np.interp(elev,stops,colors[:,i]) for i in range(3)],axis=-1)
dy,dx=np.gradient(elev, (north-south)*111000/h, (east-west)*110000/w)
shade=np.clip((1+0.9*dx+0.9*dy)/np.sqrt(1+dx*dx+dy*dy),.68,1.14)
rgb=np.clip(rgb*shade[...,None],0,255).astype("uint8")
Path("assets").mkdir(exist_ok=True)
Image.fromarray(rgb).save("assets/terrain-v4.webp","WEBP",quality=88)
print("TERRAIN",w,h,"max elevation",round(float(elev.max())),"meters",flush=True)
