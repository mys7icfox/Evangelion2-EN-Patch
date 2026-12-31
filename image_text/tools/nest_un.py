import struct,zlib
def un(b):
    if len(b)>8:
        n=struct.unpack_from('<I',b)[0]
        if 0<n<9e6:
            try:
                r=zlib.decompressobj(-15).decompress(b[4:])
                if len(r)==n: return r,1
            except zlib.error: pass
    return b,0
