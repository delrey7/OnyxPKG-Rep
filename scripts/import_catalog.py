import json, re, time
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlparse
from html.parser import HTMLParser
from pathlib import Path
BASE="https://store.brewology.com/ps4/"
class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.current=None; self.images=[]; self.descriptions=[]; self.paragraph=None
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag=="meta" and attrs.get("property")=="og:image": self.images.append((10,attrs.get("content","")))
        if tag=="meta" and (attrs.get("property")=="og:description" or attrs.get("name")=="description"): self.descriptions.append(attrs.get("content",""))
        if tag=="p": self.paragraph=""
        if tag=="img":
            src=attrs.get("data-src") or attrs.get("src","")
            label=(attrs.get("class","")+" "+attrs.get("alt","")+" "+src).lower()
            if src and not any(w in label for w in ("logo","avatar","banner","favicon","placeholder","pixel","badge")):
                score=5 if any(w in label for w in ("icon","cover","thumbnail","screenshot","app-image")) else 1
                self.images.append((score,src))
        if tag=="a":
            self.current=[dict(attrs).get("href",""),""]
    def handle_data(self, data):
        if self.current is not None: self.current[1]+=data
        if self.paragraph is not None: self.paragraph+=data
    def handle_endtag(self, tag):
        if tag=="p" and self.paragraph is not None:
            self.descriptions.append(self.paragraph); self.paragraph=None
        if tag=="a" and self.current is not None:
            self.links.append(self.current); self.current=None
def fetch(url):
    with urlopen(Request(url,headers={"User-Agent":"PhantomNexo-Catalog/1.0"}),timeout=25) as r:
        html=r.read().decode("utf-8","replace")
    p=Links();p.feed(html);time.sleep(1);return p
def same(url):
    return urlparse(url).netloc=="store.brewology.com"
root=fetch(BASE).links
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
        for ref,name in fetch(page).links:
            url=urljoin(page,ref); name=name.strip()
            if not same(url) or not name: continue
            path=urlparse(url).path
            if path.rstrip("/")==urlparse(category).path.rstrip("/") and url!=category:
                if url not in seen: queue.append(url)
                continue
            if not re.fullmatch(r"/ps4/[^/]+/?",path): continue
            if path.rstrip("/").split("/")[-1] in ("apps","games","emulators","tools","payloads","guides","whats-new"): continue
            if url in entries: continue
            parsed=fetch(url)
            links=parsed.links
            pkgs=[urljoin(url,h) for h,t in links if urlparse(urljoin(url,h)).path.lower().endswith(".pkg") and urlparse(urljoin(url,h)).scheme=="https"]
            if pkgs:
                entries[url]={"n":name,"c":cats[key],"d":"Homebrew PS4 — consulte a fonte para informações.","u":url,"pkg":pkgs[0],"versions":list(dict.fromkeys(pkgs))}
                descriptions=[" ".join(t.split()) for t in parsed.descriptions]
                descriptions=[t for t in descriptions if len(t)>=45 and not any(w in t.lower() for w in ("cookie","copyright","all rights reserved","brewology.com","privacy policy","please login","playstation store brewology"))]
                if descriptions:
                    entries[url]["d"]=max(descriptions,key=len)[:1500]
                    entries[url]["description_source"]="Brewology"
                candidates=[urljoin(url,src) for score,src in sorted(parsed.images,reverse=True) if score>=5 and src and urlparse(urljoin(url,src)).scheme=="https"]
                if candidates: entries[url]["image"]=candidates[0]
if not entries: raise SystemExit("No packages found; existing catalog preserved")
previous=json.loads(Path("catalog.json").read_text()) if Path("catalog.json").exists() else []
merged={x["u"]:x for x in previous}
for url,item in entries.items():
    old=merged.get(url,{})
    if old.get("description_source") and not item.get("description_source"): item.pop("d",None)
    merged[url]={**old,**item}
Path("catalog.json").write_text(json.dumps(list(merged.values()),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("Imported",len(entries),"projects")
