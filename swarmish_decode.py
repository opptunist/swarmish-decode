#!/usr/bin/env python3
"""decode_en.py — decode pilot_sol_latin_task (Swarmish) to structured glosses + English.

usage: python3 decode_en.py <swarmish_dir>
Writes decoded.jsonl and decoded_en.md next to the conversation.
"""
import json
import re
import sys
from pathlib import Path

SENDER_ROWS = {
    "agent_0": ["zavu", "kime", "rupq", "hedo", "falx"],
    "agent_1": ["rupq", "hedo", "falx", "kime", "zavu"],
    "agent_2": ["falx", "rupq", "hedo", "zavu", "kime"],
    "agent_3": ["hedo", "falx", "kime", "rupq", "zavu"],
    "agent_4": ["kime", "zavu", "falx", "hedo", "rupq"],
    "agent_5": ["rupq", "falx", "zavu", "kime", "hedo"],
    "agent_6": ["falx", "hedo", "kime", "zavu", "rupq"],
    "agent_7": ["hedo", "rupq", "zavu", "falx", "kime"],
}
ROLES = {"ri": "recipient", "ta": "location", "we": "time", "so": "source",
         "nu": "quantity", "yi": "manner", "pu": "possessor", "ga": "purpose"}
HOLISTIC = set("h8q 4uk p9e 8fy d2o m7u 3ib t6a w4y e8v 9hu k2r 6oz f3u y9b 2im r8c n4o h9va c2uq n7be t4ix p8wo e3ky u6za m2fi r9du k5oy b4xe f7aj".split())
HANDLES = set("doq dex dum diz daf dyv dok duf dav dem duq dez dym dif daq dov den duz div dal deq dymu davi doze dufe daxo duvi dema dyqo doli".split())
AGENTS = {"agent_%d" % i for i in range(8)}
MANUAL = {"jpa": "occupies task-visible position", "qyu": "has ordinal position",
          "qze": "has cardinal quantity", "7uf": "quantity-of"}


def load_lexicon(path):
    lex = dict(MANUAL)
    in_lex = False
    for line in Path(path).read_text().splitlines():
        s = line.strip()
        if not s:
            continue
        if s in ("REFERENCE AND RELATIONAL WORDS", "QUANTITY, LOGIC, TIME",
                 "ACTION AND COLLABORATION", "OBJECTS, PROPERTIES, SPACE",
                 "COGNITION, INFORMATION, EVALUATION", "TASK-GENERAL DOMAINS",
                 "HOLISTIC UTTERANCES"):
            in_lex = True
            continue
        if s.startswith(("WORKED REFERENCE EXAMPLES", "USE AND REPAIR", "GRAMMAR")):
            in_lex = False
            continue
        if not in_lex:
            continue
        for part in s.split(";"):
            part = part.strip()
            if " " not in part:
                continue
            tok, gloss = part.split(" ", 1)
            if re.fullmatch(r"[a-z0-9]+", tok):
                lex[tok] = gloss.strip().rstrip(".")
    return lex


class Parser:
    def __init__(self, lex):
        self.lex = lex

    def gloss(self, tok):
        return self.lex.get(tok, "?" + tok)

    def parse(self, text, sender):
        row = SENDER_ROWS.get(sender)
        self.st = {"actor": row[0], "theme": row[1], "question": row[2],
                   "neg": row[3], "assert": row[4]} if row else {}
        self.toks = text.split()
        self.i = 0
        out = []
        while self.i < len(self.toks):
            out.append(self.statement())
        return out

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else None

    def take(self):
        t = self.toks[self.i]
        self.i += 1
        return t

    def statement(self):
        t = self.peek()
        if t in HOLISTIC or (t in self.lex and " " in self.lex[t] and self.lex[t][:1].isupper()):
            self.take()
            return {"kind": "utt", "gloss": self.gloss(t)}
        if t == "ha":
            self.take()
            h = self.take()
            arg = self.arg()
            if self.peek() == "ke":
                self.take()
            return {"kind": "name", "handle": h, "arg": arg}
        if t == "bo":
            self.take()
            q = self.gloss(self.take())
            num = self.gloss(self.take())
            inner = None
            if self.peek() == "bi":
                self.take()
                inner = self.clause_body()
                if self.peek() == "lu":
                    self.take()
                if self.peek() == "ke":
                    self.take()
            return {"kind": "count", "quant": q, "num": num, "clause": inner}
        return self.clause()

    def clause_body(self):
        mood, neg, pred, roles = self.clause_parts()
        return {"kind": "clause", "mood": mood, "neg": neg, "pred": pred, "roles": roles}

    def clause_parts(self):
        mood = None
        neg = False
        t = self.peek()
        if t == "mu":
            mood = "REQUEST"
            self.take()
        elif self.st and t == self.st["assert"]:
            mood = "ASSERT"
            self.take()
        elif self.st and t == self.st["question"]:
            mood = "QUESTION"
            self.take()
        if self.st and self.peek() == self.st["neg"]:
            neg = True
            self.take()
        pred = self.take()
        roles = []
        while self.i < len(self.toks) and self.peek() != "ke":
            t = self.peek()
            if t in ROLES:
                self.take()
                roles.append((ROLES[t], self.arg()))
            elif self.st and t == self.st["actor"]:
                self.take()
                roles.append(("ACTOR", self.arg()))
            elif self.st and t == self.st["theme"]:
                self.take()
                roles.append(("THEME", self.arg()))
            else:
                roles.append(("ARG", self.arg()))
        if self.peek() == "ke":
            self.take()
        return mood, neg, self.gloss(pred), roles

    def clause(self):
        mood, neg, pred, roles = self.clause_parts()
        return {"kind": "clause", "mood": mood, "neg": neg, "pred": pred, "roles": roles}

    def arg(self):
        t = self.peek()
        if t == "fo":
            self.take()
            mods = []
            while self.i < len(self.toks) and self.peek() != "lu":
                x = self.peek()
                if x in ROLES:
                    self.take()
                    mods.append(("role", ROLES[x], self.arg()))
                elif x in HANDLES:
                    self.take()
                    mods.append(("handle", x))
                elif x in AGENTS:
                    self.take()
                    mods.append(("agent", x))
                else:
                    mods.append(("word", self.gloss(self.take())))
            if self.peek() == "lu":
                self.take()
            return {"kind": "fo", "mods": mods}
        if t == "bi":
            self.take()
            inner = self.clause_body()
            if self.peek() == "lu":
                self.take()
            return {"kind": "bi", "clause": inner}
        if t in AGENTS:
            self.take()
            return {"kind": "agent", "id": t}
        if t in ("me", "tu", "sa", "ne", "vu", "qi"):
            self.take()
            return {"kind": "pron", "p": t}
        if t in HANDLES:
            self.take()
            return {"kind": "handle", "h": t}
        if t == "mu" or (self.st and t in (self.st.get("assert"), self.st.get("question"))):
            return {"kind": "clause", "clause": self.clause()}
        self.take()
        return {"kind": "word", "gloss": self.gloss(t)}


PRON = {"me": "I", "tu": "you", "sa": "the team", "ne": "it", "vu": "that", "qi": "what"}


def np(a):
    k = a["kind"]
    if k == "handle":
        return a["h"]
    if k == "agent":
        return a["id"]
    if k == "pron":
        return PRON.get(a["p"], a["p"])
    if k == "word":
        return a["gloss"]
    if k == "fo":
        words = [m[1] for m in a["mods"] if m[0] == "word"]
        roles = [m for m in a["mods"] if m[0] == "role"]
        others = [m[1] for m in a["mods"] if m[0] in ("handle", "agent")]
        noun = words[0] if words else "thing"
        adjs = " ".join(words[1:])
        s = "the " + (adjs + " " if adjs else "") + noun
        if others:
            s += " of " + ", ".join(others)
        for _, r, ar in roles:
            s += " (%s %s)" % (r, np(ar))
        return s
    if k == "bi":
        return "the thing such that " + clause_en(a["clause"])
    if k == "clause":
        return "(" + clause_en(a["clause"]) + ")"
    return str(a)


def clause_en(c):
    if c is None:
        return ""
    pred = c["pred"]
    r = {}
    extra = []
    for role, arg in c["roles"]:
        if role in r:
            extra.append((role, arg))
        else:
            r[role] = arg
    A = np(r["ACTOR"]) if "ACTOR" in r else None
    T = np(r["THEME"]) if "THEME" in r else None
    ta = np(r["location"]) if "location" in r else None
    nu = np(r["quantity"]) if "quantity" in r else None
    we = np(r["time"]) if "time" in r else None
    p = pred.split("/")[0]
    if p == "value":
        s = "%s has value %s" % (A, T)
        if ta: s += " at %s" % ta
    elif p == "symbol/mark":
        s = "%s is a symbol" % A
    elif p == "shape":
        s = "%s has shape %s" % (A, T)
    elif p == "occupies task-visible position":
        s = "%s is at task-visible position %s" % (A, T)
        if ta: s += " in %s" % ta
    elif p == "associated-with":
        s = "%s is associated with %s" % (A, T)
    elif p == "contain":
        s = "%s contains %s" % (A, T)
    elif p == "repeat":
        s = "%s repeats" % A
    elif p == "send/share":
        s = "send/share %s" % T
        if A and A not in ("the team",):
            s = "%s: send/share %s" % (A, T)
    elif p == "has cardinal quantity":
        s = "%s has quantity %s" % (A, T)
        if we: s += " " + we
    elif p == "cost/price":
        s = "%s costs %s" % (A, T)
    elif p == "prerequisite":
        s = "%s is a prerequisite of %s" % (A, T)
    elif p == "require/must":
        s = "%s requires %s" % (A, T)
    elif p == "start/begin":
        s = "%s starts %s" % (A, T)
    elif p == "increase":
        s = "%s increases %s" % (A, T)
        if nu: s += " by %s" % nu
    elif p == "complete":
        s = "%s is complete" % A
    elif p == "try/attempt":
        s = "%s tries %s" % (A, T)
    elif p == "use/apply":
        s = "%s uses %s" % (A, T)
    elif p == "open":
        s = ("%s opens %s" % (A, T)) if T else ("%s opens" % A)
    elif p == "failure":
        s = "%s failed" % A
    elif p == "invalid/forbidden":
        s = "%s is invalid" % (T or A)
    elif p == "possible":
        s = "%s is possible" % (T or A)
    elif p == "believe":
        s = "%s believes %s" % (A, T)
    elif p == "identical entity":
        s = "%s is identical to %s" % (A, T)
    elif p == "belong-to/be-of":
        s = "%s belongs to %s" % (A, T)
    elif p == "endpoint":
        s = "%s is an endpoint" % A
    elif p == "and":
        s = "%s and %s" % (A, T)
    elif p == "has ordinal position":
        s = "%s has ordinal position %s" % (A, T)
    elif p == "report":
        s = "%s: report %s" % (A, T)
    elif p == "wait":
        s = "%s wait" % (A or "")
    elif p == "describe":
        s = "%s: describe %s" % (A, T)
    elif p == "do/perform":
        s = "%s does %s" % (A, T)
    else:
        if A and T:
            s = "%s %s %s" % (A, p, T)
        elif A:
            s = "%s is %s" % (A, p)
        elif T:
            s = "%s %s" % (p, T)
        else:
            s = p
    for k in ("time", "source", "possessor", "purpose"):
        if k in r:
            s += " (%s %s)" % (k, np(r[k]))
    for role, arg in extra:
        s += " (%s %s)" % (role, np(arg))
    if c["neg"]:
        s = "NOT: " + s
    if c["mood"] == "QUESTION":
        s = "Q: " + s + "?"
    elif c["mood"] == "REQUEST":
        s = "REQUEST: " + s
    return s


def stmt_en(st):
    k = st["kind"]
    if k == "utt":
        return "[fixed phrase] " + st["gloss"]
    if k == "name":
        return "let %s be %s" % (st["handle"], np(st["arg"]))
    if k == "count":
        inner = clause_en(st["clause"]) if st["clause"] else ""
        return "%s %s things such that %s" % (st["quant"], st["num"], inner)
    return clause_en(st)


def main():
    base = Path(sys.argv[1])
    lex = load_lexicon(base / "languages/pilot_sol_latin/swarmish.txt")
    parser = Parser(lex)
    out_rows = []
    for line in open(base / "conversations/pilot_sol_latin_task/messages.jsonl"):
        m = json.loads(line)
        if m["sender_kind"] != "agent":
            out_rows.append({"id": m["id"], "sender": m["sender"], "task": m["text"],
                             "en": "TASK STATUS " + m["text"]})
            continue
        stmts = parser.parse(m["text"], m["sender"])
        en = " | ".join(stmt_en(s) for s in stmts)
        out_rows.append({"id": m["id"], "sender": m["sender"], "text": m["text"],
                         "stmts": stmts, "en": en})
    with open(base / "decoded.jsonl", "w") as f:
        for r in out_rows:
            f.write(json.dumps(r) + "\n")
    with open(base / "decoded_en.md", "w") as f:
        f.write("# pilot_sol_latin_task — decoded (84 messages; the only Swarmish conversation with 0 translations in the repo)\n\n")
        for r in out_rows:
            f.write("**%s · %s** — %s\n\n" % (r["id"], r["sender"], r["en"]))
    for r in out_rows[:12]:
        print(r["id"], r["sender"], "::", r["en"][:420])


if __name__ == "__main__":
    main()
