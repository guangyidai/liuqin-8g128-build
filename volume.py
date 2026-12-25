"""Host-side separate volume preparation, without the XNU and UEFI build toolchains."""
from pathlib import Path
import hashlib, json, sys, os, contextlib
core=Path(os.environ['UNIXNU_ROOT'])
device=Path(os.environ['UNIXNU_DEVICE'])
sys.path.insert(0,str(core/'scripts'))
from unixnu import cli,userdata
from unixnu.config import Context
from unixnu.ipsw import Ipsw

def context():
    args=cli.parser().parse_args(['build','userdata','-D',str(device),'--os','macos-27'])
    ctx=Context(args)
    if ctx.name!='liuqin' or ctx.board['ipsw']['build']!='26C5035r' or ctx.work.resolve()!=Path(os.environ['WORK']).resolve():
        raise ValueError('wrong profile')
    if [r['name'] for r in ctx.board['userdata']['windows']]!=['OS','SystemOS','App']:
        raise ValueError('wrong system windows')
    return ctx

def prepare(ctx):
    source=Ipsw(ctx)
    tables=ctx.work/'companion-tables'
    tables.mkdir(exist_ok=True,parents=True)
    for row in ctx.board['userdata']['windows']:
        name=row['name']
        policy=device/'scripts/policies/macos-27.3-26C5035r'/name
        header=(policy/'manifest.header.bin').read_bytes()
        record=json.loads((policy/'verification.json').read_bytes())
        image=source.disk_image(row['component'])
        size=userdata.image_size(image)
        if size!=record['image_bytes'] or len(header)!=544:raise ValueError('bad reference dimensions')
        digest=hashlib.sha256()
        table=hashlib.sha256()
        total=0
        with (tables/(name+'.vroot')).open('wb') as out, contextlib.closing(userdata.disk_blocks(image,size)) as blocks:
            for chunk in blocks:
                if len(chunk)%4096:raise ValueError('unaligned system image')
                digest.update(chunk)
                total+=len(chunk)
                v=memoryview(chunk)
                b=b''.join(hashlib.sha256(v[i:i+4096]).digest() for i in range(0,len(chunk),4096))
                table.update(b)
                out.write(b)
        if (total!=size or digest.hexdigest()!=record['image_sha256'] or
                header[56:88]!=digest.digest() or header[88:120]!=table.digest()):
            raise ValueError('system image or block table differs from pinned profile')
        print(name,total,'bytes. Matched volume and table digests.')

def assemble(ctx):
    ctx.args.object=[name+'.vroot='+str(ctx.work/'companion-tables'/(name+'.vroot')) for name in ('OS','SystemOS','App')]
    userdata.build(ctx)

if __name__=='__main__':
    {'prepare':prepare,'assemble':assemble}[sys.argv[1]](context())
