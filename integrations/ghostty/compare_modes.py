"""Build an offline comparison using unmodified 15 pt Ghostty captures."""
import base64
import html
import json
from pathlib import Path
import sys

from PIL import Image
from stock_grid_check import review_rows

ROOT = Path(__file__).resolve().parents[2] / "benchmarks/results/zig-native"
MODES = (
    ("Overflow", "overflow/overflow.png", 40, "Borrows clear space above and below. Constrains individual glyphs near obstacles."),
    ("Balanced", "balanced/shared-review.png", 48, "One Khmer size with 20% more space on every row, including English."),
    ("Uniform", "uniform/uniform.png", 40, "One smaller Khmer size that leaves room for tall stacks."),
    ("Compact", "uniform/compact.png", 40, "Fits each run separately. Adjacent stacks can change the size of the same letter."),
    ("Original", "overflow/original.png", 65, "The original Go-backed reference reserves extra space across the grid."),
    ("Stock", "overflow/stock.png", 40, "Unpatched Ghostty on the same Mac. No Khmer layout changes."),
)


def build(out):
    modes = []
    for name, file, step, note in MODES:
        path = ROOT / file
        with Image.open(path) as im:
            if im.width != 1440 or im.height != step * (16 if name == "Original" else 40):
                raise ValueError(f"wrong capture size for {name}")
            mask = im.convert("L").point(lambda x: 255 if x > 100 else 0)
            sizes = []
            for i in range(8, 16):
                box = mask.crop((36, step*i, 54, step*(i+1))).getbbox()
                if not box:
                    raise ValueError(f"missing base at {i}")
                sizes.append(box[3]-box[1])
        height = str(min(sizes)) if min(sizes) == max(sizes) else f"{min(sizes)}–{max(sizes)}"
        modes.append(dict(name=name, step=step, height=height, note=note,
                          src="data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()))
    source = html.escape("\n".join(review_rows()[:7]))
    page = PAGE
    for case in ("clear", "blocked"):
        capture = (ROOT / "overflow" / (case + ".png")).read_bytes()
        page = page.replace("@@" + case.upper() + "@@", base64.b64encode(capture).decode())
    out.write_text(page.replace("@@SOURCE@@", source).replace("@@MODES@@", json.dumps(modes)), encoding="utf-8")


PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Khmer in Ghostty · Visual comparison</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#121619;color:#edf1f4;font:15px/1.5 -apple-system,BlinkMacSystemFont,Arial,sans-serif;color-scheme:dark}
main{max-width:1490px;margin:auto;padding:36px clamp(14px,3vw,48px)}
header,.tools,.group,.bar{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header,.tools,.bar{justify-content:space-between}header{border-bottom:1px solid #344049;padding-bottom:21px}
h1{font-size:clamp(24px,3vw,36px);letter-spacing:-.035em;margin:5px 0 0;line-height:1.15}
small,.micro{color:#78dfc2;font:600 12px ui-monospace,monospace;letter-spacing:.09em}
p{margin:0;color:#b7c2cc}button,select{color:inherit;font:inherit;cursor:pointer;background:#20282f;border:1px solid #40505a;padding:8px 14px;border-radius:8px}
button:hover,select:hover{border-color:#78dfc2}button[aria-pressed=true]{color:#102522;background:#92e5d0;border-color:#92e5d0}
.tools{margin:23px 0 17px}.group{gap:7px}label{cursor:pointer}input{accent-color:#92e5d0}
#panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
article{border:1px solid #36424b;background:#1b2126;border-radius:13px;overflow:hidden;min-width:0}
.bar{padding:15px 16px}.bar select{font-weight:600;font-size:17px}.metric{font:14px ui-monospace,monospace;color:#b9cad4}
strong{color:#fafcfd}article p{padding:14px 16px;font-size:14px}
.view{background:#282c34;overflow:auto}.frame{position:relative;overflow:hidden}.frame img{position:absolute;display:block;max-width:none;left:0}
.guides .frame:after{content:"";position:absolute;inset:0;background:repeating-linear-gradient(to bottom,#7beac980 0 1px,transparent 1px var(--step));pointer-events:none}
#legend{margin:16px 0 22px;font-size:14px}.pick{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px}
.pick button{text-align:left;padding:12px;min-width:0}.pick span{display:block;margin-top:6px;color:#bbcad6;font-size:13px}
.pick button.active{border-color:#83d6c3;background:#18302f}.pick button.active b{color:#96e7d6}
.demo{margin-top:26px;padding-top:18px;border-top:1px solid #344049}
.demo h2{font-size:19px;margin:0 0 6px}.shots{display:flex;gap:20px;flex-wrap:wrap;margin-top:14px}
figure{margin:0}figcaption{margin-bottom:5px;color:#a7d9cf}.strip{width:280px;height:120px;overflow:hidden;position:relative;border-radius:7px}
.strip img{position:absolute;top:-120px;width:1440px;left:0}
.strip:after{content:"";position:absolute;inset:40px 0 39px;border-block:1px dashed #94ffde70}
details{margin:23px 0;border-top:1px solid #344049;padding:18px 0}summary{cursor:pointer;color:#a7d9cf}
pre{white-space:pre-wrap;font:20px/2 'Khmer MN',sans-serif}a{color:#82d9c2}
@media(max-width:960px){#panels{grid-template-columns:1fr}.pick{grid-template-columns:repeat(3,1fr)}}
@media(max-width:530px){.pick{grid-template-columns:repeat(2,1fr)}.bar{gap:6px;padding:10px}.metric{font-size:12px}}
</style>
<main>
<header><div><small>GHOSTTY / KHMER</small><h1>Compare Khmer rendering</h1></div><p>15 pt · 2× display · macOS · CoreText + Metal</p></header>
<div class="tools"><div class="group"><button id="text" aria-pressed="true">Corpus lines 26–32</button><button id="base" aria-pressed="false">Repeated ក</button></div>
<div class="group"><label><input id="lines" type="checkbox"> Row guides</label>
<select id="zoom" aria-label="Shared zoom"><option value="fit">Fit both</option><option value="1">1× pixels</option><option value="1.5">1.5× pixels</option><option value="2">2× pixels</option></select>
<button id="swap">Swap sides</button><button id="all" aria-pressed="false">All six</button></div></div>
<div id="panels"></div><p id="legend">Both panes use the same zoom. Use the menus to change either side, or choose a mode below for the right pane.</p>
<div class="pick" id="pick"></div>
<section class="demo">
<h2>What happens when the next row changes?</h2>
<p>Only the backgrounds above and below the Khmer text changed. The dashed lines mark the 40 px row. Removing the blue backgrounds restored the original pixels.</p>
<div class="shots">
<figure><figcaption>Clear neighbors</figcaption><div class="strip"><img alt="Marks extending into adjacent clear rows" src="data:image/png;base64,@@CLEAR@@"></div></figure>
<figure><figcaption>Protected neighbors</figcaption><div class="strip"><img alt="Marks contained between blue rows" src="data:image/png;base64,@@BLOCKED@@"></div></figure>
</div></section>
<details><summary>Source text and measurement notes</summary>
<pre lang="km">@@SOURCE@@</pre>
<p>All six screenshots show the same UTF-8 fixture, captured in 80-column windows. The display shows the text area of each original PNG. Row guides are optional overlays. Measurements are in source pixels. The ក height is the visible ink in the first letter cell across eight different neighboring stacks, using a luminance threshold of 100. It is not the point size. The source text above uses your browser’s font.</p></details>
</main>
<script>
const modes=@@MODES@@;
const el=id=>document.getElementById(id);
let pair=[1,0],all=false,base=false;
function draw(){
 const indices=all?modes.map((m,i)=>i):pair;
 el('panels').replaceChildren();
 for(const [side,i] of indices.entries()){
  const m=modes[i], card=document.createElement('article');
  card.innerHTML='<div class="bar"><select aria-label="Mode '+(side+1)+'"></select><span class="metric"><strong>'+m.step+' px</strong> row · <strong>'+m.height+' px</strong> ក</span></div><div class="view"><div class="frame"><img></div></div><p></p>';
  const menu=card.querySelector('select');
  modes.forEach((v,k)=>menu.add(new Option(v.name,k,false,k===i)));
  menu.disabled=all; menu.onchange=()=>{pair[side]=+menu.value;draw()};
  const image=card.querySelector('img');image.src=m.src;image.alt=m.name+' Khmer terminal capture';
  card.querySelector('p').textContent=m.note;
  card.dataset.step=m.step;
  el('panels').append(card);
 }
 el('pick').replaceChildren();
 modes.forEach((m,i)=>{
  const b=document.createElement('button');
  b.innerHTML='<b>'+m.name+'</b><span>'+m.step+' px row · '+m.height+' px ក</span>';
  b.classList.toggle('active',!all&&i===pair[1]);
  b.onclick=()=>{if(pair[0]===i)pair.reverse();else pair[1]=i;all=false;draw()};
  el('pick').append(b)
 });
 el('all').setAttribute('aria-pressed',all);el('swap').disabled=all;
 el('text').setAttribute('aria-pressed',!base);el('base').setAttribute('aria-pressed',base);
 el('legend').textContent=all?'Six captures at the same zoom. Select a mode below to return to a pair.':'Both panes use the same zoom. Use the menus to change either side, or choose a mode below for the right pane.';
 layout();
}
function layout(){
 const cards=[...document.querySelectorAll('article')];
 const z=el('zoom').value==='fit'?Math.min(1,Math.min(...cards.map(c=>c.querySelector('.view').clientWidth))/650):+el('zoom').value;
 for(const c of cards){
  const h=+c.dataset.step*z,frame=c.querySelector('.frame'),img=c.querySelector('img');
  frame.style.width=Math.max(650*z,c.querySelector('.view').clientWidth)+'px';frame.style.height=(base?8:7)*h+'px';frame.style.setProperty('--step',h+'px');
  img.style.width=1440*z+'px';img.style.top=base?(-8*h)+'px':'0px';
  const view=c.querySelector('.view');
  view.onscroll=()=>{for(const o of cards){let v=o.querySelector('.view');if(v.scrollLeft!==view.scrollLeft)v.scrollLeft=view.scrollLeft}};
 }
}
el('all').onclick=()=>{all=!all;draw()};el('swap').onclick=()=>{pair.reverse();draw()};
el('text').onclick=()=>{base=false;draw()};el('base').onclick=()=>{base=true;draw()};
el('lines').onchange=()=>el('panels').classList.toggle('guides',el('lines').checked);
el('zoom').onchange=layout;window.addEventListener('resize',layout);draw();
</script></html>"""

if __name__ == "__main__":
    build(Path(sys.argv[1]))
