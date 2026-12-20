"""Make the demo video from real runs and the saved scores. Uses only what is on a Windows desktop:
Edge draws the scenes, a built-in Windows voice reads the text, and ffmpeg joins them.

Usage: python scripts/make_video.py WORK_FOLDER     (needs: pip install imageio-ffmpeg opencv-python)
Writes docs/video/demo.mp4, docs/video/demo.srt and docs/video/SCRIPT.md
"""
import json
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT, EDGE = ROOT / "docs" / "video", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
FPS, GAP, FADE, VOICE = 25, 0.35, 7, "George"
SAY = {"14B": "fourteen B", "3B": "three B", "41 of 65": "41 out of 65", "10 of 34": "10 out of 34"}


def data():
    """The scores come from the project's own environment, which has the search libraries."""
    code = "import sys,json;sys.path[:0]=['eval','scripts'];import page;print(json.dumps(page.numbers()))"
    return json.loads(subprocess.run([ROOT / ".venv/Scripts/python.exe", "-X", "utf8", "-c", code], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout)


def slide(head, sub="", small=""):
    return f'<div class="slide"><h1>{head}</h1><p class="sub">{sub}</p><p class="small">{small}</p></div>'


def term(case, parts, seconds, hot=""):
    """Show exact lines from a saved run. parts are (start text, number of lines). Cuts are marked."""
    lines, body = (OUT / "runs" / f"{case}.txt").read_text(encoding="utf-8").split("\n"), []
    for start, count in parts:
        at = next(i for i, x in enumerate(lines) if x.startswith(start))
        if body:
            body.append('<span class="cut">[cut]</span>')
        for x in lines[at:at + count]:
            cls = "ask" if x.startswith(">") else "cap" if x.isupper() else ""
            body.append(f'<div class="{cls}">{escape(x) or "&nbsp;"}</div>')
    html = "".join(body)
    if hot:
        assert escape(hot) in html, hot
        html = html.replace(escape(hot), f"<mark>{escape(hot)}</mark>")
    return f'<div class="term">{html}</div><p class="tag">Real run, December 20, 2026. The {seconds} second wait is cut.</p>'


def bars(title, rows, of, target=None):
    out = "".join(f'<div class="row"><span>{escape(a)}</span><div class="track"><i class="{c}" style="width:{100 * n / (out_of or of):.1f}%"></i><b>{n}</b></div></div>' for a, n, c, out_of in (r if len(r) == 4 else (*r, None) for r in rows))
    line = f'<div class="ref"><em>Target: {target} of {of}</em></div>' if target else ""
    return f'<div class="chart"><h2>{title}</h2><div class="plot">{line}{out}</div></div>'


def scenes(d):
    L, plain, n = d["layers"], d["plain"], d["total"]
    best, F = L["14b"]["found"], d["fixes"]
    lost = L["14b"]["search"] + L["14b"]["ranking"]
    b, t, _ = d["place"].values()
    title = slide("Compliance Pre-Read for Product Managers", "Can a small AI model show a PM the rules before they design?", "A portfolio project. Built with Claude Code. The voice is computer generated.")
    hero = slide(f'<span class="big">{100 * best / n:.0f}%</span> of the rules found', "The target was 80%.", f"{best} of {n} rules, in {d['cases']} test cases, with the best of three models")
    ask = term("F06", [("> If", 1)], 37)
    top = term("F06", [("> If", 1), ("PROVISIONS", 9)], 37)
    key = term("F06", [("> If", 1), ("5. ", 3)], 37, "subject to the following conditions:")
    quest = term("F06", [("> If", 1), ("QUESTIONS", 6)], 37)
    no = term("F09", [("> After", 5)], 16, "NOT COVERED")
    bad = term("S05", [("> Add", 9)], 17, "NOT COVERED")
    model = bars("Rules found, with and without a model", [("Llama 3.2 3B", L["3b"]["found"], "a"), ("Plain search, same length", plain["3b"], "b"), ("Qwen 2.5 14B", best, "a"), ("Plain search, same length", plain["14b"], "b")], n, -(-n * 4 // 5))
    place = bars(f"The {b[1]} rules that search lost, handed back to the model", [("At the bottom of its list", b[0], "a"), ("At the top of its list", t[0], "a")], b[1])
    fix = bars("The fix for finding more rules. Bars show the share found", [("Tuning, before, of 51", 23, "b", 51), ("Tuning, after, of 51", 29, "b", 51), ("Locked cases, before, of 65", F["before"]["rules"][0], "a"), ("Locked cases, after, of 65", F["after"]["rules"][0], "a")], 65)
    twice = slide(f"{d['same'][0]} of {d['same'][1]} lists were identical", "The totals held. The individual answers moved.", "Search and screening repeated on all 44 locked cases")
    end = slide("What is next", "A compliance expert to check the answer keys. Better screening of the rules.", "Test requests are invented. Not legal advice. The decision log covers every choice, including the wrong ones.")
    assert F["before"]["rules"] == F["after"]["rules"] and F["before"]["refused"][0] == 0 and L["3b"]["found"] == plain["3b"]
    return [
        (title, ["Product managers often design a feature first, and meet compliance second.", "Then the design gets reworked.", "I wanted to know if a small AI model, running on one desktop, could show them the rules earlier."]),
        (hero, [f"The honest result first. The best model found {100 * best / n:.0f}% of the rules a reviewer should raise.", "My target was 80%. So it is not ready to rely on, and this video shows why."]),
        (ask, ["Here is a real run, on a made-up feature. If a client passed identity checks at a partner bank abroad, skip ours and open the account."]),
        (top, ["The tool lists rules that probably apply.", "Each one has its exact paragraph, and a quote from the source."]),
        (key, ["This is the most useful one. A bank may rely on checks done by someone else, but with conditions.", "It came fifth in the list, so the order still needs work."]),
        (quest, ["It ends with questions to take to compliance.", "It is built never to say if the feature is allowed. That decision belongs to people."]),
        (no, ["Next, a feature its documents do not cover.", "It says so, instead of guessing.", f"The first version got this wrong {F['before']['refused'][1]} times out of {F['before']['refused'][1]}. After a fix, it got all {F['after']['refused'][0]} right."]),
        (bad, ["Now a failure. A button that deletes a client's data after they leave.", "The tool says not covered. That is wrong. Banks must keep identity records for five years after the client leaves.", "Search did find that rule. Then the model threw it away."]),
        (model, ["Does the model add anything? I compared each one with plain search.", f"The smallest model found {L['3b']['found']} rules. So did search on its own.", f"The largest found {best}, against {plain['14b']}."]),
        (place, [f"Most misses came from search. But when I handed those {b[1]} rules back, position mattered.", f"At the bottom of the list, the model used {b[0]}. At the top, it used {t[0]}."]),
        (fix, ["So I built a fix. In tuning, it looked like a clear gain.", "On locked test cases, the gain was zero.", "Without those locked cases, I would have claimed an improvement that was not real."]),
        (twice, ["I also ran it twice.", f"The totals held, but only {d['same'][0]} of {d['same'][1]} lists were identical."]),
        (end, ["Next, I would ask a compliance expert to check my answer keys. Nobody with that background has yet.", "Every decision is in the project log, including the ones I got wrong."])]


CSS = """*{box-sizing:border-box;margin:0}body{width:1920px;height:1080px;background:#f9f9f9;color:#191919;font-family:"Segoe UI",sans-serif;overflow:hidden}
main{height:910px;padding:60px 130px;display:flex;flex-direction:column;justify-content:center}
.say{position:absolute;bottom:0;left:0;width:1920px;height:170px;background:#191919;color:#fff;display:flex;align-items:center;justify-content:center;text-align:center;font-size:40px;line-height:1.3;padding:0 170px}
h1{font-size:84px;line-height:1.15;letter-spacing:-1px}.big{font-size:210px;line-height:1}.sub{font-size:44px;margin-top:28px}.small{font-size:30px;color:#666;margin-top:40px}
.term{background:#111;color:#ddd;border-radius:16px;padding:40px 46px;font:27px/1.45 Consolas,monospace;white-space:pre-wrap}.term .ask{color:#fff;font-weight:700}.term .cap{color:#6aabf1;font-weight:700}.cut{color:#888}mark{background:#f2a600;color:#111}
.tag{font-size:26px;color:#666;margin-top:22px}h2{font-size:52px;margin-bottom:56px}.plot{position:relative;padding-top:20px}
.row{display:flex;align-items:center;height:92px;font-size:34px}.row span{width:520px;flex:none}.track{flex:1;display:flex;align-items:center;border-left:2px solid #ccc;height:92px;padding-right:90px}.track i{height:46px;border-radius:0 8px 8px 0;flex:none}.track b{font-size:40px;padding-left:18px}.a{background:#257de0}.b{background:#f47230}
.ref{position:absolute;top:0;bottom:0;left:calc(520px + (100% - 610px)*.8);border-left:3px dashed #666}.ref em{position:absolute;bottom:100%;left:-120px;white-space:nowrap;font-style:normal;font-size:28px;color:#666}"""

TTS = r"""
param($list,$voice)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.DataReader,Windows.Storage.Streams,ContentType=WindowsRuntime]
$m=([System.WindowsRuntimeSystemExtensions].GetMethods()|?{$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
function Wait-Op($op,$type){$t=$m.MakeGenericMethod($type).Invoke($null,@($op));$t.Wait();$t.Result}
$s=New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$s.Voice=[Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices|?{$_.DisplayName -like "*$voice*"}|select -First 1
foreach($x in (Get-Content $list -Raw -Encoding UTF8|ConvertFrom-Json)){
$r=Wait-Op ($s.SynthesizeTextToStreamAsync($x.text)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
$in=[System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($r);$o=[IO.File]::Create($x.file);$in.CopyTo($o);$o.Close()}
"""


def main():
    work = Path(sys.argv[1]).resolve()
    work.mkdir(parents=True, exist_ok=True)
    parts = scenes(data())
    beats = [(html, line) for html, said in parts for line in said]

    def draw(k):
        html, line = beats[k]
        page = work / f"{k:02}.html"
        page.write_text(f'<!DOCTYPE html><meta charset="utf-8"><style>{CSS}</style><main>{html}</main><div class="say">{escape(line)}</div>', encoding="utf-8")
        subprocess.run([EDGE, "--headless", "--disable-gpu", "--hide-scrollbars", "--window-size=1920,1080", f"--user-data-dir={work / f'edge{k % 4}'}",
                        f"--screenshot={work / f'{k:02}.png'}", page.as_uri()], check=True, capture_output=True, timeout=60)
    with ThreadPoolExecutor(4) as pool:         # each worker chain keeps its own browser profile
        list(pool.map(lambda w: [draw(k) for k in range(w, len(beats), 4)], range(4)))

    def spoken(x):
        for a, b in SAY.items():
            x = x.replace(a, b)
        return x
    (work / "say.json").write_text(json.dumps([{"text": spoken(x), "file": str(work / f"{k:02}.wav")} for k, (_, x) in enumerate(beats)]), encoding="utf-8")
    (work / "say.ps1").write_text(TTS, encoding="utf-8-sig")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", work / "say.ps1", "-list", work / "say.json", "-voice", VOICE], check=True)

    sound, frames, srt, at = [], [], [], 0
    stamp = lambda s: f"{int(s // 3600):02}:{int(s // 60 % 60):02}:{int(s % 60):02},{int(s * 1000 % 1000):03}"
    for k, (html, line) in enumerate(beats):
        with wave.open(str(work / f"{k:02}.wav")) as w:
            rate, a = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), np.int16)
            assert w.getnchannels() == 1 and w.getsampwidth() == 2
        loud = np.flatnonzero(np.abs(a) > 250)
        a = a[loud[0]:loud[-1] + rate // 20]
        new_scene = k + 1 == len(beats) or beats[k + 1][0] != html
        count = int(np.ceil((len(a) / rate + GAP + (0.6 if new_scene else 0)) * FPS))
        sound.append(np.concatenate([a, np.zeros(count * rate // FPS - len(a), np.int16)]))
        frames.append(count)
        srt.append(f"{k + 1}\n{stamp(at / FPS)} --> {stamp(at / FPS + len(a) / rate)}\n{line}\n")
        at += count
    with wave.open(str(work / "all.wav"), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes(np.concatenate(sound).tobytes())
    run = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                            "-i", work / "all.wav", "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "20", "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "48000",
                            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", OUT / "demo.mp4"], stdin=subprocess.PIPE)
    last = None
    for k, count in enumerate(frames):
        img = cv2.imread(str(work / f"{k:02}.png"))
        assert img.shape == (1080, 1920, 3)
        still = cv2.cvtColor(img, cv2.COLOR_BGR2YUV_I420).tobytes()
        for f in range(count):
            mix = cv2.addWeighted(last, 1 - (f + 1) / FADE, img, (f + 1) / FADE, 0) if last is not None and f < FADE - 1 else None
            run.stdin.write(still if mix is None else cv2.cvtColor(mix, cv2.COLOR_BGR2YUV_I420).tobytes())
        last = img
    run.stdin.close()
    if run.wait():
        raise SystemExit("ffmpeg failed")
    (OUT / "demo.srt").write_text("\n".join(srt), encoding="utf-8", newline="\n")
    text = "\n\n".join(f"**{n}.** " + " ".join(said) for n, (_, said) in enumerate(parts, 1))
    (OUT / "SCRIPT.md").write_text("# Video script\n\nMade by `scripts/make_video.py`. One paragraph per scene.\n\n" + text + "\n", encoding="utf-8", newline="\n")
    print(len(beats), "lines,", round(at / FPS), "seconds,", round((OUT / "demo.mp4").stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
