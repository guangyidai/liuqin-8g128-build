"""Verify the companion SHNGROOT volume as a file. No block-device functions."""
import hashlib,json,stat,struct,sys
from pathlib import Path
M=1<<20
def need(ok,message):
    if not ok:raise ValueError(message)
def validate(image,record,policies=None):
    need(not image.is_symlink() and stat.S_ISREG(image.stat().st_mode),'root must be a regular file')
    size=image.stat().st_size
    data=json.loads(record.read_bytes())
    need(data['required_label']=='unixnu' and not data.get('flash_command'),'unsafe target')
    need(size==data['image_bytes'] and 8<<30<size<24<<30,'root size')
    with image.open('rb') as f:
        header=f.read(4096)
        need(header[:8]==b'SHNGROOT','manifest magic')
        need(struct.unpack_from('<IIQ',header,8)==(2,6,size),'manifest dimensions')
        need(hashlib.sha256(header[:4064]).digest()==header[4064:],'manifest integrity')
        need(hashlib.sha256(header).hexdigest()==data['manifest_sha256'],'manifest receipt')
        whole=hashlib.sha256()
        f.seek(0)
        cursor=0
        tables={}
        rows=data['windows']+data['objects']
        need([r['name'] for r in rows]==['OS','SystemOS','App','OS.vroot','SystemOS.vroot','App.vroot'],'root contents')
        for i,row in enumerate(rows):
            name,at,n,block,flags,want=struct.unpack_from('<32sQQII32s',header,24+i*128)
            name=name.split(b'\0')[0].decode('ascii')
            need((name,at,n,want.hex())==(row['name'],row['offset'],row['size'],row['sha256']),'entry receipt')
            need((block,flags)==((512,1) if i<3 else (4096,3)),'entry format')
            need(at>=max(cursor,M) and at%M==0 and at-cursor<=M and n>0 and at+n<=size,'entry bounds')
            whole.update(f.read(at-cursor))
            checksum=hashlib.sha256()
            table=hashlib.sha256()
            left=n
            while left:
                buf=f.read(min(left,8*M))
                need(bool(buf),'short root')
                checksum.update(buf);whole.update(buf)
                if i<3:
                    view=memoryview(buf)
                    for j in range(0,len(buf),4096):
                        table.update(hashlib.sha256(view[j:j+4096]).digest())
                left-=len(buf)
            need(checksum.digest()==want,'content hash: '+name)
            if i<3:
                tables[name+'.vroot']=(table.digest(),((n+4095)//4096)*32)
                if policies:
                    ref=json.loads((policies/name/'verification.json').read_bytes())
                    need(want.hex()==ref['image_sha256'] and n==ref['image_bytes'],'profile volume mismatch')
            else:
                need((want,n)==tables[name],'root and block table do not match')
            cursor=at+n
        need(size-cursor<M,'unexpected trailing area')
        whole.update(f.read())
        need(whole.hexdigest()==data['image_sha256'],'root digest')
    return {'bytes':size,'sha256':whole.hexdigest(),'volumes_checked':3,'block_tables_checked':3,
            'required_label':'unixnu','hardware_tested':False}

def split_encrypted(folder):
    # The input must already be an age message. Emit fixed-sized private-transfer parts.
    stream=sys.stdin.buffer
    first=stream.peek(40)
    need(first.startswith(b'age-encryption.org/v1\n'),'expected sealed transfer')
    folder.mkdir(exist_ok=True)
    i=0
    while stream.peek(1):
        need(i<9,'sealed stream exceeds limit')
        with (folder/f'root-{i}.agepart').open('xb') as f:
            left=1890*M
            while left:
                b=stream.read(min(left,4*M))
                if not b: break
                f.write(b); left-=len(b)
        i+=1
    need(i>0,'empty stream')

if __name__=='__main__':
    if sys.argv[1]=='split':split_encrypted(Path(sys.argv[2]))
    elif sys.argv[1]=='check' and len(sys.argv)==4:
        base=Path(__file__).resolve().parent/'device/scripts/policies/macos-27.3-26C5035r'
        result=validate(Path(sys.argv[2]),Path(sys.argv[3]),base)
        print(json.dumps(result,indent=2))
    else:raise SystemExit('select check or split')
