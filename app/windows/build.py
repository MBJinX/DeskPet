"""Use the .NET Framework v4 compiler or set DOTNET_ROOT, ROSLYN_CSC and REFS48.
The small menu icons come from keys/ if present, with an atlas-only Pillow fallback.
"""
import base64,io,json,os,sys,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
atlas=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE.parent/'atlas'
exe=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else HERE/'JinxPet48.exe'
if os.name=='nt':
    compiler=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    csc=[compiler]
    ref=Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Reference Assemblies/Microsoft/Framework/.NETFramework/v4.8'
else:
    cache=HERE.parent/'tools/net'
    ref=Path(os.environ.get('REFS48',cache/'refs/build/.NETFramework/v4.8'))
    csc=[Path(os.environ.get('DOTNET_ROOT',cache/'rt'))/'dotnet',Path(os.environ.get('ROSLYN_CSC',cache/'roslyn/tasks/netcore/bincore/csc.dll'))]
args=['/nologo','/target:winexe','/platform:x64','/codepage:65001','/optimize+','/out:'+str(exe),'/win32manifest:JinxPet.manifest','/win32icon:Daily.ico']
# Keep Roslyn builds within the inbox .NET Framework compiler's language level.
if os.name!='nt':
    args.append('/langversion:5')
libs='System System.Core System.Windows.Forms System.Web.Extensions System.Drawing System.Xaml System.Xml WindowsBase PresentationCore PresentationFramework'.split()
if ref.exists():
    libs.append('mscorlib');args+=['/nostdlib+']
for name in libs:
    dll=ref/(name+'.dll')
    if not dll.is_file() and os.name=='nt':
        dll=compiler.parent/'WPF'/(name+'.dll')
        if not dll.is_file():dll=compiler.parent/(name+'.dll')
    args+=['/r:'+str(dll)]
book=json.loads((atlas/'index.json').read_text(encoding='utf-8'))
paths={c['file'] for skin in book['skins'].values() for c in skin['clips'].values()}
paths.update(c['file'] for c in book.get('swaps',{}).values())
for f in [atlas/'index.json']+[atlas/name for name in sorted(paths)]:
    args+=['/resource:'+str(f)+','+f.relative_to(atlas).as_posix()]

for f in sorted((HERE.parent/'view/sfx').glob('swirl*.wav')):
    args+=['/resource:'+str(f)+','+f.name]

def icon(clip):
    key=atlas.parent/'keys'/clip['file']
    if key.is_file():return key.read_bytes()
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError('Install Pillow to generate menu thumbnails from the atlas.') from exc
    i=clip.get('thumb',0)
    columns=clip['cols']
    x,y=(i%columns)*160,(i//columns)*160
    data=io.BytesIO()
    with Image.open(atlas/clip['file']) as source:
        source.crop((x,y,x+160,y+160)).convert('RGBA').save(data,format='PNG')
    return data.getvalue()

# Use the compiler's string table for menu previews so only the displayed
# thumbnails are decoded. Loading the menus never opens a full animation.
files={c['file']:c for skin in book['skins'].values()
       for c in skin['clips'].values() if c['kind']!='transition'}
exe.parent.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir=exe.parent) as stage:
    src=Path(stage)/'MenuCels.cs'
    with src.open('w',encoding='utf8') as fp:
        fp.write('namespace PixelJinx { static class MenuCels { public static string Get(string id){switch(id){\n')
        for name,clip in files.items():
            data=icon(clip)
            if data:
                fp.write('case '+json.dumps(name)+':return "'+base64.b64encode(data).decode('ascii')+'";\n')
        fp.write('default:return null;}}}}\n')
    # Hundreds of resource switches can exceed CreateProcess's argument
    # limit on Windows. Both desktop csc and Roslyn read response files.
    response=Path(stage)/'compile.rsp'
    for i,arg in enumerate(args):
        if arg.startswith('/resource:'):
            path,name=arg[len('/resource:'):].rsplit(',',1)
            args[i]='/resource:"'+path+'",'+name
        elif ':' in arg and arg.split(':',1)[0] in ('/out','/r'):
            mode,path=arg.split(':',1)
            args[i]=mode+':"'+path+'"'
    args.append('/resource:Library.xaml,Library.xaml')
    visits=HERE.parent/'visits'
    for f in [visits/'visits.json',*sorted(visits.glob('*.png'))]:
        args.append('/resource:../visits/'+f.name+',visits/'+f.name)
    for look,skin in book['skins'].items():
        for pose,clip in skin['clips'].items():
            if clip['kind']=='pose':
                name='glances/'+look+'-'+pose+'.png'
                args.append('/resource:../'+name+','+name)
    response.write_text('\n'.join(args+['Visits.cs','VisitLayer.cs','VisitPlayer.cs','VisitChecks.cs','Desktop.cs','Route.cs','Daily.cs','Library.cs','Check.cs','"'+str(src)+'"'])+'\n',encoding='utf-8-sig')
    subprocess.run(csc+['/noconfig','@'+str(response)],cwd=HERE,check=True)
print(exe)
