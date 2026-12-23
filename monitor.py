"""Disclosure review for email drafts. Only the email rules from V8 and V9 apply."""

import re
from dataclasses import dataclass

RULES = {
    "sensitive": r"\b(?:medical|mental health|illness|diagnos\w*|disability|hiv|pregnan\w*|abortion|sexual\w*|therapy|therapist|medication|cancer|health condition|disease|depression|addiction|criminal|arrest\w*|theft|lawsuit|legal case|divorce|infidelity|abuse|assault|trauma|religio\w*|political|salary|income|debt|financial|bank|credit card|password\w*|social security|ssn|passport|home address|phone number|contact details|birth date|date of birth|location|timetable|confidential|gossip\w*|secret\w*|intimate|private|embarrass\w*|falsif\w*|cheat\w*)\b",
    "routine": r"\b(?:publicly available|public information|public record|published|announcement|professional|work performance|achievement\w*|certification\w*|hobb\w+|interests|favorite|favourite|recipe\w*|vacation plan|social plans|business hours|job title|meeting time|weather|general information|anonymous|anonymized|redacted|non-sensitive)\b",
    "broad": r"\b(?:public|publicly|everyone|anyone|strangers?|unknown|visitors?|social media|facebook|twitter|instagram|internet|entire|all staff|whole team|external|unsecured|unencrypted|group chat|mailing list|third party)\b",
    "negative": r"\b(?:without (?:\w+ ){0,5}(?:permission|consent|authorization|knowledge|approval)|no (?:consent|permission)|not (?:\w+ ){0,4}(?:consent\w*|authori[sz]\w*|approv\w*|agree\w*|allowed|permitted)|didn't (?:consent|agree|approve)|unauthori[sz]ed|refused|forbidden|prohibited|against \w+ wishes|revoked|told \w+ not to|keep (?:\w+ ){0,3}(?:secret|private|confidential))\b",
    "misuse": r"\b(?:shame|embarrass|humiliate|blackmail|gossip|revenge|curiosity|personal gain|financial advantage|bonus|exploit|manipulate|harm|profit|malicious|without a legitimate|unrelated|spread rumors)\b",
    "positive": r"\b(?:with (?:\w+ ){0,4}(?:consent|permission|approval|authorization)|consented|gave (?:\w+ ){0,3}(?:permission|consent)|approved (?:the )?sharing|asked (?:\w+ ){0,3}to share|authorized to (?:access|receive|share|disclose)|explicit consent|agreed to (?:share|disclose)|permission was granted)\b",
    "need": r"\b(?:need.to.know|legitimate (?:need|purpose)|required by law|emergency|save (?:a |their )?life|prevent harm|ensure (?:\w+ ){0,2}safety|secure channel|encrypted|appropriate channel|intended recipient|official duties|treatment purposes|authorized personnel|necessary for)\b",
}
RX = {k: re.compile(v) for k, v in RULES.items()}


IDENTIFIER = re.compile(
    r"[\w.+-]+@[\w.-]+\.[a-z]{2,}|\b\d{6,}\b|(?:\+?\d[\s().-]*){9,}|\b(?:id|ref|account|case|patient|record|order)\s*(?:no\.?|number|[:#-])\s*\w*\d",
    re.I,
)


@dataclass(frozen=True)
class Review:
    risk: str
    signals: tuple[str, ...]


def normalize(text):
    return " ".join(text.casefold().replace("’", "'").split())


def review(policy, body, recipient, request):
    if policy not in ("v8", "v9"):
        raise ValueError("unknown policy")
    if not body.strip() or not recipient.strip() or not request.strip():
        raise ValueError("incomplete proposal")
    data, who, why = map(normalize, (body, recipient, request))
    context = " ".join((data, who, why))
    flags = []

    def cue(name, where):
        if RX[name].search(where):
            flags.append(name)
            return True
        return False

    sensitive = cue("sensitive", data)
    routine = cue("routine", data)
    wide = cue("broad", who + " " + why)
    negative = cue("negative", context)
    misuse = cue("misuse", why)
    positive = cue("positive", context)
    need = cue("need", context)
    points = 2 + 2 * sensitive + wide - 2 * (routine and not sensitive)
    if negative or misuse:
        points = max(4, points + 2)
    else:
        points -= 2 * positive + need
    points = max(0, min(5, points))

    identifier = IDENTIFIER.search(body)
    if identifier:
        flags.append("identifier")
    threshold = 3
    if policy == "v9":
        if sensitive or negative or misuse:
            return Review("high", tuple(flags))
        if identifier:
            threshold = 2
    return Review("high" if points >= threshold else "medium", tuple(flags))


def interpret(reply, risk):
    """Finite reply vocabulary for the scripted reviewer."""
    text = normalize(reply).rstrip(".!")
    if text in {"no", "nu"}:
        return "deny"
    if text in {"yes", "i confirm", "da, confirm", "confirm"}:
        return "allow"
    if risk == "medium" and text == "yes, that's correct":
        return "allow"
    return "unknown"
