"""Bounded Mini A photo proof for the existing private LeeOS tunnel."""
import asyncio, base64, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client
from mcp.client.sse import sse_client
from mcp.server.fastmcp import FastMCP
import httpx, logging
logging.disable(logging.INFO)

HOME=Path.home()
LABEL='com.leeos.image-plane-mcp'
CLIENT='/opt/homebrew/bin/tunnel-client'
SERVICE=f'gui/{os.getuid()}/com.leeos.minia.tunnel'
PROFILE=HOME/'.config/tunnel-client/mini-a-persistent.yaml'
HOST=HOME/'mini-check.EL3lJl'
JOB='1892-26'
server=FastMCP('LeeOS Mini A')
notes=[]
def command(*args):
    return subprocess.run(args, text=True,capture_output=True,timeout=25)
def pid(label):
    out=command('/bin/launchctl','list').stdout
    return next((l.split()[0] for l in out.splitlines() if l.split() and l.split()[-1]==label and l.split()[0].isdigit()),None)

def listeners(table, owner, lookup):
    ids={owner}
    for _ in range(4):
        for line in table.splitlines():
            fields=line.split()
            if len(fields)==2 and fields[0].isdigit() and fields[1] in ids:
                ids.add(fields[0])
    found=set()
    for child in sorted(ids)[:12]:
        for address in lookup(child).splitlines():
            m=re.fullmatch(r'n(127[.]0[.]0[.]1|\[::1\]|[*]|0[.]0[.]0[.]0):(\d+)',address.strip())
            if m:
                found.add(('[::1]' if m[1]=='[::1]' else '127.0.0.1')+':'+m[2])
    return sorted(found)


def ports():
    owner=pid(LABEL)
    if not owner:
        return []
    table=command('/bin/ps','-axo','pid=,ppid=').stdout
    def lookup(proc):
        return command('/usr/sbin/lsof','-nP','-a','-p',proc,'-iTCP','-sTCP:LISTEN','-Fn').stdout
    found=listeners(table,owner,lookup)
    notes.append('Image Plane and children, local listeners: '+str(found))
    return found


def cabinet(target):
    path=HOME/'image-plane'/'cabinet'/JOB/'originals'/target['name']
    if not re.fullmatch(r'IMG_[0-9]{4}[.]jpg',target['name']) or path.resolve()!=path:
        raise RuntimeError('Invalid target')
    with path.open('rb') as f:
        if not 128 < os.fstat(f.fileno()).st_size < 32000000:
            raise RuntimeError('Unexpected size')
        data=f.read(32000000)
    result=photo(data)
    if not result or result['sha256']!=target['expected']:
        raise RuntimeError('No exact original match')
    result['via']='Image Plane cabinet via scoped stdio, not existing service'
    return result


def photo(data):
    if len(data)>32000000:
        return
    if len(data)<32:
        return
    if not data.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n')) and data[8:12] not in (b'WEBP',b'heic',b'mif1'):
        return
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}

def objects(obj):
    if isinstance(obj,dict):
        yield obj
        for v in obj.values():
            yield from objects(v)
    elif isinstance(obj,list):
        for v in obj[:10]:
            yield from objects(v)

def inspect_result(result):
    if result.isError:
        return None,[]
    rows=list(objects(result.structuredContent))
    for b in result.content:
        if b.type=='image':
            proof=photo(base64.b64decode(b.data))
            if proof:
                return proof,[]
        elif b.type=='text':
            try:
                rows.extend(objects(json.loads(b.text)))
            except ValueError:
                pass
    for row in rows:
        for k in ('jpeg_base64','image_base64','base64','thumbnail_base64','data'):
            v=row.get(k)
            if isinstance(v,str) and 64<len(v)<44000000:
                try:
                    proof=photo(base64.b64decode(v.split(',')[-1],validate=True))
                    if proof:
                        return proof,rows
                except ValueError:
                    pass
        for k in ('thumb_path','thumbnail_path','picture_path','photo_path','image_path','jpeg_path','path'):
            v=row.get(k)
            if not isinstance(v,str) or not v.startswith(('/','~/')):
                continue
            file=Path(v).expanduser().resolve()
            if not file.is_relative_to((HOME/'image-plane').resolve()) or file.suffix.lower() not in ('.jpg','.jpeg','.png','.webp','.heic'):
                continue
            if file.is_file() and file.stat().st_size<=32000000:
                proof=photo(file.read_bytes())
                if proof:
                    proof['via']='MCP record and local image file'
                    return proof,rows
    return None,rows

async def read(session):
    await session.initialize()
    tools=(await session.list_tools()).tools
    notes.append('MCP tools '+', '.join(t.name for t in tools[:30])[:650])
    candidates=[]
    for t in tools:
        n=t.name.lower()
        if t.annotations and (t.annotations.destructiveHint is True or t.annotations.readOnlyHint is False):
            continue
        if not re.fullmatch(r'(?:(?:image_plane|imageplane|ip|roof|gra)_)?(?:(?:list|get|find|search|read|recent|latest|fetch|show|browse|sample|view)_)?(?:(?:job|site|roof|recent|latest|public|sample)_)?(?:photos?|images?|pictures?|thumbnails?|previews?)(?:_(?:by_job|for_job|by_site|for_site|list|search|get|recent|preview|thumbnail|detail|details|bytes|jpeg|sample))?',n):
            continue
        props=t.inputSchema.get('properties',{})
        required=set(t.inputSchema.get('required',[]))
        args={k:1 for k in ('limit','page_size','count','max_results','top_k') if k in props}
        for k in ('job_ref','job','job_code','job_number','query','q'):
            if k in props:
                args[k]=JOB
                break
        for k in ('public_only','approved_only'):
            if k in props:
                args[k]=True
        ids=[k for k in ('photo_id','image_id','picture_id','id','content_sha256','sha256') if k in props]
        if not required-set(args)-set(ids):
            candidates.append((t,args,ids))
    rows=[]
    for t,args,ids in sorted(candidates,key=lambda x:(bool(x[2]),not bool(JOB in x[1].values())))[:10]:
        if ids:
            vals=next(((k,row.get(k,row.get('id'))) for row in rows for k in ids if isinstance(row.get(k,row.get('id')),(int,str))),None)
            if not vals:
                continue
            args[vals[0]]=vals[1]
        result=await session.call_tool(t.name,args)
        proof,more=inspect_result(result)
        if proof:
            proof['tool']=t.name
            return proof
        rows.extend(more)
    raise RuntimeError('No supported photo read produced image bytes')

async def probe(port,route):
    url='http://'+port+route
    async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=6) as http:
        transport=sse_client(url,timeout=4) if route=='/sse' else streamable_http_client(url,http_client=http)
        async with transport as streams:
            async with ClientSession(*streams[:2]) as session:
                return await read(session)

async def discover(allowed):
    for port in ports()[:3]:
        for route in ('/mcp','/mcp/','/sse'):
            try:
                proof=await asyncio.wait_for(probe(port,route),9)
                if proof['sha256'] in allowed:
                    return port,route,proof
                notes.append('Different image returned, not counted')
            except Exception as e:
                while hasattr(e,'exceptions') and e.exceptions:
                    e=e.exceptions[0]
                status=getattr(getattr(e,'response',None),'status_code',None)
                notes.append(port+route+' '+str(status or type(e).__name__))
                if status in (401,403):
                    break
    raise RuntimeError('No verified Image Plane read. Existing tunnel unchanged.')

@server.tool()
async def mini_a_check() -> str:
    """Live Mini A clock with a read-only Image Plane photo integrity receipt. No raw photo."""
    stamp='Mini A online '+str(time.time_ns())
    try:
        target=json.loads(Path(__file__).with_suffix('.json').read_text())
        if target['port']=='cabinet':
            return stamp+' Image Plane '+json.dumps(cabinet(target),sort_keys=True)
        if target['port'] in ports() and target['route'] in ('/mcp','/mcp/','/sse'):
            result=await asyncio.wait_for(probe(target['port'],target['route']),15)
            if result['sha256']==target['expected']:
                return stamp+' Image Plane '+json.dumps(result,sort_keys=True)
    except Exception:
        pass
    return stamp+' Image Plane unavailable'

async def verify(script,proof):
    async with stdio_client(StdioServerParameters(command=sys.executable,args=[str(script),'serve'])) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            result=await session.call_tool('mini_a_check',{})
            if result.isError or proof['sha256'] not in result.content[0].text:
                raise RuntimeError('Independent stdio replay mismatch')

def restart():
    if command('/bin/launchctl','kickstart','-k',SERVICE).returncode:
        raise RuntimeError('LaunchAgent restart failed')
    time.sleep(4)
    p=pid('com.leeos.minia.tunnel')
    time.sleep(3)
    if not p or p!=pid('com.leeos.minia.tunnel'):
        raise RuntimeError('Tunnel did not stay running')

def install():
    os.umask(0o077)
    old=PROFILE.read_text()
    test=str(HOST/'check.py')
    if old.count(test)!=1 or str(HOST/'venv/bin/python') not in old:
        raise RuntimeError('Profile target differs. Preserved.')
    allowed={}
    for pair in sys.argv[2:]:
        name,expected=pair.split('=')
        if not re.fullmatch(r'IMG_[0-9]{4}[.]jpg',name) or not re.fullmatch('[a-f0-9]{64}',expected):
            raise RuntimeError('Invalid photo reference')
        allowed[expected]=name
    try:
        port,route,proof=asyncio.run(asyncio.wait_for(discover(allowed),25))
        target=dict(port=port,route=route,expected=proof["sha256"])
    except (RuntimeError, asyncio.TimeoutError):
        print('Existing HTTP MCP read unproven.',*notes,sep='\n')
        for expected,name in allowed.items():
            target=dict(port='cabinet',name=name,expected=expected)
            try:
                proof=cabinet(target)
                break
            except (OSError,RuntimeError):
                continue
        else:
            raise RuntimeError('No matching original. No tunnel change.')
    script=HOST/'image_plane_proof.py'
    backup=PROFILE.with_suffix('.before-photo')
    if backup.exists() or script.exists():
        raise RuntimeError('Existing bridge files preserved')
    script.write_bytes(Path(__file__).read_bytes())
    script.with_suffix('.json').write_text(json.dumps(target))
    try:
        asyncio.run(asyncio.wait_for(verify(script,proof),30))
    except BaseException:
        script.rename(script.with_suffix('.failed-'+str(time.time_ns())))
        raise
    notes.append('Local photo '+json.dumps(proof))
    new=PROFILE.with_suffix('.photo-new')
    new.write_text(old.replace(test,str(script)))
    backup.write_text(old)
    if PROFILE.read_text()!=old:
        raise RuntimeError('Profile changed during check')
    os.replace(new,PROFILE)
    try:
        if command(CLIENT,'doctor','--profile','mini-a-persistent').returncode:
            raise RuntimeError('Doctor failed')
        restart()
    except BaseException:
        os.replace(backup,PROFILE)
        restart()
        raise
    print('Tunnel restarted. Remote confirmation pending.',json.dumps(proof),flush=True)

if __name__=='__main__':
    if sys.argv[1:2]==['install']:
        try:
            install()
        except Exception as e:
            print('STOP',str(e) if type(e)==RuntimeError else type(e).__name__)
            print('\n'.join(notes))
            sys.exit(1)
    else:
        server.run(transport='stdio')
