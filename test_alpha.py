"""Replay the private Kega snapshot on Genesis Plus GX, without audio.
Run from the repository root with a local 64-bit Windows libretro core.
The fixture is specific to the before-attack state. Never distribute replay.bin.
"""
from pathlib import Path
import sys
scenario = sys.argv[1] if len(sys.argv)>1 else 'hero'
assert scenario in ('hero','paladin','level','classic','menu','cancel','boss','quickboss','bars','barclassic')
bars = scenario in ('bars','barclassic')
menu = bars or scenario in ('menu','cancel')
classic = scenario in ('classic','boss','barclassic')
paladin = scenario=='paladin'
r=bytearray(Path('build/SF2-Fast-Alpha6.bin').read_bytes())
filename='avant attack du paladin.gsx' if paladin else 'avant attack.gsx'
a=bytearray((Path('documents/savestates')/filename).read_bytes())
if not menu and scenario!='classic':
    a[0x2478+0xf70f]=0xa3 if scenario=='quickboss' else 0xa7
if scenario in ('boss','quickboss'):
    a[0x114c7]=87  # synthetic Kraken Head ID in Gizmo's enemy slot
if scenario=='level':
    a[0x10ca8]=90  # force one level in the private test fixture
assert len(a)==140408 and a[200:204]==bytes.fromhex('fc0e0000')
# Fill VRAM, CRAM, RAM and resume from WaitForVInt with Z80 stopped.
# Monitor the original sound commands without a running audio coprocessor.
# Log hit and healing commands only, then pass control to the real handler.
trap = bytes.fromhex('48e7 8080 206f 000a 3010 0c40 0053 6604 5238 f70a '
                     '0c40 0071 6604 5238 f70b 4cdf 0101 4ef9') + r[128:132]
r[128:132]=bytes.fromhex('00043d00')
r[0x43d00:0x43d00+len(trap)]=trap
a[0x2478+0xf70a:0x2478+0xf70c]=bytes(2)
code=bytearray()
def op(s):code.extend(bytes.fromhex(s))
op('33fc 0100 00a11100 33fc 0100 00a11200 4e71 4e71 4e71 13fc 0076 00a00000 33fc 0000 00a11100 13fc 0040 00a10009 43f9 00c00004')
for i,v in enumerate(a[250:269]):
 if i==1:v=4
 op(f'32bc {128+i:02x}{v:02x}')
def block(data,cmd):
 op(f'41f9 {len(r):08x} 22bc {cmd} 303c {len(data)//2-1:04x} 3498 51c8 fffc')
 r.extend(data)
op('45f9 00c00000')
block(a[0x12478:0x22478],'40000000')
block(bytes(x for i in range(274,402,2) for x in (a[i+1],a[i])),'c0000000')
block(bytes(80),'40000010')
op(f'41f9 {len(r):08x} 45f9 00ff0000 303c 7fff 34d8 51c8 fffc')
r.extend(a[0x2478:0x12478])
op(f'32bc 8164 4cf9 ffff {len(r):08x} 46fc 2300 4ef9 00000efc')
r.extend(b''.join(a[i:i+4][::-1] for i in range(128,192,4)))
r[4:8]=bytes.fromhex('00043b00')
r[0x43b00:0x43b00+len(code)]=code
Path('local/replay.bin').write_bytes(r)
from ctypes import *
from pathlib import Path
lib=CDLL(str(next(Path('local/genesis').glob('*.dll')).resolve()))
refs=[]
def cb(name,ret,*args):
 f=CFUNCTYPE(ret,*args)(lambda *x: key(x[3]) if name=='input_state' and x[0]==0 else video(*x) if name=='video_refresh' else 0)
 refs.append(f)
 getattr(lib,'retro_set_'+name)(f)
U,P=c_uint,c_void_p
cb('environment',c_bool,U,P)
cb('video_refresh',None,P,U,U,c_size_t)
cb('audio_sample',None,c_short,c_short)
cb('audio_sample_batch',c_size_t,P,c_size_t)
cb('input_poll',None)
cb('input_state',c_short,U,U,U,U)
lib.retro_init()

name=c_char_p(str(Path('local/replay.bin').resolve()).encode())
info=(P*4)(cast(name,P),None,0,None)
assert lib.retro_load_game(byref(info))
lib.retro_get_memory_data.restype=P
ram=lib.retro_get_memory_data(2)
def key(k):
 if menu:
  # Free cursor, empty tile, CONFIG, change all three, apply or cancel.
  if frame<400:
   buttons = {25:0,55:7,80:8,110:7,130:8,184:7,202:5,228:7,
              248:5,267:7,290:0 if scenario=='cancel' else 8,330:0,370:0}
   if bars:
    buttons.update({228:5,248:5,267:7})
    if classic:
     del buttons[184]
   return k==buttons.get(frame)
  return ((k==4 and 420<=frame<438) or (k==6 and 455<=frame<463)
          or (k==8 and frame in [474,475,504,505,579,580]))
 if paladin:
  return ((k==8 and frame in [25,26,720,721,768,769,800,801,865,866,930,931]) or (k==4 and 660<=frame<678) or (k==7 and 694<=frame<700) or (k==6 and 750<=frame<754))
 return (k==4 and 16<=frame<34) or (k==6 and 51<=frame<59) or (k==8 and frame in [70,71,100,101,175,176])
def video(data,w,h,p):
 global pic
 if data:pic=(string_at(data,p*h),w,h,p)

# RGB565 samples inside the left padding of each rendered bubble.
from runpy import run_path
glyphs = run_path('build.py')['TILES']
blue, red, yellow, gold = ('1101','04c9','68ee','48ec')
samples = {205:(94,68,blue), 230:(94,60,yellow)}
if paladin:
    samples = {50:(94,68,blue), 90:(70,60,yellow), 365:(70,116,red),
               960:(118,68,blue), 990:(118,92,yellow)}
elif scenario=='level':
    samples.update({f:(94,68,gold) for f in (269,300,335)})


def encoded(message, coloured):
    return b''.join((0xc5c0+glyphs.index(ord(c)) if coloured else 0xc000+ord(c))
                    .to_bytes(2,'big') for c in message)


if menu:
    samples = {602:(94,68,blue),635:(94,60,yellow)}
seen = set()
expected = ('-2','+24 EXP','+60 G','-3','+3 HP','+11 EXP') if paladin else ('-3','+15 EXP')
for frame in range(1110 if paladin else 1300 if bars else 820):
    pic = None
    lib.retro_run()
    # Ignore the initial GSX restoration, then check every visible frame.
    if frame >= 16 and not classic:
        assert pic is not None, ('missing video', frame)
        pixels, width, height, pitch = pic
        assert any(pixels[y*pitch:y*pitch+2*width].strip(b'\x00')
                   for y in range(height)), ('black frame', frame)
    b = bytearray(string_at(ram,65536))
    b[::2],b[1::2] = b[1::2],b[::2]
    if bars and frame in (165,282):
        ui=b[0xb800:0xc800]
        pos=ui.index(encoded('HP BARS',False))+32
        assert ui[pos:pos+4]==encoded('OF' if frame==165 else 'ON',False)
    if menu and not bars and frame in (165,282):
        ui=b[0xb800:0xc800]
        assert encoded('BATTLE OPTIONS',False) in ui
        for row,value in zip(('FAST BATTLES','ATTACK SOUNDS','BOSS SCENES'),
                             ('OFF','ON','ON') if frame==165 else ('ON','OFF','OFF')):
            pos=ui.index(encoded(row,False))+32
            assert ui[pos:pos+4]==encoded(value[:2],False)
    if bars and frame==315:
        assert b[0xf70f]==(0xae if classic else 0xaf)
    if menu and not bars and frame==315:
        assert b[0xf70f]==(0 if scenario=='cancel' else 0xa1)
        if scenario=='cancel':
            print('cancel OK')
            sys.exit(0)
    if classic and not bars and frame==230:
        assert b[0xf027]==5 and b[0xe830]==0
    for message in expected+('CHESTER','LV'):
        native = message in ('CHESTER', '+3 HP', '-2' if paladin else '-3')
        tiles = encoded(message, not native)
        if tiles in b[0xb800:0xc800] and message not in seen:
            print(frame,message)
            seen.add(message)
    if bars and frame in (410,718 if not classic else 1260):
        # Read the rendered sprite list. Bars use a 24 x 8 sprite, with a
        # black outline and three transparent pixels on either side.
        entries=[b[i:i+8] for i in range(0xdd00,0xde60,8)]
        levels=[(int.from_bytes(s[4:6],'big')-0x477d)//3 for s in entries
                if s[2]==8 and int.from_bytes(s[:2],'big')>1]
        assert 16 in levels and 13 in levels, levels
        if frame==410:
            assert 6 not in levels
        else:
            assert 6 in levels, levels
    if not classic and frame in samples:
        x,y,colour = samples[frame]
        start = y*pitch+2*x
        assert pixels[start:start+8]==bytes.fromhex(colour)*4, (frame, colour)
    if paladin and frame==90:
        # One 10-tile-wide window, gold indented one tile on the next row.
        reward = b.index(encoded('+24 EXP',True),0xb800,0xc800)
        assert b[reward+22:reward+32]==encoded('+60 G',True)
    if paladin and frame==650:
        assert b[0xe80f]==9 and b[0xe8a0]==24 and b[0xf027]==0
        assert b[0xf046:0xf048]==bytes([255,255])
        assert int.from_bytes(b[0xf600:0xf604],'big')==120
if classic:
    assert not set(expected).intersection(seen) and b[0xf027]==2 and b[0xe830]==15
    print(scenario,'OK')
    sys.exit(0)
assert set(expected)<=seen, seen
assert b[0xe80f]==12
assert b[0xf70a]==(0 if menu and not bars else 2 if paladin else 1), b[0xf70a]
assert b[0xf70b]==int(paladin), b[0xf70b]
if paladin:
    assert b[0xe849]==7 and b[0xe868]==11
else:
    assert b[0xf027]==2 and ('CHESTER' in seen or menu)
    if scenario=='level':
        assert b[0xe80b]==2 and b[0xe830]==5 and 'LV' in seen
    else:
        assert b[0xe830]==15
print(scenario, 'OK')
