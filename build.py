"""Build the US prototype from the user's unmodified cartridge image."""
from pathlib import Path
import hashlib
import struct

ROOT = Path(__file__).resolve().parent
BASE = 0x42600
HOOK = 0x241C8
SHA = '9adf662d09881f58ec37d174ab01e87a7fcfb24700b5f84b26c0cd4f351509e9'


# New 5x7 glyphs for coloured popups. Each pair is one row of five bits.
GLYPHS = {
    ' ': '00000000000000', '+': '0004041f040400', '-': '0000001f000000',
    '0': '0e11131519110e', '1': '040c040404040e', '2': '0e11010204081f',
    '3': '1e01010e01011e', '4': '02060a121f0202', '5': '1f10101e01011e',
    '6': '0e10101e11110e', '7': '1f010204080808', '8': '0e11110e11110e',
    '9': '0e11110f01010e', 'E': '1f10101e10101f', 'X': '11110a040a1111',
    'P': '1e11111e101010', 'G': '0f10101711110f', 'L': '1010101010101f',
    'V': '11111111110a04', 'H': '1111111f111111', 'M': '111b1515111111',
    'A': '0e11111f111111', 'T': '1f040404040404', 'K': '11121418141211',
    'D': '1e11111111111e', 'F': '1f10101e101010', 'I': '0e04040404040e',
}
TILES = list(map(ord, GLYPHS)) + [0x60, 0x61, 0x70]
LOOKUP = 0x42d00
BANK = 0x42e00


def coloured_tiles(theme):
    # Palette 2 is shared by the interface. Reuse its colours without modifying
    # CRAM, the native font, the map or any other window.
    ink, fill, rim = [
        ('1', 'aaaaaaaa', '1'),  # white on red
        ('2', 'bbbbbbbb', '1'),  # black on yellow
        ('2', 'bb777777', 'b'),  # black on amber, reflective edge
    ][theme]
    result = bytearray()
    for tile in TILES:
        if tile == 0x60:
            rows = ['02222222','f2rrrrrr','2rr22222','2r22ffff',
                    '2r2fffff','2r2fffff','2r2fffff','2r2fffff']
        elif tile == 0x61:
            rows = ['22222222','rrrrrrrr','22222222'] + ['ffffffff']*5
        elif tile == 0x70:
            rows = ['2r2fffff']*8
        else:
            rows = [''.join(ink if (bits | (bits << 1)) & (1 << x) else 'f' for x in range(5,-1,-1)) + 'ff'
                    for bits in bytes.fromhex(GLYPHS[chr(tile)]) + b'\0']
        for y, row in enumerate(rows):
            result.extend(bytes.fromhex(row.replace('f',fill[y]).replace('r',rim)))
    return result


BAR_ART = 0x1eb910
BAR_CODE = 0x63b80


def bar_art():
    # 3 x 8px tiles. Transparent margins x=0..2 and 21..23, black rim,
    # 16px gauge. Palette 3 uses B for yellow, A for red, 2 for black.
    out = bytearray()
    for remaining in range(1,17):
        fill = 'b'*remaining + 'a'*(16-remaining)
        rows = ['00'+'2'*14+'00', '02'+fill[1:-1]+'20', '2'+fill+'2',
                '02'+fill[1:-1]+'20', '00'+'2'*14+'00'] + ['0'*18]*3
        for x in (0,8,16):
            for row in rows:
                out.extend(bytes.fromhex(('000'+row+'000')[x:x+8]))
    return out


def bar_code():
    code = bytearray()
    labels, refs = {}, []

    def op(words):
        code.extend(bytes.fromhex(words))

    def label(name):
        labels[name] = BAR_CODE + len(code)

    def branch(cc, name):
        op(cc+'00')
        refs.append((len(code), name))
        op('0000')

    # Only replace the battle map's sprite callback. The game resets its
    # callback table when switching scenes, so other screens are untouched.
    label('install')
    op('48e7 fffe 1038 f70f 0200 00f8 0c00 00a8')
    branch('66','disable')
    op('0cb8 00004c68 df0a')
    branch('66','return')
    # VRAM F000..F5FF is shared with the minimap and classic battle ground.
    op(f'41f9 {BAR_ART:08x} 43f9 0000f000 303c 0300 7202 4eb8 119e 4eb8 0f2a')
    op('21fc 00000000 df0a')
    callback_ref = len(code)-6
    branch('60','return')
    label('disable')
    op('0cb8 00000000 df0a')
    check_ref = len(code)-6
    branch('66','return')
    op('21fc 00004c68 df0a')
    label('return')
    op('4cdf 7fff 4e75')

    label('turn')
    op('4eb8 4ed8 4278 b09c')
    branch('61','install')
    op('4e75')
    label('map')
    op('4eb9 001ac000')
    branch('60','install')
    label('mini')
    op('4e56 ffe0 2d78 aee2 ffe0')
    branch('61','disableMini')
    op('4ef9 00012898')
    label('disableMini')
    op('48e7 fffe')
    branch('60','disable')
    label('miniEnd')
    op('4eb8 0c80')
    branch('61','install')
    op('4e5e 4e75')

    label('render')
    # Native update positions sprites, handles scroll/blink and rebuilds
    # the sprite chain first. Only borrow hidden entries, never the cursor.
    op('4eb8 4c68 48e7 fffe 41f8 b140 43f8 e800 45f8 dd00 47f8 de60 7e3d')
    label('unit')
    op('7000 1018 0c40 002c')
    branch('64','next')
    op('e748 49f2 0000 3214 0c41 007e')
    branch('65','next')
    op('0c41 0166')
    branch('64','next')
    op('0c2c 000a 0002')
    branch('66','next')
    # HP words +0E/+0C. Ensure that injured units always show some red,
    # and living units always show at least one yellow pixel.
    op('7400 3429 000e')
    branch('67','next')
    op('3629 000c')
    branch('67','next')
    op('b443')
    branch('65','partial')
    op('7410')
    branch('60','slot')
    label('partial')
    op('e98a 84c3 4a42')
    branch('66','slot')
    op('7401')
    label('slot')
    op('b7ca')
    branch('63','order')
    op('518b 0c53 0001')
    branch('66','slot')
    # Keep the existing link byte. Low priority puts windows over bars.
    op('5d41 3681 177c 0008 0002 c4fc 0003 0642 477d 3742 0004 376c 0006 0006')
    label('next')
    op('d2fc 0038 5347')
    branch('6a','unit')
    # Move the bar sprites to the front of the existing entity chain.
    # This keeps bars visible between two vertically adjacent units.
    # Preserve the cursor tail and the relative order of all other actors.
    label('order')
    op('41f8 dcb8 45f8 dc80 7e2f')
    label('link')
    op('7000 1028 0003 0c40 0010')
    branch('65','return')
    op('3200 e749 43f2 1000 0c29 0008 0002')
    branch('66','advance')
    op('0c69 4780 0004')
    branch('65','advance')
    op('0c69 47ad 0004')
    branch('62','advance')
    op('1169 0003 0003 1378 dcbb 0003 11c0 dcbb')
    branch('60','again')
    label('advance')
    op('2049')
    label('again')
    op('5347')
    branch('6a','link')
    branch('60','return')
    for pos in (callback_ref,check_ref):
        struct.pack_into('>I',code,pos,labels['render'])
    for pos,name in refs:
        struct.pack_into('>h',code,pos,labels[name]-BAR_CODE-pos)
    return code, labels


CONFIG = 0x63500
# F70F is the last padding byte after battle area height, within the slot
# checksum. A0..AF encode fast (1), attack sounds (2), boss scenes (4), HP bars (8).
# Unmarked saves start in classic mode with sounds and boss scenes enabled.
def config_code():
    code = bytearray()
    labels, refs = {}, []

    def op(words):
        code.extend(bytes.fromhex(words))

    def label(name):
        labels[name] = CONFIG + len(code)

    def branch(cc, name):
        op(cc+'00')
        refs.append((len(code), name))
        op('0000')

    # End of WriteBattlesceneScript. A6 points just beyond the terminator.
    # Classic scenes need the script in the original buffer before video init.
    label('route')
    op('1038 f70f 0200 00f1 0c00 00a1')
    branch('66','classic')
    op('0838 0002 f70f')
    branch('67','fast')
    op('7000 1038 b64e')
    branch('61','boss')
    branch('67','classic')
    op('41f8 b652 3438 b63e')
    branch('67','fast')
    label('targets')
    op('7000 1018')
    branch('61','boss')
    branch('67','classic')
    op('5342')
    branch('66','targets')
    branch('60','fast')
    label('boss')
    op('4eb9 0000806c')
    # Named bosses from Kraken Head to Zeon, excluding Prism Flowers.
    op('0c41 0057')
    branch('65','ordinary')
    op('0c41 0062')
    branch('62','ordinary')
    op('0c41 005d')
    branch('67','ordinary')
    op('7000 4e75')
    label('ordinary')
    op('7001 4e75')
    label('classic')
    op('41f9 00ff4400 43f9 00ff0000')
    label('copy')
    op('32d8 b1ce')
    branch('65','copy')
    op('33fc ffff 00ff4400')
    label('fast')
    op('4e5a 4cdf 7fff 4e75')

    label('menu')
    op('48e7 fffe 5238 b13f 303c 1a11 323c 031c 4eb8 4802 3600')
    branch('6b','exit')
    op('2649 7800 7a00 1a38 f717 7c00 1c38 f718 7e00 1e38 f70f')
    op('3007 0240 00f0 0c40 00a0')
    branch('67','init')
    op('3e3c 00a6')
    label('init')
    op('303c 1a11 224b 4eb9 00013c9c')

    def write(row, col, text):
        offset = (row*26+col)*2
        for char in text:
            op(f'377c c0{ord(char):02x} {offset:04x}')
            offset += 2

    write(1,5,'BATTLE OPTIONS')
    for i, caption in enumerate(('FAST BATTLES','ATTACK SOUNDS','BOSS SCENES',
                                 'HP BARS','MESSAGE SPEED','BATTLE MESSAGES')):
        write(3+i*2,4,caption)
    write(15,2,'A/C: APPLY  B: CANCEL')
    branch('61','draw')
    op('3003 323c 0305 7404 4eb8 48f4 4eb8 497c')
    label('read')
    op('4eb8 0eee 7000 1038 de9b')
    branch('67','read')
    op('0800 0004')
    branch('66','close')
    op('3200 0241 0060')
    branch('66','save')
    op('0800 0000')
    branch('67','down')
    op('5344')
    branch('6a','refresh')
    op('7805')
    branch('60','refresh')
    label('down')
    op('0800 0001')
    branch('67','toggle')
    op('5244 0c44 0006')
    branch('65','refresh')
    op('7800')
    branch('60','refresh')
    label('toggle')
    op('0240 000c')
    branch('67','read')
    op('0c44 0004')
    branch('67','speed')
    branch('62','messages')
    op('0947')  # BCHG D4,D7
    branch('60','refresh')
    label('messages')
    op('0a46 0001')
    branch('60','refresh')
    label('speed')
    op('5245 0800 0002')
    branch('67','wrap')
    op('5545')
    label('wrap')
    op('0245 0003')
    label('refresh')
    op('4e40 0042')
    branch('61','draw')
    op('3003 323c 8080 4eb8 4866')
    branch('60','read')
    label('save')
    op('11c7 f70f 11c5 f717 11c6 f718')
    op(f'4eb9 {BAR_CODE:08x}')
    label('close')
    op('3003 323c 031e 7404 4eb8 48f4 4eb8 497c 3003 4eb8 492e')
    label('exit')
    op('5338 b13f 4cdf 7fff 4e75')

    label('draw')
    for i in range(6):
        row = 3+i*2
        write(row,2,' ')
        op(f'0c44 {i:04x}')
        branch('66',f'value{i}')
        write(row,2,'>')
        label(f'value{i}')
        if i==4:
            op(f'3005 0640 c031 3740 {(row*26+21)*2:04x}')
            continue
        if i==5:
            op('4a46')
            branch('66',f'off{i}')
        else:
            op(f'0807 {i:04x}')
            branch('67',f'off{i}')
        write(row,20,'ON ')
        branch('60',f'end{i}')
        label(f'off{i}')
        write(row,20,'OFF')
        label(f'end{i}')
    op('4e75')
    label('name')
    code.extend(b'CONFIG\0\0')
    for pos,name in refs:
        struct.pack_into('>h',code,pos,labels[name]-CONFIG-pos)
    return code, labels


def assemble():
    # 68000 words, with symbolic PC-relative branches.
    code = bytearray()
    labels, refs = {}, []

    def op(words):
        code.extend(bytes.fromhex(words))

    def label(name):
        labels[name] = len(code)

    def branch(cc, name):
        op(cc + '00')
        refs.append((len(code), name))
        op('0000')

    op('0c79 ffff 00ff4400')
    branch('66','quick')
    op('4eb9 00018004 4ef9 000241ce')
    label('quick')
    op('48e7 fffe')  # save D0-D7/A0-A6, original A6 also saved by caller
    # Resolve the game's script in order. D0/D1 contain the initial enemy/ally.
    op('31c0 b3ce 31c1 b3d4')
    op('4a38 af93')
    branch('67','resolved')
    op('4eb9 00010018')
    label('resolved')
    op('4278 b402 11fc 00ff b58a 4238 b56c 4df9 00ff4400')
    label('next')
    op('301e')
    branch('6b','finish')
    # Operands are words. Animation, timing and dialog commands have no
    # gameplay side effects. Gold and item awards occur during script creation.
    handlers = ['skip2','skip2','skip1','skip1','next','next',
                'enemy','ally','enemyOnly','allyOnly','hitEnemy','hitAlly',
                'next','next','skip1','exp','message','message','next','next','next']
    for number, name in enumerate(handlers):
        op(f'0c40 {number:04x}')
        branch('67',name)
    label('finish')
    # Keep the map live. Run the leader event, pop the caller's saved A6,
    # then use the native end-of-turn window and sprite cleanup.
    op('4cdf 7fff 4eb9 00044050 4cdf 4000 4238 b199 4ef9 0002420e')
    label('message')
    op('0c56 011e')
    branch('66','gold')
    op('302e 0002 7e0a')
    branch('61','popup')
    branch('60','skipMessage')
    label('gold')
    op('0c56 0189')
    branch('66','skipMessage')
    op('3038 b3d4 7600 362e 0008 7e09')
    branch('61','popup')
    label('skipMessage')
    op('dcfc 000a')
    branch('60','next')
    label('skip2')
    op('544e')
    label('skip1')
    op('544e')
    branch('60','next')
    for side, slot, other in [('enemy','b3ce','b3d4'),('ally','b3d4','b3ce')]:
        label(side+'Only')
        op('31fc ffff '+other+' 31de '+slot)
        branch('60','next')
        label(side)
        op('31de '+slot)
        branch('60','skip1')

    label('hitEnemy')
    op('4bf8 b3ce')
    branch('60','reaction')
    label('hitAlly')
    op('4bf8 b3d4')
    label('reaction')
    op('3015 0c40 ffff')
    branch('66','apply')
    op('504e')
    branch('60','next')
    label('apply')
    for stat, plus, minus in [('hp','8110','8140'),('mp','8108','813c')]:
        op('321e')
        branch('6b',stat+'minus')
        op('4eb9 0000'+plus)
        branch('60',stat+'done')
        label(stat+'minus')
        op('4441 4eb9 0000'+minus)
        label(stat+'done')
    op('321e 4eb9 00008094 4eb9 00008164 544e')
    op('3015 7600 362e fff8')
    branch('67','checkDead')
    branch('6b','damage')
    op('7e02')
    branch('60','showHP')
    label('damage')
    op('4443 7e00 0c43 8000')
    branch('66','showHP')
    op('7e0b')
    label('showHP')
    op('0838 0001 f70f')
    branch('67','silent')
    op('0c47 0002')
    branch('67','healSound')
    op('4e40 0053')
    branch('60','silent')
    label('healSound')
    op('4e40 0071')
    label('silent')
    branch('61','popup')
    label('checkDead')
    op('3015 4eb9 00008048 4a41')
    branch('66','next')
    # Append victim and terminator to the native post-turn removal queue.
    op('3238 b402 41f8 b58a 1180 1000 11bc 00ff 1001 5278 b402 3abc ffff')
    branch('60','next')

    label('exp')
    op('7200 321e 3038 b3d4 0c40 ffff')
    branch('67','next')
    op('2f01 0241 7fff 4eb9 00008114 261f 4a43')
    branch('6f','levelCheck')
    # Consume the adjacent gold message together with EXP. Gold has
    # already been credited by the game. A6 points at the next command.
    op('3038 b3d4 7e01 0c96 00100189')
    branch('66','expOnly')
    op('7e0c')
    branch('61','popup')
    op('dcfc 000c')
    branch('60','levelCheck')
    label('expOnly')
    branch('61','popup')
    label('levelCheck')
    op('3038 b3d4 4eb9 0000804c 0441 0064')
    branch('65','next')
    op('4eb9 000080c4 4eb9 00008200')
    for index in range(6):
        op(f'3038 b3d4 7600 1638 {0xaf82+index:04x}')
        branch('67','stat'+str(index))
        op('0c03 00ff')
        branch('67','next')
        op(f'7e{3+index:02x}')
        branch('61','popup')
        label('stat'+str(index))
    branch('60','next')

    label('popup')
    op('48e7 fffe')
    # Mode 13 = allied damage. The sign bit of the byte identifies enemies.
    op('4a47')
    branch('66','coords')
    op('4a00')
    branch('6b','coords')
    op('7e0d')
    label('coords')
    # Convert combatant coordinates to screen tiles, clamp to 32x28.
    for side, getter, camera, reg, low, high, bias in [
            ('x','8014','a810',4,0,22,4), ('y','8008','a812',5,2,23,4)]:
        op(f'4eb9 0000{getter} 0241 00ff c2fc 0003 3438 {camera} ee4a 9242')
        op(f'0441 {bias:04x} 0c41 {low:04x}')
        branch('6c',side+'min')
        op(f'72{low:02x}')
        label(side+'min')
        op(f'0c41 {high:04x}')
        branch('6f',side+'max')
        op(f'72{high:02x}')
        label(side+'max')
        op('3801' if reg == 4 else '3a01')
    op('343c 0a03 0c47 000c')
    branch('66','create')
    op('5242 0c45 0002')
    branch('63','create')
    op('5345')
    label('create')
    op('e14c 1805 3204 3002 4eb8 4802 3c00')
    branch('6b','done')
    op('2449 3002 4eb9 00013c9c 43ea 0016')
    # Extra reward row, up to 65535 G. A6 still references the gold message.
    op('0c47 000c')
    branch('66','single')
    op('2f03 7600 362e 000a 0c43 2710')
    branch('64','wideGold')
    op('337c c047 0020 43e9 001e')
    branch('60','goldDigits')
    label('wideGold')
    op('337c c047 0022 43e9 0020')
    label('goldDigits')
    op('86fc 000a 4843 0643 c030 3303 4243 4843 4a43')
    branch('66','goldDigits')
    op('333c c02b 261f 43ea 0016')
    label('single')
    for mode, word in [(10,'MISS'),(11,'KO')]:
        op(f'0c47 {mode:04x}')
        branch('66','after'+word)
        op('5849')
        for c in word:
            op(f'32fc c0{ord(c):02x}')
        branch('60','animate')
        label('after'+word)
    # Right-align up to three digits and place the sign beside the value.
    for i, caption in enumerate(['','EXP','HP','LV','HP','MP','ATK','DEF','AGI','G','','','EXP']):
        if not caption:
            continue
        op(f'0c47 {i:04x}')
        branch('66','caption'+str(i))
        for pos,c in enumerate(caption):
            op(f'337c c0{ord(c):02x} {10+pos*2:04x}')
        label('caption'+str(i))
    op('5049 0c43 03e7')
    branch('65','number')
    op('363c 03e7')
    label('number')
    op('86fc 000a 4843 0643 c030 3303 4243 4843 4a43')
    branch('66','number')
    op('0c47 000d')
    branch('67','negative')
    op('4a47')
    branch('67','negative')
    op('0c47 0003')
    branch('67','animate')
    op('333c c02b')
    branch('60','animate')
    label('negative')
    op('333c c02d')
    label('animate')
    # Colour only this window. Upload one small glyph bank into the closed
    # command menu's VRAM tiles. The next menu reloads its own artwork.
    op('0c47 000d')
    branch('67','red')
    for mode in [1,9,12]:
        op(f'0c47 {mode:04x}')
        branch('67','yellow')
    op('0c47 0003')
    branch('65','bounce')
    op('0c47 0008')
    branch('62','bounce')
    size = len(TILES)*32
    op(f'41f9 {BANK+2*size:08x}')
    branch('60','upload')
    label('red')
    op(f'41f9 {BANK:08x}')
    branch('60','upload')
    label('yellow')
    op(f'41f9 {BANK+size:08x}')
    label('upload')
    op(f'43f9 0000b800 303c {size//2:04x} 7202 4eb8 119e')
    op(f'41f9 {LOOKUP:08x} 741d 0c47 000c')
    branch('66','remap')
    op('7427')
    label('remap')
    op('3012 3200 0241 00ff 0240 f800 1030 1000 0040 05c0 34c0 5342')
    branch('6a','remap')
    label('bounce')
    for delta in ('5341 5341','5341'):
        op('3006 3204 '+delta+' 7405 4eb8 48f8 4eb8 497c')
    op('0c47 000c')
    branch('66','shortHold')
    op('7e1d')
    branch('60','hold')
    label('shortHold')
    op('7e11')
    label('hold')
    op('4eb8 0eee 51cf fffa 3006 323c 2000 7401 4eb8 48f8 4eb8 497c 3006 4eb8 492e 4eb8 0eee')
    label('done')
    op('4cdf 7fff 4e75')
    for pos, name in refs:
        struct.pack_into('>h', code, pos, labels[name]-pos)
    return code


def build():
    raw = (ROOT.parent / 'Shining Force II (U) [!].bin').read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('Unexpected ROM revision')
    data = bytearray(raw)
    code = assemble()
    if data[BASE:BASE+len(code)] != b'\xff'*len(code):
        raise ValueError('Expected free space')
    banks = b''.join(coloured_tiles(i) for i in range(3))
    if BASE+len(code)>LOOKUP or data[LOOKUP:BANK+len(banks)] != b'\xff'*(BANK+len(banks)-LOOKUP):
        raise ValueError('Insufficient space for popup tiles')
    data[LOOKUP:BANK] = bytes(TILES.index(i) if i in TILES else 0 for i in range(256))
    data[BANK:BANK+len(banks)] = banks
    data[BASE:BASE+len(code)] = code
    data[HOOK:HOOK+6] = bytes.fromhex('4ef9 00042600')
    # FF0000 holds live map data. Reuse movement scratch after pathfinding,
    # before the next unit rebuilds its grid. Match the reader above.
    data[0x9baa:0x9bac] = bytes.fromhex('4400')
    menu, labels = config_code()
    if data[CONFIG:CONFIG+len(menu)] != b'\xff'*len(menu):
        raise ValueError('Insufficient menu space')
    data[CONFIG:CONFIG+len(menu)] = menu
    for pos, entry in [(0x1586e,'menu'),(0x9dce,'route')]:
        struct.pack_into('>HI',data,pos,0x4ef9,labels[entry])
    struct.pack_into('>I',data,0x1124c,labels['name'])
    bars, entrypoints = bar_code()
    if CONFIG + len(menu) > BAR_CODE:
        raise ValueError('Menu overlaps HP code')
    for addr, block in ((BAR_ART,bar_art()),(BAR_CODE,bars)):
        if data[addr:addr+len(block)] != b'\xff'*len(block):
            raise ValueError('HP area not empty')
        data[addr:addr+len(block)] = block
    for pos,name in [(0x23eb0,'turn'),(0x25684,'map'),(0x1288e,'mini'),(0x129e0,'miniEnd')]:
        struct.pack_into('>HI',data,pos,0x4ef9 if name.startswith('mini') else 0x4eb9,entrypoints[name])
    data[0x23eb6:0x23eb8] = bytes.fromhex('4e71')
    checksum = sum(x for x, in struct.iter_unpack('>H',data[512:])) & 65535
    struct.pack_into('>H',data,398,checksum)
    return data


if __name__ == '__main__':
    folder = ROOT / 'build'
    folder.mkdir(exist_ok=True)
    (folder / 'SF2-Fast-Alpha6.bin').write_bytes(build())
