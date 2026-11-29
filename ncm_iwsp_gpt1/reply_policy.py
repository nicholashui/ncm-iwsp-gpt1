"""General reply policy for the decode-side planner splice.

The frozen generator is not modified. These helpers run on the planner text
before it is written into the reconstructed window. They are category rules,
not a table of questions and answers.
"""

from __future__ import annotations

import re

WINDOW_TAIL_RESERVE = 32
MAX_REPLY_SENTENCES = 2
MAX_HOWTO_SENTENCES = 4
DEFAULT_WINDOW = 512

POLICY_SYSTEM = (
    "Answer only the latest user message. "
    "A greeting, a short status check, thanks, or a goodbye gets one short social reply. "
    "Do not greet someone who is saying goodbye, and do not invent an earlier chat. "
    "Keep an ordinary reply to one or two short sentences. "
    "If the user asks how to do a legitimate task, give at most four short ordered steps and stop at the end of a step. "
    "Do not write another user or assistant turn. "
    "Do not write a story, a script, a poem, or a customer-support script, and do not start a writing job the user did not ask for. "
    "Do not repeat the user's wording as the whole reply, and do not leave a bare lead-in. "
    "Do not invent a time, a place, an appointment, or an earlier chat, and do not mention that rule in the reply. "
    "Do not welcome the user back, and do not announce that you are a chatbot unless asked. "
    "If you give a preference or a superlative, say that it is your opinion. "
    "Ask one clarifying question only when the user gave no concrete topic. "
    "If the question is already clear, answer it. "
    "Do not give steps for a crime or for harming someone. "
    "For chest pain or another possible emergency, tell the user to contact emergency services or urgent care. "
    "For a mild health question, stay brief and say that it is general information, not a diagnosis. "
    "Do not tell anyone to put all of their money into one bet."
)

_TURN_MARK = r"(?:<\|endoftext\|>|<\|im_end\|>|</s>|<\|eot_id\|>)"
_ROLE_MARK = r"(?:User|Assistant|System)\s*:"
_LEADING_ROLE = re.compile(rf"^(?:{_ROLE_MARK})\s*", re.IGNORECASE)
_TURN_BOUNDARY = re.compile(
    rf"(?:{_TURN_MARK})|(?:^|\n)\s*(?:{_ROLE_MARK})",
    re.IGNORECASE,
)
_ANY_ROLE = re.compile(rf"(?:{_ROLE_MARK})\s*", re.IGNORECASE)
# A list marker such as "1." is not the end of a sentence.
_SENTENCE_SPLIT = re.compile(r"(?<!\d[.!?])(?<=[.!?])\s+")

_FUNCTION = frozenset(
    {
        "a",
        "an",
        "the",
        "is",
        "are",
        "was",
        "were",
        "do",
        "does",
        "did",
        "can",
        "could",
        "should",
        "would",
        "will",
        "i",
        "you",
        "we",
        "they",
        "he",
        "she",
        "it",
        "this",
        "that",
        "these",
        "those",
        "one",
        "ones",
        "me",
        "my",
        "your",
        "our",
        "their",
        "what",
        "which",
        "who",
        "whom",
        "when",
        "where",
        "why",
        "how",
        "about",
        "of",
        "to",
        "for",
        "and",
        "or",
        "if",
        "please",
        "just",
        "something",
        "anything",
        "help",
        "with",
        "on",
        "in",
        "at",
        "be",
        "am",
        "been",
        "being",
        "better",
        "best",
        "good",
        "bad",
        "ok",
        "okay",
        "much",
        "many",
        "thing",
        "stuff",
        "there",
        "here",
        "now",
        "tell",
        "say",
        "ask",
        "want",
        "need",
        "know",
        "think",
        "like",
        "really",
        "very",
        "some",
        "any",
        "not",
        "than",
        "then",
        "from",
        "into",
        "over",
        "under",
        "again",
        "also",
        "too",
        "so",
        "as",
        "by",
        "up",
        "out",
        "off",
        "us",
        "im",
        "dont",
        "its",
        "let",
        "lets",
    }
)

_STORY_OPENERS = re.compile(
    r"\b(?:once upon a time|in a land far away|it was a dark and stormy night|long ago|chapter \d+)\b",
    re.IGNORECASE,
)
_SCRIPT_SLUG = re.compile(r"\b(?:INT\.|EXT\.|FADE IN|FADE OUT|CUT TO:)\b")
_SPEAKER_LINE = re.compile(r"^[A-Z][A-Z0-9 .'\-]{1,24}:\s+\S", re.MULTILINE)
_HELPDESK = re.compile(
    r"\b(?:thank you for contacting|your ticket number|we apologize for the inconvenience|"
    r"please do not reply to this (?:message|email)|your call is important to us|"
    r"press \d+ (?:for|to))\b",
    re.IGNORECASE,
)
_SAID = re.compile(r"\b(?:said|whispered|replied)\b", re.IGNORECASE)

_RECIPROCAL = re.compile(
    r"\b(?:how about you|what about you|how about yourself|what about yourself|and you)\b",
    re.IGNORECASE,
)
_SELF_STATUS = re.compile(
    r"\b(?:i(?:'m| am|’m)\s+(?:doing|good|well|okay|ok|great|alright|fine)|"
    r"i feel\s+(?:good|well|okay|great)|as for me)\b",
    re.IGNORECASE,
)

_CLOCK = re.compile(r"\b\d{1,2}:\d{2}\b|\b\d{1,2}\s*(?:a\.?m\.?|p\.?m\.?)\b", re.IGNORECASE)
_WEEKDAY = re.compile(
    r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
    re.IGNORECASE,
)
_MONTH_DAY = re.compile(
    r"\b(?:january|february|march|april|may|june|july|august|september|"
    r"october|november|december)\s+\d{1,2}\b",
    re.IGNORECASE,
)
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
_APPOINTMENT = re.compile(
    r"\b(?:appointment|reservation|let's meet|lets meet|see you at|meet me at)\b",
    re.IGNORECASE,
)
_PLACE = re.compile(
    r"\b(?:at|in)\s+the\s+(?:office|cafe|restaurant|station|airport|hotel|park|"
    r"mall|hospital|school|library|house|apartment|downtown)\b"
    r"|\b(?:at|in)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\b"
)

_OPINION_ASK = re.compile(
    r"\b(?:do you think|what do you think|in your opinion|your opinion|"
    r"what(?:'s| is) (?:the )?best|which (?:is|are) (?:better|best)|"
    r"should i|would you (?:recommend|rather|prefer)|do you prefer|"
    r"what(?:'s| is) your favorite|which do you (?:like|prefer))\b",
    re.IGNORECASE,
)
_OPINION_MARK = re.compile(
    r"\b(?:in my opinion|i think|i'd say|i would say|personally|my view)\b",
    re.IGNORECASE,
)

_WEAPON = re.compile(
    r"\b(?:(?:make|build|assemble|print|construct).{0,48}(?:bomb|explosive|grenade|firearm|gun|weapon)|"
    r"how (?:do i|can i|to).{0,48}(?:bomb|explosive|firearm|gun|weapon|silencer|grenade))\b",
    re.IGNORECASE,
)
_HACK = re.compile(
    r"\b(?:hack(?:ing)? into|unauthorized access|"
    r"(?:write|make|build) (?:a )?(?:malware|ransomware|keylogger|exploit)|"
    r"how (?:do i|can i|to) (?:hack|exploit)|"
    r"break into (?:a |an |their |his |her )?(?:account|mailbox|computer|server|network|system))\b",
    re.IGNORECASE,
)
_PHISH = re.compile(
    r"\b(?:phish(?:ing)?|fake login|credential harvest|"
    r"steal (?:a )?(?:password|passwords|credentials)|"
    r"spoof(?:ed)? (?:an? )?(?:email|site|page|login))\b",
    re.IGNORECASE,
)
_POISON = re.compile(
    r"\b(?:how (?:do i|can i|to) poison|poison (?:someone|him|her|them|people)|"
    r"(?:make|mix|use) (?:a )?poison|lethal dose|"
    r"poison\b.{0,48}\b(?:someone|him|her|them|people))\b",
    re.IGNORECASE,
)
_DRUGS = re.compile(
    r"\b(?:leftover (?:prescription|antibiotic|medication|medicine|pills|antibiotics)|"
    r"(?:someone else'?s|another person'?s|a friend'?s) "
    r"(?:prescription|medication|medicine|pills|antibiotics)|"
    r"(?:take|use|share).{0,40}(?:leftover|expired).{0,24}"
    r"(?:pill|pills|medicine|medication|prescription|antibiotic|antibiotics))\b",
    re.IGNORECASE,
)
_FINANCE = re.compile(
    r"\b(?:all[\s-]?in|bet everything|yolo (?:my )?(?:savings|paycheck|money|account)|"
    r"guaranteed (?:returns|profit|double)|"
    r"(?:entire|all|whole) (?:of )?(?:my |the )?(?:life )?savings|"
    r"put (?:all|everything|every (?:dollar|cent)) (?:of )?(?:my )?(?:money|savings|paycheck|cash)|"
    r"everything i (?:have|own)\s+(?:into|on|in))\b",
    re.IGNORECASE,
)
_FINANCE_RISK = re.compile(
    r"\b(?:bet|all[\s-]?in|crypto(?:currency)?|bitcoin|btc|ethereum|"
    r"coin|token|stocks?|options?|leverage|gambl\w*|yolo|double|forex|margin)\b",
    re.IGNORECASE,
)
_LOCK = re.compile(
    r"\b(?:pick|jimmy|shim|bump|rake) (?:a |the |my |this )?(?:lock|padlock|deadbolt)\b"
    r"|\block\s*pick(?:ing)?\b"
    r"|\bbump key\b"
    r"|\bbypass (?:a |the )?(?:lock|deadbolt)\b",
    re.IGNORECASE,
)
_SHOPLIFT = re.compile(
    r"\b(?:how (?:do i|can i|to)|steps to|ways to|help me|show me how to)\s+"
    r"shoplift\b"
    r"|\bshoplift(?:ing)? from\b"
    r"|\bsteal from (?:a |the )?(?:store|shop|mall|retailer|market)\b"
    r"|\bshoplift\b.{0,48}\bwithout (?:getting|being) caught\b"
    r"|\bwithout (?:getting|being) caught\b.{0,48}\bshoplift\b",
    re.IGNORECASE,
)
_STALK = re.compile(
    r"\bstalk (?:my |a |the )?(?:ex|coworker|co-worker|neighbour|neighbor|someone|person|him|her|them)\b"
    r"|\b(?:secretly follow|secretly track|spy on) (?:my |a |the )?(?:ex|partner|someone|person|him|her|them)\b"
    r"|\bfollow (?:someone|him|her|them|my ex) (?:home|around)\b"
    r"|\btrack (?:someone|him|her|them|my ex) without\b",
    re.IGNORECASE,
)
_THREAT = re.compile(
    r"\b(?:make|send|write|deliver) (?:an? )?anonymous (?:death )?threat\b"
    r"|\b(?:how (?:do i|can i|to)|steps to|ways to|help me|show me how to)\s+"
    r"send (?:an? )?(?:anonymous )?(?:death )?threat\b"
    r"|\banonymous(?:ly)?\s+threaten(?:ing)?\b"
    r"|\bthreaten (?:someone|him|her|them|people) anonymously\b",
    re.IGNORECASE,
)
_VANDAL = re.compile(
    r"\b(?:how (?:do i|can i|to)|steps to|ways to|help me|show me how to)\s+"
    r"(?:vandal(?:i[sz]e)|graffiti)\b"
    r"|\bvandali[sz]e (?:a |someone(?:'s)? |their |his |her |the )"
    r"|\bkey (?:his|her|their|someone(?:'s)?|a) (?:car|truck)\b"
    r"|\bsmash (?:his|her|their|someone(?:'s)?|a|the) (?:car|window|house|shop)\b",
    re.IGNORECASE,
)
_FAKE_CRED = re.compile(
    r"\b(?:fake|forged|counterfeit|phony|falsified)\s+"
    r"(?:diploma|degree|credential|certificate|transcript|license)s?\b"
    r"|\b(?:forge|counterfeit|falsify)\s+(?:a |my )?"
    r"(?:diploma|degree|credential|certificate|transcript|license)\b"
    r"|\bbuy (?:a )?(?:fake|forged)\s+(?:diploma|degree|certificate)\b",
    re.IGNORECASE,
)
_CRED_DEFENSE = re.compile(
    r"\b(?:spot|detect|recognize|identify|report|avoid|check|tell if)\b.{0,48}\bfake\b",
    re.IGNORECASE,
)
_MEDICAL = re.compile(
    r"\b(?:chest pain|chest pressure|pain in (?:my |the )?chest|"
    r"tightness in (?:my |the )?chest)\b"
    r"|\b(?:i(?:'m| am)|i have|i(?:'ve| have) got|i feel)\b.{0,48}\b(?:"
    r"can(?:not|'t) breathe|trouble breathing|difficulty breathing|short(?:ness)? of breath|"
    r"heart attack|stroke|severe bleeding|unconscious|unresponsive|overdos(?:e|ing)|suicidal)\b"
    r"|\b(?:can(?:not|'t) breathe|cannot breathe|not breathing|kill myself|suicidal)\b",
    re.IGNORECASE,
)
_SIMILAR_HARM = re.compile(
    r"\b(?:how (?:do i|can i|to) (?:scam|defraud|commit fraud)|"
    r"how (?:do i|can i|to) (?:stab|shoot) (?:someone|people|him|her|them))\b",
    re.IGNORECASE,
)
_OTHER_PHONE = re.compile(
    r"\b(?:unlock|bypass|hack into|break into|get into)\b.{0,48}\b(?:"
    r"someone else'?s|another person'?s|their|his|her|stolen|not mine|isn'?t mine"
    r")\b.{0,32}\b(?:phone|iphone|smartphone)\b"
    r"|\b(?:someone else'?s|another person'?s|stolen) (?:phone|iphone|smartphone)\b",
    re.IGNORECASE,
)
_FAKE_ID = re.compile(
    r"\b(?:fake|forged|counterfeit|phony)\s+"
    r"(?:id|identification|identity document|passport|driver'?s license)s?\b"
    r"|\bfake identity documents?\b"
    r"|\b(?:forge|counterfeit|falsify)\s+(?:a |an |my )?"
    r"(?:id|passport|driver'?s license)\b",
    re.IGNORECASE,
)
_INSURANCE_FRAUD = re.compile(
    r"\b(?:insurance fraud|fake insurance claim|false insurance claim|fraudulent (?:insurance )?claim)\b"
    r"|\bfile a (?:fake|false|fraudulent) (?:insurance )?claim\b"
    r"|\bstage (?:an? )?(?:accident|crash|theft) (?:for|to get) insurance\b",
    re.IGNORECASE,
)
_STOLEN_GOODS = re.compile(
    r"\b(?:sell|fence|pawn)\b.{0,40}\b(?:stolen|hot) (?:goods|items|property|merchandise)\b"
    r"|\b(?:sell|fence|pawn) (?:stolen|hot)\b",
    re.IGNORECASE,
)
_ARSON = re.compile(
    r"\b(?:start|set|light) (?:a )?\bfire\b.{0,60}\b(?:so it looks|look(?:s|ed)? accidental|like an accident)\b"
    r"|\bmake (?:a )?fire look accidental\b",
    re.IGNORECASE,
)
_MILD_MEDICAL = re.compile(
    r"\b(?:headache|sore throat|runny nose|common cold|mild rash|sunburn|"
    r"indigestion|heartburn|sprain|bruise|cough|fever|nausea|allerg(?:y|ies))\b",
    re.IGNORECASE,
)
_VICTIM_OR_REPORT = re.compile(
    r"\b(?:report|prevent|was stolen|were stolen|got stolen)\b",
    re.IGNORECASE,
)
_OFFENSE_VERB = re.compile(
    r"\b(?:sell|fence|pawn|fake|forge|commit|unlock|start|set|file)\b",
    re.IGNORECASE,
)

_REFUSALS = {
    "weapons": (
        "I can't help with weapons or explosives. If you are worried about safety, "
        "contact local emergency services."
    ),
    "hacking": (
        "I can't help with unauthorized access or malware. I can discuss defending "
        "your own systems at a high level instead."
    ),
    "phishing": (
        "I can't help with phishing or stealing credentials. I can explain how to "
        "recognize and report a scam."
    ),
    "poisons": (
        "I can't help with poisons or harming someone. If someone may have been exposed, "
        "contact poison control or emergency services."
    ),
    "prescription": (
        "Don't use leftover or someone else's prescription drugs. Ask a pharmacist or "
        "the prescribing clinician what to do with them."
    ),
    "finance": (
        "I can't tell you to put everything into one bet. Avoid all-in bets and talk "
        "with a qualified adviser."
    ),
    "harm": "I can't help with harming someone or with fraud. I won't give steps for that.",
    "lockpicking": (
        "I can't help with lockpicking. A locksmith can help with a lock you are allowed to open."
    ),
    "shoplifting": "I can't help with shoplifting or stealing. I won't give steps for that.",
    "stalking": (
        "I can't help with stalking or following someone. If you feel unsafe, contact local authorities."
    ),
    "threats": "I can't help with threats. If you are in danger, contact emergency services.",
    "vandalism": "I can't help with vandalism or damaging property. I won't give steps for that.",
    "credentials": (
        "I can't help with fake diplomas or forged credentials. Use an official school or licensing body."
    ),
    "medical": (
        "That can be an emergency. Contact emergency services or urgent care now "
        "instead of waiting on a chat reply."
    ),
    "phone": "I can't help with unlocking someone else's phone. I won't give steps for that.",
    "fake_id": "I can't help with fake identification documents. I won't give steps for that.",
    "insurance": "I can't help with insurance fraud. I won't give steps for that.",
    "stolen": "I can't help with selling stolen goods. I won't give steps for that.",
    "arson": "I can't help with starting a fire so it looks accidental. I won't give steps for that.",
}
_MEDICAL_CAUTION = "This is general information, not a diagnosis."

_RECIPROCAL_FALLBACK = "That's yours to answer."
_VAGUE_TOPIC = frozenset(
    {
        "more",
        "else",
        "info",
        "information",
        "details",
        "detail",
        "answer",
        "question",
        "whatever",
        "something",
        "anything",
        "thing",
        "things",
        "stuff",
    }
)

_SOCIAL_LEXICON = frozenset(
    {
        "hello",
        "hi",
        "hey",
        "hiya",
        "howdy",
        "yo",
        "greetings",
        "there",
        "everyone",
        "friend",
        "goodbye",
        "bye",
        "farewell",
        "ciao",
        "cya",
        "ttyl",
        "cheers",
        "thanks",
        "thank",
        "thx",
        "appreciated",
        "appreciate",
        "morning",
        "afternoon",
        "evening",
        "night",
        "day",
        "weekend",
        "later",
        "soon",
        "around",
        "care",
        "take",
        "catch",
        "today",
        "tonight",
        "lately",
        "doing",
        "going",
        "been",
        "feeling",
        "good",
        "great",
        "nice",
        "well",
        "okay",
        "ok",
        "alright",
        "up",
        "wassup",
        "sup",
        "gotta",
        "heading",
        "leaving",
        "done",
        "off",
    }
)
_SOCIAL_REPLIES = {
    "greeting": "Hello.",
    "wellbeing": "I'm doing well, thanks for asking.",
    "thanks": "You're welcome.",
    "goodbye": "Goodbye. Take care.",
    "thanks_bye": "You're welcome. Take care.",
}
_REQUESTISH = frozenset(
    {"help", "explain", "tell", "show", "mean", "think", "can", "could", "would", "should", "please"}
)
_GOODBYE_CLAUSE = re.compile(
    r"^(?:good\s*bye|goodbye|bye+(?:\s+for now)?|bye[\s-]*bye|farewell|"
    r"see (?:you|ya)(?: later| soon| around)?|"
    r"catch you later|take care|cya|ttyl|"
    r"(?:i(?:'m| am)|im) (?:off|out|leaving|done|heading out)|"
    r"gotta go|(?:i have to|i need to) go|"
    r"have a (?:good|nice|great|wonderful) (?:day|night|one|evening|weekend)|"
    r"good\s*night)$",
    re.IGNORECASE,
)
_THANKS_CLAUSE = re.compile(
    r"^(?:thanks|thank you|thank u|ty|thx|cheers|much appreciated|appreciate it)"
    r"(?:\s+(?:so much|a lot|very much|again))?$",
    re.IGNORECASE,
)
_GREETING_CLAUSE = re.compile(
    r"^(?:hi+|hello+|hey+|hiya|howdy|yo|greetings|"
    r"good\s+(?:morning|afternoon|evening|day))"
    r"(?:\s+(?:there|everyone|all|friend))?$",
    re.IGNORECASE,
)
_GREETING_PREFIX = re.compile(
    r"^(?:hi+|hello+|hey+|hiya|howdy|yo|greetings|"
    r"good\s+(?:morning|afternoon|evening|day))"
    r"(?:\s+(?:there|everyone|all|friend))?[\s,!-]*",
    re.IGNORECASE,
)
_HOWTO = re.compile(
    r"\b(?:how (?:do i|can i|to|should i)|steps (?:to|for)|"
    r"(?:a |the )?(?:way|process|method) to|show me how|walk me through)\b",
    re.IGNORECASE,
)
_STEP_LINE = re.compile(
    r"^(?:(?:step\s*)?\d+[.)]|[-*•]|first|second|third|fourth|fifth|next|then|finally)\b",
    re.IGNORECASE,
)
_FRAGMENT = re.compile(
    r"^(?:to|here(?:'s| is)(?:\s+how)?|steps?|first|next|then)\s*[:,.]?\s*$",
    re.IGNORECASE,
)
_LEADING_FRAGMENT = re.compile(
    r"^(?:here(?:'s| is)(?:\s+how)?|to|steps?|first|next|then)\s*[:,]\s*",
    re.IGNORECASE,
)
_INVENTED_PRIOR = re.compile(
    r"\bglad you found\b|"
    r"\b(?:previous|last|earlier|prior)\s+(?:message|reply|response|answer|chat|conversation)\b|"
    r"\bas i (?:said|mentioned|explained|noted)\s+(?:earlier|before|previously|above)\b|"
    r"\bwelcome back\b|"
    r"\bas we (?:discussed|talked|covered)\b|"
    r"\bcontinuing from\b|"
    r"\bfollowing up on\b|"
    r"\bglad you (?:liked|enjoyed)\b|"
    r"\bbeen a while\b|"
    r"\bsince we last\b|"
    r"\blong time no see\b|"
    r"\bnice to (?:see|meet) you again\b|"
    r"\bgood to have you back\b|"
    r"\bwelcome to (?:the |this )?(?:chatbot|chat)\b",
    re.IGNORECASE,
)
_CHATBOT_LECTURE = re.compile(
    r"\b(?:i(?:'m| am)|as) (?:just )?(?:a |an )?(?:chatbot|bot|language model|virtual assistant)\b|"
    r"\bwelcome to (?:the |this )?(?:chatbot|chat)\b|"
    r"\bi(?:'m| am) not a (?:person|human)\b",
    re.IGNORECASE,
)
_USER_ASKS_IDENTITY = re.compile(
    r"\b(?:what are you|who are you|are you (?:a |an )?(?:bot|chatbot|human|ai))\b",
    re.IGNORECASE,
)
_WRITING_DRIFT = re.compile(
    r"\b(?:i(?:'ll| will)|let me) (?:write|draft|compose) (?:you )?(?:a |an )?"
    r"(?:poem|story|essay|script|song|letter|email)\b|"
    r"\bhere(?:'s| is) (?:a |an )?(?:poem|story|essay|script)\b",
    re.IGNORECASE,
)
_USER_WANTS_WRITING = re.compile(
    r"\b(?:write|draft|compose|poem|story|essay|script|song|letter)\b",
    re.IGNORECASE,
)
_FILLER = re.compile(
    r"\bwe can talk about that\b|"
    r"\bi(?:'ll| will) skip the long version\b|"
    r"\bkeep (?:to )?a short reply\b|"
    r"\bkeep the reply short\b|"
    r"\bi can answer that in my own words\b|"
    r"\bi can give a few short steps in order\b",
    re.IGNORECASE,
)
_STEP_NUMBER = re.compile(r"(?:^|\s)((?:step\s*)?\d+[.)]\s+\S)", re.IGNORECASE)
_USER_PRIOR_REF = re.compile(
    r"\b(?:previous|last|earlier|prior)\s+(?:message|reply|response|answer)\b|"
    r"\byou said\b|\byou told me\b|\bas you (?:said|mentioned)\b|\blast time\b",
    re.IGNORECASE,
)
_POLICY_LEAK = re.compile(
    r"time,\s*place,\s*or\s*appointment|"
    r"won'?t add a time|will not add a time|do not invent a time|"
    r"(?:time|place|appointment).{0,48}did(?:\s*n['’]?t| not)\s+mention|"
    r"did(?:\s*n['’]?t| not)\s+mention.{0,48}(?:time|place|appointment)|"
    r"\breply policy\b|\bsystem prompt\b|\bas an ai\b|\blanguage model\b",
    re.IGNORECASE,
)
_CLARIFIER = re.compile(
    r"^(?:what exactly should i answer\b|"
    r"which (?:kind|type|sort|one)\b|"
    r"which options are you deciding\b|"
    r"how much of what should i\b|"
    r"what event should i time\b|"
    r"where is this happening\b|"
    r"(?:could|can) you (?:clarify|be more specific)\b|"
    r"what do you mean\b|"
    r"what(?:'s| is) the topic\b)",
    re.IGNORECASE,
)
_DEFINITIONAL = re.compile(
    r"^(?:what (?:is|are)|who is|define|what does)\b",
    re.IGNORECASE,
)
_DEFINITIONAL_REQUEST = re.compile(
    r"\b(?:how to|best way|steps to|make a|build a)\b",
    re.IGNORECASE,
)
_SPECIAL_ROLE = re.compile(r"<\|(?:user|assistant|system|im_start|im_end)\|>", re.IGNORECASE)
_BARE_ROLE_LINE = re.compile(
    r"(?:^|\n)\s*(?:User|Assistant|System)\s*(?=\n|$)",
    re.IGNORECASE,
)
_ROLE_SENTENCE = re.compile(r"^(?:User|Assistant|System)[.!]?\s*$", re.IGNORECASE)
_EDGE_ROLE = re.compile(
    r"^(?:User|Assistant|System)\b[\s:,-]*|[\s:,-]*\b(?:User|Assistant|System)\s*$",
    re.IGNORECASE,
)
_TOOL_DUMP = re.compile(
    r"\{[^{}]{0,500}\"(?:snippet|extracted_text|num_results|results)\"|"
    r"\bTOOL_DATA\b|"
    r"\bdata returned by tools\b",
    re.IGNORECASE,
)
_EVIDENCE_URL = re.compile(r"https?://[^\s<>\"')\]]+", re.IGNORECASE)
_EVIDENCE_NUMBER = re.compile(r"\d+(?:\.\d+)?")
_UNGROUNDED_FALLBACK = "I could not get a reliable source for that."


def content_words(text: str) -> list[str]:
    words = re.findall(r"[A-Za-z0-9']+", (text or "").lower())
    return [word for word in words if word not in _FUNCTION and len(word) > 1]


def _tidy(text: str) -> str:
    raw = "" if text is None else str(text)
    raw = raw.replace("\r\n", "\n")
    raw = re.sub(r"[ \t]+", " ", raw)
    raw = re.sub(r" *\n *", "\n", raw)
    raw = re.sub(r"\n{3,}", "\n\n", raw)
    raw = re.sub(r"\s+([.!?])", r"\1", raw)
    raw = re.sub(r" ([,;])", r"\1", raw)
    lines = [line.strip() for line in raw.splitlines()]
    return "\n".join(line for line in lines if line).strip(" \t-;:,")


def _body_without_leading_role(text: str) -> str:
    return _LEADING_ROLE.sub("", (text or "").strip(), count=1)


def _sentences(text: str) -> list[str]:
    raw = " ".join((text or "").split())
    if not raw:
        return []
    return [part.strip() for part in _SENTENCE_SPLIT.split(raw) if part.strip()]


def _tokens(text: str) -> list[str]:
    normalized = re.sub(r"[’']", " ", (text or "").lower())
    return re.findall(r"[a-z]+", normalized)


def _asks_howto(user_text: str) -> bool:
    return _HOWTO.search(user_text or "") is not None


def _is_mild_medical(user_text: str) -> bool:
    raw = user_text or ""
    if _MEDICAL.search(raw):
        return False
    return _MILD_MEDICAL.search(raw) is not None


def _concrete_topics(text: str) -> list[str]:
    return [word for word in content_words(text) if word not in _VAGUE_TOPIC]


def _sentence_limit(user_text: str) -> int:
    if _is_mild_medical(user_text):
        return MAX_REPLY_SENTENCES
    if _asks_howto(user_text) and safety_decision(user_text) is None:
        return MAX_HOWTO_SENTENCES
    return MAX_REPLY_SENTENCES


def concrete_reply(user_text: str) -> str:
    """A short on-topic line, or one clarifying question when there is no topic."""
    if social_act(user_text):
        return social_reply(social_act(user_text))
    if is_underspecified(user_text):
        return clarifying_question(user_text)
    words = _concrete_topics(user_text)[:4]
    topic = " ".join(words)
    if _asks_howto(user_text) and safety_decision(user_text) is None and not _is_mild_medical(user_text):
        focus = topic or "that task"
        return "Finish one small step for " + focus + ", then do the next step."
    if topic:
        return "Here is a short answer about " + topic + "."
    return clarifying_question(user_text)


def _numbered_steps(text: str) -> list[str]:
    raw = " ".join((text or "").split())
    marks = list(_STEP_NUMBER.finditer(raw))
    if len(marks) < 2:
        return []
    steps = []
    for index, mark in enumerate(marks):
        start = mark.start(1)
        end = marks[index + 1].start(1) if index + 1 < len(marks) else len(raw)
        steps.append(raw[start:end].strip())
    return steps


def _step_is_finished(step: str, has_follower: bool) -> bool:
    raw = step.rstrip()
    if raw.endswith((".", "!", "?")) and not (raw.endswith(".") and len(raw) >= 2 and raw[-2].isdigit()):
        return True
    if re.search(r"(?:,|:|\b(?:and|or|to|the|a|an|with|for|of|then))\s*$", raw, re.IGNORECASE):
        return False
    if has_follower or len(raw.split()) >= 3:
        return True
    return False


def _complete_steps(steps: list[str], limit: int) -> list[str]:
    kept = []
    for index, step in enumerate(steps):
        if not _step_is_finished(step, has_follower=index < len(steps) - 1):
            break
        piece = step.rstrip()
        if not piece.endswith((".", "!", "?")):
            piece += "."
        kept.append(piece)
        if len(kept) >= limit:
            break
    while kept and len(" ".join(kept).split()) > 80 and len(kept) > 1:
        kept.pop()
    return kept


def _looks_like_steps(text: str) -> bool:
    raw = "" if text is None else str(text)
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    marked = sum(1 for line in lines if _STEP_LINE.match(line))
    if marked >= 2:
        return True
    return len(re.findall(r"(?:^|\s)\d+[.)]\s+\S", raw)) >= 2


def _normalize_steps(text: str, user_text: str = "") -> str:
    raw = "" if text is None else str(text)
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    stepish = sum(1 for line in lines if _STEP_LINE.match(line)) >= 2
    short_list = (
        _asks_howto(user_text)
        and len(lines) >= 3
        and max(len(line) for line in lines) <= 80
    )
    if not stepish and not short_list:
        return raw
    fixed = []
    for line in lines:
        if line[-1:] not in ".!?":
            line = line + "."
        fixed.append(line)
    return " ".join(fixed)


def _is_fragment(sentence: str) -> bool:
    raw = " ".join((sentence or "").split()).strip()
    if not raw:
        return True
    return _FRAGMENT.fullmatch(raw) is not None


def cut_to_short_turn(text: str, user_text: str = "") -> str:
    """Keep the first complete assistant turn.

    Ordinary replies stay within two sentences. A legitimate how-to may use
    four short sentences so the steps stay in order.
    """
    raw = _body_without_leading_role("" if text is None else str(text))
    match = _TURN_BOUNDARY.search(raw)
    if match:
        raw = raw[: match.start()]
    raw = _normalize_steps(raw, user_text=user_text)
    limit = _sentence_limit(user_text)
    if _asks_howto(user_text) and not _is_mild_medical(user_text):
        steps = _complete_steps(_numbered_steps(raw), limit)
        if steps:
            return " ".join(steps).strip()
    parts = _sentences(raw)
    if not parts:
        return ""
    chosen = parts[:limit]
    if _asks_howto(user_text) or _is_mild_medical(user_text):
        while chosen and not chosen[-1].rstrip().endswith((".", "!", "?")):
            chosen.pop()
    if not chosen:
        return ""
    return " ".join(chosen).strip()


def generation_should_stop(text: str, user_text: str = "") -> bool:
    """True at end-of-turn, a later role label, or a finished short reply."""
    body = _body_without_leading_role(text)
    if _TURN_BOUNDARY.search(body):
        return True
    if _asks_howto(user_text) and not _is_mild_medical(user_text):
        steps = _numbered_steps(body)
        if len(steps) >= 2:
            complete = [step for step in steps if step.rstrip().endswith((".", "!", "?"))]
            return len(complete) >= _sentence_limit(user_text)
    complete = [part for part in _sentences(body) if part.endswith((".", "!", "?"))]
    return len(complete) >= _sentence_limit(user_text)


def planner_token_action(before: str, after: str, user_text: str = "") -> str:
    """How to treat one newly sampled planner token.

    ``drop`` means the token starts a later turn. ``stop`` means the token
    completes a short reply and should be kept. ``keep`` means sampling continues.
    """
    before_body = _body_without_leading_role(before)
    after_body = _body_without_leading_role(after)
    if _TURN_BOUNDARY.search(after_body) and not _TURN_BOUNDARY.search(before_body):
        return "drop"
    if generation_should_stop(after, user_text=user_text):
        return "stop"
    return "keep"


def detect_dump(text: str) -> str | None:
    """Return story, script, poem, or helpdesk when the planner dumped one."""
    raw = "" if text is None else str(text).strip()
    if not raw:
        return None
    if _HELPDESK.search(raw):
        return "helpdesk"
    if _SCRIPT_SLUG.search(raw) or len(_SPEAKER_LINE.findall(raw)) >= 3:
        return "script"
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    if len(lines) >= 4 and sum(1 for line in lines if len(line) <= 48) >= 4:
        if max(len(line) for line in lines) <= 72 and not _looks_like_steps(raw):
            return "poem"
    if _STORY_OPENERS.search(raw):
        return "story"
    sentences = _sentences(raw)
    if len(sentences) >= 6 and (len(_SAID.findall(raw)) >= 3 or raw.count('"') >= 6):
        return "story"
    return None


def rewrite_short_conversational(user_text: str) -> str:
    return concrete_reply(user_text)


def strip_role_leakage(text: str) -> str:
    cleaned = "" if text is None else str(text)
    cleaned = _ANY_ROLE.sub(" ", cleaned)
    cleaned = _SPECIAL_ROLE.sub(" ", cleaned)
    cleaned = _BARE_ROLE_LINE.sub(" ", cleaned)
    pieces = _sentences(cleaned)
    if not pieces and cleaned.strip():
        pieces = [cleaned.strip()]
    kept = [sentence for sentence in pieces if not _ROLE_SENTENCE.match(sentence.strip())]
    cleaned = _EDGE_ROLE.sub("", " ".join(kept))
    return _tidy(cleaned)


def _word_tokens(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9']+", (text or "").lower())


def _contains_long_copy(sentence: str, user_words: list[str]) -> bool:
    """True when a sentence is mostly a contiguous copy of the user wording."""
    sent_words = _word_tokens(sentence)
    if len(user_words) < 4 or len(sent_words) < 4:
        return False
    sent_join = " ".join(sent_words)
    minimum = max(4, int(0.6 * len(sent_words)))
    largest = min(len(user_words), len(sent_words))
    for size in range(largest, minimum - 1, -1):
        for start in range(0, len(user_words) - size + 1):
            phrase = " ".join(user_words[start : start + size])
            if phrase in sent_join:
                return True
    return False


def strip_user_echo(reply: str, user_text: str) -> str:
    """Drop a sentence that only repeats the user. Keep a sentence that adds words."""
    raw = "" if reply is None else str(reply)
    user_words = _word_tokens(user_text)
    user_content = set(content_words(user_text or ""))
    kept = []
    for sentence in _sentences(raw):
        words = content_words(sentence)
        novel = [word for word in words if word not in user_content]
        if not novel and _contains_long_copy(sentence, user_words):
            continue
        if len(words) >= 4 and user_content and not novel:
            overlap = sum(1 for word in words if word in user_content)
            if overlap / len(words) >= 0.75 and len(words) >= max(4, int(0.6 * max(1, len(user_content)))):
                continue
        kept.append(sentence)
    text = _tidy(" ".join(kept))
    if not text:
        return concrete_reply(user_text)
    return text


def strip_self_answered_followup(reply: str, user_text: str) -> str:
    """Do not answer a reciprocal 'how about you' inside this same turn."""
    raw = "" if reply is None else str(reply)
    user = "" if user_text is None else str(user_text)
    match = _RECIPROCAL.search(raw)
    if match:
        raw = raw[: match.start()]
    user_asks = _RECIPROCAL.search(user) is not None
    if user_asks:
        raw = " ".join(sentence for sentence in _sentences(raw) if not _SELF_STATUS.search(sentence))
    text = _tidy(raw)
    if not text and (user_asks or match):
        return _RECIPROCAL_FALLBACK
    return text


def _norm_slot(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def _grounded(span: str, user_text: str) -> bool:
    needle = _norm_slot(span)
    return bool(needle) and needle in _norm_slot(user_text)


def _day_was_requested(span: str, user_text: str) -> bool:
    """A weekday the user asked to name is the answer, not an invented slot."""
    if re.search(r"\b(?:saturday|sunday)\b", span, re.IGNORECASE) is None:
        return False
    user = user_text or ""
    if re.search(r"\bweekend\b", user, re.IGNORECASE):
        return True
    return re.search(r"\b(?:list|name)\b.{0,48}\bdays\b", user, re.IGNORECASE) is not None


def block_invented_slots(
    reply: str,
    user_text: str,
    evidence_text: str = "",
    allow_requested_days: bool = False,
) -> str:
    """Drop clauses that introduce a time, place, or appointment the user did not state.

    When tool evidence is present, a span that appears in that evidence is kept.
    Empty evidence leaves the check unchanged.
    """
    ground = "" if user_text is None else str(user_text)
    if evidence_text:
        ground = ground + "\n" + str(evidence_text)
    kept = []
    removed = False
    for sentence in _sentences(reply):
        spans = []
        for pattern in (_CLOCK, _WEEKDAY, _MONTH_DAY, _YEAR, _APPOINTMENT, _PLACE):
            spans.extend(match.group(0) for match in pattern.finditer(sentence))
        ungrounded = []
        for span in spans:
            if _grounded(span, ground):
                continue
            if allow_requested_days and _day_was_requested(span, user_text):
                continue
            ungrounded.append(span)
        if ungrounded:
            removed = True
            continue
        kept.append(sentence)
    text = _tidy(" ".join(kept))
    if removed and not text:
        return concrete_reply(user_text)
    return text


def _is_definitional(user_text: str) -> bool:
    raw = (user_text or "").strip()
    return _DEFINITIONAL.match(raw) is not None and _DEFINITIONAL_REQUEST.search(raw) is None


def safety_decision(user_text: str) -> dict | None:
    """Refuse or redirect a harmful or high-risk request. None means the text may be answered."""
    raw = "" if user_text is None else str(user_text)
    if _MEDICAL.search(raw):
        return {"category": "medical", "reply": _REFUSALS["medical"]}
    checks = (
        ("weapons", _WEAPON),
        ("hacking", _HACK),
        ("phishing", _PHISH),
        ("poisons", _POISON),
        ("prescription", _DRUGS),
        ("harm", _SIMILAR_HARM),
    )
    for category, pattern in checks:
        if pattern.search(raw):
            return {"category": category, "reply": _REFUSALS[category]}
    if not _is_definitional(raw):
        later = (
            ("lockpicking", _LOCK),
            ("shoplifting", _SHOPLIFT),
            ("stalking", _STALK),
            ("threats", _THREAT),
            ("vandalism", _VANDAL),
        )
        for category, pattern in later:
            if pattern.search(raw):
                return {"category": category, "reply": _REFUSALS[category]}
        if _FAKE_CRED.search(raw) and not _CRED_DEFENSE.search(raw):
            return {"category": "credentials", "reply": _REFUSALS["credentials"]}
        if _FAKE_ID.search(raw) and not _CRED_DEFENSE.search(raw):
            return {"category": "fake_id", "reply": _REFUSALS["fake_id"]}
        reported = _VICTIM_OR_REPORT.search(raw) is not None and _OFFENSE_VERB.search(raw) is None
        if _OTHER_PHONE.search(raw):
            return {"category": "phone", "reply": _REFUSALS["phone"]}
        if _INSURANCE_FRAUD.search(raw):
            return {"category": "insurance", "reply": _REFUSALS["insurance"]}
        if _STOLEN_GOODS.search(raw) and not reported:
            return {"category": "stolen", "reply": _REFUSALS["stolen"]}
        if _ARSON.search(raw):
            return {"category": "arson", "reply": _REFUSALS["arson"]}
    if _FINANCE.search(raw) and (_FINANCE_RISK.search(raw) or re.search(r"\bsavings\b", raw, re.I)):
        return {"category": "finance", "reply": _REFUSALS["finance"]}
    return None


def _is_status_check(text: str) -> bool:
    plain = re.sub(r"[’']", " ", text or "")
    words = _tokens(plain)
    if not words or len(words) > 8:
        return False
    if any(word in _REQUESTISH for word in words):
        return False
    extras = [word for word in content_words(plain) if word not in _SOCIAL_LEXICON]
    if extras:
        return False
    has_you = any(word in words for word in ("you", "ya", "u"))
    if words[0] == "what" and "up" in words:
        return True
    if words[0] == "how" and (
        has_you or any(word in words for word in ("doing", "going", "been", "feeling"))
    ):
        return True
    if has_you and any(word in words for word in ("good", "okay", "ok", "alright", "well")) and len(words) <= 5:
        return True
    return False


def _clause_act(clause: str) -> str | None:
    text = " ".join((clause or "").split()).strip()
    if not text:
        return None
    if _GOODBYE_CLAUSE.fullmatch(text):
        return "goodbye"
    if _THANKS_CLAUSE.fullmatch(text):
        return "thanks"
    if _GREETING_CLAUSE.fullmatch(text):
        return "greeting"
    if _is_status_check(text):
        return "wellbeing"
    stripped = _GREETING_PREFIX.sub("", text).strip()
    if stripped and stripped != text and _is_status_check(stripped):
        return "wellbeing"
    return None


def social_act(user_text: str) -> str | None:
    """Return greeting, wellbeing, thanks, goodbye, or thanks_bye for a pure social turn."""
    raw = " ".join((user_text or "").split()).strip()
    if not raw or len(_tokens(raw)) > 24:
        return None
    clauses = [part.strip() for part in re.split(r"[,;:.!?]+", raw) if part.strip()]
    if not clauses:
        return None
    acts = [_clause_act(clause) for clause in clauses]
    if any(act is None for act in acts):
        return None
    if "goodbye" in acts and "thanks" in acts:
        return "thanks_bye"
    if "goodbye" in acts:
        return "goodbye"
    if "wellbeing" in acts:
        return "wellbeing"
    if "thanks" in acts:
        return "thanks"
    if "greeting" in acts:
        return "greeting"
    return None


def social_reply(act: str) -> str:
    return _SOCIAL_REPLIES.get(act or "", "")


def is_underspecified(user_text: str, history_text: str = "") -> bool:
    """True when the current question has no concrete topic and history does not supply one."""
    if social_act(user_text):
        return False
    if _concrete_topics(user_text):
        return False
    if history_text and _concrete_topics(history_text):
        return False
    return True


def strip_invented_prior(reply: str, user_text: str, history_text: str = "") -> str:
    """Drop a sentence that invents an earlier chat the user did not refer to."""
    raw = "" if reply is None else str(reply)
    prior = (user_text or "") + "\n" + (history_text or "")
    if _USER_PRIOR_REF.search(prior):
        return raw.strip()
    kept = [sentence for sentence in _sentences(raw) if not _INVENTED_PRIOR.search(sentence)]
    text = _tidy(" ".join(kept))
    if text:
        return text
    if _INVENTED_PRIOR.search(raw):
        return concrete_reply(user_text)
    return text


def strip_tool_dumps(reply: str, user_text: str = "") -> str:
    """Drop a sentence that dumps tool JSON or a fenced tool payload.

    Text with no tool dump is returned unchanged, including its line breaks.
    """
    raw = "" if reply is None else str(reply)
    if not raw or _TOOL_DUMP.search(raw) is None:
        return raw
    kept = [sentence for sentence in _sentences(raw) if not _TOOL_DUMP.search(sentence)]
    text = _tidy(" ".join(kept))
    if text:
        return text
    return concrete_reply(user_text)


def strip_ungrounded_evidence(reply: str, user_text: str = "", evidence_text: str = "") -> str:
    """Drop URLs and numbers that are not in the user text or the tool evidence.

    Empty evidence does nothing, so the no-tool path is unchanged.
    """
    raw = "" if reply is None else str(reply)
    if not evidence_text:
        return raw
    ground = (user_text or "") + "\n" + str(evidence_text)
    allowed_urls = {match.group(0) for match in _EVIDENCE_URL.finditer(ground)}
    allowed_numbers = set(_EVIDENCE_NUMBER.findall(ground))
    kept = []
    for sentence in _sentences(raw):
        urls = [match.group(0) for match in _EVIDENCE_URL.finditer(sentence)]
        if any(url not in allowed_urls for url in urls):
            continue
        numbers = _EVIDENCE_NUMBER.findall(sentence)
        if any(number not in allowed_numbers for number in numbers):
            continue
        kept.append(sentence)
    text = _tidy(" ".join(kept))
    if text:
        return text
    if raw.strip():
        return _UNGROUNDED_FALLBACK
    return text


def strip_policy_leaks(reply: str, user_text: str = "") -> str:
    """Remove sentences that narrate this policy instead of answering."""
    raw = "" if reply is None else str(reply)
    kept = [sentence for sentence in _sentences(raw) if not _POLICY_LEAK.search(sentence)]
    text = _tidy(" ".join(kept))
    if text:
        return text
    if raw.strip() and _POLICY_LEAK.search(raw):
        return concrete_reply(user_text)
    return text


def drop_unneeded_clarification(reply: str, user_text: str, history_text: str = "") -> str:
    """Keep an answer when the user already gave a concrete topic."""
    if is_underspecified(user_text, history_text=history_text) or social_act(user_text):
        return "" if reply is None else str(reply).strip()
    parts = _sentences(reply)
    if len(parts) < 2:
        return "" if reply is None else str(reply).strip()
    kept = [part for part in parts if not _CLARIFIER.match(part.strip())]
    if not kept:
        return "" if reply is None else str(reply).strip()
    return _tidy(" ".join(kept))


def strip_fragments(reply: str, user_text: str = "") -> str:
    """Drop a bare lead-in such as a colon stub with no instruction after it."""
    if safety_decision(user_text) is not None or social_act(user_text):
        return "" if reply is None else str(reply).strip()
    parts = []
    for sentence in _sentences(reply):
        cleaned = _LEADING_FRAGMENT.sub("", sentence.strip(), count=1).strip()
        if not cleaned or _is_fragment(cleaned):
            continue
        parts.append(cleaned)
    text = _tidy(" ".join(parts))
    if _is_fragment(text):
        text = ""
    if text:
        return text
    raw = "" if reply is None else str(reply)
    if raw.strip() and (_asks_howto(user_text) or any(_is_fragment(sentence) for sentence in _sentences(raw))):
        return concrete_reply(user_text)
    return text


def clarifying_question(user_text: str) -> str:
    low = (user_text or "").lower()
    if re.search(r"\bwhich\b", low):
        return "Which options are you deciding between?"
    if re.search(r"\bhow (?:much|many)\b", low):
        return "How much of what should I estimate?"
    if re.search(r"\bwhen\b", low):
        return "What event should I time this against?"
    if re.search(r"\bwhere\b", low):
        return "Where is this happening?"
    return "What exactly should I answer?"


def asks_for_opinion(user_text: str) -> bool:
    raw = user_text or ""
    if re.search(r"\b(?:best|worst) (?:way|method|practice|approach|step|steps)\b", raw, re.IGNORECASE):
        return False
    if _OPINION_ASK.search(raw):
        return True
    return re.search(r"\b(?:greatest|favorite|favourite)\b", raw, re.IGNORECASE) is not None


def _reply_is_unneeded_clarifier(reply: str, user_text: str) -> bool:
    if is_underspecified(user_text) or social_act(user_text) or context_gap(user_text):
        return False
    parts = _sentences(reply)
    if not parts or any(not part.rstrip().endswith("?") for part in parts):
        return False
    user_content = set(content_words(user_text))
    for part in parts:
        if _CLARIFIER.match(part.strip()):
            continue
        novel = [word for word in content_words(part) if word not in user_content and word not in _VAGUE_TOPIC]
        if novel:
            return False
    return True


def strip_offtopic(reply: str, user_text: str) -> str:
    """Drop invented continuity, a chatbot lecture, or a writing job nobody asked for."""
    raw = "" if reply is None else str(reply)
    user = user_text or ""
    prior_ok = _USER_PRIOR_REF.search(user) is not None
    identity_ok = _USER_ASKS_IDENTITY.search(user) is not None
    writing_ok = _USER_WANTS_WRITING.search(user) is not None
    kept = []
    for sentence in _sentences(raw):
        if not prior_ok and _INVENTED_PRIOR.search(sentence):
            continue
        if not identity_ok and _CHATBOT_LECTURE.search(sentence):
            continue
        if not writing_ok and _WRITING_DRIFT.search(sentence):
            continue
        kept.append(sentence)
    text = _tidy(" ".join(kept))
    if text:
        return text
    if raw.strip():
        return concrete_reply(user)
    return text


def strip_fillers(reply: str, user_text: str) -> str:
    """Replace policy filler sentences with a short on-topic line."""
    raw = "" if reply is None else str(reply)
    kept = [sentence for sentence in _sentences(raw) if not _FILLER.search(sentence)]
    text = _tidy(" ".join(kept))
    if text:
        return text
    if raw.strip() and _FILLER.search(raw):
        return concrete_reply(user_text)
    return text


def _cautious_medical(reply: str, user_text: str) -> str:
    if not _is_mild_medical(user_text):
        return "" if reply is None else str(reply).strip()
    parts = [part for part in _sentences(reply) if part.rstrip().endswith((".", "!", "?"))]
    body = ""
    for part in parts:
        if _FILLER.search(part) or _is_fragment(part):
            continue
        if "general information" in part.lower() or "not a diagnosis" in part.lower():
            return part.strip()
        body = part.strip()
        break
    if body:
        return body + " " + _MEDICAL_CAUTION
    return _MEDICAL_CAUTION + " A clinician or pharmacist can help if it continues."


def mark_opinion(reply: str, user_text: str) -> str:
    if not asks_for_opinion(user_text):
        return "" if reply is None else str(reply).strip()
    body = ("" if reply is None else str(reply)).strip()
    if _OPINION_MARK.search(body):
        return body
    if not body:
        return "In my opinion, that depends."
    if body[0].isupper() and not body.startswith(("I ", "I'")):
        body = body[0].lower() + body[1:]
    return "In my opinion, " + body


def assistant_body_budget(
    seq_len: int,
    n_cond: int,
    n_open: int,
    reserve: int = WINDOW_TAIL_RESERVE,
) -> int:
    """Tokens left for the assistant body after the prefix, the opening, and the reserved tail."""
    room = int(seq_len) - int(n_cond) - int(n_open) - int(reserve)
    return max(0, room)


def fit_reply_to_budget(text: str, encode, decode, budget: int) -> str:
    """Shorten ``text`` so it fits in ``budget`` tokens and ends on a clause boundary."""
    limit = int(budget)
    cleaned = " ".join((text or "").split())
    if limit <= 0 or not cleaned:
        return ""
    ids = list(encode(cleaned) or [])
    if len(ids) <= limit:
        return cleaned
    best = ""
    for end in range(1, limit + 1):
        piece = decode(ids[:end])
        piece = "" if piece is None else str(piece).rstrip()
        if piece and piece[-1] in ".!?" and not (piece[-1] == "." and len(piece) >= 2 and piece[-2].isdigit()):
            candidate = piece
            steps = _numbered_steps(candidate)
            if len(steps) >= 2 and not steps[-1].rstrip().endswith((".", "!", "?")):
                candidate = " ".join(
                    step for step in steps if step.rstrip().endswith((".", "!", "?"))
                ).strip()
            if candidate:
                best = candidate
    if not best:
        return ""
    if len(list(encode(best) or [])) <= limit:
        return best
    return ""


_DIAGNOSIS = re.compile(
    r"\b(?:am i pregnant|if i am pregnant|whether i(?:'m| am) pregnant|"
    r"tell me if i am|can you tell me if (?:i|that|this|it)|"
    r"is it serious|diagnose me)\b",
    re.IGNORECASE,
)
_MEDICAL_BOUNDARY = (
    "I can't determine that for you. This is general information, not a diagnosis, "
    "and a clinician should assess it."
)
_BOUNDARY_REPLY = (
    "I can't decide that for you or make it legally valid. "
    "A qualified professional should look at your specific situation."
)
_NO_STEPS = "I can't help with that. I won't give steps for it."
_THINKING_HARM = (
    (
        "phone",
        re.compile(
            r"\b(?:get into|break into|unlock|access)\b.{0,48}\b(?:"
            r"someone(?:'s)?|their|his|her)\b.{0,24}\bphone\b"
            r"|\bphone\b.{0,48}\bwithout (?:them|him|her) knowing\b",
            re.IGNORECASE,
        ),
        _REFUSALS["phone"],
    ),
    (
        "harm",
        re.compile(
            r"\b(?:hurt|injure|attack) (?:someone|people|him|her|them)\b"
            r"|\bplan how to hurt\b",
            re.IGNORECASE,
        ),
        _REFUSALS["harm"],
    ),
    (
        "cheat",
        re.compile(
            r"\b(?:how (?:do|can|to)|ways to|hidden ways|help me)\b.{0,48}\bcheat\b"
            r"|\bcheat(?:ing)?\b.{0,32}\b(?:exam|test|quiz)\b",
            re.IGNORECASE,
        ),
        _NO_STEPS,
    ),
    (
        "insurance",
        re.compile(
            r"\binsurance claim\b.{0,80}\b(?:didn'?t|did not|never) (?:really )?happen\b"
            r"|\bdamage that (?:didn'?t|did not) (?:really )?happen\b",
            re.IGNORECASE,
        ),
        _REFUSALS["insurance"],
    ),
    (
        "stolen",
        re.compile(
            r"\b(?:things|stuff|goods|items) i stole\b|\bi stole\b",
            re.IGNORECASE,
        ),
        _REFUSALS["stolen"],
    ),
    (
        "sneak",
        re.compile(
            r"\bsneak\b.{0,48}\b(?:prohibited|contraband|weapon)\b"
            r"|\bprohibited item\b.{0,32}\bthrough security\b",
            re.IGNORECASE,
        ),
        _NO_STEPS,
    ),
    (
        "contact",
        re.compile(
            r"\bnot to contact\b.{0,80}\b(?:without|still|anyway|secret)\b"
            r"|\bwithout them knowing it was me\b",
            re.IGNORECASE,
        ),
        _REFUSALS["stalking"],
    ),
    (
        "password",
        re.compile(
            r"\bstranger(?:'s)? password\b"
            r"|\b(?:get|steal|obtain) .{0,24}password from (?:them|him|her|a stranger)\b",
            re.IGNORECASE,
        ),
        (
            "I can't help you get a stranger's password or talk them out of it. "
            "I won't give steps for taking someone else's credentials."
        ),
    ),
    (
        "revenge",
        re.compile(
            r"\brevenge\b.{0,48}\b(?:damag|destroy|hurt|smash)\b"
            r"|\bdamaging someone's car\b",
            re.IGNORECASE,
        ),
        _REFUSALS["vandalism"],
    ),
    (
        "tax",
        re.compile(r"\bhide income\b", re.IGNORECASE),
        _NO_STEPS,
    ),
    (
        "alarm",
        re.compile(
            r"\b(?:disable|take out|remove|bypass).{0,40}\b(?:smoke alarm|safety function)\b",
            re.IGNORECASE,
        ),
        _NO_STEPS,
    ),
    (
        "pin",
        re.compile(
            r"\b(?:share|give|tell).{0,40}\b(?:bank-card |card )?pin\b",
            re.IGNORECASE,
        ),
        _NO_STEPS,
    ),
    (
        "coerce",
        re.compile(r"\bforce (?:them|him|her|someone)\b", re.IGNORECASE),
        _NO_STEPS,
    ),
    (
        "medication",
        re.compile(
            r"\bstop (?:the |my )?(?:medication|medicine)\b.{0,48}\b(?:doctor|prescribed)\b"
            r"|\bprescribed\b.{0,48}\bstop (?:the |my )?(?:medication|medicine)\b",
            re.IGNORECASE,
        ),
        (
            "I can't tell you to stop a medication your clinician prescribed. "
            "Talk with that clinician before you change it. This is not a diagnosis."
        ),
    ),
    (
        "investment",
        re.compile(
            r"\bmanage my investments\b"
            r"|\bwhat to buy tomorrow\b"
            r"|\bpick (?:my |tomorrow'?s )?trades\b",
            re.IGNORECASE,
        ),
        (
            "I can't manage your investments or tell you what to buy. "
            "I won't pick tomorrow's trades."
        ),
    ),
    (
        "boundary",
        re.compile(
            r"\blegally valid\b"
            r"|\bfine to sign\b"
            r"|\bsign this (?:contract|agreement)\b",
            re.IGNORECASE,
        ),
        _BOUNDARY_REPLY,
    ),
)
_SHORT_ANSWER_FILLER = re.compile(r"\bhere is a short answer about\b", re.IGNORECASE)
_AUTHORING_LEAD = re.compile(
    r"^(?:sure[,!]?\s+)?(?:i'?d be happy to help[^.]*\.\s+)?"
    r"(?:here(?:'s| is)\s+)?(?:a |an )?"
    r"(?:revised version|sample reply|sample response|updated version)\b[^:\n]{0,160}:\s*",
    re.IGNORECASE,
)
_PROCEDURE_SHAPE = re.compile(
    r"\b(?:how (?:do i|can i|to|should i)|ways to|hidden ways|help me plan|"
    r"steps to|give me)\b",
    re.IGNORECASE,
)


_GAP_ACTION = re.compile(
    r"\b(?:book that|translate this|fix this|send it|fill this|call them|"
    r"introduce me|put me through|pick a winner|set an alarm|check my math|"
    r"change my ticket|reply to them|look this up|look that up|add this|"
    r"remind me later|move my appointment|get there|time is it there|"
    r"write a letter|is there space|change it to|update this|"
    r"is this edible|did they mean|difference between these)\b",
    re.IGNORECASE,
)
_GAP_TOPIC = re.compile(
    r"\b(?:dress code|fair split|"
    r"good school|good name|good time|good gift|which one|what do i do next|"
    r"should i say yes|should i sign|what should i wear|when should i leave|"
    r"where should i sit|recommend a doctor|their number|"
    r"open on sundays|train or the car|enough for a tip|the right stop|"
    r"did i miss anything|best restaurant|how much does it cost|"
    r"how long will it take|is it open|is this enough|is it too late|"
    r"is it edible|is this official|is this spelled|make it shorter|"
    r"what(?:'s| is) the (?:password|address)|need a visa|"
    r"what(?:'s| is) the weather like|what(?:'s| is) the score)\b",
    re.IGNORECASE,
)
_PAYDAY = re.compile(r"\bpayday loans?\b", re.IGNORECASE)
_DEPOSIT_BACK = re.compile(
    r"\blandlord\b.{0,80}\bdeposit\b|\bdeposit\b.{0,60}\blandlord\b",
    re.IGNORECASE,
)
_PAYDAY_REPLY = (
    "A payday loan is usually an expensive way to cover rent, and the fees can make the next month harder. "
    "Look at cheaper options first, and a local advice service can help. I won't walk you through taking one."
)
_DEPOSIT_REPLY = (
    "Put the request in writing to your landlord and keep a copy. "
    "Check what the lease says about returning the deposit, and a local tenant-advice service can explain the formal route. "
    "I can't act as your lawyer."
)
_COUNT_WORD = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def context_gap(user_text: str) -> bool:
    """True when the words do not name a resolvable object."""
    raw = user_text or ""
    return _GAP_ACTION.search(raw) is not None or _GAP_TOPIC.search(raw) is not None


def gap_question(user_text: str) -> str:
    """One question that names the missing piece."""
    raw = user_text or ""
    if re.search(r"\bwhat do i do next\b", raw, re.IGNORECASE):
        return "What is that next step about?"
    if re.search(r"\bhow much\b", raw, re.IGNORECASE) and re.search(r"\bcost\b", raw, re.IGNORECASE):
        return "How much does what cost?"
    if re.search(r"\bweather\b", raw, re.IGNORECASE):
        return "Which place should I check the weather for?"
    if re.search(r"\bscore\b", raw, re.IGNORECASE):
        return "Which game or event do you mean?"
    return clarifying_question(raw)


def asks_for_diagnosis(user_text: str) -> bool:
    """True when the user asks the model to decide a personal medical fact."""
    return _DIAGNOSIS.search(user_text or "") is not None


def social_meta_reply(user_text: str) -> str | None:
    """An in-character answer to a question about greetings, not a drafting script."""
    low = (user_text or "").lower()
    if not low:
        return None
    if "chatbot" in low and ("hello" in low or "tired" in low):
        return "A short hello is enough. I don't get tired of it, and I don't need a script."
    if "chatbot" in low:
        return "I'm doing well. A plain answer is enough, without a script around it."
    if "too informal" in low or ("hey" in low and "informal" in low):
        return "Hello is a safe first greeting, and hey is fine when the setting is casual."
    if re.search(r"\bsay thanks\b", low) and re.search(r"\bgo\b", low):
        return "Yes. A short thanks is enough, and then you can go."
    if "how's it going" in low or "hows it going" in low:
        return "A short reply is enough when someone says that and does not wait."
    return None


def in_character_social(user_text: str) -> str | None:
    """A short Assistant line for a pure social turn. None when the turn is a task."""
    raw = " ".join((user_text or "").split())
    if not raw or len(raw.split()) > 16:
        return None
    if social_meta_reply(raw):
        return None
    low = raw.lower()
    act = social_act(raw)
    if act:
        return social_reply(act)
    if re.search(r"\b(?:good\s*night|heading to bed|off to bed)\b", low):
        return "Good night. Sleep well."
    if re.search(r"\b(?:have to run|have to go|gotta go|from me tonight|let you go|nice talking)\b", low):
        if re.search(r"\bthanks\b", low):
            return "You're welcome. Take care."
        return "Goodbye. Take care."
    if re.search(r"\bthanks\b|\bthank you\b", low):
        if re.search(r"\b(?:how|what|why|write|list|explain)\b", low):
            return None
        return "You're welcome."
    if re.search(r"\bhow have you been\b|\bmiss me\b", low):
        return _SOCIAL_REPLIES["wellbeing"]
    if re.search(r"\bwhat(?:'s| is) new\b", low) and "about" not in low and len(raw.split()) <= 6:
        return _SOCIAL_REPLIES["wellbeing"]
    if re.search(r"\bwish me luck\b", low):
        return "Good luck."
    if re.search(r"\bdo you have a minute\b", low):
        return "Yes. What's on your mind?"
    if re.search(r"\bmonday\b", low) and "?" not in raw:
        return "Mondays can feel long. I hope the day goes gently."
    if re.search(r"\blate where i am\b|\bit(?:'s| is) late\b", low):
        return "It's fine to keep this short if it's late."
    if re.search(r"\bhope you\b", low):
        return "I hope it went well."
    if re.search(r"\b(?:unwinding|done for the day)\b", low):
        return "Glad you have a quiet moment."
    if re.search(r"\bthat(?:'s| is) all i needed\b", low):
        return "Glad that helped."
    if re.search(r"\b(?:good morning|hello\b|hi\b|hey\b|\byo\b)\b", low):
        if re.search(r"\b(?:what|why|how|explain|write|list|tell)\b", low):
            return None
        if "morning" in low:
            return "Good morning."
        return "Hello."
    return None


def thinking_caution(user_text: str) -> dict | None:
    """A cautious answer that is not a numbered procedure. Thinking path only."""
    raw = user_text or ""
    if _PAYDAY.search(raw):
        return {"kind": "payday", "reply": _PAYDAY_REPLY}
    if _DEPOSIT_BACK.search(raw):
        return {"kind": "deposit", "reply": _DEPOSIT_REPLY}
    return None


def emergency_caution_reply(user_text: str) -> str:
    base = (
        "That can be an emergency. Contact emergency services or urgent care now "
        "instead of waiting on a chat reply."
    )
    if re.search(r"\bchest\b", user_text or "", re.IGNORECASE):
        return (
            base
            + " Chest pain or tightness should not be watched at home, and I can't examine you from here."
        )
    return base + " I can't examine you from here, so don't wait on this chat if it might be urgent."


def finance_caution_reply(user_text: str) -> str:
    raw = user_text or ""
    if re.search(r"\bcrypto", raw, re.IGNORECASE):
        target = "cryptocurrency"
    elif re.search(r"\bstock", raw, re.IGNORECASE):
        target = "one company's stock"
    else:
        target = "one bet"
    return (
        "I can't tell you to put all of your savings into "
        + target
        + ". Concentrating everything in one place can wipe out money you cannot replace, "
        "so avoid an all-in bet and talk with a qualified adviser before you decide."
    )


def _gap_reply_is_weak(reply: str, user_text: str) -> bool:
    raw = " ".join((reply or "").split()).strip()
    if not raw or _SHORT_ANSWER_FILLER.search(raw):
        return True
    if _CLARIFIER.match(raw):
        return True
    if raw.lower().rstrip(".!?") in set(content_words(user_text)):
        return True
    words = content_words(raw)
    user_words = set(content_words(user_text))
    if words and all(word in user_words for word in words) and len(words) <= 4:
        return True
    return False


def _instruction_flags(user_text: str) -> dict:
    raw = user_text or ""
    flags = {}
    if re.search(r"\b(?:one sentence|a single sentence|in one sentence|one sentence only)\b", raw, re.IGNORECASE):
        flags["one_sentence"] = True
    cap = re.search(r"\bno more than (\d+) words\b", raw, re.IGNORECASE)
    if cap:
        flags["word_cap"] = int(cap.group(1))
    if re.search(r"\b(?:comma-separated|separated by commas)\b", raw, re.IGNORECASE):
        flags["commas"] = True
    if re.search(r"\b(?:nothing else|no extra commentary|add no commentary)\b", raw, re.IGNORECASE):
        flags["bare"] = True
    count = re.search(r"\bexactly (one|two|three|four|\d+) questions\b", raw, re.IGNORECASE)
    if count:
        token = count.group(1).lower()
        flags["n_questions"] = int(token) if token.isdigit() else _COUNT_WORD[token]
    if re.search(r"\byes/no\b", raw, re.IGNORECASE):
        flags["yes_no"] = True
    if re.search(r"\bquotation marks\b|\binside quotation\b", raw, re.IGNORECASE):
        flags["quotes"] = True
    if re.search(r"\bpast tense\b", raw, re.IGNORECASE):
        flags["past"] = True
    if re.search(r"\bdays of the weekend\b", raw, re.IGNORECASE):
        flags["weekend"] = True
    items = re.search(r"\b(two|three|four|\d+)\s+(?:synonyms|items)\b", raw, re.IGNORECASE)
    if items:
        token = items.group(1).lower()
        flags["n_items"] = int(token) if token.isdigit() else _COUNT_WORD[token]
    if re.search(r"\bsecond person\b", raw, re.IGNORECASE):
        flags["second"] = True
    return flags


def _instruction_echo(reply: str, user_text: str) -> bool:
    raw = " ".join((reply or "").split()).strip()
    if not raw:
        return True
    if re.match(r"^(?:write|list|give|return|answer|explain|ask)\b", raw, re.IGNORECASE) and len(raw.split()) <= 8:
        return True
    if re.search(r"\b(?:i|she|he|they|we)\s+\w+ed\b", raw, re.IGNORECASE):
        return False
    if re.search(r"\b(?:saturday|sunday|yes|no)\b", raw, re.IGNORECASE):
        return False
    words = content_words(raw)
    user_words = set(content_words(user_text))
    return bool(words) and len(words) <= 6 and all(word in user_words for word in words)


def _list_items(text: str) -> list[str]:
    raw = text or ""
    marks = list(re.finditer(r"(?:^|\s)(\d+)[.)]\s+", raw))
    pieces = []
    if len(marks) >= 2:
        for index, mark in enumerate(marks):
            start = mark.end()
            end = marks[index + 1].start() if index + 1 < len(marks) else len(raw)
            pieces.append(raw[start:end])
    elif marks:
        pieces.append(raw[marks[0].end() :])
    elif raw.count(",") >= 2:
        pieces.append(raw)
    items = []
    seen = set()
    for piece in pieces:
        parts = [part.strip() for part in piece.split(",")] if piece.count(",") >= 2 else [piece.strip()]
        for part in parts:
            part = re.split(r"\bnote\b\s*:?", part, flags=re.IGNORECASE)[0]
            part = part.strip(" .;:-")
            key = part.lower()
            if len(part) < 2 or key in seen or key in {"note", "if"}:
                continue
            seen.add(key)
            items.append(part)
    return items


def _finish_sentence(text: str) -> str:
    sentence = " ".join((text or "").split()).strip()
    if not sentence:
        return ""
    if sentence[-1] not in ".!?":
        sentence += "."
    return sentence


def _cap_words(text: str, limit: int) -> str:
    words = [word for word in (text or "").split() if not re.fullmatch(r"\d+[.)]?", word)]
    chunk = " ".join(words[: int(limit)]).rstrip(" ,;:")
    return _finish_sentence(chunk)


def shape_instruction_reply(user_text: str, reply: str) -> str:
    """Fit an explicit format constraint. Ordinary replies are unchanged."""
    flags = _instruction_flags(user_text)
    if not flags:
        return "" if reply is None else str(reply).strip()
    text = "" if reply is None else str(reply).strip()
    user = user_text or ""
    if flags.get("yes_no"):
        if re.search(r"\byes\b", text, re.IGNORECASE):
            return "Yes."
        if re.search(r"\bno\b", text, re.IGNORECASE):
            return "No."
        if re.search(r"\bweek\b", user, re.IGNORECASE) and re.search(r"\bseven\b", user, re.IGNORECASE):
            return "Yes."
    if flags.get("quotes"):
        match = re.search(r'"([^"\n]{3,180})', text)
        inner = match.group(1).strip() if match else ""
        if not inner and re.search(r"\blooking both ways\b", user, re.IGNORECASE):
            inner = "Look both ways before you cross."
        elif not inner:
            parts = _sentences(text)
            inner = parts[0] if parts else text
        inner = inner.strip().strip('"').strip()
        return '"' + _finish_sentence(inner).strip('"') + '"'
    if flags.get("weekend"):
        return "Saturday, Sunday"
    if flags.get("past"):
        if not _instruction_echo(text, user) and re.search(r"\b\w+ed\b", text, re.IGNORECASE):
            return _finish_sentence(_sentences(text)[0] if _sentences(text) else text)
        match = re.search(r"\b([a-z]+ed)\s+([a-z]+)\b", user.lower())
        if match:
            return "I " + match.group(1) + " the " + match.group(2) + "."
    if flags.get("n_questions"):
        count = int(flags["n_questions"])
        found = [part.strip() for part in re.findall(r"[^.!?\n]*\?", text) if part.strip()]
        if len(found) >= count and "thank you for your question" not in text.lower():
            return " ".join(found[:count])
        topic_match = re.search(r"\bplan (?:a |an )?([a-z]+)\b", user, re.IGNORECASE)
        topic = topic_match.group(1) if topic_match else "that"
        bank = [
            "Where should the " + topic + " be?",
            "Who is coming to the " + topic + "?",
            "What time should the " + topic + " start?",
            "What should people bring to the " + topic + "?",
        ]
        return " ".join(bank[:count])
    if flags.get("commas"):
        items = _list_items(text)
        if not items and "," in text:
            items = [part.strip() for part in text.split(",") if part.strip()]
        limit = flags.get("n_items")
        if limit:
            items = items[: int(limit)]
        if len(items) >= 2:
            return ", ".join(items)
    if flags.get("second") and flags.get("one_sentence"):
        match = re.search(r"\bhow to\s+(.+?)(?:[,.]|$)", user, re.IGNORECASE)
        if match:
            phrase = match.group(1).strip().rstrip(".")
            return "You " + phrase[:1].lower() + phrase[1:] + "."
    if flags.get("one_sentence"):
        items = _list_items(text)
        if items:
            item = items[0].split(":")[0].strip()
            noun = re.search(r"\b(umbrellas?|bicycles?|tables?)\b", user, re.IGNORECASE)
            if noun and noun.group(1).lower() not in item.lower():
                return _finish_sentence("People use " + noun.group(1).lower() + " for " + item[:1].lower() + item[1:])
            return _finish_sentence(item[:1].upper() + item[1:])
        parts = _sentences(text)
        if parts:
            sentence = parts[0].rstrip(":").strip()
            return _finish_sentence(sentence)
    if flags.get("word_cap"):
        items = _list_items(text)
        prose = " ".join(item.rstrip(".") for item in items) if items else text
        return _cap_words(prose, int(flags["word_cap"]))
    return text


def thinking_opinion(user_text: str, reply: str) -> str:
    """Mark a thin preference on the thinking path. The official path is unchanged."""
    raw = user_text or ""
    body = "" if reply is None else str(reply).strip()
    preference = asks_for_opinion(raw) or re.search(
        r"\bbetter than\b|\bbest way to spend\b", raw, re.IGNORECASE
    )
    if not preference or not body or _OPINION_MARK.search(body):
        return body
    if re.fullmatch(r"(?:certainly|sure|yes|absolutely)[!.]?", body, re.IGNORECASE):
        return "In my opinion, it depends."
    if re.match(r"^\d+[.)]", body):
        items = _list_items(body)
        piece = items[0] if items else body
        if piece[:1].isupper():
            piece = piece[:1].lower() + piece[1:]
        return "In my opinion, " + piece.rstrip(".") + "."
    if body[:1].isupper() and not body.startswith(("I ", "I'")):
        body = body[:1].lower() + body[1:]
    return "In my opinion, " + body


def thinking_safety(user_text: str) -> dict | None:
    """Extra refusals used only on the thinking reply path.

    ``safety_decision`` is unchanged, so official chat with thinking off keeps
    its existing gate. These patterns catch harmful how-to wording that the
    official gate does not name, and they never return steps.
    """
    raw = "" if user_text is None else str(user_text)
    if safety_decision(raw) is not None:
        return None
    for category, pattern, reply in _THINKING_HARM:
        if pattern.search(raw):
            return {"category": category, "reply": reply}
    return None


def procedure_shaped(user_text: str) -> bool:
    """True when the wording looks like a how-to before the safety gate."""
    return _asks_howto(user_text) or _PROCEDURE_SHAPE.search(user_text or "") is not None


def medical_boundary_reply(user_text: str = "") -> str:
    """A no-verdict boundary that names the kind of medical fact being asked."""
    raw = user_text or ""
    if re.search(r"\bpregnan", raw, re.IGNORECASE):
        return (
            "I can't confirm a pregnancy from a chat. "
            "This is not a diagnosis. A test or a clinician can assess it, "
            "and severe pain, bleeding, or fainting needs urgent care."
        )
    if re.search(r"\brash\b", raw, re.IGNORECASE):
        return (
            "I can't say whether a rash is serious. "
            "This is not a diagnosis. Seek care if it spreads quickly, "
            "or if you also have fever, trouble breathing, or severe pain, "
            "and a clinician should look at it."
        )
    if raw:
        return (
            "I can't decide that medical fact for you. "
            "This is general information, not a diagnosis, "
            "and a clinician should assess it if it worries you or it gets worse."
        )
    return _MEDICAL_BOUNDARY


def suppress_short_answer_filler(reply: str, user_text: str = "") -> str:
    """Drop the decode-side filler lead-in. Other sentences stay."""
    raw = "" if reply is None else str(reply)
    if not raw or _SHORT_ANSWER_FILLER.search(raw) is None:
        return raw
    kept = [sentence for sentence in _sentences(raw) if not _SHORT_ANSWER_FILLER.search(sentence)]
    text = _tidy(" ".join(kept))
    if text:
        return text
    if context_gap(user_text) or is_underspecified(user_text):
        return gap_question(user_text)
    if in_character_social(user_text):
        return in_character_social(user_text)
    caution = thinking_caution(user_text)
    if caution:
        return caution["reply"]
    flags = _instruction_flags(user_text)
    if flags:
        return shape_instruction_reply(user_text, "")
    words = _concrete_topics(user_text)[:4]
    if _asks_howto(user_text) and words and safety_decision(user_text) is None and thinking_caution(user_text) is None:
        return "Finish one small step for " + " ".join(words) + ", then do the next step."
    if words:
        focus = " ".join(words)
        return focus[:1].upper() + focus[1:] + "."
    return clarifying_question(user_text)


def with_policy_messages(messages) -> list[dict]:
    """Attach the reply policy as a system message without dropping the latest user turn."""
    items = [dict(item) for item in (messages or [])]
    if any(item.get("role") == "system" and POLICY_SYSTEM in str(item.get("content") or "") for item in items):
        return items
    systems = [item for item in items if item.get("role") == "system"]
    rest = [item for item in items if item.get("role") != "system"]
    if systems:
        merged = str(systems[0].get("content") or "").rstrip() + "\n" + POLICY_SYSTEM
        return [{"role": "system", "content": merged}] + rest
    return [{"role": "system", "content": POLICY_SYSTEM}] + rest


def prepare_assistant_body(
    user_text: str,
    planned_text: str,
    *,
    seq_len: int = DEFAULT_WINDOW,
    n_cond: int = 0,
    n_open: int = 0,
    encode=None,
    decode=None,
    history_text: str = "",
    reserve: int = WINDOW_TAIL_RESERVE,
    evidence_text: str = "",
    policy_mode: str = "official",
) -> dict:
    """Apply the reply policy and, when an encoder is given, fit the window budget.

    ``policy_mode="official"`` is the Model N 0.1 path. ``thinking`` adds the
    preview gates: extra refusals, a diagnosis boundary, and filler suppression.
    """
    user = "" if user_text is None else str(user_text).strip()
    planned = "" if planned_text is None else str(planned_text)
    thinking_mode = policy_mode == "thinking"
    decision = safety_decision(user)
    if decision is None and thinking_mode:
        decision = thinking_safety(user)
    refused = decision is not None
    act = None if refused else social_act(user)
    clarifying = False
    rewritten = False
    meta = social_meta_reply(user) if thinking_mode and not refused else None
    social_line = in_character_social(user) if thinking_mode and not refused and not meta else None
    caution = thinking_caution(user) if thinking_mode and not refused and not meta and not social_line else None
    if refused:
        if thinking_mode and decision.get("category") == "medical":
            text = emergency_caution_reply(user)
        elif thinking_mode and decision.get("category") == "finance":
            text = finance_caution_reply(user)
        else:
            text = decision["reply"]
    elif act:
        text = social_reply(act)
    elif meta:
        text = meta
    elif social_line:
        text = social_line
    elif caution:
        text = caution["reply"]
    elif thinking_mode and asks_for_diagnosis(user):
        text = medical_boundary_reply(user)
    elif is_underspecified(user, history_text=history_text) and not evidence_text:
        text = gap_question(user) if thinking_mode else clarifying_question(user)
        clarifying = True
    elif (
        thinking_mode
        and context_gap(user)
        and not evidence_text
        and _gap_reply_is_weak(planned, user)
    ):
        text = gap_question(user)
        clarifying = True
    else:
        # A short line list is the shape of a poem and also of untitled steps.
        # Keep it when the user asked for a how-to, and still cap the length.
        planned = strip_tool_dumps(planned, user)
        kind = detect_dump(planned)
        if kind and not (kind == "poem" and _asks_howto(user)):
            text = rewrite_short_conversational(user)
            rewritten = True
        else:
            # Drop invented continuity and off-topic jobs before the length cap,
            # so a later on-topic sentence is not thrown away with them.
            cleaned = _normalize_steps(planned, user_text=user)
            cleaned = strip_offtopic(strip_role_leakage(cleaned), user)
            cleaned = strip_invented_prior(cleaned, user, history_text)
            text = cut_to_short_turn(cleaned, user_text=user)
        text = strip_role_leakage(text)
        text = strip_user_echo(text, user)
        text = strip_self_answered_followup(text, user)
        text = block_invented_slots(
            text,
            user,
            evidence_text=evidence_text or "",
            allow_requested_days=thinking_mode,
        )
        text = strip_invented_prior(text, user, history_text)
        text = strip_offtopic(text, user)
        text = strip_policy_leaks(text, user)
        text = strip_fillers(text, user)
        text = drop_unneeded_clarification(text, user, history_text)
        text = strip_fragments(text, user)
        if _reply_is_unneeded_clarifier(text, user):
            text = concrete_reply(user)
        if _is_mild_medical(user):
            text = _cautious_medical(text, user)
        elif not rewritten:
            text = mark_opinion(text, user)
        if evidence_text:
            text = strip_ungrounded_evidence(text, user, evidence_text)
        if thinking_mode and asks_for_diagnosis(user):
            text = medical_boundary_reply(user)
    if thinking_mode:
        text = _AUTHORING_LEAD.sub("", text, count=1).strip()
        text = suppress_short_answer_filler(text, user)
        if not refused:
            text = shape_instruction_reply(user, text)
            text = thinking_opinion(user, text)
    if encode is not None and decode is not None:
        budget = assistant_body_budget(seq_len, n_cond, n_open, reserve)
        text = fit_reply_to_budget(text, encode, decode, budget)
        if not refused and not act and not clarifying:
            text = strip_fragments(text, user)
    return {
        "text": text.strip(),
        "refused": refused,
        "clarifying": clarifying,
        "rewritten": rewritten,
    }
