"""Builds the site: copies every .html post and writes a home page with a card for each.
Optional tags in a post's <head>:
  <meta name="date" content="2026-12-29">          newest posts show first
  <meta name="description" content="One line">     text on the card
  <meta name="topic" content="Networking">         adds a topic button"""
import html
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "public"
GOAT_CODE = ""  # your GoatCounter code, e.g. "coldinformatica"


def counted(text):
    """Add the visit counter just before </body>."""
    if not GOAT_CODE:
        return text
    tag = (f'<script data-goatcounter="https://{GOAT_CODE}.goatcounter.com/count" '
           'async src="https://gc.zgo.at/count.js"></script>\n')
    at = text.lower().rfind("</body>")
    return text + tag if at < 0 else text[:at] + tag + text[at:]

shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir()


def meta(text, name):
    for tag in re.findall(r"<meta\b[^>]*>", text, re.I):
        if re.search(rf"""name\s*=\s*["']{name}["']""", tag, re.I):
            found = re.search(r"""content\s*=\s*(["'])(.*?)\1""", tag, re.I | re.S)
            return html.unescape(found.group(2)).strip() if found else ""
    return ""


posts = []
for page in sorted(ROOT.glob("*.html"), key=lambda p: p.name.lower()):
    name = page.name.lower()
    if name == "index.html":
        continue
    shutil.copy(page, OUT / page.name)
    if name == "admin.html":
        continue  # the posting page is published but not listed
    text = page.read_text(encoding="utf-8", errors="replace")
    (OUT / page.name).write_text(counted(text), encoding="utf-8")
    title = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    image = re.search(r"""<img\b[^>]*?\ssrc\s*=\s*(["'])(.*?)\1""", text, re.I | re.S)
    posts.append({
        "title": html.unescape(title.group(1)).strip() if title else page.stem,
        "link": page.name.replace("%", "%25").replace("#", "%23").replace("?", "%3F"),
        "date": meta(text, "date"),
        "about": meta(text, "description"),
        "topic": meta(text, "topic"),
        "image": html.unescape(image.group(2)) if image else "",
    })

posts.sort(key=lambda p: p["date"], reverse=True)
e = html.escape
cards = ""
for p in posts:
    picture = f'<img src="{e(p["image"])}" alt="" loading="lazy" onerror="this.remove()">' if p["image"] else ""
    cards += (f'<a class="card" href="{e(p["link"])}" data-topic="{e(p["topic"])}">'
              f'<div class="pic">{picture}</div><div class="text"><h2>{e(p["title"])}</h2>'
              f'<p>{e(p["about"])}</p></div></a>\n')
topics = "".join(f'<button data-t="{e(t)}">{e(t)}</button>'
                 for t in sorted({p["topic"] for p in posts if p["topic"]}))

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Netford</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f7f8ff;color:#101640;font:1rem/1.6 system-ui,sans-serif}
nav{background:#00008b;color:#fff;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;padding:28px max(20px,calc(50% - 480px))}
.brand{margin-right:auto}
h1{font-size:1.8rem;line-height:1.15;margin:0}
.brand p{margin:4px 0 0;color:#c9d2ff}
nav button{font:inherit;color:#fff;background:none;border:1px solid #7f8ad0;border-radius:20px;padding:5px 14px;cursor:pointer}
nav button.on{background:#fff;color:#00008b}
main{max-width:1000px;margin:auto;padding:28px 20px}
input{width:100%;padding:13px;border:1px solid #c3caef;border-radius:10px;font:inherit;margin-bottom:22px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:20px}
.card{display:block;background:#fff;border:1px solid #d5daf5;border-radius:12px;overflow:hidden;color:inherit;text-decoration:none}
.card:hover{border-color:#00008b}
.card[hidden]{display:none}
.pic{height:160px;background:linear-gradient(135deg,#c9d2ff,#eef0ff)}
.pic img{width:100%;height:100%;object-fit:cover}
.text{padding:16px}
h2{font-size:1.1rem;line-height:1.35;margin:0;color:#00008b}
.text p{margin:6px 0 0;color:#545b80}
</style>
</head>
<body>
<nav><div class="brand"><h1>Netford</h1><p>Tech, explained simply.</p></div>
<button class="on" data-t="">All posts</button>__TOPICS__</nav>
<main>
<input type="search" id="q" placeholder="Search posts" aria-label="Search posts">
<div class="grid">
__CARDS__</div>
</main>
<script>
let topic='';
const q=document.getElementById('q'),buttons=document.querySelectorAll('nav button');
function filter(){
  document.querySelectorAll('.card').forEach(c=>{
    c.hidden=!c.textContent.toLowerCase().includes(q.value.toLowerCase())||(topic!==''&&c.dataset.topic!==topic);
  });
}
q.oninput=filter;
buttons.forEach(b=>b.onclick=()=>{topic=b.dataset.t;buttons.forEach(x=>x.classList.toggle('on',x===b));filter()});
</script>
</body>
</html>
"""
page = PAGE.replace("__TOPICS__", topics).replace("__CARDS__", cards or "<p>No posts yet.</p>")
(OUT / "index.html").write_text(counted(page), encoding="utf-8")
print(f"Built {len(posts)} post(s)")
