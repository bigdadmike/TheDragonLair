"""RADFALL cards: our own words on the card, the engine's words underneath (Gandor, card file v0.4.4).

to_print(line)   what the card says      "put 2 Goat survivor tokens, each with 2 strike and 2 guard, into play"
to_reader(text)  what the parser reads   "put 2 2/2 Goat survivor tokens into play"
In cards.py, load_cards():  c["text"] = braced(own_words.to_reader(c["print"]))
"""
import re

FIXED = [("Rigs you control have Crew 1 less (minimum 1).", "Rigs you control need 1 less Muscle (minimum 1)."),
         ("Whenever this attacks, Crew a Rig you control without spending another survivor.", "Whenever this attacks, it can work one of your Rigs alone."),
         ("Use: Target Rig becomes a survivor until end of turn without being crewed.", "Use: Until the turn ends, target Rig fights as a survivor, and nobody has to work it."),
         ("Spend it only on Rigs or Crew.", "Spend it only on Rigs."),
         ("Your opponents' Rigs have Crew 1 more.", "Your opponents' Rigs need 1 more Muscle."),
         ("Can't be blocked by survivors with Power 3 or more.", "Can't be blocked by survivors with 3 strike or more."),
         ("each survivor with Power 2 or less your opponents control", "each survivor with 2 strike or less your opponents control"),
         ("target survivor with Power 2 or less until", "target survivor with 2 strike or less until"),
         ("target survivor with Power 1 or less until", "target survivor with 1 strike or less until"),
         ("Rads equal to its Power.", "Rads equal to its strike."),
         # nothing in the wasteland is a spell (Shakespeare, 12-22): a card is cast, a Site is played
         ("spells your opponents cast cost 1 more", "cards your opponents cast cost 1 more"),
         ("on target spell.", "on target card as it is cast."),
         ("the first spell each opponent casts", "the first card each opponent casts"),
         ("Whenever an opponent casts a spell,", "Whenever an opponent casts a card,"),
         ("on every spell this turn.", "on every card they cast this turn."),
         ("can't cast spells with cost", "can't cast cards with cost")]
NAME = r"([A-Z][A-Za-z' -]+?)"
R_ONE = re.compile(r"\b([Pp])ut a (\d+)/(\d+) " + NAME + r" survivor token(?: with ([A-Z][a-z]+(?: \d+)?))? into play\.")
R_MANY = re.compile(r"\b([Pp])ut (\d+) (\d+)/(\d+) " + NAME + r" survivor tokens(?: with ([A-Z][a-z]+(?: \d+)?))? into play\.")
R_RIG = re.compile(r"\b([Pp])ut a (\d+)/(\d+) Rig token " + NAME + r" with Crew (\d+) into play\.")
P_ONE = re.compile(r"\b([Pp])ut a " + NAME + r" survivor token with (\d+) strike(?: and (\d+) guard|, (\d+) guard and ([A-Z][a-z]+(?: \d+)?)) into play\.")
P_MANY = re.compile(r"\b([Pp])ut (\d+) " + NAME + r" survivor tokens, each with (\d+) strike(?: and (\d+) guard|, (\d+) guard and ([A-Z][a-z]+(?: \d+)?)), into play\.")
P_RIG = re.compile(r"\b([Pp])ut a " + NAME + r" Rig token with (\d+) strike, (\d+) guard and Muscle (\d+) into play\.")
stats = lambda s, g, k: "%s strike, %s guard and %s" % (s, g, k) if k else "%s strike and %s guard" % (s, g)


def to_print(t):
    for a, b in FIXED:
        t = t.replace(a, b)
    t = t.replace("Until end of turn", "Until the turn ends").replace("until end of turn", "until the turn ends")
    t = R_RIG.sub(lambda m: "%sut a %s Rig token with %s strike, %s guard and Muscle %s into play." % (m[1], m[4], m[2], m[3], m[5]), t)
    t = R_ONE.sub(lambda m: "%sut a %s survivor token with %s into play." % (m[1], m[4], stats(m[2], m[3], m[5])), t)
    t = R_MANY.sub(lambda m: "%sut %s %s survivor tokens, each with %s, into play." % (m[1], m[2], m[5], stats(m[3], m[4], m[6])), t)
    return re.sub(r"(?m)^Crew (\d+)$", r"Muscle \1", t)


def to_reader(t):
    for a, b in FIXED:
        t = t.replace(b, a)
    t = t.replace("Until the turn ends", "Until end of turn").replace("until the turn ends", "until end of turn")
    w = lambda k: " with " + k if k else ""
    t = P_RIG.sub(lambda m: "%sut a %s/%s Rig token %s with Crew %s into play." % (m[1], m[3], m[4], m[2], m[5]), t)
    t = P_ONE.sub(lambda m: "%sut a %s/%s %s survivor token%s into play." % (m[1], m[3], m[4] or m[5], m[2], w(m[6])), t)
    t = P_MANY.sub(lambda m: "%sut %s %s/%s %s survivor tokens%s into play." % (m[1], m[2], m[4], m[5] or m[6], m[3], w(m[7])), t)
    return re.sub(r"(?m)^Muscle (\d+)$", r"Crew \1", t)
