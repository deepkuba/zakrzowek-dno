#!/usr/bin/env python3
"""Interpretive v2: source PNG contours plus a photo-guided quarry ramp.

No previous mesh or depth raster is read. map_base contains the original PNG
tracing and triangulation utilities. Photographs constrain morphology, not a
photogrammetric measurement. All added coordinates remain editable below.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial import cKDTree
import shapely
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import map_base as base

ROOT = Path(__file__).resolve().parent
RELIEF = .12
MAX_DEPTH = 31.5
BASE = -.138
base.RELIEF, base.BASE = RELIEF, BASE
base.CMAP = LinearSegmentedColormap.from_list('depth_v2',
    ['#e7e2bb', '#a7c7ae', '#6bb5af', '#378e9d', '#245b7f', '#233958'])

# Pixel XY of the user-supplied 1792 x 2816 PNG. Descending centreline:
# entrance at the eastern indentation, northbound leg, hooked turn around the
# submerged promontory, then a southwest leg merging into the deeper floor.
# Heights/widths are interpretive. The terminal leg has lower confidence.
RAMP = np.array([
    [992,1108,0.7,14], [997,1085,2.0,17], [992,1040,3.8,18],
    [974,995,5.6,18], [949,951,7.3,18], [928,908,8.9,18],
    [918,862,10.5,18], [905,819,12.0,19], [879,791,13.4,21],
    [847,789,14.7,21], [821,811,16.0,20], [805,847,17.4,19],
    [792,886,19.1,18], [776,925,21.0,18], [754,961,23.2,17],
    [735,993,25.5,16], [730,1025,27.7,14],
], dtype=float)

SOURCES = [
    {'title':'Mapa Garmin dostarczona przez użytkownika', 'role':'obrys i orientacyjne głębokości', 'file':'garmin-bathymetry-original.png'},
    {'title':'Kraken — zdjęcie 4', 'role':'zakręt i ciągłość rampy', 'url':'https://www.kraken.pl/galeria/ZAKRZWEKprzedzalaniem/photos/photo4.html'},
    {'title':'Kraken — zdjęcie 11', 'role':'profil półki i stroma ściana', 'url':'https://www.kraken.pl/galeria/ZAKRZWEKprzedzalaniem/photos/photo11.html'},
    {'title':'Andrzej Słota, fotografia opisana jako 1992, Fotopolska / MNK', 'role':'charakter tarasów i ścian', 'url':'https://fotopolska.eu/2765330,foto.html'},
    {'title':'A. Wagner, 2026, ryc. 10, str. 100 (PDF 101)', 'role':'orientacja dróg na zdjęciach lotniczych 1982 i 1993', 'url':'https://jbc.bj.uj.edu.pl/Content/1024735/NDIGCZAS120367.pdf#page=101'},
    {'title':'Bartłomiej Lipa, BestDivers — mapa dna', 'role':'pomocnicze położenie zjazdu po zalaniu', 'url':'https://www.bestdivers.pl/wp-content/uploads/2016/05/Mapowanie_Mapa_Dna_Zakrzowka-B.Lipa_.pdf'},
    {'title':'Motyka i in., 2022, Energies 15, 4382, ryc. 3', 'role':'kontrola ogólnej morfologii; nie dodano nieulokowanego dołu 38 m', 'url':'https://www.mdpi.com/1996-1073/15/12/4382'},
]


def sample_ramp():
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(RAMP[:,:2],axis=0),axis=1))]
    t = np.linspace(0, s[-1], int(s[-1]/1.5)+1)
    xy = CubicSpline(s,RAMP[:,:2],axis=0,bc_type='natural')(t)
    return np.c_[xy,PchipInterpolator(s,RAMP[:,2])(t),
                 PchipInterpolator(s,RAMP[:,3])(t)], t


def interpret(grid,poly,ramp):
    # Broad benches with short steep transitions, guided by quarry photographs.
    # A monotone map preserves the order of PNG depth contours. The heights
    # are illustrative; this is not a survey of individual bench elevations.
    transfer = PchipInterpolator(
        [0,2,4,5,7,9,10.5,12,14,17,19,21,24,26,28,30,31.5],
        [0,1.8,5.7,6,6.4,9.5,11.8,12.2,12.8,18,19.8,20.5,25,26.8,28.2,30,31.5])
    terrace = transfer(np.clip(grid,0,31.5))
    yy,xx=np.mgrid[:grid.shape[0],:grid.shape[1]]*4
    distance,nearest=cKDTree(ramp[:,:2]).query(np.c_[xx.ravel(),yy.ravel()])
    distance=distance.reshape(grid.shape); nearest=nearest.reshape(grid.shape)
    width=ramp[nearest,3]
    # Flat transverse road bed with a narrow rock shoulder; a 10-pixel blend
    # makes an explicit break in slope without creating disconnected surfaces.
    u=np.clip((distance-width)/10,0,1)
    blend=1-u*u*(3-2*u)
    # Taper the road into the floor at the lower end.
    tail=np.clip((len(ramp)-1-nearest)/24,0,1)
    blend*=tail*tail*(3-2*tail)
    target=ramp[nearest,2]
    field=terrace*(1-blend)+target*blend
    inside=shapely.contains_xy(poly,xx,yy)
    field[~inside]=0
    return field, blend


def map_xyz(xy,depth,rim):
    xmin,ymin,xmax,ymax=rim.bounds; length=ymax-ymin
    return np.c_[(xy[:,0]-(xmin+xmax)/2)/length,
                 ((ymin+ymax)/2-xy[:,1])/length,-np.asarray(depth)/MAX_DEPTH*RELIEF]


def make_plots(surface,field,poly,ramp,route_xyz,out):
    fig=plt.figure(figsize=(14,11),dpi=140,facecolor='#102b32')
    ax=fig.add_subplot(111,projection='3d',computed_zorder=False)
    ax.set_facecolor('#102b32')
    faces=surface.vertices[surface.faces]
    light=np.array([-.65,-.25,.72]); light/=np.linalg.norm(light)
    shade=.48+.52*np.maximum(surface.face_normals@light,0)
    colors=np.tile([.82,.81,.71,1.],(len(faces),1));colors[:,:3]*=shade[:,None]
    ax.add_collection3d(Poly3DCollection(faces,facecolors=colors,edgecolors='none',antialiased=False))
    # Dense sampling keeps the highlighted centreline on the surface.
    ax.plot(route_xyz[:,0],route_xyz[:,1],route_xyz[:,2]+.0007,color='#ffbc63',lw=2,zorder=3)
    lo,hi=surface.bounds
    ax.set_xlim(lo[0],hi[0]);ax.set_ylim(-.5,.5);ax.set_zlim(BASE,.015)
    ax.set_box_aspect((hi[0]-lo[0],1,.20));ax.view_init(elev=57,azim=-72)
    ax.set_axis_off();fig.subplots_adjust(left=0,right=1,top=.96,bottom=0)
    fig.savefig(out/'preview.png',facecolor=fig.get_facecolor());plt.close(fig)

    fig,ax=plt.subplots(figsize=(7,12),dpi=150,facecolor='#102b32')
    yy,xx=np.mgrid[:field.shape[0],:field.shape[1]]*4
    inside=shapely.contains_xy(poly,xx,yy)
    z=np.where(inside,field,np.nan)
    ax.set_facecolor('#102b32')
    ax.pcolormesh(xx,yy,z,cmap=base.CMAP,vmin=0,vmax=MAX_DEPTH,shading='auto',rasterized=True)
    ax.contour(xx,yy,z,levels=[6,12,20,27,30],colors='#ffffff',linewidths=.35,alpha=.4)
    ax.plot(ramp[:,0],ramp[:,1],color='#ffbc63',lw=2)
    ax.scatter(*ramp[0,:2],color='#ffbc63',s=24)
    ax.set_aspect('equal'); ax.invert_yaxis(); ax.axis('off')
    fig.tight_layout(pad=0);fig.savefig(out/'plan.png',facecolor=fig.get_facecolor());plt.close(fig)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,default=ROOT.parent/'garmin-bathymetry-original.png')
    parser.add_argument('--output',type=Path,default=ROOT)
    args=parser.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
    rgb=np.asarray(Image.open(args.source).convert('RGB'))
    assert rgb.shape[:2]==(2816,1792)
    _,poly=base.shoreline(rgb)
    original,_,_=base.depth_field(poly,rgb.shape)
    ramp,station=sample_ramp()
    assert shapely.contains_xy(poly,ramp[:,0],ramp[:,1]).all(),'Road outside source shoreline'
    field,influence=interpret(original,poly,ramp)
    surface,rim,length=base.make_surface(poly,field,step=5)
    solid=base.make_solid(surface)
    (out/'zakrzowek-v2.obj').write_text(surface.export(file_type='obj').rstrip()+'\n')
    glb=surface.copy()
    glb.vertices=np.c_[surface.vertices[:,0],surface.vertices[:,2],-surface.vertices[:,1]]
    glb.metadata={'version':2,'horizontal_scale':'normalized; no georeferencing',
                  'depth':'interpretive','morphology':'PNG contours plus photo-guided road and terraces'}
    glb.export(out/'zakrzowek-v2.glb')
    solid.apply_scale(200);solid.apply_translation([0,0,-BASE*200])
    solid.export(out/'zakrzowek-v2-200mm.stl')
    road_depth=ndimage.map_coordinates(field,[ramp[:,1]/4,ramp[:,0]/4],order=1)
    route_xyz=map_xyz(ramp[:,:2],road_depth,rim)
    route_gl=np.c_[route_xyz[:,0],route_xyz[:,2],-route_xyz[:,1]]
    boundary=np.asarray(poly.exterior.coords)
    edge=map_xyz(boundary,np.zeros(len(boundary)),rim)
    rim_xy=np.asarray(rim.exterior.coords)
    rim_xyz=map_xyz(rim_xy,np.zeros(len(rim_xy)),rim)
    # Geometrically identical water footprint, projected onto a horizontal plane
    # in the viewer. Depth testing hides it beneath exposed terraces.
    water=glb.copy();water.vertices[:,1]=0
    water.export(out/'water-footprint.glb')
    def anchor(x,y):
        d=ndimage.map_coordinates(field,[[y/4],[x/4]],order=1)
        p=map_xyz(np.array([[x,y]]),d,rim)[0]
        return [float(p[0]),float(p[2]),float(-p[1])]
    meta={'version':2,'maxDepth':MAX_DEPTH,'relief':RELIEF,
          'route':np.round(route_gl,6).tolist(),
          'profile':np.round(np.c_[station/station[-1],road_depth],3).tolist(),
          'shoreline':np.round(np.c_[edge[:,0],edge[:,2],-edge[:,1]],6).tolist(),
          'rim':np.round(np.c_[rim_xyz[:,0],rim_xyz[:,2],-rim_xyz[:,1]],6).tolist(),
          'anchors':[
              {'label':'01 · Droga zjazdowa','position':anchor(965,975)},
              {'label':'02 · Zakręt na półce','position':anchor(846,790)},
              {'label':'03 · Głębsza niecka','position':anchor(658,1538)},
              {'label':'04 · Południowa część','position':anchor(900,2100)}],
          'sources':SOURCES}
    (out/'model.json').write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')))
    (out/'interpretation.json').write_text(json.dumps({'ramp_xy_depth_halfwidth_px':RAMP.tolist(),
        'note':'Ręczna interpretacja. Głębokość i szerokość rampy oraz wysokości półek nie są pomiarami.',
        'unplaced_feature':'Lokalne zagłębienie 38 m z publikacji nie zostało dodane bez potwierdzonej lokalizacji.',
        'sources':SOURCES},ensure_ascii=False,indent=2))
    np.savez_compressed(out/'depth-field.npz',depth=field,baseline=original,pixel_step=4,
                        shoreline=boundary,ramp=ramp)
    # Meaningful geometry checks: topology, finite coordinates, source outline,
    # actual sampled descent and stable exports. The terminal merge may vary.
    assert np.isfinite(surface.vertices).all()
    assert surface.euler_number==1 and surface.is_winding_consistent
    assert np.min(np.diff(road_depth[:-24]))>-.12,'Unexpected uphill step in ramp'
    report={'source_sha256':hashlib.sha256(args.source.read_bytes()).hexdigest(),
        'vertices':len(surface.vertices),'triangles':len(surface.faces),
        'surface_euler_number':surface.euler_number,'print_watertight':bool(solid.is_watertight),
        'print_components':len(solid.split()),'print_winding_consistent':bool(solid.is_winding_consistent),
        'print_size_mm':solid.extents.tolist(),'road_inside_shoreline':True,
        'road_start_end_depth':road_depth[[0,-1]].tolist(),
        'min_road_depth_increment_excluding_merge':float(np.min(np.diff(road_depth[:-24]))),
        'depth_range':[float(field.min()),float(field.max())],
        'mesh_inputs':['source PNG','manual source-contour guides','photo-guided ramp controls'],
        'previous_mesh_inputs':[]}
    (out/'validation.json').write_text(json.dumps(report,indent=2))
    make_plots(surface,field,poly,ramp,route_xyz,out)
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
