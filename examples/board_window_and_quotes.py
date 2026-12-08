# Example storyboard from the "In Jensen We Trust" set (2026-11-24). Copy to WORK/boards/board_<name>.py and rewrite.
import sys, os
sys.path.insert(0, os.path.expanduser("~/.claude/skills/td-shorts/scripts"))
from td_common import *

SLUG = "jn-01-in-jensen-we-trust"
inks(SLUG, "boss_tyrant", "stock_cheer", "chip_idol", "idol_statue")
x = start(SLUG)
O, I, Q, CH, L, _B, ST, board = x.kit()
t0, t1 = x.t0, x.t1

# whisper missed Huang's "Thank you all for the second chance." and stretched "I'm" over the applause (Parakeet times)
x.find("I'm", 18)[0][2]["start"] = 24.69
x.insert_words([("Thank", 22.61, 22.93), ("you", 22.93, 23.01), ("all", 23.17, 23.33), ("for", 23.41, 23.57), ("the", 23.57, 23.65),
                ("second", 23.65, 23.89), ("chance.", 24.05, 24.69)], [3, 4])
# shorten the silent applause before it (keeps 1.5 s of the welcome)
x.cut_out(19.6, 22.2)
for w in ("Wong",):
    try: x.fix(w, "Huang")
    except KeyError: pass

# hook (talking head): "We don't need God. We just need Jensen. And Jensen we trust."
x.hook("Jensen we trust")
H1 = x.e["hookEnd"]
x.regroup("God"); x.emph("God", "emph"); x.regroup("Jensen"); x.emph("Jensen", "accent")

# Jesse Watters (Fox): "All those stories ... the boss from hell ... tear off their arms ... who cares if you've been dismembered?"
W0 = t0("All those stories", H1); WG = t0("Watch how", W0); AS = t0("As long as", WG)
x.regroup("boss from hell", W0); x.emph("boss from hell", "emph", W0)
x.regroup("dismembered", W0); x.emph("dismembered", "emph", W0)
board([(W0 - 0.05, I("boss-tyrant"))], t1("greeted him", WG) + 0.1)
# then the real footage: Nvidia staff greeting Huang ("Thank you all for the second chance ...")
x.credit("Source: Fox News", W0 - 0.05, AS - 0.05)
footage_window(x, SLUG, t1("greeted him", WG) + 0.1, AS - 0.05)
x.regroup("second chance", WG); x.emph("second chance", "accent", WG)

# Flurry (boxed): "As long as the stocks are up ... who cares what he does? Who cares how he lives? ..."
WC = t0("who cares what he does", AS); BK = t0("We're back", WC); DP = t0("The whole country", BK); JB = t0("Jensen is back", DP)
x.regroup("stocks are up", AS); x.emph("stocks are up", "emph", AS)
x.regroup("dependent upon this man", DP); x.emph("dependent upon this man", "emph", DP)
x.regroup("booming", DP); x.emph("booming", "emph", DP)
board([
    (AS - 0.08, I("stock-cheer")),
    (WC - 0.08, Q(("who cares what he does?", "serif", "who cares what he does"), ("WHO CARES HOW HE LIVES?", "big", "Who cares how"),
                  ("what he does to his employees?", "serif", "Who cares what he does to"))),
    (DP - 0.08, I("chip-idol")),
], JB - 0.05)

# "Jensen Huang made his return after 11 days." (talking head) -> "We need him. We need people like him."
RT = t0("made his return", JB); D11 = t0("11 days", RT); NH = t0("We need him", D11); DN = t0("We don't need God", NH)
x.regroup("Jensen is back", JB); x.emph("Jensen is back", "accent", JB)
x.regroup("We need him", NH); x.emph("We need him", "emph", NH)
CD = t0("Character does not", DN); ZI = t0("People have zero", CD); TM = t0("that's all that matters", ZI)
board([
    (D11 - 0.1, ST("made his return after", "11 DAYS")),
], NH - 0.1)
board([
    (NH - 0.08, I("idol-statue")),
    (DN - 0.08, Q(("we don't need God", "serif", "We don't need God"), ("WE JUST NEED JENSEN", "big", "We just need"),
                  ("IN JENSEN WE TRUST", "accent", "and Jensen we trust"))),
], CD - 0.1)

# landing: "Character does not matter a bit. People have zero interest in your character. If you've got a little bit of
# competence for the job, that's all that matters."
x.regroup("does not matter", CD); x.emph("does not matter", "accent", CD)
board([
    (ZI - 0.08, Q(("people have", "small", "People have"), ("ZERO INTEREST", "big", "zero interest"), ("in your character", "serif", "your character"),
                  ("A LITTLE BIT OF COMPETENCE", "accent", "a little bit"))),
], TM - 0.1)
x.regroup("all that matters", TM); x.emph("all that matters", "accent", TM)

done(x, SLUG, track=4)   # album track number, or a file path
