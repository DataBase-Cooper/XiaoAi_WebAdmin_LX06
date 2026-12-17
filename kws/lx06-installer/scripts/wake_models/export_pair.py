"""Extract learned gates with the target compiler, preserving float and struct layout."""
import base64, hashlib, json, re, struct, subprocess
from pathlib import Path

DECL = re.compile(r'static const (float|int8_t|int|struct oww_aligned_example) (\w+)((?:\[\d*\])*)\s*=\s*[^;]*;')


def pack_negatives(raw):
    # Each template is eight consecutive 96-D signed byte frames. Keep the
    # order and every coefficient, including repeated frames across windows.
    if len(raw) % 768:
        raise ValueError('incomplete negative template')
    frames = {}
    indices = bytearray()
    for pos in range(0, len(raw), 96):
        frame = raw[pos:pos+96]
        indices.extend(struct.pack('<H', frames.setdefault(frame, len(frames))))
    bank = b''.join(frames)
    restored = b''.join(bank[i*96:(i+1)*96] for i, in struct.iter_unpack('<H', indices))
    if restored != raw:
        raise ValueError('negative template mismatch')
    return indices, bank


def compact_primary(data, sizes):
    # mel_frame applies the filter bank in bin-major order. Keep that order
    # and copy each nonzero float verbatim so that accumulation is unchanged.
    start = 8 + 512*4
    stop = start + 257*32*4
    sparse = bytearray()
    restored = bytearray(stop-start)
    for offset in range(0, stop-start, 4):
        coefficient = data[start+offset:start+offset+4]
        if coefficient != bytes(4):
            sparse.extend(struct.pack('<HH', *divmod(offset//4, 32)))
            sparse.extend(coefficient)
            restored[offset:offset+4] = coefficient
    assert restored == data[start:stop]
    sizes['MEL_ENTRIES'] = len(sparse)//8
    sparse.extend(bytes(-len(sparse)%16))
    sizes['MEL_BYTES'] = len(sparse)
    return data[:start]+sparse+data[stop:]


def export(core, stage, base):
    root = core / 'openwakeword'
    def original(name):
        return subprocess.check_output(['unsquashfs','-cat',base,'usr/lib/lx06/'+name])
    data = bytearray(original('wakeword/weights.bin'))
    extra = original('wakeword/additional-weights.bin')
    sizes = {'PRIMARY':len(data),'EXTRA':len(extra)}
    compact = compact_primary(data, sizes)
    sizes['COMPACT_PRIMARY'] = len(compact)
    compact.extend(extra)
    data.extend(extra)
    files = sorted(root.glob('*-weights.inc')) + [root/'nihao_guanjia-additional-guard.inc',
              root/'nihao-aligned-examples.inc',core/'openwakeword-paired.inc']
    declarations = {}
    for file in files:
        for m in DECL.finditer(file.read_text()):
            if file.parent == root or m[2] in ('negatives','norms'):
                declarations[m[2]] = m[0]
    assert {'negatives','oww_joint_weights','oww_aligned_examples','guanjia_prefix_weights'} <= declarations.keys()
    source = '#include <stdint.h>\nstruct oww_aligned_example {unsigned group,offset,length;};\n'
    source += '\n'.join(declarations.values())
    obj = core/'arrays.o'
    subprocess.run(['arm-linux-gnueabihf-gcc','-c','-fdata-sections','-x','c','-','-o',obj],
                   input=source,text=True,check=True)
    macros = {}
    for name,decl in declarations.items():
        ctype,_,dims = DECL.fullmatch(decl).groups()
        raw = core/(name+'.raw')
        subprocess.run(['arm-linux-gnueabihf-objcopy','-O','binary','-j','.rodata.'+name,obj,raw],check=True)
        buf = raw.read_bytes()
        assert buf,name
        if '[]' in dims:
            stride = {'float':4,'int':4,'int8_t':1,'struct oww_aligned_example':12}[ctype]
            for n in re.findall(r'\[(\d+)\]',dims):
                stride *= int(n)
            assert len(buf)%stride == 0
            dims = dims.replace('[]',f'[{len(buf)//stride}]')
        data.extend(bytes(-len(data)%16))
        compact.extend(bytes(-len(compact)%16))
        if name == 'negatives':
            indices, bank = pack_negatives(buf)
            sizes['NEGATIVE_V1'] = len(data)
            sizes['NEGATIVE_INDEX'] = len(compact)
            compact.extend(indices)
            sizes['NEGATIVE_BANK'] = len(compact)
            compact.extend(bank)
            macros[name] = ''
        else:
            offset = f'(oww_compact ? {len(compact)} : {len(data)})'
            macros[name] = f'\n#define {name} (*(const {ctype} (*){dims})(oww_pack + {offset}))\n'
            compact.extend(buf)
        data.extend(buf)
    for file in files:
        text = file.read_text()
        updated = DECL.sub(lambda m:macros.get(m[2],m[0]),text)
        if file.name == 'openwakeword-paired.inc':
            original_dot = 'for(unsigned j=0;j<768;j++) dot+=x[j]*negatives[i][j];'
            if updated.count(original_dot) != 1:
                raise ValueError('negative verifier implementation changed')
            updated = updated.replace(original_dot, 'dot=oww_negative_dot(x,i);')
        if updated != text:
            file.write_text(updated)
            if file.parent == root and (core/file.name).exists():
                (core/file.name).write_text(updated)
    examples = json.loads(re.search(r'owwExamples = (\{[^\n]*\});',original('web/index.html').decode())[1])
    for word,key in [('nihao_xiaozhi','XZ'),('nihao_guanjia','GJ')]:
        mp3 = base64.b64decode(examples[word],validate=True)
        sizes[key+'_START'] = len(data)
        sizes[key+'_COMPACT_START'] = len(compact)
        compact.extend(mp3)
        sizes[key+'_SIZE'] = len(mp3)
        data.extend(mp3)
    digest = hashlib.sha256(data).hexdigest()
    if digest != '44d9c78bd00187842b9c4b7fbf7fe71a6375111bf0a5111c72964498382f803d':
        raise ValueError('pair-v1 content changed, new engine version required')
    header = ''.join(f'#define OWW_{k} {v}u\n' for k,v in sizes.items())
    header += f'#define OWW_PACK_SIZE {len(data)}u\n#define OWW_PACK_SHA "{digest}"\n'
    compact_digest = hashlib.sha256(compact).hexdigest()
    header += f'#define OWW_COMPACT_SIZE {len(compact)}u\n#define OWW_COMPACT_SHA "{compact_digest}"\n'
    (stage/'pair-v2.bin').write_bytes(compact)
    print('compact',len(compact),compact_digest)
    (stage/'pair-v1.bin').write_bytes(data)
    (stage/'model-layout.h').write_text(header)
    (root/'model-layout.h').write_text(header)
    print(len(declarations),'external weights',len(data),digest)
