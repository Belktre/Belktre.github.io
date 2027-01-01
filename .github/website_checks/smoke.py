"""Static website regression checks; no network requests, form sends, or deploys."""
import hashlib
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote

DOMAIN = "filamentandink.com"
LOCKED_BSM_SHA256 = "644a5695935c07e120103c446e158688f091228c329c83dd467b10a12126e76a"
CORE = ("index.html", "shop/index.html", "rosterpop/index.html", "keno/index.html",
        "applicator/index.html", "business/index.html", "custom/index.html",
        "about/index.html", "faq/index.html", "contact/index.html", "bsm/index.html")
class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
    def attrs(self, tag):
        return [a for t, a in self.tags if t == tag]
def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()
def redirect_ok(text, expected=LOCKED_BSM_SHA256):
    p = Page(text)
    canonical = [a.get("href","") for a in p.attrs("link") if a.get("rel") == "canonical"]
    refresh = [a.get("content","").split("url=",1)[-1] for a in p.attrs("meta") if a.get("http-equiv","").lower() == "refresh"]
    anchors = [a.get("href","") for a in p.attrs("a")]
    scripts = re.findall(r'location\.replace\(["\']([^"\']+)["\']\)',text)
    return all(len(g)==1 and digest(g[0])==expected for g in (canonical,refresh,anchors,scripts))
def form_ok(text):
    p = Page(text)
    forms = [a for a in p.attrs("form") if a.get("id")=="custom-form"]
    fields = {a.get("name"):a for a in p.attrs("input")}
    fallback = any(a.get("href","").rstrip("/")=="https://filamentandink.etsy.com" for a in p.attrs("a"))
    return (len(forms)==1 and forms[0].get("method","").lower()=="post"
        and forms[0].get("action")=="https://api.web3forms.com/submit"
        and bool(fields.get("access_key",{}).get("value"))
        and fields.get("email",{}).get("type")=="email"
        and "required" in fields.get("email",{})
        and "required" in fields.get("product",{})
        and "botcheck" in fields and fallback)
def local_target(root, page, href):
    if not href or href.startswith("#"): return None
    u = urlsplit(urljoin("https://"+DOMAIN+"/"+page, href))
    if u.scheme not in ("http","https") or u.netloc != DOMAIN: return None
    path = unquote(u.path).lstrip("/")
    target = root / path
    if not target.resolve().is_relative_to(root.resolve()): return False
    if target.is_dir(): target = target / "index.html"
    return target.is_file()
def check(root):
    errors=[]
    def require(ok, message):
        if not ok: errors.append(message)
    cname=root/"CNAME"
    require(cname.is_file() and cname.read_text().strip()==DOMAIN, "CNAME missing or changed")
    for name in CORE:
        path=root/name
        if not path.is_file():
            errors.append("Missing critical page: "+name); continue
        text=path.read_text()
        if name=="bsm/index.html":
            require(redirect_ok(text), "Locked BSM QR redirect changed or incomplete")
            continue
        p=Page(text)
        require(bool(p.attrs("title")), name+": missing title")
        require(any(a.get("name")=="viewport" for a in p.attrs("meta")), name+": missing mobile viewport")
        for index,a in enumerate(p.attrs("a"),1):
            require(local_target(root,name,a.get("href","")) is not False, f"{name}: missing or unsafe internal link #{index}")
        if name=="custom/index.html":
            require(form_ok(text), "Custom form structure, required inputs, provider or Etsy fallback changed")
    for name in ("assets/style.css","assets/site.js"):
        require((root/name).is_file(), "Missing shared asset: "+name)
    return errors
if __name__=="__main__":
    errors=check(Path.cwd())
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    print("PASS: static repository smoke checks; delivery, mobile rendering and live QR behavior NOT_VERIFIED")
