"""Render the five F-16 toy body studies in a shared Thunderbirds scheme."""

import argparse
import math
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from catalog import slug
from f16_studies import STUDIES, build_study
from render_studio import BODY_DROP, Toy, cross_section, material, mesh, position_camera, render_frame, rgb, studio

WHITE, RED, BLUE = "#f4f4ef", "#d01c28", "#162740"


class ThunderbirdToy(Toy):
    def __init__(self, study):
        super().__init__((study.name,WHITE,RED,"#d4d7da","plain","f16-study"))
        self.study=study
        self.ink=material("Dark blue pad print",BLUE,.37,.04,.15)

    def mat(self,role,top=0):
        if role in self.fixed:
            return self.fixed[role]
        key=(role,round(top,3))
        if key not in self.paint:
            self.paint[key]=self.livery(role,top)
        return self.paint[key]

    def livery(self,role,top):
        mat=material(f"Thunderbirds {role}",WHITE,.235,.06,.40,.0008)
        nodes,links=mat.node_tree.nodes,mat.node_tree.links

        def link(value,socket):
            if isinstance(value,bpy.types.NodeSocket):
                links.new(value,socket)
            else:
                socket.default_value=value

        def op(name,a,b=0):
            node=nodes.new("ShaderNodeMath")
            node.operation=name
            link(a,node.inputs[0])
            link(b,node.inputs[1])
            return node.outputs[0]

        def band(value,low,high):
            return op("MULTIPLY",op("GREATER_THAN",value,low),op("LESS_THAN",value,high))

        def mix(a,b,factor):
            node=nodes.new("ShaderNodeMixRGB")
            link(factor,node.inputs[0])
            link(a,node.inputs[1])
            link(b,node.inputs[2])
            return node.outputs[0]

        tex=nodes.new("ShaderNodeTexCoord")
        tex.object=self.origin
        xyz=nodes.new("ShaderNodeSeparateXYZ")
        links.new(tex.outputs["Object"],xyz.inputs[0])
        x,y,z=xyz.outputs
        span=op("ABSOLUTE",y)
        w,r,b=rgb(WHITE),rgb(RED),rgb(BLUE)
        color=w
        tail,nose=self.study.hull[0][0],self.study.hull[-1][0]
        along=op("MULTIPLY",op("SUBTRACT",x,tail),1/(nose-tail))
        if role=="body":
            # The blue nose band sweeps forward at the top, then opens into a white chevron.
            nose_ring=op("ADD",along,op("ADD",op("MULTIPLY",op("SUBTRACT",z,1.48),.17),
                                         op("MULTIPLY",span,-.026)))
            color=mix(color,b,band(nose_ring,.78,.836))
            color=mix(color,r,op("GREATER_THAN",nose_ring,.892))
            bird_belly=op("MULTIPLY",op("LESS_THAN",z,1.10),band(along,.045,.746))
            color=mix(color,b,bird_belly)
        if role in {"wing","tail"}:
            geo=nodes.new("ShaderNodeNewGeometry")
            normal=nodes.new("ShaderNodeSeparateXYZ")
            links.new(geo.outputs["Normal"],normal.inputs[0])
            below=op("LESS_THAN",normal.outputs["Z"],-.10)
            s=op("MULTIPLY",span,1/top)
            # Project stepped feathers into the lower wing only, leaving the upper wing white.
            feather=op("FLOOR",op("MULTIPLY",s,6))
            swept=op("ADD",along,op("ADD",op("MULTIPLY",s,.55),op("MULTIPLY",feather,.017)))
            color=mix(color,b,op("MULTIPLY",below,band(swept,.18,.77)))
            color=mix(color,b,band(s,.843,.885))
            color=mix(color,r,op("GREATER_THAN",s,.925))
        if role=="fin":
            front,tipfront,_,_,_,base,crown,_=self.study.fin
            height=op("MULTIPLY",op("SUBTRACT",z,base),1/(crown-base))
            leading=op("ADD",front,op("MULTIPLY",height,tipfront-front))
            scallop=op("MULTIPLY",op("COSINE",op("MULTIPLY",height,math.tau*3)),.092)
            edge=op("ADD",leading,op("ADD",-.25,scallop))
            color=mix(color,r,op("MAXIMUM",op("GREATER_THAN",x,edge),op("GREATER_THAN",height,.945)))
        link(color,nodes.get("Principled BSDF").inputs["Base Color"])
        return mat

    def decals(self,number):
        # Dot the white tail field with dark stars, like the demo jets.
        front,tipfront,tipback,back,_,base,crown,_=self.study.fin
        for i,t in enumerate((.20,.34,.50,.65,.79,.87)):
            leading=front+(tipfront-front)*t
            trailing=back+(tipback-back)*t
            cx=leading+(trailing-leading)*(.77 if i%2==0 else .86)
            cz=base+(crown-base)*t-BODY_DROP
            radius=.063 if i<4 else .046
            for side in (-1,1):
                verts=[(cx,.092*side,cz)]
                for j in range(10):
                    a=j*math.tau/10
                    r=radius if j%2==0 else radius*.43
                    verts.append((cx+r*math.sin(a),.092*side,cz+r*math.cos(a)))
                mesh("Fin star",verts,[(0,j+1,(j+1)%10+1) for j in range(10)],self.ink)
        hull=self.study.hull
        rear,front=hull[0][0],hull[-1][0]
        self.side_text("UNITED STATES AIR FORCE",hull,rear+.37*(front-rear),.71,.12)
        # Keep the dark numeral on the white patch aft of the curved nose stripe.
        self.side_text(str(number),hull,rear+.71*(front-rear),.40,.19)

    def side_text(self,text,hull,x,height,size):
        for side in (-1,1):
            bpy.ops.object.text_add()
            obj=bpy.context.object
            obj.name=f"Pad print · {text}"
            obj.data.body=text
            obj.data.align_x="CENTER"
            obj.data.align_y="CENTER"
            obj.data.size=size
            obj.data.offset=.002
            bpy.ops.object.convert(target="MESH")
            obj.data.materials.append(self.ink)
            _,lo,hi=cross_section(hull,x)
            for v in obj.data.vertices:
                px=x-v.co.x*side
                h=height+v.co.y/(hi-lo)
                u,y,z=self.skin(hull,px,h,side,.012)
                v.co=(u,y,z-BODY_DROP)
            obj.data.update()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only",action="append",default=[])
    parser.add_argument("--samples",type=int,default=16)
    parser.add_argument("--width",type=int,default=960)
    parser.add_argument("--height",type=int,default=720)
    parser.add_argument("--out",type=Path,default=ROOT/"project"/"thunderbirds")
    parser.add_argument("--front-only",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    entries=[(i,s) for i,s in enumerate(STUDIES,1) if not args.only or slug(s.name) in args.only]
    if not entries:
        parser.error("No body study matches --only")
    args.out.mkdir(parents=True,exist_ok=True)
    for i,study in entries:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        toy=ThunderbirdToy(study)
        build_study(toy,study)
        toy.decals(i)
        scene,floor=studio(args.samples,args.width,args.height,"front")
        # Preserve readable white-shell highlights against the neutral sweep.
        scene.view_settings.exposure=-.26
        floor_material=floor.data.materials[0]
        floor_material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=rgb("#bebebc")
        key=slug(study.name)
        print(f"Rendering {study.name} / Thunderbird {i}",flush=True)
        render_frame(scene,args.out/f"{key}.webp")
        if not args.front_only:
            position_camera(scene.camera,floor,args.width/args.height,"side")
            render_frame(scene,args.out/f"{key}-side.webp")


if __name__=="__main__":
    main()
