"""Make the "HD" ISO: a copy of the game whose textures PCSX2 can recognise and replace.

  python patch_iso.py <game.iso> <new hd.iso>

The game itself looks and plays the same. Only the main program changes, in two ways:

1. Texture limits. Most images are not a power of two in size. PCSX2 then also hashes whatever lies next to the image in video
   memory, so its name changes from run to run. The patch adds the real size (CLAMP_1, REGION_CLAMP) to the texture packet that
   FUN_0010b1f8 builds. FUN_0010c010 sends these packets, and there
   - a power-of-two texture also gets CLAMP_1 = 0, or the limits of the texture before it would stay active;
   - if the game has just set limits of its own (the message box tiles its frame that way) they are kept in both cases.

2. Font image. Letters are drawn into a 256x512 image in the order they are first needed, over uninitialised memory. The patch
   clears that image and its palette and draws all characters English text uses in a fixed order when a font is loaded, so the
   image is constant. They keep a use count of 0, so the game can still reuse their cells for other characters.

The new code replaces the sceGs debug dump at 0x18b758, which nothing in the program or its overlays calls.

Two files for PCSX2 are saved next to the new ISO: a settings file (.ini) and a patch (.pnach). The patch turns off a filter for old TVs:
the game draws every finished frame three times, one line up, one line down and in place, the last one half transparent. At a high
resolution that shows as double edges, most of all on text. FUN_001427b0 has the draw list; the patch makes the last copy opaque."""
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'py_scripts'))
import iso_patch  # noqa: E402

ELF = '/SLPS_252.99'
FONT_CAVE, CLAMP_CAVE, SEND_CAVE, CAVE_END = 0x18b758, 0x18b958, 0x18ba00, 0x18b758 + 1784
FILTER = 0x1d8f00           # colour and opacity (0x40 = half) of the last copy. The list for the other field is made from this one, 0x260 further
REG = dict(zero=0, v0=2, v1=3, a0=4, a1=5, a2=6, s0=16, s1=17, s2=18, s3=19, s4=20, sp=29)

# first and last code of each run of characters (ASCII, then Shift-JIS), in the order they are drawn
CHARS = [(0x20, 0x7e), (0x824f, 0x8258), (0x8260, 0x8279), (0x8281, 0x829a), (0x8140, 0x8151), (0x815b, 0x815e), (0x8160, 0x8160),
         (0x8163, 0x816a), (0x816d, 0x816e), (0x8175, 0x817e), (0x8180, 0x8181), (0x8193, 0x8197), (0x8199, 0x81a8)]


# ---- a few MIPS instructions
def imm(op, rs, rt, v): return op << 26 | REG[rs] << 21 | REG[rt] << 16 | v & 0xffff
def alu(f, d, s, t): return REG[s] << 21 | REG[t] << 16 | REG[d] << 11 | f
def lw(t, o, b): return imm(0x23, b, t, o)
def lh(t, o, b): return imm(0x21, b, t, o)
def lhu(t, o, b): return imm(0x25, b, t, o)
def lbu(t, o, b): return imm(0x24, b, t, o)
def sw(t, o, b): return imm(0x2b, b, t, o)
def sb(t, o, b): return imm(0x28, b, t, o)
def addiu(t, s, v): return imm(9, s, t, v)
def ori(t, s, v): return imm(13, s, t, v)
def slti(t, s, v): return imm(10, s, t, v)
def lui(t, v): return imm(15, 'zero', t, v)
def beq(s, t, n): return imm(4, s, t, n)
def bne(s, t, n): return imm(5, s, t, n)
def sll(d, t, n): return REG[t] << 16 | REG[d] << 11 | n << 6
def sra(d, t, n): return REG[t] << 16 | REG[d] << 11 | n << 6 | 3
def addu(d, s, t): return alu(0x21, d, s, t)
def move(d, s): return alu(0x21, d, s, 'zero')
def j(a): return 2 << 26 | a >> 2 & 0x3ffffff
def jal(a): return 3 << 26 | a >> 2 & 0x3ffffff


NOP = 0


def clamp_code():
    "s1 = texture object: +0 GIF tag, +0x30 free packet entry, +0x54/56 size, +0x58/5a size rounded up to 2^n"
    return [
        lhu('v0', 0x54, 's1'), lhu('v1', 0x58, 's1'), lhu('a0', 0x56, 's1'), lhu('a1', 0x5a, 's1'),
        alu(0x26, 'v1', 'v1', 'v0'), alu(0x26, 'a1', 'a1', 'a0'), alu(0x25, 'v1', 'v1', 'a1'),
        beq('v1', 'zero', 12), addiu('a2', 'zero', 8),              # already 2^n: nothing to add
        addiu('v0', 'v0', -1), sll('v0', 'v0', 14), ori('v0', 'v0', 0xa), addiu('a0', 'a0', -1), sll('a0', 'a0', 2),
        sw('v0', 0x30, 's1'), sw('a0', 0x34, 's1'), sw('a2', 0x38, 's1'), sw('zero', 0x3c, 's1'),
        addiu('v0', 'zero', 3), sb('v0', 0, 's1'),                  # the packet now writes 3 registers
        j(0x10b3e0), NOP]


def send_code():
    "replaces the end of FUN_0010c010, which copies the packet of texture s1 to the frame's packet buffer (next free byte: 0x281bf0)"
    p, at, todo = [], {}, []

    def branch(f, s, t, label):
        todo.append((len(p), label))
        p.append(f(s, t, 0))

    p += [lui('v0', 0x28), lw('s0', 0x1bf0, 'v0'),
          lw('v1', -32, 's0'), ori('a1', 'zero', 0x8001), alu(0x26, 'v1', 'v1', 'a1'),                # v1 = 0: the game has just written CLAMP_1
          lw('a1', -24, 's0'), addiu('a1', 'a1', -8), alu(0x25, 'v1', 'v1', 'a1'),                    # (GIF tag: 1 loop, register 8; then the value)
          lbu('a2', 0, 's1'), addiu('a1', 'zero', 2)]
    branch(beq, 'a2', 'a1', 'pow2'); p += [move('v0', 'zero'), addiu('a1', 'zero', 3)]
    branch(bne, 'a2', 'a1', 'send'); p += [NOP]                                                       # mipmaps: send as it is
    branch(bne, 'v1', 'zero', 'send'); p += [lw('a1', -16, 's0'), lw('a2', -12, 's0'), alu(0x25, 'a1', 'a1', 'a2')]
    branch(beq, 'a1', 'zero', 'send'); p += [NOP]
    branch(beq, 'zero', 'zero', 'send'); p += [addiu('v0', 'zero', -16)]                              # drop our limits, keep the game's
    at['pow2'] = len(p)
    branch(beq, 'v1', 'zero', 'send'); p += [NOP, addiu('v0', 'zero', 16)]                            # add CLAMP_1 = 0
    at['send'] = len(p)
    p += [sw('v0', 0, 'sp'), lh('a0', 0x7c, 's1'), jal(0x10a070), addiu('a0', 'a0', 16),
          move('a0', 's0'), move('a1', 's1'), jal(0x1bcf94), lh('a2', 0x7c, 's1'),                    # copy the packet
          lh('a1', 0x7c, 's1'), addu('v0', 's0', 'a1'), sw('zero', 0, 'v0'), sw('zero', 4, 'v0'),     # CLAMP_1 = 0 after it
          addiu('v1', 'zero', 8), sw('v1', 8, 'v0'), sw('zero', 12, 'v0'),
          lw('v0', 0, 'sp'), addu('a1', 'a1', 'v0'), sra('v0', 'v0', 4), lbu('v1', 0, 's0'), addu('v1', 'v1', 'v0'), sb('v1', 0, 's0'),
          move('a0', 's0'), jal(0x1095a8), sra('a1', 'a1', 4), j(0x10c1ec), NOP]
    for i, label in todo:
        p[i] |= at[label] - i - 1 & 0xffff
    return p


def font_code():
    "runs at the end of the font loader FUN_00115e20; s1 = font object"
    p = [move('s2', 'zero'), move('s4', 's1')]
    top = len(p)                                                    # both copies of the font image
    p += [lw('s3', 4, 's4'), jal(0x130ed8), move('a0', 's3'), move('a0', 'v0'), move('a1', 'zero'), jal(0x1bd148), lui('a2', 1),
          jal(0x130ee8), move('a0', 's3'), move('s0', 'v0'), move('a0', 'v0'), move('a1', 'zero'), jal(0x1bd148), addiu('a2', 'zero', 64),
          lui('v1', 0x8080), ori('v1', 'v1', 0x8080), sw('v1', 0x3c, 's0'),       # palette: only entry 15 is visible
          jal(0x130a80), move('a0', 's3'), sw('zero', 0xc, 's4'), addiu('s2', 's2', 1), addiu('s4', 's4', 4), slti('v0', 's2', 2)]
    p += [bne('v0', 'zero', top - len(p) - 1), NOP,
          lui('v0', 0x1d), addiu('v1', 'zero', -1), sw('v1', 0x7fd0, 'v0')]       # next free cell = 0
    table = len(p)
    p += [NOP, NOP]
    run = len(p)
    p += [lhu('s3', 0, 's2'), lhu('s4', 2, 's2'), beq('s3', 'zero', 11), addiu('s2', 's2', 4),
          move('a0', 's1'), jal(0x116990), move('a1', 's3'),        # draw the character ...
          move('a0', 's1'), jal(0x116c50), move('a1', 'v0'),        # ... and release it again
          bne('s3', 's4', -7), addiu('s3', 's3', 1)]
    p += [beq('zero', 'zero', run - len(p) - 1), NOP, j(0x11603c), NOP]
    a = FONT_CAVE + 4 * len(p)
    p[table:table + 2] = [lui('s2', a + 0x8000 >> 16), addiu('s2', 's2', a)]
    return struct.pack('<%dI' % len(p), *p) + b''.join(struct.pack('<2H', *r) for r in CHARS) + bytes(4)


def patch_elf(elf):
    d = bytearray(elf)

    def put(va, old, new):
        o = va - 0x100000 + 0x1000
        if struct.unpack_from('<I', d, o)[0] != old:
            raise SystemExit('unexpected program (or it is already an HD ISO): %x' % va)
        struct.pack_into('<I', d, o, new)

    put(0x10b300, 0x18600037, 0x18600008)           # textures without mipmaps: go to the free slot at 0x10b324 ...
    put(0x10b324, 0, j(CLAMP_CAVE))                 # ... and on to the new code
    put(0x10b3cc, 0x24040036, 0x24040008)           # textures with mipmaps: the entry for levels 4-6 (never used) becomes CLAMP_1 = 0
    put(0x10b00c, 0xfe020040, 0)
    put(0x10c1bc, jal(0x10a070), j(SEND_CAVE))
    put(0x116008, 0x1000000c, j(FONT_CAVE))
    put(FILTER, 0x40808080, 0x40808080)             # only a check: this one is changed by the PCSX2 patch
    clamp, send = (struct.pack('<%dI' % len(c), *c) for c in (clamp_code(), send_code()))
    for va, code, end in ((FONT_CAVE, font_code(), CLAMP_CAVE), (CLAMP_CAVE, clamp, SEND_CAVE), (SEND_CAVE, send, CAVE_END)):
        assert va + len(code) <= end
        o = va - 0x100000 + 0x1000
        d[o:o + len(code)] = code
    return bytes(d)


SETTINGS = """[EmuCore/GS]
Renderer = 14
upscale_multiplier = 6
LoadTextureReplacements = true
LoadTextureReplacementsAsync = false

[Patches]
Enable = Sharp Picture
"""
PATCH = """gametitle=Shinseiki Evangelions 2 (SLPS-25299), HD ISO

[Sharp Picture]
description=Turns off the TV flicker filter, which draws faint copies of the picture one line up and one line down.
"""


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    src, dst = map(Path, sys.argv[1:])
    if dst.exists():
        raise SystemExit('%s already exists' % dst)
    with open(src, 'rb') as f:
        lba, size, _ = iso_patch.scan(f)[ELF]
        f.seek(lba * 2048)
        elf = patch_elf(f.read(size))
    print('copying ...')
    shutil.copyfile(src, dst)
    with open(dst, 'r+b') as f:
        f.seek(lba * 2048)
        f.write(elf)
    crc = 0
    for w in struct.unpack('<%dI' % (len(elf) // 4), elf[:len(elf) // 4 * 4]):
        crc ^= w
    name = 'SLPS-25299_%08X' % crc
    dst.with_name(name + '.ini').write_text(SETTINGS)
    dst.with_name(name + '.pnach').write_text(PATCH + ''.join('patch=1,EE,%08X,word,80808080\n' % a for a in (FILTER, FILTER + 0x260)))
    print('done:', dst, '\nPCSX2 files next to it: %s.ini and %s.pnach' % (name, name))


if __name__ == '__main__':
    main()
