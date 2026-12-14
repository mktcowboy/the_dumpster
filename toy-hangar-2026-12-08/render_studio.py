"""Generate the product photography and editable presentation model in Blender."""

import argparse
import bisect
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from airframes import build
from catalog import slug, variants

BODY_DROP = .23


def linear(c):
    return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4


def rgb(hexcode):
    return tuple(linear(int(hexcode[i:i+2],16)/255) for i in (1,3,5)) + (1,)


def material(name, color, roughness, metallic=0, coat=0, texture=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgb(color)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    for socket, val in {
        "Base Color": rgb(color), "Metallic": metallic,
        "Roughness": roughness, "Coat Weight": coat, "Coat Roughness": .17,
    }.items():
        shader.inputs[socket].default_value = val
    if texture:
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 110
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .18
        bump.inputs["Distance"].default_value = texture
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def paint(role, base, accent, trim, pattern, origin, top, name):
    silver = name in {"Heritage Silver","Blackbird Bare Metal","Jumbo Polished","Mustang Silver","Tomcat Sunburst"}
    mat = material(role.title() + " enamel", base, .215, .52 if silver else .07, .42, .0008)
    mat.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value = .36
    nodes, links = mat.node_tree.nodes, mat.node_tree.links

    def connect(value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            links.new(value, socket)
        else:
            socket.default_value = value

    def op(operation, a, b=0):
        n = nodes.new("ShaderNodeMath")
        n.operation = operation
        connect(a,n.inputs[0])
        connect(b,n.inputs[1])
        return n.outputs[0]

    def mix(a,b,factor):
        n = nodes.new("ShaderNodeMixRGB")
        connect(factor,n.inputs[0])
        connect(a,n.inputs[1])
        connect(b,n.inputs[2])
        return n.outputs[0]

    def band(value, low, high):
        return op("MULTIPLY", op("GREATER_THAN",value,low), op("LESS_THAN",value,high))

    tex = nodes.new("ShaderNodeTexCoord")
    tex.object = origin
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tex.outputs["Object"],split.inputs[0])
    x,y,z = split.outputs
    span = op("ABSOLUTE",y)
    b,a,t = rgb(base),rgb(accent),rgb(trim)
    c = b
    if role in {"wing", "tail"}:
        c = t if pattern == "plain" else mix(b,t,.08 if name=="Spirit Dawn" else .18)
    if role == "pod":
        c = mix(b,t,.32)
    if role == "body":
        # A fine part break between the painted upper body and the lower pan.
        c = mix(c,mix(b,rgb("#30343a"),.24),op("LESS_THAN",z,.97))
    if pattern == "cheat" and role not in {"wing", "tail"}:
        stripe = op("ADD", z, op("MULTIPLY",x,-.027))
        c = mix(c,a,band(stripe,1.31,1.48))
        c = mix(c,t,band(stripe,1.26,1.29))
    if pattern == "belly":
        c = mix(c,a,op("LESS_THAN",z,1.26 if name=="Orbiter" else 1.28))
        c = mix(c,t,band(z,1.285,1.31))
    if pattern == "nose":
        cut = op("ADD",x,op("MULTIPLY",z,.29))
        point = 3.14 if name not in {"Mustang Silver","Mustang Olive"} else 2.92
        c = mix(c,a,op("GREATER_THAN",cut,point))
        c = mix(c,t,band(cut,point-.13,point-.08))
    if pattern == "bands":
        drift = op("ADD",x,op("MULTIPLY",span,.86))
        if name == "Tiger Meet":
            # Offset a pointed racing stripe into a second contrasting print pass.
            drift = op("ADD",drift,op("MULTIPLY",op("SINE",op("MULTIPLY",span,4.0)),.22))
        for pos,color,width in [(-.72,a,.30),(.02,a,.23),(.57,t,.13)]:
            c = mix(c,color,band(drift,pos,pos+width))
    if pattern == "camo":
        noise = nodes.new("ShaderNodeTexNoise")
        links.new(tex.outputs["Object"],noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = 1.35 if name=="Aggressor Splinter" else .85
        noise.inputs["Detail"].default_value = .0
        mask = noise.outputs["Fac"]
        if name == "Aggressor Splinter":
            # Discrete, hard-edged triangular panels on the blue aggressor.
            wave = op("ADD",op("MULTIPLY",x,.68),op("MULTIPLY",span,1.33))
            c = mix(c,a,op("LESS_THAN",op("FRACT",wave),.30))
            cross = op("SUBTRACT",op("MULTIPLY",x,.45),op("MULTIPLY",span,.93))
            c = mix(c,t,op("MULTIPLY",op("GREATER_THAN",op("FRACT",cross),.65),op("GREATER_THAN",mask,.44)))
        else:
            c = mix(c,a,op("GREATER_THAN",mask,.50))
            c = mix(c,t,op("LESS_THAN",mask,.31))
    if pattern == "burst":
        sweep = op("ADD",span,op("MULTIPLY",x,.48))
        c = mix(c,a,band(sweep,.67,1.14))
        c = mix(c,t,band(sweep,.34,.58))
        side_sweep = op("ADD",z,op("MULTIPLY",x,-.08))
        c = mix(c,t,band(side_sweep,1.17,1.29))
    if role == "fin" and pattern not in {"plain", "camo"}:
        c = mix(c,a,op("GREATER_THAN",z,top-.46))
        c = mix(c,t,band(z,top-.57,top-.49))
    if role in {"wing", "tail"} and pattern != "camo":
        c = mix(c,a,op("GREATER_THAN",span,top-.24))
        c = mix(c,t,band(span,top-.36,top-.30))
    if role == "body" and name == "Hangar Grey":
        c = mix(c,rgb("#49525a"),op("MULTIPLY",band(z,1.115,1.132),.45))
    if role == "body" and name == "X-59 Quiet Jet":
        nose = op("ADD",x,op("MULTIPLY",z,.48))
        c = mix(c,a,op("GREATER_THAN",nose,3.54))
        c = mix(c,t,band(nose,3.39,3.50))
    connect(c,nodes.get("Principled BSDF").inputs["Base Color"])
    return mat


def mesh(name, verts, faces, mat, smooth=False, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for face in data.polygons:
        face.use_smooth = smooth
    if bevel:
        mod = obj.modifiers.new("Soft molded edge", "BEVEL")
        mod.width, mod.segments = bevel, 4
        mod.harden_normals = True
        normals = obj.modifiers.new("Corner normals", "WEIGHTED_NORMAL")
        normals.keep_sharp = True
    return obj


def rings(name, rows, mat, smooth=True):
    count = len(rows[0])
    assert all(len(row)==count for row in rows)
    faces = [tuple(reversed(range(count)))]
    for i in range(len(rows)-1):
        faces.extend((i*count+j, i*count+(j+1)%count, (i+1)*count+(j+1)%count, (i+1)*count+j)
                     for j in range(count))
    faces.append(tuple((len(rows)-1)*count+j for j in range(count)))
    return mesh(name, [v for row in rows for v in row], faces, mat, smooth)


def prism(name, points, offset, mat, bevel):
    half = Vector(offset)/2
    n = len(points)
    verts = [Vector(v)-half for v in points] + [Vector(v)+half for v in points]
    faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return mesh(name,verts,faces,mat,True,bevel)


def cross_section(profile,x):
    """Interpolate smooth, monotone section dimensions for skin and decals alike."""
    i = max(0,min(len(profile)-2,bisect.bisect_right(profile,x,key=lambda p:p[0])-1))
    l,r = profile[i:i+2]
    h = r[0]-l[0]
    t = max(0,min(1,(x-l[0])/h))

    def slope(k,j):
        if j in (0,len(profile)-1):
            a,b = profile[:2] if j==0 else profile[-2:]
            return (b[k]-a[k])/(b[0]-a[0])
        a,b,c = profile[j-1:j+2]
        left,right = (b[k]-a[k])/(b[0]-a[0]),(c[k]-b[k])/(c[0]-b[0])
        return 2*left*right/(left+right) if left*right>0 else 0

    return [(2*t**3-3*t*t+1)*l[k] + (t**3-2*t*t+t)*h*slope(k,i)
            + (-2*t**3+3*t*t)*r[k] + (t**3-t*t)*h*slope(k,i+1) for k in range(1,len(l))]


class Toy:
    def __init__(self, variant):
        self.name,self.base,self.accent,self.trim,self.pattern,_ = variant
        self.origin = bpy.data.objects.new("Paint coordinates",None)
        bpy.context.collection.objects.link(self.origin)
        self.paint = {}
        self.fixed = {
            "glass":material("Smoked canopy plastic","#203341",.19,.25,.44),
            "mask":material("Cockpit surround","#202126",.29,.08,.28),
            "black":material("Dark insert","#232528",.35,.04,.12),
            "rubber":material("Molded black rubber","#28272a",.52,texture=.008),
            "chrome":material("Satin metal hub","#b1b8bf",.27,.76,.14),
            "axle":material("Underside dark gray","#42464b",.34,.32,.11),
            "inside":material("Recess shadow","#17181b",.58),
            "trim":material("Accent-colored molded part",self.trim,.26,.12,.27),
            "accent":material("Secondary molded color",self.accent,.25,.10,.27),
        }

    def mat(self, role, top=0):
        if role in self.fixed:
            return self.fixed[role]
        key = (role, round(top,3))
        if key not in self.paint:
            self.paint[key] = paint(role,self.base,self.accent,self.trim,self.pattern,self.origin,top,self.name)
        return self.paint[key]

    def loft(self,name,profile,role,faceted=False,y=0):
        count = 8 if faceted else 48
        steps = 1 if faceted else 8
        xs = [a[0]+(b[0]-a[0])*i/steps for a,b in zip(profile,profile[1:]) for i in range(steps)]
        xs.append(profile[-1][0])
        semicircle = [(math.sin(a*math.tau/count),math.cos(a*math.tau/count)) for a in range(count)]
        rows = []
        for x in xs:
            w,lo,hi = cross_section(profile,x)
            rows.append([(x,y+s*w,(lo+hi)/2+c*(hi-lo)/2) for s,c in semicircle])
        return rings(name,rows,self.mat(role),not faceted)

    def canopy(self,spec,faceted=False):
        lo,hi,w,sill,top = spec
        def stations(scale,offset):
            return [(lo+(hi-lo)*x, max(.015,w*r*scale), sill+offset, sill+(top-sill)*h*scale+offset)
                    for x,r,h in [(0,.12,.08),(.20,.75,.70),(.41,1,1),(.62,.95,.94),
                                  (.82,.61,.62),(1,.10,.11)]]
        self.loft("Canopy gasket",stations(1.09,-.045),"mask",faceted)
        self.loft("Smoked canopy insert",stations(1,0),"glass",faceted)

    def wing(self,name,points,thick,role,continuous=False):
        top = max(p[1] for p in points)
        if continuous:
            shape = points + [(x,-y,z) for x,y,z in reversed(points) if y>0]
            prism(name,shape,(0,0,thick),self.mat(role,top),min(.071,thick*.39))
        else:
            for side in (-1,1):
                prism(name,[(x,y*side,z) for x,y,z in points],(0,0,thick),
                      self.mat(role,top),min(.071,thick*.39))

    def fin(self,spec):
        front,tipfront,tipback,back,y,z,tip,rake = spec
        for sign in (-1,1) if y else (1,):
            span, out = y*sign,(y+rake)*sign
            points = [(front,span,z),(tipfront,out,tip),(tipback,out,tip),(back,span,z)]
            prism("Tail fin",points,(0,.18,0),self.mat("fin",tip),.070)

    def foil(self,name,stations,role):
        steps = 7
        spans = [a[0]+(b[0]-a[0])*i/steps for a,b in zip(stations,stations[1:]) for i in range(steps)]
        spans.append(stations[-1][0])
        angles = [(math.cos(j*math.tau/40),math.sin(j*math.tau/40)) for j in range(40)]
        for side in (-1,1):
            rows = []
            for y in spans:
                rear,front,z,depth = cross_section(stations,y)
                rows.append([((rear+front)/2+c*(front-rear)/2,y*side,z+s*depth*(.44+.09*c))
                             for c,s in angles])
            rings(name,rows,self.mat(role,spans[-1]))

    def racer_fin(self):
        points = [(-.98,0,1.77),(-1.85,0,2.77),(-2.01,0,2.93),(-2.29,0,2.93),
                  (-2.46,0,2.79),(-2.63,0,1.60)]
        prism("Rounded swept fin",points,(0,.24,0),self.mat("fin",2.93),.105)

    def strut(self,start,end,r,role,name="Support"):
        delta = Vector(end)-Vector(start)
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=delta.length,
                                            location=(Vector(start)+Vector(end))/2)
        obj = bpy.context.object
        obj.name = name
        obj.rotation_euler = delta.to_track_quat("Z","Y").to_euler()
        obj.data.materials.append(self.mat(role))
        for f in obj.data.polygons:
            f.use_smooth = True
        bevel = obj.modifiers.new("Rounded rim","BEVEL")
        bevel.width,bevel.segments = r*.16,3
        obj.modifiers.new("Corner normals","WEIGHTED_NORMAL")
        return obj

    def lathe(self,name,origin,section,axis,role):
        idx = "xy".index(axis)
        def vertex(pos,rad,angle):
            values = list(origin)
            values[idx] += pos
            values[1-idx] += rad*math.cos(angle)
            values[2] += rad*math.sin(angle)
            return values
        rows = [[vertex(a,r,j*math.tau/64) for j in range(64)] for a,r in section]
        if section[0]==section[-1]:  # Closed cross-section without a filled disk over the mouth.
            n = len(rows)-1
            faces = [(i*64+j, i*64+(j+1)%64, ((i+1)%n)*64+(j+1)%64, ((i+1)%n)*64+j)
                     for i in range(n) for j in range(64)]
            return mesh(name,[v for row in rows[:-1] for v in row],faces,self.mat(role),True)
        return rings(name,rows,self.mat(role))

    def engine(self,x,y,z,length,r,prop=False,cone=False):
        rear,front = -length/2,length/2
        self.lathe("Engine pod",(x,y,z),[(rear,r*.62),(rear+.09,r*.79),(rear+.22,r*.91),
                  (-length*.12,r),(front-.14,r),(front-.06,r*.96),(front,r*.83),
                  (front-.02,r*.68),(front-.10,r*.66),(front-.18,r*.67),(rear,r*.52),(rear,r*.62)],
                   "x","pod")
        self.strut((x+front-.26,y,z),(x+front-.24,y,z),r*.78,"inside","Recessed engine face")
        if prop:
            self.propeller(x+front+.07,y,z,r*1.67)
        else:
            self.nozzle(x+rear,y,z,r*.72)
            shape = [(-.12,r*.34),(.03,r*.33),(.21,r*.14),(.32,.02)] if cone else [
                (-.10,r*.30),(-.03,r*.35),(.015,r*.16),(.025,.013)]
            self.lathe("Intake center detail",(x+front-.10,y,z),shape,"x","axle")

    def nozzle(self,x,y,z,r):
        self.lathe("Satin exhaust rim",(x,y,z),[(-.21,r*.82),(-.18,r),(-.10,r*1.04),
                   (.12,r*.85),(.13,r*.60),(-.10,r*.67),(-.19,r*.71),(-.21,r*.82)],"x","axle")
        self.strut((x-.10,y,z),(x+.04,y,z),r*.68,"inside","Closed toy exhaust")

    def intake(self,x,y,z,length,r,squared=False):
        a,b=x-length/2,x+length/2
        sides=32
        def row(at,yr,zr):
            def spow(n):
                return math.copysign(abs(n)**(.48 if squared else 1),n)
            return [(at,y+yr*spow(math.cos(j*math.tau/sides)),
                     z+zr*spow(math.sin(j*math.tau/sides))) for j in range(sides)]
        rows=[row(a,r*.51,r*.31),row(a+.14,r*.87,r*.61),row(b-.15,r,r*.75),
              row(b-.05,r*.99,r*.74),row(b,r*.87,r*.65),row(b+.01,r*.73,r*.51),
              row(b-.045,r*.71,r*.47),row(b-.15,r*.71,r*.47)]
        obj = rings("Recessed scoop",rows,self.mat("pod"))
        obj.data.materials.append(self.mat("inside"))
        for poly in list(obj.data.polygons)[-(sides+1):]:
            poly.material_index=1

    def propeller(self,x,y,z,r):
        for j in range(3):
            ang = (18+j*120)*math.pi/180
            def point(d,w):
                return (x,y+d*math.sin(ang)+w*math.cos(ang),z+d*math.cos(ang)-w*math.sin(ang))
            prism("Blunt molded propeller blade",
                  [point(.04,-r*.10),point(.58*r,-r*.16),point(.91*r,-r*.12),
                   point(r,r*.03),point(.81*r,r*.12),point(.12*r,r*.08)],(.095,0,0),
                  self.mat("black"),.036)
            prism("Painted propeller tip",
                  [(x+.05,py,pz) for _,py,pz in [point(.78*r,-r*.103),point(.90*r,-r*.095),
                   point(.958*r,r*.021),point(.82*r,r*.086)]],(.009,0,0),self.mat("trim"),.004)
        self.lathe("Rounded propeller spinner",(x,y,z),
                   [(-.12,r*.235),(-.06,r*.29),(.046,r*.27),(.135,r*.19),(.17,r*.11),(.18,.015)],
                   "x","accent")

    def skin(self,profile,x,height,sign,offset):
        w,lo,hi = cross_section(profile,x)
        return (x,sign*(w*math.sqrt(max(0,1-(2*height-1)**2))+offset),lo+height*(hi-lo))

    def skin_patch(self,profile,coords,faces,name,role,offset):
        for side in (-1,1):
            verts=[self.skin(profile,x,h,side,offset) for x,h in coords]
            winding=faces if side==1 else [tuple(reversed(f)) for f in faces]
            mesh(name,verts,winding,self.mat(role),True)

    def panel(self,profile,x,height,width,local_height,name,role,offset=.013,shape=.62):
        steps = 32
        coords = [(x,height)]
        for r in (.25,.50,.75,1.0):
            for j in range(steps):
                q=j*math.tau/steps
                ca,sa=math.cos(q),math.sin(q)
                coords.append((x+r*math.copysign(abs(ca)**shape,ca)*width/2,
                               height+r*math.copysign(abs(sa)**shape,sa)*local_height/2))
        faces=[(0,j+1,(j+1)%steps+1) for j in range(steps)]
        for layer in range(3):
            a,b=1+layer*steps,1+(layer+1)*steps
            faces.extend((a+j,b+j,b+(j+1)%steps,a+(j+1)%steps) for j in range(steps))
        self.skin_patch(profile,coords,faces,name,role,offset)

    def window(self,profile,x,height,width,depth):
        w,lo,hi=cross_section(profile,x)
        self.panel(profile,x,height,width,depth/(hi-lo),"Cabin glazing","glass")

    def windshield(self,profile,spec):
        x,width,lo,hi=spec
        self.panel(profile,x,(lo+hi)/2,width*1.36,hi-lo,"Molded windshield","glass",.015)
        self.panel(profile,x-width*.92,(lo+hi)/2+.025,width*.40,(hi-lo)*.76,
                   "Side cockpit pane","glass",.014)

    def nose_art(self,profile):
        if self.name != "Shark Mouth":
            return
        x,h=2.18,.40
        self.panel(profile,x,h,.95,.32,"Shark mouth red surround","accent",.020,shape=1)
        self.panel(profile,x,h,.88,.25,"Shark mouth black print","black",.027,shape=1)
        triangles = []
        for i in range(5):
            dx=(i-2)*.13
            for side in (-1,1):
                rim=(.105-.19*abs(dx))*side
                triangles.extend([(x+dx-.06,h+rim),(x+dx+.05,h+rim),(x+dx,h+.018*side)])
        self.skin_patch(profile,triangles,[(i,i+1,i+2) for i in range(0,len(triangles),3)],
                        "Shark mouth tooth print","trim",.034)

    def gear(self,x,y,nose,r,rear_roller=False,*,width=.25,front_radius=None,hub_role="chrome"):
        # All parts built so far belong to the sprung body, including paint coordinates.
        for obj in bpy.context.collection.objects:
            obj.location.z -= BODY_DROP
        self.strut((x,-y-.065,r),(x,y+.065,r),.076,"axle","Main axle")
        for s in (-1,1):
            self.strut((x,s*y*.88,r),(x+.10,s*y*.78,1.10-BODY_DROP),.14,"axle","Molded gear leg")
            self.wheel(x,y*s,r,width,hub_role)
        nr = front_radius if front_radius is not None else (.205 if rear_roller else .29)
        self.strut((nose,0,nr),(nose-.12,0,1.25-BODY_DROP),.12,"axle","Centered roller fork")
        self.wheel(nose,0,nr,.26 if not rear_roller else .18,hub_role)

    def wheel(self,x,y,r,width,hub_role):
        origin=(x,y,r)
        w=width/2
        self.lathe("Rounded rubber tire",origin,
                   [(-w,r*.69),(-w-.025,r*.76),(-w-.024,r*.87),(-w-.005,r*.95),
                    (-w+.037,r*.99),(-w+.06,r),(w-.06,r),(w-.037,r*.99),
                    (w+.005,r*.95),(w+.024,r*.87),(w+.025,r*.76),(w,r*.69)],
                   "y","rubber")
        for s in (-1,1):
            self.lathe("Inset wheel hub",origin,[(p*s,r*k) for p,k in [
                (w-.028,.60),(w+.019,.65),(w+.030,.60),(w-.002,.52),(w-.02,.35),(w+.027,.21),(w+.025,.02)]],
                       "y",hub_role)
            self.lathe("Axle cap",origin,[(p*s,r*k) for p,k in [(w+.025,.22),(w+.043,.20),
                        (w+.052,.13),(w+.053,.015)]],"y","black")


def point_at(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def studio(samples, width, height, angle):
    scene=bpy.context.scene
    bpy.context.preferences.filepaths.save_version=0
    scene.world=bpy.data.worlds.new("Ambient studio")
    scene.world.use_nodes=True
    background=scene.world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value=(.61,.69,.81,1)
    background.inputs["Strength"].default_value=.28
    bpy.ops.mesh.primitive_plane_add(size=200)
    floor=bpy.context.object
    floor.name="Neutral seamless sweep"
    floor.data.materials.append(material("Neutral studio sweep","#c4c4bf",.66))

    def area(name,loc,energy,color,width,depth,target):
        light=bpy.data.lights.new(name,"AREA")
        light.energy,light.color,light.shape=energy,color,"RECTANGLE"
        light.size,light.size_y=width,depth
        obj=bpy.data.objects.new(name,light)
        bpy.context.collection.objects.link(obj)
        obj.location=loc
        point_at(obj,target)

    area("Large key softbox",(2.9,-4.4,8.0),1020,(1,.97,.94),6.0,4.0,(0,0,.8))
    area("Overhead strip reflection",(-3.3,1.8,6.9),780,(.87,.93,1),5.4,2.1,(0,0,1))
    area("Long fill card",(2.5,4.7,4.6),430,(.94,.97,1),5.0,3.8,(0,0,1))
    area("Front wheel card",(2.2,-6.8,2.5),145,(1,.93,.85),4.3,2.6,(0,0,.45))

    scene.render.engine="CYCLES"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.adaptive_threshold=.035
    scene.cycles.max_bounces=6
    scene.cycles.glossy_bounces=3
    scene.view_settings.view_transform="Khronos PBR Neutral"
    scene.view_settings.look="None"
    scene.view_settings.exposure=.11
    scene.render.resolution_x,scene.render.resolution_y=width,height
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="WEBP"
    scene.render.image_settings.quality=93
    scene.render.threads_mode="FIXED"
    scene.render.threads=4
    camera=bpy.data.objects.new("Product camera",bpy.data.cameras.new("Product camera"))
    bpy.context.collection.objects.link(camera)
    camera.data.type="ORTHO"
    scene.camera=camera
    position_camera(camera,floor,width/height,angle)
    return scene,floor


def position_camera(camera,floor,aspect,angle):
    camera.location=Vector({"front":(8,-13,10),"side":(1,-16,5.0),"rear":(-9,-12,8.0)}[angle])
    point_at(camera,(0,0,0))
    rotation=camera.rotation_euler.to_matrix()
    horizontal,vertical=rotation.col[0],rotation.col[1]
    bpy.context.view_layer.update()
    corners=[obj.matrix_world@Vector(c) for obj in bpy.context.scene.objects if obj.type=="MESH" and obj!=floor
             for c in obj.bound_box]
    a,b=[(min(p.dot(axis) for p in corners),max(p.dot(axis) for p in corners))
         for axis in (horizontal,vertical)]
    center=horizontal*((a[0]+a[1])/2)+vertical*((b[0]+b[1])/2-.10)
    camera.location+=center
    camera.data.ortho_scale=max((a[1]-a[0])*1.20,(b[1]-b[0])*aspect*1.20)


def render_frame(scene,path):
    # Keep a finished image intact if a run is stopped while writing its replacement.
    temporary=path.with_suffix(".part.webp")
    try:
        scene.render.filepath=str(temporary.resolve())
        bpy.ops.render.render(write_still=True)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only",action="append",default=[],help="Variant slug or airframe key (repeatable)")
    parser.add_argument("--out",type=Path)
    parser.add_argument("--samples",type=int,default=18)
    parser.add_argument("--width",type=int,default=960)
    parser.add_argument("--height",type=int,default=720)
    parser.add_argument("--skip-existing",action="store_true")
    parser.add_argument("--prototype",action="store_true",help="Save the Hangar Grey scene and two extra views")
    parser.add_argument("--racer",action="store_true",help="Render the alternate Pocket Racer body in the twelve F-16 colorways")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    matches=[v for v in variants("Main" if args.racer else None)
             if not args.only or slug(v[0]) in args.only or v[-1] in args.only]
    if not matches:
        parser.error("No variants match --only")
    if args.racer and args.prototype:
        parser.error("--prototype is for the original Pocket Viper scene")
    args.out = (args.out or ROOT/"project"/("racer-renders" if args.racer else "renders")).resolve()
    args.out.mkdir(parents=True,exist_ok=True)
    for variant in matches:
        name=slug(variant[0])
        path=args.out/f"{name}.webp"
        prototype=args.prototype and name=="hangar-grey"
        if args.skip_existing and path.is_file() and not prototype:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        airframe = "f16-racer" if args.racer else variant[-1]
        build(Toy(variant),airframe)
        scene, floor=studio(max(args.samples,32) if prototype else args.samples,
                            args.width,args.height,"front")
        print(f"Rendering {variant[0]} ({airframe})",flush=True)
        if prototype:
            bpy.context.preferences.filepaths.save_version=0
            scene.render.filepath="//hangar-grey.webp"
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type=="VIEW_3D":
                        area.spaces.active.region_3d.view_perspective="CAMERA"
                        area.spaces.active.shading.color_type="MATERIAL"
            bpy.ops.wm.save_as_mainfile(filepath=str(args.out/"pocket-viper-studio.blend"),compress=True)
        render_frame(scene,path)
        if prototype:
            for view in ("side","rear"):
                position_camera(scene.camera,floor,args.width/args.height,view)
                render_frame(scene,args.out/f"{name}-{view}.webp")


if __name__ == "__main__":
    main()
