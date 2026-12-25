"""Offline validation of the unflashed diagnostic Android boot v4 container."""
from pathlib import Path
import hashlib,json,sys,struct,zlib

def require(ok,why):
    if not ok: raise ValueError(why)

def inspect(image,manifest):
    data=image.read_bytes()
    require(4096<len(data)<=192*1024*1024 and data[:8]==b'ANDROID!', 'container')
    require(struct.unpack_from('<I',data,40)[0]==4, 'header version')
    kernel,rd,_,header=struct.unpack_from('<4I',data,8)
    require(header==1584 and rd==0 and kernel>0 and kernel+4096<=len(data),'v4 fields')
    parts=zlib.decompressobj(31)
    code=parts.decompress(data[4096:4096+kernel],360*1024**2)
    require(parts.eof and not parts.unconsumed_tail,'kernel stream')
    dtb=parts.unused_data
    require(dtb[:4]==b'\xd0\x0d\xfe\xed' and struct.unpack_from('>I',dtb,4)[0]==len(dtb),'appended FDT')
    require(b'xiaomi,liuqin\x00' in dtb and b'qcom,sm8475\x00' in dtb,'device mismatch')
    require(b'UNXNFAT1' in code and code[56:60]==b'ARM\x64','UEFI transport')
    sha=hashlib.sha256(data).hexdigest()
    meta=json.loads(manifest.read_bytes())
    require(meta['device']=='liuqin' and meta['os_profile']=='macos-27.3-26C5035r','profile')
    require(meta['outputs']['boot.img']=={'bytes':len(data),'sha256':sha},'manifest')
    args=meta['kernel_command_line'].split()
    for option in ('log','data-persist'):
        require([x for x in args if x.startswith(option+'=')]==[option+'=0'],option)
    tags=[x.split('=',1)[1] for x in args if x.startswith('build-tag=')]
    require(len(tags)==1,'missing or ambiguous profile')
    expected={'lq128-off':('0','0',None), 'lq128-dual':('0','0',None),
              'lq128-dual-csot':('4','1','0'),'lq128-dual-tm':('4','1','1')}
    require(tags[0] in expected,'unknown lab configuration')
    for option,value in zip(('touch','touch-hid','touch-fw'),expected[tags[0]]):
        require([x for x in args if x.startswith(option+'=')]==([] if value is None else [option+'='+value]),option)
    require(not any(x.startswith('data-reset=') for x in args),'data reset')
    return {'boot_bytes':len(data),'sha256':sha,'dtb_sha256':hashlib.sha256(dtb).hexdigest(),'build_tag':tags[0],
            'header_version':4,'unpacked_size':len(code),'hardware_tested':False}

if __name__=='__main__':
    print(json.dumps(inspect(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
