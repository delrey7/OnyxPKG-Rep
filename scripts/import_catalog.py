import json, re, time
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlparse
from html.parser import HTMLParser
from pathlib import Path
BASE="https://store.brewology.com/ps4/"
class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.current=None
    def handle_starttag(self, tag, attrs):
        if tag=="a":
            self.current=[dict(attrs).get("href",""),""]
    def handle_data(self, data):
        if self.current is not None: self.current[1]+=data
    def handle_endtag(self, tag):
        if tag=="a" and self.current is not None:
            self.links.append(self.current); self.current=None
def fetch(url):
    with urlopen(Request(url,headers={"User-Agent":"PhantomNexo-Catalog/1.0"}),timeout=25) as r:
        html=r.read().decode("utf-8","replace")
    p=Links();p.feed(html);time.sleep(1);return p.links
def same(url):
    return urlparse(url).netloc=="store.brewology.com"
root=fetch(BASE)
cats={"apps":"Aplicativos","games":"Jogos homebrew","emulators":"Emuladores","tools":"Ferramentas"}
entries={}
for href,label in root:
    key=label.strip().lower()
    if key not in cats: continue
    category=urljoin(BASE,href)
    seen=set();queue=[category]
    while queue:
        page=queue.pop(0)
        if page in seen: continue
        seen.add(page)
        for ref,name in fetch(page):
            url=urljoin(page,ref); name=name.strip()
            if not same(url) or not name: continue
            path=urlparse(url).path
            if path.rstrip("/")==urlparse(category).path.rstrip("/") and url!=category:
                if url not in seen: queue.append(url)
                continue
            if not re.fullmatch(r"/ps4/[^/]+/?",path): continue
            if path.rstrip("/").split("/")[-1] in ("apps","games","emulators","tools","payloads","guides","whats-new"): continue
            if url in entries: continue
            links=fetch(url)
            pkgs=[urljoin(url,h) for h,t in links if urlparse(urljoin(url,h)).path.lower().endswith(".pkg") and urlparse(urljoin(url,h)).scheme=="https"]
            if pkgs:
                entries[url]={"n":name,"c":cats[key],"d":"Homebrew PS4 — consulte a fonte para informações.","u":url,"pkg":pkgs[0],"versions":list(dict.fromkeys(pkgs))}
if not entries: raise SystemExit("No packages found; existing catalog preserved")
Path("catalog.json").write_text(json.dumps(list(entries.values()),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("Imported",len(entries),"projects")
