from pathlib import Path
import base64,json,re
base=Path(__file__).parent
d=base/'GS-Drive'/'dist'
read=lambda f:(d/f).read_text(encoding="utf-8-sig")
def uri(f,t):
 return "data:"+t+";base64,"+base64.b64encode(f.read_bytes()).decode('ascii')
effects=set(json.loads(re.search(r"const effects=(\[.*?\]);",read('drive.mjs')).group(1).replace("'",'"')))
assets={p.name:uri(p,{'.jpg':'image/jpeg','.json':'application/json','.bin':'application/octet-stream','.wav':'audio/wav'}[p.suffix]) for p in (d/'assets').iterdir() if p.is_file() and (p.suffix!='.wav' or p.stem in effects)}
assert {k[:-4] for k in assets if k.endswith('.wav')}==effects
modules=('three.mjs','vehicle.mjs','driver.mjs','lighting.mjs','terrain.mjs','exterior.mjs','multiplayer.mjs','lobby.mjs','touch.mjs')
js=read('drive.mjs')
for n in modules:
 js=re.sub(r'\./'+re.escape(n)+r'\?v=\w+','./'+n,js)
for n in modules:
 js=js.replace("'./"+n+"'","'"+uri(d/n,'text/javascript')+"'")
js=js.replace("const url=name=>'./assets/'+name;","const bundle="+json.dumps(assets,separators=(',',':'))+";const url=name=>bundle[name];")
html=read('index.html')
script=re.search(r'<script type="module" src="\./drive\.mjs\?v=\w+"></script>',html).group()
out=html.replace(script,"<!--"+read('credits.txt')+read('THREE-LICENSE.txt')+"-->"+'<script type="module">'+js+'</script>')
assert './assets/' not in out
p=base/'GS 300 - Drive.html'
p.write_text(out,encoding='utf-8')
print(p.name,p.stat().st_size)
