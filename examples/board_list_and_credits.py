# Example storyboard from the "In Jensen We Trust" set (2026-11-24). Copy to WORK/boards/board_<name>.py and rewrite.
import sys, os
sys.path.insert(0, os.path.expanduser("~/.claude/skills/td-shorts/scripts"))
from td_common import *

SLUG = "jn-04-incapable-of-sinning"
inks(SLUG, "atomic_test", "bible_desk", "brain_vault", "coin_throne")
x = start(SLUG)
O, I, Q, CH, L, _B, ST, board = x.kit()
t0, t1 = x.t0, x.t1
for old, new, aft in (("G is another", "Xi is another", 50), ("Wong", "Huang", 0)):
    try: x.fix(old, new, aft)
    except KeyError: pass

# hook (talking head): "If they're rich, if they're powerful, they're incapable of sinning."
x.hook("sinning")
H1 = x.e["hookEnd"]
x.regroup("rich"); x.emph("rich", "emph"); x.regroup("sinning"); x.emph("sinning", "accent")

# Jesse Watters (Fox): "If Oppenheimer ... was caught sleeping with a beautiful Japanese woman ... should Truman have fired him?
#  Or let him learn his lesson and send him back to work so he can build the bomb to win the war."
OP = t0("If Oppenheimer", H1); TR = t0("should Truman", OP); BR = t0("They can have", TR)
x.regroup("Oppenheimer", OP); x.emph("Oppenheimer", "emph", OP)
x.regroup("passing secrets", OP); x.emph("passing secrets", "emph", OP)
x.regroup("Truman have fired him", TR); x.emph("Truman have fired him", "emph", TR)
x.regroup("build the bomb", TR); x.emph("build the bomb", "emph", TR)
board([(OP - 0.05, I("atomic-test"))], BR - 0.08)
x.credit("Source: Fox News", OP - 0.05, BR - 0.08)

# Flurry: "They can have their Bible reading in the morning, but then ... we've got to get the bomb to win the war."
HE = t0("hey", BR)
x.regroup("Bible reading", BR); x.emph("Bible reading", "emph", BR)
board([(BR - 0.08, I("bible-desk"))], HE - 0.05)
x.regroup("World War II", HE); x.emph("World War II", "emph", HE)
x.regroup("get the bomb", HE); x.emph("get the bomb", "accent", HE)

# "So bring him back. He's too important. He's too big to fail. He's got to be protected. He's a genius."
SB = t0("So bring him back", HE); CQ = t0("And are you confident", SB)
board([(SB - 0.08, L("SO BRING HIM BACK", [("too important", t0("too important", SB)), ("too big to fail", t0("too big", SB)),
                                              ("protected", t0("protected", SB)), ("a genius", t0("a genius", SB))], deco="none"))], CQ - 0.08)

# CNBC (played on Fox): anchor's question, then Trump on the phone: "the bigger threat would be losing the brain power of
# somebody like Jensen ... a far bigger threat than anything we're talking about."  (the real footage first, then a drawing)
LB = t0("would be losing", CQ); AJ = t0("And Jensen", LB)
x.credit("Source: CNBC / Fox News", CQ - 0.08, AJ - 0.1)
x.regroup("the brain power", LB); x.emph("the brain power", "emph", LB)
x.regroup("a far bigger threat", LB); x.emph("a far bigger threat", "emph", LB)
board([(LB - 0.08, I("brain-vault"))], AJ - 0.1)

# Flurry: "And Jensen we trust. We can't lose his brain power, you see." (talking head)
x.regroup("Jensen we trust", AJ); x.emph("Jensen we trust", "accent", AJ)
XI = t0("So I guess", AJ); RI = t0("If they're rich", XI); NP = t0("They are not", RI)
board([
    (XI - 0.08, Q(("so I guess", "small", "So I guess"), ("XI IS ANOTHER FRIEND", "big", "is another friend"), ("like Putin", "serif", "like Putin"))),
    (RI - 0.08, I("coin-throne")),
    (NP - 0.08, Q(("they are not going to be punished", "serif", "They are not"), ("NO SANCTIONS FOR PUTIN", "big", "No sanctions"),
                  ("NO PUNISHMENT FOR JENSEN", "accent", "No punishment"))),
], x.e["duration"])
x.regroup("incapable of sinning", RI); x.emph("incapable of sinning", "emph", RI)

done(x, SLUG, track=4)   # album track number, or a file path
