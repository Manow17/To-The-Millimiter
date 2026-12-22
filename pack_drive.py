from pathlib import Path
import base64,json,re
base=Path(__file__).parent
d=base/'GS-Drive'/'dist'
read=lambda f:(d/f).read_text(encoding="utf-8-sig")
def uri(f,t):
 return "data:"+t+";base64,"+base64.b64encode(f.read_bytes()).decode('ascii')
effects=set(json.loads(re.search(r"const effects=(\[.*?\]);",read('drive.mjs')).group(1).replace("'",'"')))
assets={p.name:uri(p,{'.jpg':'image/jpeg','.json':'application/json','.bin':'application/octet-stream','.wav':'audio/wav','.webp':'image/webp'}[p.suffix]) for p in (d/'assets').iterdir() if p.is_file() and (p.suffix!='.wav' or p.stem in effects)}
assert {k[:-4] for k in assets if k.endswith('.wav')}==effects
# Every module becomes a data link inside the ones that import it, deepest first.
links={}
def inline(js):
 def link(m):
  name=m.group(1)
  if name not in links:links[name]='data:text/javascript;base64,'+base64.b64encode(inline(read(name)).encode()).decode('ascii')
  return "'"+links[name]+"'"
 return re.sub(r"'\./(\w+\.mjs)(?:\?v=\w+)?'",link,js)
js=inline(read('drive.mjs'))
assert set(links)=={p.name for p in d.glob('*.mjs')}-{'drive.mjs'}
js=js.replace("const url=name=>'./assets/'+name;","const bundle="+json.dumps(assets,separators=(',',':'))+";const url=name=>bundle[name];")
html=read('index.html')
script=re.search(r'<script type="module" src="\./drive\.mjs\?v=\w+"></script>',html).group()
out=html.replace(script,"<!--"+read('credits.txt')+read('THREE-LICENSE.txt')+"-->"+'<script type="module">'+js+'</script>')
assert './assets/' not in out
p=base/'GS 300 - Drive.html'
p.write_text(out,encoding='utf-8')
print(p.name,p.stat().st_size)
