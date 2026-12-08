import json, math
INK='#1d2127'
n=[0]
# nose points right, 400x200. body, wing, fins(list), stab, canopy(path), wheels(x), extras
A={
'f16':dict(body='M40 100 C70 88 130 86 180 82 C220 70 262 70 292 88 C330 91 362 98 384 108 C350 118 300 124 240 126 L225 138 C200 142 170 140 160 130 L48 122 Z',
  fins=['M52 96 L50 26 L84 26 L150 90 Z'],wing='M120 112 L215 108 L150 146 L112 146 Z',stab='M40 112 L100 108 L62 136 L36 136 Z',
  can='M222 84 C236 64 278 66 296 89 Z',wheels=[150,282]),
'f15':dict(body='M34 96 L150 90 C190 88 210 72 245 72 C270 72 285 86 305 90 C340 94 368 100 386 108 C350 120 300 126 250 128 L240 134 L70 134 L34 122 Z',
  fins=['M70 94 L58 34 L90 34 L138 92 Z','M108 94 L112 22 L146 22 L184 90 Z'],wing='M130 110 L235 106 L140 150 L108 150 Z',stab='M34 116 L96 112 L52 142 L24 140 Z',
  can='M228 76 C244 56 286 62 298 90 Z',wheels=[150,296]),
'f14':dict(body='M28 100 L190 88 C215 70 270 70 296 90 C335 94 366 100 388 108 C340 122 280 128 220 130 L60 132 L28 120 Z',
  fins=['M58 98 L50 36 L82 36 L124 96 Z','M104 96 L112 28 L142 28 L170 92 Z'],wing='M150 106 L240 104 L96 150 L64 148 Z',stab='M28 114 L84 112 L40 138 L18 136 Z',
  can='M216 80 C232 60 284 62 298 91 Z',wheels=[148,300]),
'sr71':dict(body='M14 112 C60 100 150 98 230 96 C300 94 350 102 394 114 C340 122 260 126 180 126 L30 122 Z',
  fins=['M70 102 L96 58 L128 58 L124 100 Z'],wing='M60 114 L260 110 L90 140 L40 138 Z',stab='',can='M270 97 C286 86 316 90 330 102 Z',wheels=[140,300],
  extra='<rect x="82" y="108" width="104" height="30" rx="15" fill="{a}" stroke="%s" stroke-width="3"/><path d="M186 112 L214 123 L186 134 Z" fill="{t}"/>'%INK),
'conc':dict(body='M18 104 C70 92 180 92 300 94 C335 95 362 106 392 130 C362 126 335 118 300 118 L60 118 Z',
  fins=['M44 98 L40 30 L72 30 L140 95 Z'],wing='M70 110 C150 108 220 108 280 110 C200 120 150 140 70 142 Z',stab='',can='M318 98 L340 104 L348 112 L316 106 Z',wheels=[150,310],windows=(120,290,104),
  extra='<path d="M110 126 L196 126 L190 144 L104 144 Z" fill="{t}" stroke="%s" stroke-width="3"/>'%INK),
'b2':dict(body='M20 126 C90 118 140 96 196 80 C226 72 262 84 280 100 C322 108 360 116 386 126 C320 140 240 144 180 140 C130 146 70 136 20 126 Z',
  fins=[],wing='M60 128 L330 124 L240 146 L190 134 L140 148 Z',stab='',can='M236 86 C250 80 268 88 278 100 L244 98 Z',wheels=[150,270]),
'f117':dict(body='M30 118 L150 94 L224 62 L276 94 L390 122 L290 134 L110 136 Z',
  fins=['M44 116 L24 52 L58 52 L130 104 Z'],wing='M120 118 L270 116 L112 152 L70 150 Z',stab='',can='M222 68 L260 90 L214 90 Z',wheels=[160,286]),
'bizjet':dict(body='M36 88 C90 90 130 82 200 80 L300 80 C350 82 384 100 386 108 C376 124 340 128 300 128 L160 128 C110 126 70 112 36 96 Z',
  fins=['M54 92 L34 30 L70 30 L130 88 Z'],wing='M170 114 L250 114 L150 152 L118 152 L106 134 L122 150 Z',stab='M14 28 L84 28 L70 40 L30 40 Z',
  can='M326 86 C346 88 362 94 372 102 L330 102 Z',wheels=[190,320],windows=(160,300,98),
  extra='<rect x="82" y="82" width="76" height="28" rx="14" fill="{t}" stroke="%s" stroke-width="3"/>'%INK),
'jumbo':dict(body='M28 86 C80 90 120 76 190 76 L250 76 C268 52 340 52 366 78 C386 92 392 106 380 118 C368 130 340 132 300 132 L140 132 C100 128 60 108 28 94 Z',
  fins=['M46 90 L34 24 L70 24 L124 84 Z'],wing='M180 114 L262 114 L150 154 L116 154 Z',stab='M24 94 L90 100 L40 112 L14 110 Z',
  can='M330 66 C344 66 356 72 362 80 L332 80 Z',wheels=[170,200,330],windows=(120,320,96),
  extra='<rect x="170" y="128" width="46" height="22" rx="11" fill="{t}" stroke="%s" stroke-width="3"/>'%INK),
'guppy':dict(body='M30 104 C60 96 80 40 190 36 C300 34 372 66 380 100 C386 124 356 136 310 136 L130 136 C90 130 50 116 30 110 Z',
  fins=['M46 104 L34 30 L70 30 L110 90 Z'],wing='M170 118 L260 118 L160 154 L124 154 Z',stab='M22 106 L92 108 L44 124 L12 122 Z',
  can='M340 86 C356 90 368 96 372 106 L342 104 Z',wheels=[180,320],windows=(330,331,98),
  extra='<rect x="188" y="130" width="48" height="22" rx="8" fill="{t}" stroke="%s" stroke-width="3"/><ellipse cx="240" cy="141" rx="5" ry="30" fill="{a}" stroke="%s" stroke-width="2"/>'%(INK,INK)),
'shuttle':dict(body='M52 74 L260 74 C320 76 370 98 384 116 C372 132 340 136 300 136 L52 136 Z',
  fins=['M56 78 L38 20 L72 20 L142 76 Z'],wing='M60 128 L270 124 L220 140 L70 154 Z',stab='',can='M300 84 L330 94 L338 106 L298 100 Z',wheels=[130,310],
  extra='<path d="M52 82 L28 74 L28 100 L52 96 Z M52 108 L26 104 L26 132 L52 124 Z" fill="%s"/>'%INK),
'x15':dict(body='M36 94 L240 90 C310 90 360 102 394 112 C360 122 310 130 240 130 L36 128 Z',
  fins=['M44 96 L56 40 L92 40 L110 94 Z','M48 124 L58 160 L84 160 L100 124 Z'],wing='M130 112 L210 110 L150 144 L124 144 Z',stab='M36 112 L90 110 L52 134 L30 132 Z',can='M270 94 C286 80 312 84 322 98 Z',wheels=[130,300]),
'x59':dict(body='M24 100 L130 94 C160 72 205 76 225 96 L396 114 L230 120 C190 132 120 134 50 126 L24 116 Z',
  fins=['M40 100 L32 32 L62 32 L118 96 Z'],wing='M86 114 L220 112 L100 144 L70 142 Z',stab='M200 112 L252 114 L206 128 Z',can='M168 84 C184 76 210 82 222 96 Z',wheels=[120,250],
  extra='<rect x="92" y="68" width="66" height="28" rx="14" fill="{t}" stroke="%s" stroke-width="3"/>'%INK),
'u2':dict(body='M30 100 C90 94 150 90 230 86 C290 80 350 96 380 110 C350 124 300 126 220 124 L40 118 Z',
  fins=['M46 100 L40 36 L74 36 L116 96 Z'],wing='M170 106 L240 106 L70 156 L40 154 Z',stab='M30 108 L84 108 L46 128 L24 126 Z',can='M254 87 C270 68 306 74 316 94 Z',wheels=[160,260]),
'mustang':dict(body='M34 96 L150 90 C175 66 220 70 238 90 L330 92 C350 94 362 102 366 110 C358 124 340 130 300 130 L170 134 L40 110 Z',
  fins=['M42 98 L40 46 C60 36 76 44 82 60 L112 94 Z'],wing='M180 114 L270 114 L200 154 L160 154 Z',stab='M28 100 L92 102 L50 118 L22 114 Z',can='M168 91 C182 66 222 70 236 92 Z',wheels=[110,260],prop=370),
'highwing':dict(body='M30 96 L150 90 L176 66 L270 66 L298 92 L346 98 C364 104 366 124 346 130 L200 136 L40 110 Z',
  fins=['M38 98 L30 42 L62 42 L108 94 Z'],wing='M140 58 L300 54 C316 56 316 68 300 70 L146 72 Z',stab='M24 100 L90 102 L56 116 L20 112 Z',can='M180 72 L264 72 L286 92 L170 92 Z',wheels=[200,320],prop=368),
}
def plane(kind,base,accent,trim,pat,label=''):
    s=A[kind];n[0]+=1;c='c%d'%n[0]
    P=lambda d,f:f'<path d="{d}" fill="{f}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
    pats={'plain':'',
     'cheat':f'<rect y="106" width="400" height="11" fill="{accent}"/><rect y="119" width="400" height="4" fill="{trim}"/>',
     'belly':f'<rect y="112" width="400" height="90" fill="{accent}"/>',
     'nose':f'<rect x="316" width="90" height="200" fill="{accent}"/><rect x="304" width="9" height="200" fill="{trim}"/>',
     'bands':''.join(f'<path d="M{x} 0 h18 l-50 200 h-18 Z" fill="{accent}"/>' for x in (160,196))+f'<path d="M232 0 h9 l-50 200 h-9 Z" fill="{trim}"/>',
     'camo':f'<path d="M40 60 q50 20 40 50 t-60 30z M130 100 q40 -30 80 0 t-20 40 q-50 10 -60 -40z M260 60 q50 0 60 40 t-50 30 q-30 -30 -10 -70z" fill="{accent}"/><path d="M90 120 q30 -10 50 20 h-50z M320 100 q30 -5 50 20 l-40 10z" fill="{trim}"/>',
     'burst':''.join(f'<path d="M390 110 L0 {y} L0 {y+16} Z" fill="{accent}"/>' for y in (40,90,140))+f'<path d="M390 110 L0 66 L0 78 Z" fill="{trim}"/>'}
    o=[f'<svg viewBox="0 0 400 200" width="100%" role="img" aria-label="{label}" style="display:block">',
       '<ellipse cx="205" cy="185" rx="165" ry="7" fill="#000" opacity="0.10"/>']
    clipd=[s['body']]+s['fins']
    o.append(f'<defs><clipPath id="{c}">'+''.join(f'<path d="{d}"/>' for d in clipd)+'</clipPath></defs>')
    if s['stab'] and kind not in('bizjet',):o.append(f'<g transform="translate(12,-22)">{P(s["stab"],trim)}</g>')
    o+= [P(d,base) for d in s['fins']]
    o.append(P(s['body'],base))
    o.append(f'<g clip-path="url(#{c})">{pats[pat]}')
    if s['fins'] and pat!='camo':o.append(f'<rect x="0" y="0" width="200" height="52" fill="{accent}"/><rect x="0" y="52" width="200" height="7" fill="{trim}"/>')
    o.append('</g>')
    o+=[f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>' for d in clipd]
    o.append(f'<path d="{s["can"]}" fill="#26384a" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    if 'windows' in s:
        a,b,y=s['windows'];o+=[f'<circle cx="{x}" cy="{y}" r="4.5" fill="#26384a"/>' for x in range(a,b,18)]
    o.append(P(s['wing'],trim))
    if s['stab']:o.append(P(s['stab'],accent))
    o.append(s.get('extra','').format(a=accent,t=trim))
    for x in s['wheels']:
        o.append(f'<rect x="{x-4}" y="124" width="8" height="40" fill="{INK}"/><circle cx="{x}" cy="164" r="19" fill="{INK}"/><circle cx="{x}" cy="164" r="10" fill="#eef0f2"/><circle cx="{x}" cy="164" r="4" fill="{accent}"/>')
    if 'prop' in s:
        x=s['prop'];o.append(f'<ellipse cx="{x}" cy="111" rx="6" ry="54" fill="{trim}" stroke="{INK}" stroke-width="3"/><path d="M{x-6} 100 q26 11 0 22z" fill="{accent}" stroke="{INK}" stroke-width="3"/>')
    o.append('<path d="M130 101 C180 96 250 96 300 100" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity="0.45"/></svg>')
    return ''.join(o)

W='#f4f5f2';K='#2b2f36';G='#9aa3ab';DG='#5d666f';R='#c8342c';B='#1f4fa3';LB='#6fb7e0';Y='#f2b822';O='#ea6a20';GR='#4d6b3c';TN='#c2a46f';BR='#7a5536';S='#d5dade';NV='#14284b';T='#1c8c84';PK='#e8879c'
boards=[
('Main','F-16 Pocket Viper','One airframe, twelve paint jobs.','f16',[
 ('Hangar Grey',G,DG,S,'belly'),('Red White Blue',W,R,B,'burst'),('Blue Angle',NV,Y,Y,'cheat'),('Aggressor Splinter',LB,B,NV,'camo'),('Desert Fox',TN,BR,'#e3d3ac','camo'),('Jungle Cat',GR,'#2f4527',BR,'camo'),
 ('Tiger Meet',Y,K,O,'bands'),('Arctic',W,G,DG,'camo'),('Heritage Silver',S,Y,K,'cheat'),('Night Owl',K,DG,R,'nose'),('Sunset Strip',O,PK,Y,'bands'),('Test Bird',W,R,K,'nose')]),
('F15','F-15 Big Bird','Twin tails, same dozen moods.','f15',[
 ('Compass Grey',G,DG,S,'belly'),('Dark Strike',DG,K,G,'camo'),('Splash One',W,R,B,'bands'),('Desert Storm',TN,BR,G,'camo'),('Aggressor Blue',LB,NV,W,'camo'),('Gold Anniversary',K,Y,W,'cheat'),
 ('Shark Mouth',G,R,W,'nose'),('Arctic Orange',W,O,K,'nose'),('Bicentennial',W,B,R,'burst'),('Euro Green',GR,K,DG,'camo'),('Midnight',NV,LB,S,'cheat'),('Prototype',W,B,O,'bands')]),
('Fighters','More Fast Movers','Tomcat, Nighthawk, Spirit and Blackbird.',None,[
 ('Tomcat High Viz',W,R,K,'belly','f14'),('Tomcat Skull Black',G,K,Y,'nose','f14'),('Tomcat Sunburst',S,O,Y,'bands','f14'),('Nighthawk Stealth',K,DG,K,'plain','f117'),('Nighthawk Stars',W,R,B,'burst','f117'),('Nighthawk Grey',G,DG,K,'camo','f117'),
 ('Spirit Midnight',K,DG,'#3d434c','plain','b2'),('Spirit Dove',G,DG,S,'belly','b2'),('Spirit Dawn',NV,O,Y,'cheat','b2'),('Blackbird',K,R,DG,'plain','sr71'),('Blackbird White Nose',K,W,R,'nose','sr71'),('Blackbird Bare Metal',S,K,G,'nose','sr71')]),
('Research','Research Fleet','NASA-inspired schemes: white, blue, orange.',None,[
 ('Orbiter',W,K,S,'belly','shuttle'),('Shuttle Carrier 747',W,B,G,'cheat','jumbo'),('Super Guppy',W,B,S,'cheat','guppy'),('X-15 Rocket Plane',K,O,DG,'plain','x15'),('X-59 Quiet Jet',W,B,R,'belly','x59'),('Earth Science U-2',W,B,G,'cheat','u2'),
 ('Blackbird Research',K,W,B,'cheat','sr71'),('F-15 Flight Research',W,B,R,'cheat','f15'),('F-16 Flight Research',W,NV,R,'bands','f16')]),
('Icons','The Icons','Supersonic liners and warbirds.',None,[
 ('Concorde Classic',W,B,R,'cheat','conc'),('Concorde Red Tail',W,R,NV,'belly','conc'),('Concorde Pop',LB,PK,Y,'bands','conc'),('Mustang Silver',S,R,Y,'nose','mustang'),('Mustang Olive',GR,Y,W,'nose','mustang'),('Mustang Racer',Y,K,R,'bands','mustang'),
 ('Jumbo Retro',W,O,BR,'cheat','jumbo'),('Jumbo Navy',W,NV,Y,'belly','jumbo'),('Jumbo Polished',S,R,B,'cheat','jumbo')]),
('Private','Private Ramp','Gulfstream-style jets and weekend flyers.',None,[
 ('Long Range Pearl',W,NV,Y,'cheat','bizjet'),('Boardroom Black',K,Y,S,'cheat','bizjet'),('Riviera',W,T,LB,'belly','bizjet'),('Racing Green',GR,TN,W,'cheat','bizjet'),('Ranch Hand',W,R,TN,'bands','bizjet'),('Tangerine',O,W,K,'cheat','bizjet'),
 ('Sunday Flyer Red',W,R,K,'cheat','highwing'),('Bush Yellow',Y,K,W,'cheat','highwing'),('Lake Blue',W,B,LB,'belly','highwing')]),
]
canvas={"v":3,"createdOnFiles":{"v":1,"at":"2026-12-08T12:00:00Z"},"title":"Toy Hangar Collection","launch":{"view":"canvas"},"pages":[],"boards":{},"order":[],"notes":{},"designSystems":[]}
for i,(f,title,sub,kind,items) in enumerate(boards):
    cards=''
    for it in items:
        name,b,a,t,p=it[:5];k=kind or it[5]
        cards+=f'<div style="background:#ffffff;border-radius:24px;padding:20px 18px 18px">{plane(k,b,a,t,p,name+" toy plane")}<h2 style="margin:14px 0 0;font-size:19px;text-align:center">{name}</h2></div>\n'
    rows=math.ceil(len(items)/3);h=190+rows*270
    html=f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@400;600&amp;display=swap" rel="stylesheet">
<style>body{{margin:0}}</style>
</helmet>
<div style="background:#ece8df;color:{INK};font-family:Fredoka,system-ui,sans-serif;padding:48px;min-height:{h}px;box-sizing:border-box">
<h1 style="margin:0;font-size:52px">{title}</h1>
<p style="margin:6px 0 32px;font-size:20px">{sub}</p>
<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:20px">
{cards}</div>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1280,"height":{h}}}}}'>
class Component extends DCLogic {{ renderVals() {{ return {{}}; }} }}
</script>
</body>
</html>'''
    fn=f+'.dc.html';open('project/'+fn,'w').write(html)
    canvas['boards'][fn]={"x":(i%3)*1360,"y":(i//3)*1500,"w":1280,"h":h,"title":title,"expand":"fill"};canvas['order'].append(fn)
json.dump(canvas,open('project/canvas.json','w'))
print(sum(len(x[4]) for x in boards))
