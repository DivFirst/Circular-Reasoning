"""Build docs/index.html, the results page, from the saved results. Never calls a model.

Usage: python eval/page.py [--repo ADDRESS]
The links point at the GitHub repository, so they work on the published page. Use --repo "" for links to local files.
"""
import argparse
import json
import sys
from collections import Counter
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "eval")]
from compare import load
from report import MODELS, margin, score
from run_eval import OUT, load_cases, rows

NAMES = {"3b": "Llama 3.2 3B", "8b": "Llama 3.1 8B", "14b": "Qwen 2.5 14B"}
EXAMPLE = ("F06", "KYC/22")     # the official answer


def numbers():
    cases = {c["id"]: c for c in load_cases()}
    hits = json.loads((OUT / "search.json").read_text(encoding="utf-8"))["cases"]
    layers, plain = {m: Counter() for m in MODELS}, Counter()
    for r in rows(OUT / "answers.jsonl"):
        if r["pass"] == "main":
            s, case = score(r, cases[r["case"]], hits[r["case"]]), cases[r["case"]]
            layers[r["model"]] += s["layers"]
            plain[r["model"]] += sum(bool(set(c["any_of"]) & set(r["sources"][:s["listed"]])) for c in case["core"])
    t = json.loads((OUT / "teardown.json").read_text(encoding="utf-8"))
    place = {"Bottom of the list": t["supply last"], "Top of the list": t["supply first"],
             "Unrelated rules at the top": [x for x in t["control"] if x[:2] == ["14b", "first"]]}
    fixes = {}
    for v in ("before", "after"):
        got = [(f[i], c) for cs, _, _, f in (load(n, v) for n in ("golden", "fresh")) for i, c in cs.items()]
        none, real = [f for f, c in got if c["coverage"] == "none"], [f for f, c in got if c["coverage"] != "none"]
        fixes[v] = {"refused": (sum(f["refused"] for f in none), len(none)), "wrong": (sum(f["refused"] for f in real), len(real)),
                    "rules": (sum(f["listed"] for f, _ in got), sum(f["core"] for f, _ in got))}
    again = json.loads((OUT / "repeat.json").read_text(encoding="utf-8"))
    pairs = []
    for name in ("golden", "fresh"):
        for i, r in load(name, "after")[1].items():
            pairs.append(({p["id"] for p in r["answer"]["provisions"]} if r["answer"] else set(), set(again[i]["listed"])))
    lists = [a == b for a, b in pairs if a or b]
    cs, got, _, _ = load("fresh", "after")
    listed = got[EXAMPLE[0]]["answer"]["provisions"]
    at = [p["id"] for p in listed].index(EXAMPLE[1])
    example = {"ask": cs[EXAMPLE[0]]["request"], "place": at + 1, "of": len(listed), **{k: listed[at][k] for k in ("citation", "why", "quote")}}
    return {"same": (sum(lists), len(lists)), "example": example, "layers": layers, "plain": plain, "total": sum(len(c["core"]) for c in cases.values()), "cases": len(cases),
            "place": {k: (sum(x[-1] for x in v), len(v)) for k, v in place.items()}, "fixes": fixes}


def bar(label, n, of, tip, kind="s1"):
    mark = f'<i class="{kind}" style="width:{100 * n / of:.2f}%"></i>' if n else ""
    return (f'<div class="row" tabindex="0" data-n="{n} of {of}" data-tip="{escape(tip)}" aria-label="{escape(tip)}: {n} of {of}">'
            f'<span class="lab">{escape(label)}</span><span class="track">{mark}<b>{n}</b></span></div>')


def data_table(head, body):
    cell = lambda tag, xs: "<tr>" + "".join(f"<{tag}>{escape(str(x))}</{tag}>" for x in xs) + "</tr>"
    return (f'<details><summary>See the numbers</summary><div class="scroll"><table><thead>{cell("th", head)}</thead>'
            f'<tbody>{"".join(cell("td", r) for r in body)}</tbody></table></div></details>')


def build(d, repo):
    n, L, plain, P, F = d["total"], d["layers"], d["plain"], d["place"], d["fixes"]
    best = L["14b"]["found"]
    link = lambda p: f"{repo}/blob/main/{p}" if repo else (p[5:] if p.startswith("docs/") else "../" + p)
    need = -(-n * 4 // 5)
    models = "".join(f'<div class="group"><p>{NAMES[m]}</p>' + bar("Model", L[m]["found"], n, f"{NAMES[m]}, rules found")
                     + bar("Plain search", plain[m], n, f"Plain search, as many results as {NAMES[m]} listed", "s2") + "</div>" for m in MODELS)
    parts = [("Found", best, "s1"), ("Never found by search", L["14b"]["search"], "s2"),
             ("Found by search, ranked too low", L["14b"]["ranking"], "s3"), ("Seen by the model, not listed", L["14b"]["model"], "s4")]
    assert sum(k for _, k, _ in parts) == n
    lost_search = parts[1][1] + parts[2][1]
    split = "".join(f'<span class="seg {c}" tabindex="0" style="flex-grow:{k}" data-n="{k} of {n}" data-tip="{t}" aria-label="{t}: {k} of {n}">{k}</span>' for t, k, c in parts)
    legend = lambda xs: '<p class="legend">' + "".join(f'<span><i class="{c}"></i>{t}</span>' for t, c in xs) + "</p>"
    panel = lambda title, key: (f'<div class="group"><p>{title}</p>' + "".join(bar(v.capitalize(), *F[v][key], f"{title.rsplit(', of', 1)[0]}, {v} the fixes") for v in ("before", "after")) + "</div>")
    b, t, u = P.values()
    fa, fb = F["after"], F["before"]
    limits = [
        "<b>No compliance expert has checked the answer keys.</b> Two AI models and the project owner have.",
        "<b>The test requests are invented.</b> They do not describe real features, or any bank's work.",
        f"<b>It misses about {round(10 * (n - best) / n)} in 10 rules.</b> An empty or short list does not mean a feature is fine.",
        f"<b>It wrongly refuses some features,</b> {fa['wrong'][0]} of {fa['wrong'][1]} in testing.",
        "<b>The samples are small.</b> On 32 cases, the likely range is " + margin(best, n).split(", ")[1].rstrip(")") + " for the best model and "
        + margin(L["8b"]["found"], n).split(", ")[1].rstrip(")") + " for the two smaller ones. The ranges overlap, so the gap between them is not certain.",
        f"<b>The list can change from run to run.</b> In a second run the totals held, but only {d['same'][0]} of {d['same'][1]} lists were identical.",
        "<b>The documents are a snapshot</b> from December 19, 2026. This is not legal advice."]
    links = [("README.md", "README", "What it is and how to run it"), ("docs/TEARDOWN.md", "Failure teardown", "What broke, and how we know"),
             ("docs/AFTER_FIXES.md", "Before and after", "Which fix worked and which did not"), ("docs/DECISIONS.md", "Decision log", "Every choice and its weak points")]
    body = f"""
<header>
<p class="kicker">Compliance Pre-Read for Product Managers</p>
<h1>The best model found <span class="hero">{100 * best / n:.0f}%</span> of the rules. The target was 80%.</h1>
<p class="lead">A product manager describes a banking feature. The tool lists the Indian regulations that probably apply, with exact paragraphs, and the questions compliance may ask. It never says whether a feature is allowed. This page shows how well it works, and why it falls short.</p>
</header>
<section><h2>The smallest model added nothing to plain search</h2>
<p>The 3B model found {L['3b']['found']} rules. Taking the same number of top search results, with no model, found {plain['3b']}. The 8B was slightly ahead, {L['8b']['found']} against {plain['8b']}. The 14B was well ahead, {best} against {plain['14b']}.</p>
<figure><figcaption>Rules found, out of {n}, in {d['cases']} test cases</figcaption>{legend([("Model", "s1"), ("Plain search, same number of results", "s2")])}
<div class="plot target"><span class="ref"><em>Target 80%, {need} of {n}</em></span>{models}</div>
{data_table(["", "Model", "Plain search", "Target"], [[NAMES[m], f"{L[m]['found']} of {n}", f"{plain[m]} of {n}", f"{need} of {n}"] for m in MODELS])}</figure></section>
<section><h2>Search lost most of the missing rules</h2>
<p>The 14B missed {n - best} rules. {lost_search} of them never reached it, because a PM's words are far from the rule's words. It skipped only {parts[3][1]} that it was shown.</p>
<figure><figcaption>What happened to each of the {n} rules, 14B model</figcaption><div class="split">{split}</div>{legend([(t_, c) for t_, _, c in parts])}
{data_table(["What happened", "Rules"], [[x, k] for x, k, _ in parts])}</figure></section>
<section><h2>Finding a rule is not enough. Its place in the list matters</h2>
<p>We handed the model the {b[1]} rules that search had lost. At the bottom of its list it used {b[0]}. At the top it used {t[0]}. It was not just copying the top: it used {u[0]} of {u[1]} unrelated rules placed there.</p>
<figure><figcaption>Rules the 14B model used, out of {b[1]}</figcaption><div class="plot wide">{"".join(bar(k, *v, f"{k}, rules used") for k, v in P.items())}</div>
{data_table(["Where we put them", "Used"], [[k, f"{v[0]} of {v[1]}"] for k, v in P.items()])}</figure></section>
<section><h2>One fix worked. Another did nothing</h2>
<p>The tool now admits when its documents do not cover a feature. The fix meant to find more rules gained nothing, even though it had looked good in tuning, where it went from 23 to 29 of 51.</p>
<figure><figcaption>14B model, {d['cases']} original and 12 new test cases. Bars show the share of each total</figcaption><div class="plot">{panel(f"Uncovered features refused, of {fa['refused'][1]}", "refused")}{panel(f"Rules found, of {fa['rules'][1]}", "rules")}{panel(f"Covered features wrongly refused, of {fa['wrong'][1]}", "wrong")}</div>
{data_table(["", "Before", "After"], [[x, *[f"{F[v][k][0]} of {F[v][k][1]}" for v in ("before", "after")]] for x, k in (("Uncovered features refused", "refused"), ("Rules found", "rules"), ("Covered features wrongly refused", "wrong"))])}</figure></section>
<section><h2>What an answer looks like</h2>
<blockquote><p class="ask">"{escape(d['example']['ask'])}"</p>
<p><b>{escape(d['example']['citation'])}</b></p>
<p>{escape(d['example']['why'])}</p>
<p class="src">"{escape(d['example']['quote'])}..."</p></blockquote>
<p class="note">Real output from a locked test case. This is the most useful of the {d['example']['of']} rules it listed. It came number {d['example']['place']}, which shows how the order still needs work.</p></section>
<section><h2>What it cannot do</h2><ul>{"".join(f"<li>{x}</li>" for x in limits)}</ul></section>
<section><h2>Read more</h2><ul class="links"><li><a href="video/demo.mp4">Demo video</a><span>Two and a half minutes, with captions and a computer voice</span></li>{"".join(f'<li><a href="{link(p)}">{x}</a><span>{y}</span></li>' for p, x, y in links)}</ul>
<p class="note">Built with Claude Code. Every model in the tool ran on one desktop, at no cost. The numbers in the charts are read from the saved results.</p></section>"""
    return PAGE.replace("%%BODY%%", body)


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Compliance Pre-Read: results</title>
<meta name="description" content="How well a local AI tool finds the banking rules that apply to a feature, and why it falls short.">
<style>
:root{color-scheme:light dark;--page:#f9f9f9;--card:#fff;--ink:#191919;--soft:#666;--line:#e7e7e7;--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--lab:104px;--pad:38px}
@media (prefers-color-scheme:dark){:root{--page:#0b0b0b;--card:#191919;--ink:#efefef;--soft:#9c9c9c;--line:#303030;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:17px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:720px;margin:0 auto;padding:56px 20px 72px}
h1{font-size:clamp(28px,5.4vw,40px);line-height:1.2;margin:8px 0 20px;letter-spacing:-.01em;text-wrap:balance}
.hero{font-size:1.5em;line-height:1}
h2{font-size:23px;line-height:1.3;margin:0 0 8px;text-wrap:balance}
section{margin-top:56px}section>p{margin:0 0 18px}
.kicker,figcaption,.legend,.note,.src,details,.links span{color:var(--soft)}
.kicker{margin:0;font-weight:600;font-size:15px}.lead{font-size:18px;margin:0}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px}
figcaption{font-size:14px;margin-bottom:12px}
.legend{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px;margin:0 0 14px}.legend span{display:inline-flex;align-items:center;gap:7px}
.legend i{width:11px;height:11px;border-radius:3px;flex:none}
.s1{background:var(--s1)}.s2{background:var(--s2)}.s3{background:var(--s3)}.s4{background:var(--s4)}
.plot{position:relative}.plot.wide{--lab:190px}.plot.target{padding-top:26px}
.group+.group{margin-top:16px}.group p{margin:0 0 2px;font-size:15px;font-weight:600}
.row{display:flex;align-items:center;min-height:26px;font-size:14px;border-radius:4px;cursor:default}
.lab{width:var(--lab);flex:none;padding-right:10px;color:var(--soft)}
.track{flex:1;display:flex;align-items:center;min-height:26px;padding-right:var(--pad);border-left:1px solid var(--line)}
.track i{display:block;height:16px;border-radius:0 4px 4px 0;flex:none}.track b{padding-left:7px;font-weight:600;white-space:nowrap;margin-right:calc(-1*var(--pad))}
.row:hover .track i,.row:focus-visible .track i,.seg:hover{filter:brightness(1.12)}
:focus-visible{outline:2px solid var(--s1);outline-offset:2px}
.ref{position:absolute;top:22px;bottom:0;left:calc(var(--lab) + (100% - var(--lab) - var(--pad))*.8);border-left:1.5px dashed var(--soft);pointer-events:none;z-index:1}
.ref em{position:absolute;right:-60px;bottom:100%;white-space:nowrap;font-style:normal;font-size:13px;color:var(--soft)}
.split{display:flex;gap:2px;margin-bottom:14px}.seg{flex-basis:0;height:28px;border-radius:4px;padding-left:8px;line-height:28px;font-size:14px;font-weight:600;color:#0b0b0b;min-width:0}.seg.s1{color:#fff}
details{margin-top:16px;font-size:14px}summary{cursor:pointer;width:fit-content}.scroll{overflow-x:auto}
table{border-collapse:collapse;margin-top:10px;width:100%;color:var(--ink);font-variant-numeric:tabular-nums}th,td{text-align:left;padding:6px 14px 6px 0;border-bottom:1px solid var(--line)}th{font-weight:600}
blockquote{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px}blockquote p{margin:0 0 10px}blockquote p:last-child{margin:0}
.ask{font-size:18px}.src{font-style:italic}.note{font-size:14px;margin:12px 0 0}
ul{margin:0;padding-left:20px}li+li{margin-top:8px}.links{list-style:none;padding:0}.links span{display:block;font-size:15px}
a{color:inherit;text-decoration-color:var(--s1);text-decoration-thickness:2px;text-underline-offset:3px;font-weight:600}
#tip{position:fixed;z-index:9;pointer-events:none;max-width:240px;background:var(--ink);color:var(--page);border-radius:6px;padding:7px 10px;font-size:13px;line-height:1.35}#tip strong{display:block;font-size:15px}
@media (max-width:480px){main{padding-top:32px}figure,blockquote{padding:16px}.plot.wide{--lab:118px}:root{--lab:92px}}
@media (forced-colors:active){.track i,.seg,.legend i{forced-color-adjust:none}}
@media print{.track i,.seg,.legend i{print-color-adjust:exact}}
</style></head><body><main>%%BODY%%</main><div id="tip" role="presentation" hidden><strong></strong><span></span></div>
<script>
const tip=document.getElementById('tip');
function show(el,x,y){tip.firstChild.textContent=el.dataset.n;tip.lastChild.textContent=el.dataset.tip;tip.hidden=false;
tip.style.left=Math.max(8,Math.min(x+12,innerWidth-tip.offsetWidth-8))+'px';tip.style.top=Math.max(8,y-tip.offsetHeight-12)+'px'}
document.querySelectorAll('[data-tip]').forEach(el=>{
el.addEventListener('pointermove',e=>show(el,e.clientX,e.clientY));
el.addEventListener('focus',()=>{const r=el.getBoundingClientRect();show(el,r.left+r.width/2,r.top)});
for(const k of['pointerleave','blur'])el.addEventListener(k,()=>tip.hidden=true)});
</script></body></html>
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="https://github.com/DivFirst/Circular-Reasoning", help="GitHub address, for links on the published page")
    a = ap.parse_args()
    d = numbers()
    (ROOT / "docs/index.html").write_text(build(d, a.repo.rstrip("/")), encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in d.items()}, indent=1))


if __name__ == "__main__":
    main()
