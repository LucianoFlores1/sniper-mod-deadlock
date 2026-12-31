"""Edicion de recursos compilados de Source 2 (KV3 v5 con LZ4, referencias y sus hashes)."""
import struct
VT = '''<!-- dmx encoding keyvalues2_noids 1 format vtex 1 -->
"CDmeVtex"
{
	"m_inputTextureArray" "element_array"
	[
		"CDmeInputTexture"
		{
			"m_name" "string" "0"
			"m_fileName" "string" "%s"
			"m_colorSpace" "string" "%s"
			"m_typeString" "string" "2D"
			"m_imageProcessorArray" "element_array" [ ]
		}
	]
	"m_outputTypeString" "string" "2D"
	"m_outputFormat" "string" "BC7"
	"m_outputClearColor" "vector4" "0 0 0 0"
	"m_nOutputMinDimension" "int" "0"
	"m_nOutputMaxDimension" "int" "0"
	"m_textureOutputChannelArray" "element_array"
	[
		"CDmeTextureOutputChannel"
		{
			"m_inputTextureArray" "string_array" [ "0" ]
			"m_srcChannels" "string" "rgba"
			"m_dstChannels" "string" "rgba"
			"m_mipAlgorithm" "CDmeImageProcessor"
			{
				"m_algorithm" "string" "Box"
				"m_stringArg" "string" ""
				"m_vFloat4Arg" "vector4" "0 0 0 0"
			}
			"m_outputColorSpace" "string" "%s"
		}
	]
	"m_vClamp" "vector3" "0 0 0"
	"m_bNoLod" "bool" "0"
}
'''
def lz4d(b,n):
    o = bytearray(); i = 0
    while i < len(b):
        t = b[i]; i += 1; l = t>>4
        if l == 15:
            while True:
                x = b[i]; i += 1; l += x
                if x != 255: break
        o += b[i:i+l]; i += l
        if i >= len(b): break
        f = b[i]|b[i+1]<<8; i += 2; m = t&15
        if m == 15:
            while True:
                x = b[i]; i += 1; m += x
                if x != 255: break
        m += 4
        for _ in range(m): o.append(o[-f])
    assert len(o) == n,(len(o),n); return o
def lz4c(b):   # bloque valido compuesto solo de literales
    l = len(b); o = bytearray()
    if l < 15: o.append(l<<4)
    else:
        o.append(0xf0); l -= 15
        while l >= 255: o.append(255); l -= 255
        o.append(l)
    return bytes(o)+bytes(b)
def kv(b,fn):
    """aplica fn a los dos bufferes de un KV3 v5 comprimido con LZ4; los tamanos descomprimidos no cambian"""
    assert b[:4] == b'\x053VK' and struct.unpack_from('<I',b,20)[0] == 1
    H = 20+4+4+12+4+4; tot_c = H+4; u1,c1,u2,c2 = struct.unpack_from('<4I',b,H+24); hd = 120
    assert struct.unpack_from('<I',b,tot_c)[0] == c1+c2 and struct.unpack_from('<I',b,H)[0] == u1+u2,struct.unpack_from('<30I',b,20)
    A,B = lz4d(b[hd:hd+c1],u1),lz4d(b[hd+c1:hd+c1+c2],u2); fn(A); fn(B); a,c = lz4c(A),lz4c(B); h = bytearray(b[:hd]); struct.pack_into('<I',h,tot_c,len(a)+len(c)); struct.pack_into('<4I',h,H+24,u1,len(a),u2,len(c))
    return bytes(h)+a+c+b[hd+c1+c2:]
def mm64(s,seed=0xEDABCDEF):   # MurmurHash64 (B) de los nombres de recurso
    M = 0x5bd1e995; m32 = 0xffffffff; n = len(s); h1 = seed^n; h2 = 0; i = 0
    def mix(h,k): k = k*M&m32; k ^= k>>24; k = k*M&m32; return (h*M&m32)^k
    while n-i >= 8: a,b = struct.unpack_from('<II',s,i); h1 = mix(h1,a); h2 = mix(h2,b); i += 8
    if n-i >= 4: h1 = mix(h1,struct.unpack_from('<I',s,i)[0]); i += 4
    r = s[i:]
    if r: h2 ^= int.from_bytes(r,'little'); h2 = h2*M&m32
    h1 ^= h2>>18; h1 = h1*M&m32; h2 ^= h1>>22; h2 = h2*M&m32; h1 ^= h2>>17; h1 = h1*M&m32; h2 ^= h1>>19; h2 = h2*M&m32; return h1<<32|h2
def res(path,fn,rerl=None):
    x = open(path,'rb').read(); _,hv,ver,bo,bc = struct.unpack_from('<IHHII',x); E = 8+bo; bl = []
    for i in range(bc):
        p = E+12*i; o,s = struct.unpack_from('<II',x,p+4); bl.append([x[p:p+4],x[p+4+o:p+4+o+s]])
    for q in bl:
        if q[0] == b'DATA': q[1] = kv(q[1],fn)
        if q[0] == b'RERL' and rerl: q[1] = rerl(q[1])
    out = bytearray(x[:E+12*bc])
    for i,(n,d) in enumerate(bl):
        out += b'\0'*(-len(out)%16); struct.pack_into('<II',out,E+12*i+4,len(out)-(E+12*i+4),len(d)); out += d
    struct.pack_into('<I',out,0,len(out)); return bytes(out)
