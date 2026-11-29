import ftplib, json, urllib.request, urllib.parse, ipaddress, re
from http.server import BaseHTTPRequestHandler, HTTPServer
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.end_headers()
        self.wfile.write(b'''<meta name="viewport" content="width=device-width"><h2>PhantomNexo FTP</h2><form method="post"><label>IP PS4 <input name="ip" id="ip" required></label><br><label>Porta <input name="port" id="port" value="2121" required></label><br><label>Link PKG <input name="url" id="url" required></label><br><button>Enviar para /data/pkg/</button></form><script>var q=new URLSearchParams(location.search);document.getElementById("url").value=q.get("url")||"";document.getElementById("ip").value=q.get("ip")||"";document.getElementById("port").value=q.get("port")||"2121"</script>''')
    def do_POST(self):
        try:
            if self.headers.get("Origin") not in (None,"http://127.0.0.1:8765"): raise ValueError("Origem invalida")
            p=urllib.parse.parse_qs(self.rfile.read(min(int(self.headers["Content-Length"]),16384)).decode())
            ip=ipaddress.ip_address(p["ip"][0]); port=int(p["port"][0]); url=p["url"][0]
            if not ip.is_private or ip.is_loopback or not 1<=port<=65535: raise ValueError("IP ou porta invalida")
            u=urllib.parse.urlparse(url); name=urllib.parse.unquote(u.path.split("/")[-1])
            if u.scheme!="https" or not re.fullmatch(r"[A-Za-z0-9_. +()-]+\.pkg",name,re.I): raise ValueError("Link PKG HTTPS invalido")
            with urllib.request.urlopen(url,timeout=60) as src, ftplib.FTP() as ftp:
                ftp.connect(str(ip),port,timeout=60); ftp.login(); ftp.cwd("/data/pkg")
                ftp.storbinary("STOR "+name+".part",src,65536); ftp.rename(name+".part",name)
            msg="Transferencia concluida. Instale o PKG pelo console."
        except Exception as e: msg="Falha: "+str(e)
        self.send_response(200); self.send_header("Content-Type","text/plain; charset=utf-8"); self.end_headers(); self.wfile.write(msg.encode())
HTTPServer(("127.0.0.1",8765),Handler).serve_forever()
