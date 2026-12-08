"""Canonical lineup for both the original illustrations and studio renders."""

import re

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


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def variants(board=None):
    for key, _, _, kind, items in boards:
        if board is not None and key != board:
            continue
        for name, base, accent, trim, pattern, *override in items:
            yield name, base, accent, trim, pattern, kind or override[0]
