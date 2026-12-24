"""Register the tour floor plan (local, not published) to the OSM frame -> data/processed/v4/tour_registration.json.
Usage from the repo root: .venv/bin/python scripts/v4/register_tour.py check_overlay.png"""
import json, sys
import numpy as np
from pyproj import Transformer
from scipy.optimize import least_squares
from shapely.geometry import Polygon, Point
TF=Transformer.from_crs(4326,32636,always_xy=True)
g=json.load(open('inputs/private/matterport/model_view.json'))['data']['model']['geocoordinates']
th=2*np.arctan2(g['rotation']['z'],g['rotation']['w']); RM=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
TR=np.array([g['translation']['x'],g['translation']['y']]); ORG=np.array([538041,3897717.])
e0=np.array(TF.transform(g['longitude'],g['latitude'])); conv=np.radians(0.2411)
# z3a pixel -> matterport model metres (labels EH 111, EH 114 fix scale+offset)
P=np.array([[732,206],[647,318.]]); M=np.array([[-145.91,222.71],[-153.69,212.45]])
s=np.linalg.norm(P[0]-P[1])/np.linalg.norm(M[0]-M[1]); print('px/m',s)
off=M.mean(0)-np.array([P.mean(0)[0]/s,-P.mean(0)[1]/s])
def px2mod(p): p=np.asarray(p,float); return np.c_[p[...,0]/s+off[0],-p[...,1]/s+off[1]]
C=np.array([[np.cos(conv),np.sin(conv)],[-np.sin(conv),np.cos(conv)]])  # true-north ENU -> grid
def mod2loc(m): return (m@RM.T+TR)@C.T+e0-ORG
L=lambda p: mod2loc(px2mod(np.array(p,float)))
rot=lambda a:np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
T=dict(
 corridor=[(597,133),(664,283),(702,363),(788,458),(866,538),(958,733),(1000,790),(1133,922),(1210,1100),(1281,1125),(1338,1090),(1302,1056),(1177,927),(1147,882),(1060,696),(1040,675),(926,543),(918,545),(885,502),(799,320),(718,237),(635,152),(618,133)],
 EH111=[(635,152),(712,104),(790,183),(718,235)], EH114=[(599,322),(617,364),(678,323),(660,281)],
 stair_SE1=[(885,502),(931,472),(957,516),(918,545)], stair_SE2=[(1147,882),(1192,853),(1231,860),(1247,879),(1177,927)],
 stair_NW2=[(958,733),(915,762),(937,810),(990,777)], stair_NW1=[(702,363),(659,397),(669,412),(728,463),(788,458)])
A=lambda k:Polygon(np.array(T[k])/s).area if 0 else Polygon(np.array(T[k])/10.9196).area
for k in T: print(k,'area m2',round(A(k),1))
OSM=np.array([(-54.92,-25.53),(-35.20,-46.10),(-22.09,-30.42),(-0.54,-20.28),(3.06,-15.93),(9.80,-7.25),(13.13,-3.75),(30.48,6.54),(35.67,10.82),(53.92,29.65),(44.63,41.33),(-2.94,17.69),(-32.53,-15.10)])
kin=L([(1161.5,905),(1060,696),(900.5,523),(798,318)]); ko=np.array([[-22.09,-30.42],[-.54,-20.28],[13.13,-3.75],[33.1,8.7]])
NW,SE,SW=L([(599,322),(617,364)]),L([(790,183),(712,104)]),L([(1165,1221),(1281,1125),(1340,1091),(1470,1010)])
SWC=L([(1165,1221),(1412,1045)])  # both ends of the SW end wall: without them the fit was rotated 1.7 deg and put a stair outside the outline
c0=kin.mean(0); n=np.array([np.sin(np.radians(37.2)),-np.cos(np.radians(37.2))])
def dl(p,a,b): d=(b-a)/np.linalg.norm(b-a); return (p-a)@np.array([d[1],-d[0]])
def run(use_scale):
    def f(x):
        k=x[4] if use_scale else 1.
        M=lambda p:(p-c0)@rot(x[0]).T*k+c0+x[1:3]
        return np.r_[(M(kin)+x[3]*n-ko).ravel(),dl(M(NW),OSM[11],OSM[10])+.32,dl(M(SE),OSM[8],OSM[9])+.32,dl(M(SW),OSM[0],OSM[1]),(M(SWC)-OSM[:2]).ravel()]
    q=least_squares(f,[0,0,0,8.8]+([1.] if use_scale else []),loss='soft_l1'); r=f(q.x)
    print('scale' if use_scale else 'rigid','rot',np.degrees(q.x[0]).round(2),'t',q.x[1:3].round(2),'D',q.x[3].round(2),q.x[4:].round(3),'rms',np.sqrt((r**2).mean()).round(2)); print('  res',r.round(2).tolist()); return q.x,float(np.sqrt((r**2).mean()).round(2))
x,RMS=run(False); run(True)
M=lambda p:(L(p)-c0)@rot(x[0]).T+c0+x[1:3]
O=Polygon(OSM); out={k:M(v).round(3).tolist() for k,v in T.items()}
for k,v in out.items(): P=Polygon(v); print(k,'outside OSM m2',round(P.difference(O).area,1),'max out m',round(max(O.exterior.distance(Point(p)) if not O.contains(Point(p)) else 0 for p in v),2))
R=rot(x[0]); a=(M([(0,0),(1,0),(0,1)]))
json.dump(dict(version=2,rms_m=RMS,note='Tour plan registered to the OSM frame; footprint not moved. Rigid fit on four SE facade kinks, EH111/EH114 window walls and both ends of the SW end wall.',px_per_m=float(s),rotation_deg=float(np.degrees(x[0])),translation_m=x[1:3].tolist(),affine_px_to_local=dict(origin=a[0].tolist(),dx=(a[1]-a[0]).tolist(),dy=(a[2]-a[0]).tolist()),polygons_local=out),open('data/processed/v4/tour_registration.json','w'),indent=1)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(14,12)); im=plt.imread('inputs/private/matterport/plan_z3a.jpeg'); h,w=im.shape[:2]
import matplotlib.transforms as mt
t=mt.Affine2D(np.array([[a[1][0]-a[0][0],a[2][0]-a[0][0],a[0][0]],[a[1][1]-a[0][1],a[2][1]-a[0][1],a[0][1]],[0,0,1]]))
ax.imshow(im,extent=(0,w,h,0),transform=t+ax.transData); ax.plot(*np.vstack([OSM,OSM[:1]]).T,'r')
for k,v in out.items(): ax.plot(*np.array(v+v[:1]).T,'c',lw=.8)
ax.set_xlim(-62,60);ax.set_ylim(-52,48);ax.set_aspect('equal');ax.grid(alpha=.3); fig.savefig(sys.argv[1],dpi=90)
