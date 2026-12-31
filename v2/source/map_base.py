#!/usr/bin/env python3
"""Interpret only garmin-bathymetry-original.png; no prior-model inputs.

Plan geometry is extracted from the inner cyan band. Depth guides are manually
interpreted from this PNG, then interpolated. No georeferenced scale is claimed.
"""
from pathlib import Path
import json
import hashlib
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import Delaunay
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LightSource
from matplotlib.collections import LineCollection
import shapely
from shapely.geometry import Polygon, LineString
import trimesh

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'garmin-bathymetry-original.png'
STEP = 7
# Dimensionless visualization: longest side 1, deepest point approximately 0.1.
MAX_DEPTH = 31.5
RELIEF = 0.10
BASE = -0.115
COLORS = ['#d5e6b5', '#71c9b3', '#319d9d', '#237280', '#194b68', '#182f51']
CMAP = LinearSegmentedColormap.from_list('lake_depth', COLORS)

# Source-pixel coordinates, on the 1792 x 2816 PNG. These are interpretive
# guides, not digitized survey contours. Closed guides include their last edge.
GUIDES = [
    (20, True, [
        [770,680],[820,655],[880,640],[990,656],[1090,680],[1190,730],
        [1230,790],[1260,865],[1260,940],[1210,1005],[1150,1088],
        [1100,1100],[1050,1070],[1040,1000],[980,940],[935,940],
        [900,1005],[875,1100],[830,1210],[830,1350],[775,1430],
        [755,1530],[745,1660],[750,1750],[790,1815],[910,1840],
        [1005,1850],[1060,1900],[1115,2000],[1115,2140],[1080,2215],
        [1010,2240],[910,2270],[800,2290],[700,2260],[650,2230],
        [600,2170],[590,2100],[630,2020],[680,1950],[715,1870],
        [720,1820],[688,1760],[610,1680],[575,1620],[520,1510],
        [490,1460],[470,1400],[480,1280],[490,1190],[540,1110],
        [560,1010],[610,940],[640,860],[680,760]
    ]),
    (27, True, [
        [800,700],[870,670],[990,679],[1080,714],[1150,764],[1178,832],
        [1220,860],[1205,900],[1170,930],[1145,980],[1120,1050],
        [1100,1040],[1100,975],[1050,924],[1010,880],[1010,825],
        [970,760],[900,735],[830,735],[800,715]
    ]),
    (28.5, True, [[1110,730],[1135,756],[1160,800],[1152,830],[1135,820],[1105,768]]),
    (28, True, [[1185,850],[1205,858],[1210,880],[1190,900],[1170,890],[1170,870]]),
    (23.5, True, [[712,819],[724,799],[736,798],[737,822],[729,845],[711,849],[703,838]]),
    (26, True, [[750,744],[755,733],[766,734],[770,750],[761,767],[751,759]]),
    # The dense concentric contours here are a submerged mound, not a pit:
    # the outer values are ~20 m and decrease towards the middle (~8 m).
    (20, True, [[790,820],[820,775],[883,760],[948,795],[978,855],[970,898],[940,926],[875,920],[825,886]]),
    (14, True, [[840,818],[875,801],[913,815],[937,857],[938,894],[910,908],[873,892],[850,858]]),
    (8, True, [[875,845],[889,839],[908,853],[917,877],[912,892],[894,886],[879,868]]),
    (28, True, [[710,1040],[745,990],[790,970],[830,990],[855,1050],
                [825,1130],[800,1210],[800,1280],[760,1370],[710,1440],
                [725,1560],[710,1660],[705,1710],[650,1670],[610,1600],
                [580,1500],[540,1430],[535,1360],[545,1290],[565,1280],
                [620,1310],[660,1300],[660,1200],[690,1110]]),
    (29, True, [[751,1028],[772,1007],[792,1014],[800,1040],[785,1068],[763,1072],[750,1053]]),
    (23, True, [[552,1050],[573,1012],[599,995],[610,1007],[594,1045],[570,1080],[548,1090]]),
    (21, True, [[566,1155],[592,1100],[619,1088],[640,1110],[628,1168],[604,1207],[577,1200]]),
    (19.5, True, [[592,1150],[603,1120],[615,1114],[619,1135],[607,1165],[595,1169]]),
    (9, True, [[966,999],[977,982],[998,994],[1013,1020],[1009,1031],[989,1024]]),
    (20, True, [[981,1060],[989,1044],[1002,1053],[1007,1071],[1000,1090],[987,1090]]),
    (28.5, True, [[668,1301],[686,1285],[704,1300],[708,1320],[692,1341],[675,1335]]),
    (30, True, [[575,1434],[615,1408],[650,1392],[691,1411],[704,1480],
                [704,1550],[690,1627],[660,1651],[631,1610],[604,1535]]),
    (31, True, [[610,1515],[623,1481],[635,1498],[651,1518],[663,1505],
                [674,1462],[689,1444],[691,1532],[678,1567],[656,1594],[635,1572]]),
    (23, False, [[683,1745],[711,1789],[732,1830],[745,1870],[756,1900]]),
    (27, False, [[754,1915],[793,1934],[840,1954],[900,1960]]),
    (28.5, True, [[690,2010],[730,1950],[763,1930],[817,1952],[878,1982],
                  [973,1992],[1035,2020],[1045,2140],[1012,2195],[940,2230],
                  [853,2250],[765,2243],[682,2200],[643,2153],[646,2093]]),
    (29.5, True, [[770,2015],[790,1973],[815,1985],[856,2009],[926,2020],
                  [1006,2037],[1024,2114],[1006,2176],[947,2196],
                  [897,2170],[859,2150],[811,2164],[763,2150],[741,2123],[759,2080]]),
    (28, True, [[708,2020],[724,2004],[741,2021],[742,2048],[728,2060],[712,2045]]),
    (28, True, [[809,2190],[828,2175],[850,2185],[862,2209],[845,2230],[819,2224],[800,2207]]),
]


def resample_path(points, spacing=14, closed=False):
    p = np.asarray(points, float)
    if closed:
        p = np.vstack([p, p[0]])
    line = LineString(p)
    count = max(3, int(np.ceil(line.length / spacing)))
    return np.array([line.interpolate(s).coords[0]
                     for s in np.linspace(0, line.length, count, endpoint=not closed)])


def shoreline(rgb):
    r, g, b = rgb.astype(float).transpose(2, 0, 1)
    cyan = (g-r > 25) & (b-r > 30) & (g > 65)
    background = np.linalg.norm(rgb.astype(float)-[8,22,26], axis=2) < 10
    ink = (~cyan) & (~background)
    ink = ndimage.binary_closing(ink, iterations=2)
    labels, _ = ndimage.label(ink)
    sizes = np.bincount(labels.ravel()); sizes[0] = 0
    mask = ndimage.binary_fill_holes(labels == sizes.argmax())
    fig, ax = plt.subplots()
    cs = ax.contour(ndimage.gaussian_filter(mask.astype(float), 1.4), levels=[.5])
    outline = max(cs.allsegs[0], key=len)
    plt.close(fig)
    poly = Polygon(outline).simplify(.7, preserve_topology=True)
    assert poly.is_valid and not poly.interiors
    return mask, poly


def depth_field(poly, image_shape):
    border = resample_path(poly.exterior.coords, 12)
    pts = [border]; values = [np.zeros(len(border))]
    for depth, closed, points in GUIDES:
        samples = resample_path(points, 12, closed)
        inside = shapely.contains_xy(poly, samples[:, 0], samples[:, 1])
        if not inside.all():
            raise ValueError(f'Depth guide outside shoreline: {depth}, {samples[~inside].tolist()}')
        pts.append(samples); values.append(np.full(len(samples), depth))
    # Small centre samples constrain the sense of closed contours.
    centres = np.array([[891,865,7.5],[781,1041,29.3],[610,1140,19],
                        [990,1006,8.5],[658,1538,31.5],[900,2100,29.8],
                        [725,2032,27.7],[832,2204,27.8],[1140,782,28.8],
                        [1190,877,28.3],[885,695,27.5]])
    pts.append(centres[:, :2]); values.append(centres[:, 2])
    points = np.vstack(pts); depths = np.concatenate(values)
    interpolator = LinearNDInterpolator(points, depths, fill_value=0)
    yy, xx = np.mgrid[0:image_shape[0]:4, 0:image_shape[1]:4]
    inside = shapely.contains_xy(poly, xx, yy)
    grid = np.maximum(0, interpolator(xx, yy)); grid[~inside] = 0
    grid = ndimage.gaussian_filter(grid, 1.8)
    # Keep zero exactly at the boundary when evaluating the final mesh.
    return grid, points, depths


def make_surface(poly, grid, step=STEP):
    rim = poly.buffer(13, join_style=1).simplify(.7)
    border = resample_path(rim.exterior.coords, step, True)
    # Test against the sampled polygon itself; testing chords against the
    # unsampled curved rim otherwise clips small wedges from concave edges.
    rim = Polygon(border)
    xmin,ymin,xmax,ymax = rim.bounds
    xx,yy = np.meshgrid(np.arange(xmin+step,xmax,step), np.arange(ymin+step,ymax,step))
    core = np.c_[xx.ravel(),yy.ravel()]
    core = core[shapely.contains_xy(rim.buffer(-step*.6), core[:,0],core[:,1])]
    points = np.vstack([core,border])
    triangles = Delaunay(points).simplices
    test = shapely.polygons(points[triangles])
    triangles = triangles[shapely.covers(rim.buffer(1e-6), test)]
    d = ndimage.map_coordinates(grid, [points[:,1]/4,points[:,0]/4], order=1, mode='nearest')
    d[~shapely.contains_xy(poly,points[:,0],points[:,1])] = 0
    length = ymax-ymin
    xyz = np.c_[(points[:,0]-(xmin+xmax)/2)/length,
                ((ymin+ymax)/2-points[:,1])/length, -d/MAX_DEPTH*RELIEF]
    # Delaunay is CCW in image XY. Flipping Y requires reversing winding.
    faces = triangles[:, [0,2,1]]
    mesh = trimesh.Trimesh(xyz, faces, process=True)
    mesh.update_faces(mesh.area_faces > 1e-12)
    mesh.remove_unreferenced_vertices()
    mesh.visual.vertex_colors = np.uint8(CMAP(np.clip(-mesh.vertices[:,2]/RELIEF,0,1))*255)
    assert np.all(mesh.face_normals[:,2] > 0)
    assert mesh.euler_number == 1, 'Surface must be one disk without holes'
    return mesh, rim, length


def make_solid(surface):
    v = surface.vertices.copy(); n = len(v)
    bottom = v.copy(); bottom[:,2] = BASE
    edges = surface.edges_sorted
    unique, counts = np.unique(edges,axis=0,return_counts=True)
    edge_keys = set(map(tuple,unique[counts==1]))
    directed = np.concatenate([surface.faces[:,[0,1]],surface.faces[:,[1,2]],surface.faces[:,[2,0]]])
    wall = []
    for a,b in directed:
        if tuple(sorted((a,b))) in edge_keys:
            wall.extend([[b,a,a+n],[b,a+n,b+n]])
    faces = np.vstack([surface.faces, surface.faces[:,::-1]+n, wall])
    solid = trimesh.Trimesh(np.vstack([v,bottom]), faces, process=False)
    colors = np.vstack([surface.visual.vertex_colors,
                        np.tile([65,87,87,255],(n,1))])
    solid.visual.vertex_colors = colors
    assert solid.is_watertight and solid.is_winding_consistent and solid.volume > 0
    assert solid.euler_number == 2
    assert len(solid.split(only_watertight=False)) == 1
    return solid


def figures(rgb, poly, grid, surface):
    bg='#07191f'; fg='#e1eeea'
    fig=plt.figure(figsize=(14,11),dpi=150,facecolor=bg)
    ax=fig.add_subplot(111,projection='3d',computed_zorder=False)
    ax.set_facecolor(bg)
    tris=surface.vertices[surface.faces]
    normals=surface.face_normals
    light=np.array([-0.5,0.2,0.84]); light/=np.linalg.norm(light)
    shade=.58+.42*np.maximum(normals@light,0)
    cols=CMAP(np.clip(-tris[:,:,2].mean(axis=1)/RELIEF,0,1))
    cols[:,:3]*=shade[:,None]
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    coll=Poly3DCollection(tris,facecolors=cols,linewidths=0,edgecolors='none',antialiased=False)
    ax.add_collection3d(coll)
    lo,hi=surface.bounds
    ax.set_xlim(lo[0],hi[0]);ax.set_ylim(-.5,.5);ax.set_zlim(BASE,.012)
    ax.set_box_aspect((hi[0]-lo[0],1,.127));ax.view_init(elev=52,azim=-72)
    ax.set_axis_off()
    fig.text(.08,.92,'ZAKRZÓWEK / MODEL DNA',color=fg,fontsize=23,weight='medium')
    fig.text(.08,.875,'Interpretacja poziomic z jednego pliku PNG · proporcje wysokości umowne',color='#8eb0b6',fontsize=11)
    fig.subplots_adjust(left=0,right=1,top=.89,bottom=0)
    fig.savefig(ROOT/'podglad-3d.png',facecolor=bg)
    plt.close(fig)

    fig,axs=plt.subplots(1,2,figsize=(11,15),dpi=140,facecolor=bg)
    xmin,ymin,xmax,ymax=poly.bounds
    for a in axs:
        a.set_facecolor(bg);a.set_xlim(xmin-40,xmax+40);a.set_ylim(ymax+40,ymin-40);a.set_axis_off()
    axs[0].imshow(rgb)
    b=np.asarray(poly.exterior.coords);axs[0].plot(b[:,0],b[:,1],color='#e7e5a4',lw=.8)
    yy,xx=np.mgrid[0:rgb.shape[0]:4,0:rgb.shape[1]:4]
    inside=shapely.contains_xy(poly,xx,yy)
    z=np.where(inside,grid,np.nan)
    axs[1].pcolormesh(xx,yy,z,cmap=CMAP,vmin=0,vmax=MAX_DEPTH,shading='auto',rasterized=True)
    axs[1].contour(xx,yy,z,levels=[5,10,15,20,25,28,30],colors=['#d0e7e0'],linewidths=.5,alpha=.6)
    axs[1].plot(b[:,0],b[:,1],color='#e7e5a4',lw=.8)
    for a in axs:
        a.set_aspect('equal')
    axs[0].set_title('Źródłowy PNG + wyodrębniony obrys',color=fg,pad=14)
    axs[1].set_title('Model — ten sam obrys i układ dna',color=fg,pad=14)
    fig.tight_layout();fig.savefig(ROOT/'porownanie-z-mapa.png',facecolor=bg);plt.close(fig)


def main():
    rgb=np.asarray(Image.open(SOURCE).convert('RGB'))
    assert rgb.shape[:2]==(2816,1792)
    mask,poly=shoreline(rgb)
    grid,points,depths=depth_field(poly,rgb.shape)
    surface,rim,length=make_surface(poly,grid)
    surface.export(ROOT/'zakrzowek-dno.obj')
    # glTF uses Y-up; OBJ is Z-up. This transform preserves image orientation.
    glb=surface.copy()
    glb.vertices=np.c_[surface.vertices[:,0],surface.vertices[:,2],-surface.vertices[:,1]]
    glb.metadata={'source':SOURCE.name,'scale':'normalized, not georeferenced','relief_ratio':RELIEF}
    glb.export(ROOT/'zakrzowek-dno.glb')
    solid=make_solid(surface)
    solid.apply_scale(200)
    solid.apply_translation([0,0,-BASE*200])
    solid.export(ROOT/'zakrzowek-dno-druk-200mm.stl')
    np.savez_compressed(ROOT/'pole-glebokosci.npz',depth=grid,pixel_step=4,shoreline=np.asarray(poly.exterior.coords))
    (ROOT/'punkty-interpretacji.json').write_text(json.dumps({'source':SOURCE.name,'guides':GUIDES,'note':'Interpretacja wizualna, nie dane pomiarowe.'},ensure_ascii=False,indent=2))
    # A compact but geometrically identical interpretation for the inline view.
    small,_,_=make_surface(poly,grid,step=14)
    payload={'p':np.round(small.vertices,5).ravel().tolist(),'f':small.faces.ravel().tolist()}
    (ROOT/'mesh-preview.json').write_text(json.dumps(payload,separators=(',',':')))
    figures(rgb,poly,grid,surface)
    report={'source':str(SOURCE),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            'source_dimensions':[1792,2816], 'shoreline_bounds_px':list(poly.bounds),
            'vertices':len(surface.vertices),'triangles':len(surface.faces),
            'print_watertight':bool(solid.is_watertight),'print_winding_consistent':bool(solid.is_winding_consistent),
            'print_components':len(solid.split()),'print_size_mm':solid.extents.tolist(),
            'interpretive_depth_range':[float(grid.min()),float(grid.max())],
            'horizontal_scale':'normalized; source contains no distance scale',
            'relief_ratio':RELIEF,'previous_model_inputs':[]}
    (ROOT/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
    print(json.dumps(report,indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
