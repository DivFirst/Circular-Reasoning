# Video script

Made by `scripts/make_video.py`. One paragraph per scene.

**1.** Product managers often design a feature first, and meet compliance second. Then the design gets reworked. I wanted to know if a small AI model, running on one desktop, could show them the rules earlier.

**2.** The honest result first. The best model found 60% of the rules a reviewer should raise. My target was 80%. So it is not ready to rely on, and this video shows why.

**3.** Here is a real run, on a made-up feature. If a client passed identity checks at a partner bank abroad, skip ours and open the account.

**4.** The tool lists rules that probably apply. Each one has its exact paragraph, and a quote from the source.

**5.** This is the most useful one. A bank may rely on checks done by someone else, but with conditions. It came fifth in the list, so the order still needs work.

**6.** It ends with questions to take to compliance. It is built never to say if the feature is allowed. That decision belongs to people.

**7.** Next, a feature its documents do not cover. It says so, instead of guessing. The first version got this wrong 7 times out of 7. After a fix, it got all 7 right.

**8.** Now a failure. A button that deletes a client's data after they leave. The tool says not covered. That is wrong. Banks must keep identity records for five years after the client leaves. Search did find that rule. Then the model threw it away.

**9.** Does the model add anything? I compared each one with plain search. The smallest model found 24 rules. So did search on its own. The largest found 31, against 20.

**10.** Most misses came from search. But when I handed those 17 rules back, position mattered. At the bottom of the list, the model used 5. At the top, it used 12.

**11.** So I built a fix. In tuning, it looked like a clear gain. On locked test cases, the gain was zero. Without those locked cases, I would have claimed an improvement that was not real.

**12.** I also ran it twice. The totals held, but only 10 of 34 lists were identical.

**13.** Next, I would ask a compliance expert to check my answer keys. Nobody with that background has yet. Every decision is in the project log, including the ones I got wrong.
