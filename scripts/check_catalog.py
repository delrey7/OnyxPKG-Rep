import json, datetime, concurrent.futures
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlparse
def read(name, default):
    p=Path(name)
    return json.loads(p.read_text()) if p.exists() else default
def write(name, value):
    Path(name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n")
catalog=read("catalog.json",[])
old=read("catalog-baseline.json",{})
news=read("news.json",{})
today=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
current={x["n"]:x["pkg"] for x in catalog}
if old:
    for name,url in current.items():
        if old.get(name)!=url: news[url]=today
news={url:date for url,date in news.items() if url in current.values()}
def check(url):
    if urlparse(url).scheme!="https": return url,"Não verificado"
    try:
        with urlopen(Request(url,method="HEAD",headers={"User-Agent":"PhantomNexo-Catalog/1.0"}),timeout=12) as response:
            typ=response.headers.get("Content-Type","").lower()
            return url,"Resposta OK (HEAD)" if "text/html" not in typ else "Resposta HTML — revisar"
    except HTTPError as e:
        return url,"Indisponível ("+str(e.code)+")" if e.code in (404,410) else "Não confirmado ("+str(e.code)+")"
    except Exception:
        return url,"Não confirmado"
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    statuses=dict(pool.map(check,current.values()))
write("link-status.json",statuses)
write("news.json",news)
write("catalog-baseline.json",current)
