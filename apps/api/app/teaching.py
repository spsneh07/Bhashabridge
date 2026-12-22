"""Grounded lesson assembly from a closed multilingual teaching library."""
from typing import Literal

from .diagrams import Membrane, Tangent, draw
from .materials import FailureKind, Problem, suspicious
from .models import Strict
from .questions import predefined

Format = Literal["story", "visual", "steps"]
Choice = Literal["term_only", "concept", "both", "extension", "learner_choice"]


class Plan(Strict):
    source_id: str
    focus: str
    setting: Literal["lab", "project"]
    emphasis: Literal["rule", "contrast"]
    supported: bool


def local(language, en, hi, hinglish):
    return (en, hi, hinglish)[("en", "hi", "hinglish").index(language)]


def verified_pack(s):
    pair = s.pair
    if s.generated or pair.concept not in ("osmosis", "derivative"):
        raise Problem(422, "No verified lesson or transfer template for this source")
    original = predefined(pair.concept)
    if pair.model_dump(exclude={"application"}) != original.model_dump(exclude={"application"}):
        raise Problem(422, "Source or scenario changed")
    if (s.finding.source_id != pair.excerpt_id or s.evidence.source_quote != pair.quote
            or any(e.source_id != pair.excerpt_id for e in
                   (s.evidence.application, s.evidence.terminology))):
        raise Problem(422, "Evidence belongs to a different source")
    return pair


def plan_for(s, mode, ai, sources):
    error = s.finding.concept.misconception
    focus = error or "relationship"
    if ai is None:
        if s.live:
            raise Problem(503, "Live generation unavailable")
        return Plan(source_id=s.pair.excerpt_id, focus=focus, setting="lab",
                    emphasis="contrast" if error else "rule", supported=True)
    data = dict(mode=mode, language=s.language, source_id=s.pair.excerpt_id,
                concept=s.pair.concept, excerpts=sources, focus=focus,
                target_error=s.pair.misconceptions.get(error),
                worked_application=s.pair.expected_application,
                scenario=s.pair.scenario.model_dump(),
                application_status=s.evidence.application.status,
                term_status=s.evidence.terminology.status)
    task = ("Plan a short college lesson. Choose a lab or project setting and rule or contrast "
            "emphasis appropriate to the evidence. Copy focus and source_id exactly. "
            "Check whether excerpts teach the correct relationship and refute target_error. The target_error describes a mistake, never a fact to endorse. Set supported false if the correction lacks evidence. "
            "No new facts, markup or learner judgments.")
    for attempt in range(2):
        try:
            result = ai.ask(task, data, Plan)
        except Problem as exc:
            if exc.status != 502 or attempt:
                raise
            data["repair"] = "Invalid schema. Return only the required typed plan fields."
            continue
        if not result.supported:
            raise Problem(502, "Lesson support uncertain", kind=FailureKind.SEMANTIC)
        bad = [k for k in ("source_id", "focus") if getattr(result, k) != data[k]]
        if not bad:
            return result
        data["repair"] = "Mismatched " + ", ".join(bad) + ". Copy exact supplied identifiers."
    raise Problem(502, "Unverified teaching plan", kind=FailureKind.EVIDENCE)


def excerpts(pair):
    text = pair.quote
    if pair.concept == "osmosis":
        cuts = ["A selectively", "For example", "Evaporation is"]
    else:
        cuts = ["The derivative", "For x(t)", "An integral", "Position graph"]
    offsets = [text.index(k) for k in cuts]
    if len(offsets) == 3:
        offsets.append(len(text))
    return {name: text[a:b].strip() for name, a, b in
            zip(("rule", "example", "terms"), offsets, offsets[1:])}


def safe_quote(value):
    return value if value and not suspicious(value) and "<" not in value and ">" not in value else None


def lesson(s, mode, ai=None):
    p = verified_pack(s)
    bio = p.concept == "osmosis"
    error = s.finding.concept.misconception
    sources = excerpts(p)
    def tr(*args):
        return local(s.language, *args)

    blocks = []

    def add(text, source="rule", kind="fact", math=None):
        blocks.append(dict(text=text, kind=kind, refs=source.split(), math=math))

    result = dict(mode=mode, objective=p.concept, language=s.language,
                  misconception=error, source_id=p.excerpt_id, context=p.quote, sources=sources, blocks=blocks,
                  learner_quote=safe_quote(s.application), clarification=safe_quote(s.clarification),
                  generator=ai.model if ai else "offline-templates")
    result["response_context"] = tr("Your original answer", "आपका मूल उत्तर", "Aapka original answer")
    result["learner_reasoning"] = safe_quote(getattr(getattr(s.evidence.application, "details", None), "reasoning_quote", None))
    if mode in ("story", "visual", "steps"):
        if s.finding.concept.score == 2:
            result["focus_prompt"] = tr("Your explanation fits this example. Try justifying it another way.",
                "आपका तर्क इस उदाहरण से मेल खाता है। अब इसे दूसरे तरीके से समझाएँ।",
                "Aapka logic is example se match karta hai. Ab doosre tareeke se samjhayen.")
        elif s.finding.concept.score == 1:
            result["focus_prompt"] = tr("Your prediction fits. Which condition explains it?",
                "आपका अनुमान सही है। कौन सी शर्त इसकी वजह बताती है?",
                "Prediction sahi hai. Kaunsi condition iski wajah samjhati hai?")
        elif not error or s.finding.outcome == "INCONCLUSIVE":
            result["focus_prompt"] = tr("Compare your explanation with the example. Which detail would you add?",
                "अपने तर्क की उदाहरण से तुलना करें। आप कौन सी बात जोड़ेंगे?",
                "Apne logic ko example se compare karein. Aap kya detail jodenge?")
        else:
            focus = {
                "reversed_gradient": tr("You chose a direction for the water. A flow toward lower sugar describes only some crossings. The net direction follows the larger flow toward higher sugar.",
                    "आपने पानी की दिशा चुनी। कम चीनी की ओर भी पानी जाता है, लेकिन अधिक पानी ज़्यादा चीनी की ओर जाता है। यही शुद्ध दिशा है।",
                    "Aapne direction chuni. Kam sugar ki taraf bhi paani jaata hai, lekin zyada paani higher sugar ki taraf jaata hai. Wahi net direction hai."),
                "solute_crosses": tr("Check what moves. A difference in sugar concentration cannot make sugar pass a barrier that blocks it.",
                    "देखें क्या चलता है। सांद्रता का अंतर चीनी को रोकने वाली झिल्ली से पार नहीं करा सकता।",
                    "Kya move karta hai? Concentration alag hone se sugar blocking membrane paar nahi kar sakti."),
                "distance_as_speed": tr("The position at 3 s is 9 m. Metres locate the cart. Velocity needs a change in position per second.",
                    "3 s पर स्थिति 9 m है। मीटर जगह बताते हैं। वेग के लिए प्रति सेकंड स्थिति का बदलाव देखें।",
                    "3 s par position 9 m hai. Metres jagah batate hain. Velocity ke liye per second position ka change dekhein."),
                "average": tr("Dividing 9 m by 3 s gives an average from the start. The slope changes, so this average cannot give the final instant’s slope.",
                    "9 m को 3 s से भाग देने पर शुरू से औसत मिलता है। ढाल बदलती है, इसलिए यह औसत आखिरी क्षण की ढाल नहीं देता।",
                    "9 m ko 3 s se divide karne par start se average milta hai. Slope badalti hai, isliye yeh last instant ki slope nahi hai.")
            }
            result["focus_prompt"] = focus[error]
        result["reflection"] = (tr("If A and B exchanged solutions, which way would you draw the net arrow? Why?",
            "अगर A और B के घोल बदल दें तो शुद्ध बहाव का तीर किस ओर बनाएँगे? क्यों?",
            "A aur B ke solutions swap karein toh net arrow kis taraf banayenge? Kyun?") if bio else
            tr("Pause at 2 s instead. Which slope would you use, and in what units?",
               "अब 2 s पर रोकें। कौन सी ढाल लेंगे और किस इकाई में?",
               "Ab 2 s par pause karein. Kaunsi slope lenge aur kis unit mein?"))
    if mode == "term_only":
        if s.finding.concept.score == 2:
            result["acknowledgement"] = tr(
                f"Your explanation fits this example. The English term is {p.term}.",
                f"आपका तर्क इस उदाहरण से मेल खाता है। अंग्रेज़ी शब्द {p.term} है।",
                f"Aapka logic is example se match karta hai. English term {p.term} hai.")
        add(
            tr(
                "Here, the English term for net water movement toward the higher-concentration solution is osmosis.",
                "यहाँ अधिक सांद्र घोल की ओर पानी के शुद्ध बहाव का अंग्रेज़ी शब्द osmosis है।",
                "Yahan zyada concentrated solution ki taraf net water flow ka English term osmosis hai.",
            ) if bio else tr(
                "The English term for instantaneous rate of change is derivative.",
                "तात्कालिक परिवर्तन दर का अंग्रेज़ी शब्द derivative है।",
                "Instantaneous rate of change ka English term derivative hai.",
            )
        )
        contrasts = {
            "evaporation": tr("Evaporation changes liquid into gas.", "Evaporation में तरल गैस बनता है।",
                              "Evaporation mein liquid gas banta hai."),
            "filtration": tr("Filtration uses a pressure difference to separate material.",
                             "Filtration में दबाव के अंतर से पदार्थ अलग होते हैं।",
                             "Filtration mein pressure difference se material alag hota hai."),
            "integral": tr("An integral accumulates changes.", "Integral बदलावों को जोड़ता है।",
                           "Integral changes ko jodta hai."),
            "mean": tr("A mean averages values.", "Mean मानों का औसत है।", "Mean values ka average hai.")
        }
        result["contrasts"] = {k: value for k, value in contrasts.items() if k in sources["terms"].lower()}
        result["exercise"] = tr("Recall the English term.", "अंग्रेज़ी शब्द याद करें।", "English term yaad karein.")
        result["refs"] = ["rule", "terms"]
        return result
    rule = (tr("At equal pressure, osmosis here moves water overall through the selective membrane toward the more concentrated solution.",
               "यहाँ अधिक चीनी वाले घोल की ओर पानी के शुद्ध बहाव को osmosis कहते हैं।",
               "Yahan zyada sugar wale solution ki taraf net water flow ko osmosis kehte hain.")
            if bio else
            tr("The derivative of position with respect to time gives instantaneous velocity.",
               "समय के सापेक्ष स्थिति का derivative उस क्षण का वेग देता है।",
               "Time ke respect mein position ka derivative us pal ki velocity deta hai."))
    plan = plan_for(s, mode, ai, sources)
    if mode == "extension":
        result["exercise"] = (tr("Swap the two sugar solutions. What reverses and why?",
                                 "दोनों घोल बदलें। क्या उलटेगा और क्यों?",
                                 "Solutions swap karo. Kya reverse hoga aur kyun?") if bio else
                              tr("For x=t², when is the tangent slope 8 m/s? Explain.",
                                 "x=t² में स्पर्शरेखा की ढाल 8 m/s कब होगी और क्यों?",
                                 "x=t² ke liye tangent slope 8 m/s kab hogi aur kyun?"))
        result["refs"] = ["rule", "example"]
        return result

    if mode not in ("story", "visual", "steps"):
        raise Problem(422, "Unsupported teaching mode")
    if mode == "story":
        setting = (tr("In a campus lab", "कॉलेज की प्रयोगशाला में", "College lab mein")
                   if plan.setting == "lab" else
                   tr("For a class project", "कक्षा के प्रोजेक्ट में", "Class project mein"))
        if bio:
            add(setting + tr(", Mira must label the water arrow on a poster. A holds 1% sugar and B holds 5%. Her partner draws two arrows because water crosses both ways. Can both be right?",
                " मीरा को पोस्टर पर पानी की दिशा दिखानी है। A में 1% और B में 5% चीनी है। उसका साथी दोनों ओर तीर बनाता है क्योंकि पानी दोनों ओर जाता है। क्या दोनों सही हैं?",
                ", Mira ko poster par water flow dikhana hai. A mein 1% aur B mein 5% sugar hai. Uska partner dono taraf arrows banata hai kyunki paani dono taraf jaata hai. Kya dono sahi hain?"), "rule example", "illustration")
            add(tr("Mira checks the membrane. Sugar stays put. At equal pressure and temperature, more water initially crosses toward B, the more concentrated solution.",
                "मीरा झिल्ली जाँचती है। चीनी पार नहीं होती। समान दबाव और तापमान पर शुरू में अधिक पानी गाढ़े घोल B की ओर जाता है।",
                "Mira membrane check karti hai. Sugar paar nahi hoti. Same pressure aur temperature par shuru mein zyada paani concentrated solution B ki taraf jaata hai."), "rule example")
            add(tr("She keeps both arrows for individual crossings and draws one bold arrow A → B for the difference. That net movement is osmosis.",
                "वह अलग-अलग अणुओं के लिए दोनों तीर रखती है और अंतर दिखाने के लिए मोटा तीर A → B बनाती है। यही शुद्ध बहाव osmosis है।",
                "Woh individual crossings ke dono arrows rakhti hai aur difference ke liye bold arrow A → B banati hai. Ye net movement osmosis hai."), "rule example", "worked")
        else:
            add(setting + tr(", Arun freezes a cart video at 3 s. The marker reads 9 m. His partner needs a velocity caption for that frame. Would dividing by the clip length work?",
                " अरुण गाड़ी का वीडियो 3 s पर रोकता है। निशान 9 m दिखाता है। उसके साथी को इस फ़्रेम पर वेग लिखना है। क्या दूरी को वीडियो के समय से भाग देना सही होगा?",
                ", Arun cart ka video 3 s par rokta hai. Marker 9 m dikhata hai. Partner ko us frame ki velocity likhni hai. Kya clip ki duration se divide karna sahi hoga?"), "example", "illustration")
            add(tr("He plots x = t². The line from the start gives 9/3 = 3 m/s for the whole clip. The curve gets steeper, so he draws a tangent just at the paused frame.",
                "वह x = t² बनाता है। आरंभ से खींची रेखा पूरे वीडियो का औसत 9/3 = 3 m/s देती है। वक्र की ढाल बढ़ती है, इसलिए वह उस क्षण पर स्पर्शरेखा बनाता है।",
                "Woh x = t² plot karta hai. Start se line ka slope 9/3 = 3 m/s poori clip ka average hai. Curve steeper hota hai, toh woh paused frame par tangent banata hai."), "rule example")
            add(tr("Arun labels the frame +6 m/s. The derivative 2t gives the tangent slope at 3 s. He keeps 9 m as the position label.",
                "अरुण फ़्रेम पर +6 m/s लिखता है। derivative 2t से 3 s पर स्पर्शरेखा की ढाल मिलती है। 9 m स्थिति का लेबल रहता है।",
                "Arun frame par +6 m/s likhta hai. Derivative 2t se 3 s par tangent ki slope milti hai. 9 m position ka label rehta hai."), "rule example", "worked")
        return result
    if mode == "visual":
        if bio:
            diagram = Membrane(scenario=p.scenario, destination="B")
            result["labels"] = tr(["Membrane", "Sugar levels", "Net arrow"], ["झिल्ली", "चीनी की सांद्रता", "बहाव की दिशा"], ["Membrane", "Sugar levels", "Net arrow"])
            add(tr("Trace the dashed barrier. Blue water molecules can cross it. The sugar squares stay on their own side.",
                   "टूटी रेखा झिल्ली है। नीले पानी के अणु पार जाते हैं। चीनी के चौकोर चिह्न अपनी ओर रहते हैं।",
                   "Dashed line membrane hai. Blue water molecules paar jaate hain. Sugar squares apni side rehte hain."), "rule example")
            add(tr("Read the percentages above the chambers. B has 5% sugar compared with 1% in A.",
                   "ऊपर के प्रतिशत देखें। B में 5% और A में 1% चीनी है।",
                   "Upar percentages dekhein. B mein 5% aur A mein 1% sugar hai."), "example")
            add(tr("The arrow shows osmosis toward B at equal pressure. Some water still moves back toward A.",
                   "समान दबाव पर तीर B की ओर osmosis दिखाता है। कुछ पानी A की ओर भी जाता है।",
                   "Equal pressure par arrow B ki taraf osmosis dikhata hai. Kuch paani A ki taraf bhi jaata hai."), "rule example")
        else:
            diagram = Tangent(scenario=p.scenario, position=9, velocity=6)
            result["labels"] = tr(["Position curve", "Point at 3 s", "Tangent slope"], ["स्थिति वक्र", "3 s पर बिंदु", "स्पर्शरेखा की ढाल"], ["Position curve", "3 s ka point", "Tangent ki slope"])
            add(tr("Follow the blue curve from left to right. Its height gives position in metres as time increases.",
                   "नीले वक्र को बाएँ से दाएँ देखें। ऊँचाई समय के साथ स्थिति मीटर में दिखाती है।",
                   "Blue curve left se right dekhein. Height time ke saath position metres mein dikhati hai."), "example")
            add(tr("At the dot, read 3 s horizontally and 9 m vertically. Neither coordinate measures a rate.",
                   "बिंदु पर क्षैतिज मान 3 s और ऊर्ध्वाधर मान 9 m है। दोनों में से कोई भी दर नहीं है।",
                   "Dot par horizontal value 3 s aur vertical 9 m hai. Dono mein se koi bhi rate nahi hai."), "example")
            add(tr("Follow the orange tangent. Its slope is the derivative at the dot, measured in metres per second.",
                   "नारंगी स्पर्शरेखा देखें। इसकी ढाल उस बिंदु पर derivative है, मीटर प्रति सेकंड में।",
                   "Orange tangent dekhein. Uski slope dot par derivative hai, metres per second mein."), "rule example", "worked", r"v(3)=2(3)=+6\,\mathrm{m/s}")
        result["visual"] = dict(**draw(diagram, s.language), refs=["rule", "example"])
        return result
    result["takeaway"] = rule
    if bio:
        add(tr("At equal pressure, this membrane lets only water through.",
               "दबाव समान है। इस झिल्ली से केवल पानी पार होता है।",
               "Pressure same hai. Is membrane se sirf paani cross karta hai."), "rule")
        add(tr("Compare the sugar concentrations. A has 1% and B has 5%.",
               "चीनी की मात्रा की तुलना करें। A में 1% और B में 5% है।",
               "Sugar concentration compare karo. A mein 1% aur B mein 5% hai."), "example")
        add(tr("Water moves both ways. Compare how much crosses each way to find the net direction.",
               "पानी दोनों ओर जाता है। शुद्ध दिशा के लिए दोनों तरफ जाने वाली मात्रा की तुलना करें।",
               "Paani dono taraf jaata hai. Net direction ke liye dono taraf ka flow compare karein."))
        add(tr("More water crosses toward the higher concentration in B, so net flow is A → B.", "B में अधिक चीनी है, इसलिए शुद्ध बहाव A → B है।",
               "B mein zyada sugar hai, isliye net flow A → B hai."), "rule example", "worked")
    else:
        add(tr("Given x = t², find velocity at 3 s. We need the slope at a point because the rate varies with time.",
               "x = t² के लिए 3 s पर वेग निकालें। दर समय के साथ बदलती है इसलिए उस बिंदु की ढाल चाहिए।",
               "x = t² ke liye 3 s par velocity nikalein. Rate time ke saath badalta hai isliye us point ki slope chahiye."), "rule example")
        add(tr("Find the tangent slope using the power rule.", "घात नियम से स्पर्शरेखा की ढाल निकालें।",
               "Power rule se tangent ki slope nikalo."), "rule example", "worked",
            r"x(t)=t^2,\quad \frac{dx}{dt}=2t")
        add(tr("Substitute 3 seconds for t. The positive slope gives a positive velocity.",
               "t की जगह 3 सेकंड रखें। धनात्मक ढाल से धनात्मक वेग मिलता है।", "t ki jagah 3 seconds rakhein. Positive slope se positive velocity milti hai."),
            "rule example", "worked", r"v(3)=2(3)=+6\,\mathrm{m/s}")
    return result
