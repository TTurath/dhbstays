import re,shutil,os,sys
here=os.path.dirname(os.path.abspath(__file__))
tpl=open(os.path.join(here,"services_tpl.html"),encoding="utf-8").read()
mono=open(sys.argv[2],encoding="utf-8").read()
def build(base,out):
    s=tpl.replace("%%MONO%%",mono).replace("%%BASE%%",base)
    s=re.sub(r"%%IMG:([\w-]+)%%",lambda m:base+m.group(1)+".webp",s)
    open(os.path.join(here,out),"w",encoding="utf-8").write(s); print(out,len(s))
mode=sys.argv[1]
if mode=="preview":
    os.makedirs(os.path.join(here,"preview","img"),exist_ok=True)
    pics=os.path.join(here,"..","..","pics")
    for d in ["Website 2026-11-25/WebP","Services 2026-11-25/WebP"]:
        for f in os.listdir(os.path.join(pics,d)):
            shutil.copy(os.path.join(pics,d,f),os.path.join(here,"preview","img",f))
    s_body=tpl
    build("img/","preview/index.body.html")
    b=open(os.path.join(here,"preview","index.body.html"),encoding="utf-8").read().replace("https://dhbstays.net/wp-content/uploads/2026/01/PPPangaia","fonts/PPPangaia")
    open(os.path.join(here,"preview","index.html"),"w",encoding="utf-8").write('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DHB Stays — Guest Services (preview)</title></head><body>'+b+'</body></html>')
    os.remove(os.path.join(here,"preview","index.body.html"))
else:
    build(sys.argv[3],"services_wp.html")
