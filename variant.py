"""Repack one explicit panel profile and re-verify the output with the pinned build driver."""
from pathlib import Path
import json,os,sys,subprocess
core=Path(os.environ['UNIXNU_ROOT'])
sys.path.insert(0,str(core/'scripts'))
from unixnu import cli,feeds,patches,pipeline
from unixnu.config import Context
from verify_boot import inspect

def repack(panel):
    mode={'csot':0,'tm':1}[panel]
    entry='lq128-dual-'+panel
    device=Path(os.environ['UNIXNU_DEVICE'])
    uefi=Path(os.environ['UNIXNU_UEFI'])
    work=Path(os.environ['WORK'])
    common=['-D',str(device),'--os','macos-27','--uefi',str(uefi)]
    extra=['--kernel-arg='+x for x in ('build-tag='+entry,'touch=4','touch-hid=1',f'touch-fw={mode}')]
    subprocess.run([sys.executable,'unixnu','build','payload',*common,'--gpu-backend','m2v',
                    '--data-ramdisk',str(work/'runtime/data.dbr'),*extra],check=True,cwd=core)
    subprocess.run([sys.executable,'unixnu','bootimg',*common],check=True,cwd=core)
    ctx=Context(cli.parser().parse_args(['release',*common]))
    modules=feeds.resolve(ctx)
    if ctx.soc:modules[('soc',ctx.soc.name)]=ctx.soc
    files=pipeline.outputs(ctx)
    manifest=pipeline.write_manifest(ctx,modules,patches.plan(ctx,modules),files)
    pipeline.verify(ctx,files,manifest)
    if inspect(files['boot.img'],manifest)['build_tag']!=entry:raise RuntimeError('wrong panel output')
    print('verified requested profile',entry)
if __name__=='__main__':repack(sys.argv[1])
