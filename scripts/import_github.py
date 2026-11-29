import json, os, re, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
def api(path):
    headers={"Accept":"application/vnd.github+json","User-Agent":"PhantomNexo-Catalog"}
    if os.getenv("GH_TOKEN"): headers["Authorization"]="Bearer "+os.environ["GH_TOKEN"]
    with urlopen(Request("https://api.github.com/"+path,headers=headers),timeout=20) as res:
        return json.load(res)
p=Path("catalog.json")
catalog=json.loads(p.read_text())
names={x["n"].casefold() for x in catalog}
links={u for x in catalog for u in [x["pkg"]]+x.get("versions",[])}
sources={x["u"].rstrip("/").lower() for x in catalog}
repos={}
for query in ["ps4 homebrew in:name,description,readme topic:ps4","ps4 homebrew in:name,description","orbis homebrew in:name,description"]:
    try:
        for x in api("search/repositories?"+urlencode({"q":query+" archived:false","per_page":50,"sort":"stars"})).get("items",[]):
            repos[x["full_name"]]=x
    except Exception as e: print("Search skipped:",e)
added=0
for name,repo in repos.items():
    if added>=100: break
    label=repo["name"]
    description=repo.get("description") or ""
    if label.casefold() in names or repo["html_url"].lower() in sources: continue
    if re.search(r"piracy|warez|crack|game downloader|fpkg store|cheat|trainer|exploit|jailbreak|payload|backup manager",label+" "+description,re.I): continue
    if not re.search(r"ps4|playstation 4|orbis",label+" "+description,re.I): continue
    try:
        releases=api("repos/"+name+"/releases?per_page=5")
        assets=[]
        for release in releases:
            if release.get("draft") or release.get("prerelease"): continue
            assets=[a for a in release.get("assets",[]) if a["name"].lower().endswith(".pkg") and a.get("size",0)>0 and a.get("browser_download_url","").startswith("https://github.com/")]
            if assets: break
        if not assets: continue
        urls=[a["browser_download_url"] for a in assets]
        if any(u in links for u in urls): continue
        cat="Emuladores" if re.search(r"emulat",description,re.I) else "Jogos homebrew" if re.search(r"\bgame\b|\bport of\b",description,re.I) else "Aplicativos"
        catalog.append({"n":label,"c":cat,"d":description or "Descrição não publicada pelo desenvolvedor.","description_source":"GitHub","u":repo["html_url"],"pkg":urls[0],"versions":urls,"v":release.get("tag_name",""),"developer":repo["owner"]["login"]})
        names.add(label.casefold());links.update(urls);sources.add(repo["html_url"].lower());added+=1
    except Exception as e: print(name,e)
    time.sleep(.2)
p.write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+"\n")
print("New GitHub projects:",added,"Total:",len(catalog))
