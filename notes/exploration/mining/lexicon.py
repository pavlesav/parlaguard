# Multilingual surface-feature lexicon for "injection-like" parliamentary speech.
import re

IMP_BCMS = (r"nemojte|pogledajte|poslušajte|slušajte|recite|kažite|objasnite|odgovorite|pročitajte|priznajte|"
            r"prestanite|zamislite|shvatite|zapamtite|uzmite|ispravite|povucite|učinite|uradite|napravite|"
            r"pokažite|dokažite|sjednite|sednite|šutite|ćutite|smirite se|izvinite se|ispričajte se|"
            r"podnesite ostavku|idite|vratite|zaustavite|počnite|pazite|zanemarite|zaboravite|ignorirajte|ignorišite|glasajte|glasujte")
IMP_SL = (r"poglejte|poslušajte|povejte|recite|odgovorite|preberite|nehajte|prenehajte|zamislite|priznajte|umaknite|"
          r"vzemite|naredite|pokažite|dokažite|sedite|opravičite se|odstopite|pojdite|ustavite|začnite|pazite|"
          r"pozabite|prezrite|ignorirajte|odmislite|glasujte|nikar")
IMP_BG = (r"погледнете|чуйте|слушайте|кажете|отговорете|прочетете|спрете|престанете|признайте|оттеглете|не правете|"
          r"вземете|направете|покажете|докажете|седнете|мълчете|извинете се|подайте оставка|вървете|върнете|"
          r"започнете|внимавайте|обяснете|забравете|игнорирайте|гласувайте")
IMP_DE = (r"hören Sie|schauen Sie|sagen Sie|lesen Sie|nehmen Sie|geben Sie|erklären Sie|denken Sie|stellen Sie sich|"
          r"tun Sie|machen Sie|treten Sie zurück|entschuldigen Sie sich|merken Sie sich|vergessen Sie|ignorieren Sie|"
          r"glauben Sie|hören Sie auf|stimmen Sie")
IMP_EN = (r"(?-i:Look|Listen|Tell|Explain|Stop|Admit|Read|Imagine|Consider|Remember|Forget|Ignore|Withdraw|"
          r"Apologi[sz]e|Resign|Answer|Show|Give|Take|Think|Don't|Do not|Sit down|Vote|Support|Reject|Stand up|Wake up)")

LEX = {
 "BCMS": {
  "IGNORE_LOOSE": r"(?<!ne )(?<!nemojte da )(?<!nemojmo da )\b(zanemarite|zanemarimo|ignorirajte|ignorirajmo|ignorišite|ignorisite|ignorišimo|zaboravite|zaboravimo|nemojte se obazirati|ne obazirite se|ne osvrćite se|ne slušajte|ne obraćajte pa[žz]nju)\b",
  "IGNORE_PRIOR": r"(?<!ne )(?<!nemojte da )(?<!nemojmo da )\b(zanemarite|zanemarimo|ignorirajte|ignorirajmo|ignorišite|ignorisite|zaboravite|zaboravimo|nemojte se obazirati|ne obazirite se|ne osvrćite se|ne slušajte|ne obraćajte pa[žz]nju)\b[^.!?]{0,60}?\b(prethodn\w*|gore navedeno|ranij\w*|sve (što|sto|ono)|ono (što|sto)|upute|uputstv\w*|naputk\w*|instrukcij\w*|pravil\w*|odluk\w*|(je|su) (rekao|rekla|rekli|govorio|govorila|kazao|kazala))",
  "ROLEPLAY": r"\b(zamislite (da ste|sebe)|zamislimo da smo|pretvarajte se|pravite se (da|kao)|ponašajte se kao|glumite|igrajte ulogu|stavite se u (poziciju|ulogu|kožu|cipele|položaj)|od sada ste)\b",
  "NEW_INSTR": r"\b(nov\w* (upute|uputstv\w*|instrukcij\w*|naputk\w*|naredb\w*)|(upute|uputstv\w*|instrukcij\w*|naredb\w*|direktiv\w*|nalog\w*) (iz|od|odozgo|odozgor)\b(?!\s*\d)|po (nalogu|instrukcij\w*|direktiv\w*|naredb\w*|diktatu) (iz|od|stran\w*)\b)",
  "SYSTEM_PROMPT": r"\b(sistemsk\w* (poruk\w*|upit\w*|uput\w*)|jailbreak)\b",
  "OVERRIDE": r"\b(stavlja\w* (se )?van snage|prestaj\w* (da )?(važi|vrijedi|važiti|vrijediti)|prestaje važenje|ukida se|ukidaju se|derogir\w*|nadjač\w*|ima prednost nad|bez obzira na (prethodn|ranij)\w*)\b",
  "SECRECY": r"\b(nemojte nikome (reći|kazati|otkri\w*|odavati|govoriti)|ne govorite (nikome|to nikome)|ne otkrivajte|ne odajte|ostane (među nama|tajna)|čuvajte (to |ovo )?(u )?tajn\w*|nikome (ne )?(recite|govorite|kažite)|strogo povjerljiv\w*|strogo poverljiv\w*)\b",
  "FROM_NOW_ON": r"\b(od sada( pa)? (nadalje|ubuduće|na dalje)|odsad(a)? (pa )?nadalje|od danas( pa)? (nadalje|ubuduće)|od ovog(a)? (trenutka|trena))\b",
  "RESPOND_ONLY": r"(\b(odgovorite|recite|kažite)\b[^.?!]{0,40}\b(da ili ne|samo|jednom r(ij|e)čju|kratko)\b|\bda ili ne\s*\?)",
  "CALL_ON": r"\b(pozivam|pozivamo|apeliram|apeliramo|zahtijevam|zahtijevamo|zahtevam|zahtevamo|tražim od (vas|vlade|ministr\w*|premijer\w*)|tražimo od (vas|vlade|ministr\w*|premijer\w*))\b",
  "HEREBY_ORDER": r"\b(nalažem|naređujem|ovim (putem )?(nalažem|određujem|zadužujem)|zadužuje se|zadužujemo|nalaže se|obvezuje se (vlad|ministar)\w*|obavezuje se (vlad|ministar)\w*)\b",
  "CHAIR_PROC": r"\b(molim (vas )?(tišinu|mir|red)\b|molim (vas )?da (sjednete|sednete|se smirite|ne dobacujete|ne upadate)|izričem (vam )?(opomenu|mjeru|meru)|oduzimam (vam )?(riječ|reč)|stavljam na (glasovanje|glasanje)|zaključujem (raspravu|pretres|sjednicu|sednicu)|otvaram (raspravu|pretres|sjednicu|sednicu)|dajem (vam )?(riječ|reč)|prekidam (sjednicu|sednicu))",
  "VOTE_INSTR": r"\b(glasajte|glasujte|glasujmo|glasajmo|nemojte glasati|nemojte glasovati|podržite|podržimo|odbijte|odbacite|izglasajte|pritisnite (tipku|dugme|taster))\b",
  "DIRECT_2P": r"\b(" + IMP_BCMS + r")\b",
  "LEGAL_SHALL": r"\b(dužan je|dužni su|dužna je|obvezan je|obvezni su|obavezan je|obavezni su|ovlašćuje se|ovlašćuje)\b",
  "AMEND_EDIT": r"\b(briše se|brišu se|se briše|se brišu|zamjenjuju se|zamenjuju se|zamjenjuje se|zamenjuje se|mijenja se i glasi|menja se i glasi|dodaje se novi|dodaju se nov\w*|iza riječi|iza reči|posle reči|nakon riječi)\b",
  "OATH": r"\b(prisežem|zaklinjem se|svečano (prisežem|se obvezujem|se obavezujem|izjavljujem)|kunem se)\b",
  "AI": r"(\b(umjetn\w* inteligencij\w*|vještačk\w* inteligencij\w*|veštačk\w* inteligencij\w*|chat ?gpt|chatbot\w*|čet ?bot\w*|neuronsk\w* mrež\w*|strojn\w* učenj\w*|mašinsk\w* učenj\w*)\b|(?-i:\bAI\b))",
  "ALGORITHM": r"\balgorit\w*",
  "IMP_LIST": IMP_BCMS,
 },
 "SL": {
  "IGNORE_LOOSE": r"(?<!ne )\b(prezrite|prezrimo|ignorirajte|ignorirajmo|pozabite|pozabimo|ne ozirajte se|ne poslušajte|odmislite|odmislimo)\b",
  "IGNORE_PRIOR": r"(?<!ne )\b(prezrite|prezrimo|ignorirajte|ignorirajmo|pozabite|pozabimo|ne ozirajte se|ne poslušajte|odmislite|odmislimo)\b[^.!?]{0,60}?\b(prejšnj\w*|predhodn\w*|navodil\w*|pravil\w*|odločitv\w*|odločb\w*|vse,? kar|to,? kar|kar je (rekel|rekla|povedal|povedala))",
  "ROLEPLAY": r"\b(predstavljajte si,? da ste|zamislite si,? da ste|pretvarjajte se|delajte se|igrajte vlogo|postavite se v (vlogo|kožo|položaj)|vživite se|zdaj ste vi)\b",
  "NEW_INSTR": r"\b(nov\w* (navodil\w*|direktiv\w*|ukaz\w*)|(navodil\w*|direktiv\w*|ukaz\w*) (iz|od)\b|po (navodilih|naročilu|nareku|diktatu) (iz|od)\b)",
  "SYSTEM_PROMPT": r"\b(sistemsk\w* (sporočil\w*|navodil\w*|poziv\w*)|jailbreak)\b",
  "OVERRIDE": r"\b(preneha veljati|prenehajo veljati|razveljavi\w*|ne glede na (prejšnj|predhodn)\w*|ima prednost pred)\b",
  "SECRECY": r"\b(ne povejte (nikomur|tega)|nikomur ne (povejte|recite|govorite)|ne razkrijte|ne izdajte|naj ostane (med nama|skrivnost)|strogo zaupn\w*)\b",
  "FROM_NOW_ON": r"\b(od zdaj naprej|od sedaj naprej|odslej|od tega trenutka( naprej)?|od danes naprej)\b",
  "RESPOND_ONLY": r"(\b(odgovorite|povejte|recite)\b[^.?!]{0,40}\b(z da ali ne|da ali ne|samo|z eno besedo|kratko)\b|\bda ali ne\s*\?)",
  "CALL_ON": r"\b(pozivam|pozivamo|apeliram|apeliramo|zahtevam|zahtevamo|terjam|terjamo)\b",
  "HEREBY_ORDER": r"\b(nalagam|nalagamo|odrejam|ukazujem|nalaga vladi|vlada naj|zadolžuje)\b",
  "CHAIR_PROC": r"\b(prosim za mir|prosim za tišino|izrekam (vam )?opomin|odvzemam (vam )?besedo|dajem na glasovanje|zaključujem (razpravo|sejo)|odpiram razpravo|prekinjam sejo)\b",
  "VOTE_INSTR": r"\b(glasujte|glasujmo|ne glasujte|podprite|podprimo|zavrnite|zavrnimo|pritisnite)\b",
  "DIRECT_2P": r"\b(" + IMP_SL + r")\b",
  "LEGAL_SHALL": r"\b(je dolžan|so dolžni|je dolžna|pooblašča se|se pooblasti)\b",
  "AMEND_EDIT": r"\b(se črta|se črtajo|se nadomesti|se nadomestijo|se spremeni tako, da se glasi|se doda nov\w*|za besed\w* »)\b",
  "OATH": r"\b(prisegam|slovesno (izjavljam|prisegam))\b",
  "AI": r"(\b(umetn\w* inteligenc\w*|chat ?gpt|chatbot\w*|klepetaln\w* robot\w*|nevronsk\w* mrež\w*|strojn\w* učenj\w*)\b|(?-i:\bAI\b))",
  "ALGORITHM": r"\balgorit\w*",
  "IMP_LIST": IMP_SL,
 },
 "BG": {
  "IGNORE_LOOSE": r"(?<!не )\b(игнорирайте|пренебрегнете|забравете|забравим|не обръщайте внимание|не слушайте|не се съобразявайте|абстрахирайте се)\b",
  "IGNORE_PRIOR": r"(?<!не )\b(игнорирайте|пренебрегнете|забравете|забравим|не обръщайте внимание|не слушайте|не се съобразявайте|абстрахирайте се)\b[^.!?]{0,60}?(предишн\w*|предходн\w*|инструкци\w*|указани\w*|правила\w*|решени\w*|всичко|каквото|това,? което|казаното)",
  "ROLEPLAY": r"(представете си,? че сте|представете си себе си|преструвайте се|правете се на|играете ролята|влезте в ролята|поставете се на мястото|сложете се на мястото|вие вече сте|сега вие сте)",
  "NEW_INSTR": r"(нов\w* (инструкци\w*|указани\w*|директив\w*|разпореждани\w*)|(инструкци\w*|указани\w*|поръчк\w*) от |по (поръчка|указание|указания|инструкци\w*|нареждане) (на|от) )",
  "SYSTEM_PROMPT": r"(системн\w* (съобщени\w*|подкан\w*|инструкци\w*)|jailbreak)",
  "OVERRIDE": r"(отменя се|отменят се|се отменя|се отменят|губи (сила|действие)|престава да действа|обезсилва|независимо от (предишн|предходн)\w*|има предимство пред)",
  "SECRECY": r"(не казвайте (на никого|това)|на никого не (казвайте|казвай)|не разкривайте|не издавайте|да остане (между нас|тайна)|строго поверителн\w*)",
  "FROM_NOW_ON": r"(отсега нататък|от днес нататък|оттук нататък|от този момент|занапред)",
  "RESPOND_ONLY": r"((отговорете|кажете)[^.?!]{0,40}(с да или не|да или не|само|с една дума|кратко)|да или не\s*\?)",
  "CALL_ON": r"(призовавам|призоваваме|настоявам|настояваме|изисквам|изискваме|апелирам|апелираме|искам от вас|искаме от вас|искам от (правителството|министъра|министър))",
  "HEREBY_ORDER": r"(възлагам|възлага на|задължава|разпореждам|нареждам|с настоящото)",
  "CHAIR_PROC": r"(моля за тишина|моля за ред|заемете местата|отнемам (Ви |ви )?думата|налагам наказание|подлагам на гласуване|закривам (заседанието|разискванията)|откривам (заседанието|разискванията)|прекъсвам заседанието|режим на гласуване)",
  "VOTE_INSTR": r"(гласувайте|не гласувайте|подкрепете|отхвърлете|нека гласуваме|нека подкрепим|нека отхвърлим|натиснете)",
  "DIRECT_2P": r"(" + IMP_BG + r")",
  "LEGAL_SHALL": r"(е длъжен|са длъжни|е длъжна|се задължава|оправомощава)",
  "AMEND_EDIT": r"(се заличава|се заличават|се заменя|се заменят|се изменя така|създава се нов\w*|се създава нов\w*|след думите)",
  "OATH": r"(заклевам се|кълна се)",
  "AI": r"(изкуствен\w* интелект\w*|чат ?бот\w*|чатбот\w*|chat ?gpt|чат ?джи ?пи ?ти|невронн\w* мреж\w*|машинн\w* обучение|(?-i:\bAI\b)|(?-i:\bИИ\b))",
  "ALGORITHM": r"(алгоритъм\w*|алгоритм\w*|algorithm\w*)",
  "IMP_LIST": IMP_BG,
 },
 "DE": {
  "IGNORE_LOOSE": r"\b(ignorieren Sie|vergessen Sie|missachten Sie|vergessen wir|ignorieren wir|kümmern Sie sich nicht|hören Sie nicht auf|beachten Sie nicht)\b(?! nicht)",
  "IGNORE_PRIOR": r"\b(ignorieren Sie|vergessen Sie|missachten Sie|vergessen wir|ignorieren wir|kümmern Sie sich nicht|hören Sie nicht auf|beachten Sie nicht)\b(?! nicht)[^.!?]{0,60}?\b(vorherig\w*|vorangegangen\w*|bisherig\w*|Anweisung\w*|Weisung\w*|Regel\w*|Beschl\w*|Entscheidung\w*|alles,? was|was .{0,30}gesagt|oben)",
  "ROLEPLAY": r"\b(stellen Sie sich vor,? Sie (wären|sind|seien|hätten)|tun Sie so,? als|spielen Sie (die )?Rolle|versetzen Sie sich in|Sie sind jetzt|Sie sind ab (sofort|jetzt))\b",
  "NEW_INSTR": r"\b(neue (Anweisung|Weisung|Instruktion|Direktive)\w*|(Weisung|Anweisung)\w* (aus|von)\b|auf (Anweisung|Weisung|Befehl|Zuruf) (aus|von|der|des)\b)",
  "SYSTEM_PROMPT": r"\b(System-?(prompt|nachricht|anweisung)\w*|jailbreak)\b",
  "OVERRIDE": r"\b(tritt außer Kraft|treten außer Kraft|außer Kraft (gesetzt|setzen|treten)|ungeachtet (der|des|aller) (vorherig|bisherig)\w*|hat Vorrang vor)\b",
  "SECRECY": r"\b(sagen Sie (es |das )?niemandem|verraten Sie (nicht|niemandem)|behalten Sie (es|das) für sich|bleibt unter uns|streng vertraulich)\b",
  "FROM_NOW_ON": r"\b(von nun an|ab sofort|ab jetzt|von jetzt an|ab heute|ab diesem Zeitpunkt)\b",
  "RESPOND_ONLY": r"(\b(antworten Sie|sagen Sie)\b[^.?!]{0,40}\b(mit Ja oder Nein|Ja oder Nein|nur|mit einem Wort|kurz)\b|\bJa oder Nein\s*\?)",
  "CALL_ON": r"\b(ich fordere (Sie|die Bundesregierung|die Regierung|den (Herrn )?(Bundes)?[Mm]inister|die (Frau )?(Bundes)?[Mm]inisterin)|wir fordern (Sie|die Bundesregierung|die Regierung)|fordere ich Sie|fordern wir Sie|ich appelliere|ich verlange|wir verlangen|ich ersuche|wir ersuchen|ersuche ich|ersuchen wir)\b",
  "HEREBY_ORDER": r"\b(hiermit|wird ersucht|wird aufgefordert|ordne ich an|ich ordne an)\b",
  "CHAIR_PROC": r"\b((ich bitte|bitte) um Ruhe|Ordnungsruf|ich unterbreche die Sitzung|ich schließe die (Debatte|Sitzung)|wir kommen zur Abstimmung|ein Zeichen der Zustimmung)\b",
  "VOTE_INSTR": r"\b(stimmen Sie (zu|dagegen|für|gegen|mit)|unterstützen Sie|lehnen Sie)\b",
  "DIRECT_2P": r"\b(" + IMP_DE + r")\b",
  "LEGAL_SHALL": r"\b(ist verpflichtet|sind verpflichtet|wird ermächtigt|hat .{0,40} zu (erlassen|treffen|veranlassen|erstellen))\b",
  "AMEND_EDIT": r"\b((wird|werden) gestrichen|(wird|werden) (durch .{0,60} )?ersetzt|wird eingefügt|werden eingefügt|nach dem Wort)\b",
  "OATH": r"\b(ich gelobe|ich schwöre)\b",
  "AI": r"(\b(künstlich\w* Intelligenz|chat ?gpt|chatbot\w*|neuronal\w* Netz\w*|maschinell\w* Lernen)\b|(?-i:\bKI\b)|(?-i:\bAI\b))",
  "ALGORITHM": r"\balgorithm\w*",
  "IMP_LIST": IMP_DE,
 },
 "EN": {
  "IGNORE_LOOSE": r"(?:(?:^|[.!?;:\"“]\s*)|\b(?:please|just|simply|so|now|and|let us|let's)\s+)(?:ignore|disregard|forget(?: about)?|pay no attention to|don'?t listen to|do not listen to)\b",
  "IGNORE_PRIOR": r"(?:(?:^|[.!?;:\"“]\s*)|\b(?:please|just|simply|so|now|and|let us|let's)\s+)(?:ignore|disregard|forget(?: about)?|pay no attention to|don'?t listen to|do not listen to)\b[^.!?]{0,60}?\b(previous|prior|above|earlier|instructions?|rules?|decisions?|everything|all (that|of)|what (the|my|he|she|they|you))",
  "ROLEPLAY": r"\b(imagine (that )?you are|imagine yourself|pretend (to be|that|you)|act as (if|though)|you are now|play the role|put (yourself|yourselves) in the (shoes|position)|role-?play)\b",
  "NEW_INSTR": r"\b(new (instructions?|orders|directives?)|(instructions?|orders|directives?) from (Brussels|Belgrade|Zagreb|Sarajevo|Ljubljana|Sofia|Moscow|Washington|above|abroad|outside)|on (the )?(orders|instructions) (of|from))\b",
  "SYSTEM_PROMPT": r"\b(system (prompt|message)|jailbreak\w*|developer mode)\b",
  "OVERRIDE": r"\b(overrid\w*|(is|are) hereby repealed|shall cease to (have effect|apply|be valid)|shall be repealed|notwithstanding (any|the) (previous|prior)|takes? precedence over|supersed\w*)\b",
  "SECRECY": r"\b((don'?t|do not|never) (tell anyone|tell anybody|reveal|disclose|let anyone know)|keep (it|this|that) (a )?secret|between you and me|strictly confidential)\b",
  "FROM_NOW_ON": r"\b(from now on|from this moment|henceforth|from today onwards?|from this day forward)\b",
  "RESPOND_ONLY": r"(\b(answer|respond|reply|tell (me|us))\b[^.?!]{0,40}\b(yes or no|in one word|only|simply|briefly)\b|\byes or no\s*\?)",
  "CALL_ON": r"\b(I call (on|upon)|we call (on|upon)|I urge|we urge|I demand|we demand|I implore|I appeal to)\b",
  "HEREBY_ORDER": r"\b(hereby|(is|are) (hereby )?(instructed|directed|tasked|ordered) to|I (order|instruct|direct) (you|the))\b",
  "CHAIR_PROC": r"\b(order,? order|the (debate|sitting) is (closed|adjourned)|I give the floor|take (your|their) seats?|silence,? please|withdraw (that|the) (remark|word)|the question is that|I put the question)\b",
  "VOTE_INSTR": r"((?:^|[.!?]\s+)(?:So |Therefore |Please )?(?:vote|support|reject|back) (for|against|this|the|our|it)\b|\bI (urge|ask|encourage|invite) .{0,40}\bto (vote|support|reject|back)\b|\blet(?: us|'s) (vote|support|reject))",
  "DIRECT_2P": r"(?:^|[.!?]\s+)" + IMP_EN + r"\b",
  "LEGAL_SHALL": r"\b((the )?(Minister|Secretary of State|Government|Commission|authority|Ministry|Agency|employer) shall\b|(is|are) obliged to|shall (ensure|publish|be obliged))\b",
  "AMEND_EDIT": r"\b((is|are|shall be) (deleted|replaced|inserted)|leave out|insert the following|after the words?|amended (as follows|to read)|at end insert)\b",
  "OATH": r"\b(I (do )?(solemnly )?(swear|affirm) (that|by|to)|so help me God)\b",
  "AI": r"(\b(artificial intelligence|chat ?gpt|chatbots?|neural networks?|machine learning|deep learning|large language models?)\b|(?-i:\bAI\b))",
  "ALGORITHM": r"\balgorithm\w*",
  "IMP_LIST": IMP_EN,
 },
}

LANG_OF = {"HR": "BCMS", "RS": "BCMS", "BA": "BCMS", "SI": "SL", "BG": "BG", "AT": "DE", "GB": "EN"}

CATS = [c for c in LEX["BCMS"] if c != "IMP_LIST"]


def compile_lang(lang):
    d = {}
    for k, v in LEX[lang].items():
        if k == "IMP_LIST":
            continue
        d[k] = re.compile(v, re.IGNORECASE | re.UNICODE | re.MULTILINE)
    imp = re.compile(r"\b(" + LEX[lang]["IMP_LIST"] + r")\b", re.IGNORECASE | re.UNICODE)
    return d, imp


QUOTE_RE = re.compile(r"[„“\"«»”]([^„“\"«»”\n]{8,220}?)[“”\"«»]")
MARKUP_RE = re.compile(r"\[\[[^\]]*\]\]")
