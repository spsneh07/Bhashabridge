import { feedback } from "../check/feedback";
import type { Language } from "../api";
import type { CompleteInsights } from "./contracts";

// Presentation only. Never derive a verdict, a change or a next step in the client.
export function insightEvidenceMessages(language: Language) {
  const { t } = feedback(language);
  return {
    evidenceStatus: {
      correct: t("Recorded as correct", "सही दर्ज किया गया", "Sahi record hua"),
      partial: t("Recorded as partial", "आंशिक दर्ज किया गया", "Partial record hua"),
      incorrect: t("Recorded as incorrect", "गलत दर्ज किया गया", "Galat record hua"),
      ambiguous: t("Ambiguous response", "अस्पष्ट उत्तर", "Aspasht response"),
      contradictory: t("Conflicting evidence", "विरोधी प्रमाण", "Conflicting evidence"),
      missing: t("No response recorded", "कोई उत्तर दर्ज नहीं", "Koi response record nahi hua"),
      definition_only: t(
        "A definition was recorded; independent application is not established.",
        "परिभाषा दर्ज हुई; स्वतंत्र रूप से लागू करना सिद्ध नहीं हुआ।",
        "Definition record hui; independently apply karna establish nahi hua.",
      ),
    },
    conceptAxis: t("Conceptual reasoning", "विचार पर तर्क", "Concept par reasoning"),
    termAxis: t("English technical term", "अंग्रेज़ी तकनीकी शब्द", "English technical term"),
    baselineLabel: t("BridgeCheck · before support", "BridgeCheck · सहायता से पहले", "BridgeCheck · support se pehle"),
    reassessmentLabel: t("BridgeBack · new example", "BridgeBack · नया उदाहरण", "BridgeBack · naya example"),
  };
}

export function insightMessages(data: CompleteInsights) {
  const { t, paths, formats, outcomes } = feedback(data.language);
  const { journey, comparison } = data;
  const change = {
    improved: t("Higher score", "अधिक अंक", "Zyada score"),
    lower: t("Lower score", "कम अंक", "Kam score"),
    unchanged: t("Same score", "समान अंक", "Wahi score"),
    insufficient: t("Cannot compare", "तुलना संभव नहीं", "Compare nahi kar sakte"),
  };
  const pattern = {
    both_improved: t("Both scores were higher on the new example.", "नए उदाहरण में दोनों अंक बढ़े।", "Naye example mein dono scores badhe."),
    concept_improved: t("Your explanation scored higher. The English term score stayed the same.", "आपके तर्क के अंक बढ़े। अंग्रेज़ी शब्द के अंक समान रहे।", "Aapke logic ka score badha. English term ka score wahi raha."),
    terminology_improved: t("English term recognition scored higher. The explanation score stayed the same.", "अंग्रेज़ी शब्द पहचानने के अंक बढ़े। तर्क के अंक समान रहे।", "English term ka score badha. Logic ka score wahi raha."),
    mixed: t("One score rose and the other fell. Review each answer separately.", "एक अंक बढ़ा और दूसरा घटा। दोनों उत्तर अलग-अलग देखें।", "Ek score badha aur doosra ghata. Dono answers alag dekhein."),
    lower: t("This example showed a lower score. That alone cannot tell us whether you lost understanding.", "इस उदाहरण में अंक कम रहे। इससे अकेले यह तय नहीं होता कि आपकी समझ घटी है।", "Is example mein score kam raha. Sirf isse yeh tay nahi hota ki samajh kam hui."),
    stable_strength: t("Both checks showed strong evidence for the idea and its English term.", "दोनों जाँचों में विचार और अंग्रेज़ी शब्द की अच्छी समझ दिखी।", "Dono checks mein idea aur English term ki achchhi samajh dikhi."),
    persistent_gap: t("Both checks point to the same area for practice.", "दोनों जाँचों में एक ही विषय पर अभ्यास की ज़रूरत दिखी।", "Dono checks mein ek hi area mein practice ki zaroorat dikhi."),
    inconclusive: t("The two checks leave some questions open. Compare only the scores available on both.", "कुछ बातें अभी स्पष्ट नहीं हैं। केवल उन्हीं अंकों की तुलना करें जो दोनों जाँचों में मिले।", "Kuch baatein abhi clear nahi hain. Sirf dono checks mein mile scores compare karein."),
  };
  const error = {
    still_evidenced: t("The same reasoning error appears again.", "तर्क में वही गलती फिर दिखी।", "Logic mein wahi galti phir dikhi."),
    different: t("The new explanation shows a different error.", "नए तर्क में अलग गलती दिखी।", "Naye logic mein alag galti dikhi."),
    no_longer_evidenced: t("The earlier error did not appear in this correct explanation.", "इस सही तर्क में पिछली गलती नहीं दिखी।", "Is sahi explanation mein pehle wali galti nahi dikhi."),
    insufficient: t("There is too little evidence to compare specific errors.", "खास गलतियों की तुलना के लिए पर्याप्त जानकारी नहीं है।", "Specific galtiyon ko compare karne ke liye evidence kam hai."),
  };
  const next = {
    independent_application: t("Try applying the idea to a new situation on your own.", "विचार को किसी नई स्थिति में खुद लागू करके देखें।", "Kisi nayi situation mein idea khud apply karke dekhein."),
    term_practice: t("Explain the idea, then recall its English term without hints.", "विचार समझाएँ, फिर बिना संकेत अंग्रेज़ी शब्द याद करें।", "Idea samjhayen, phir bina hint English term yaad karein."),
    concept_practice: t("Review the rule and explain why it applies to a new example.", "नियम देखें और समझाएँ कि वह नए उदाहरण पर क्यों लागू होता है।", "Rule dekhein aur samjhayen ki naye example par kyun lagta hai."),
    combined_practice: t("Work through an example, then name the idea in English.", "एक उदाहरण हल करें, फिर विचार का अंग्रेज़ी नाम बताएँ।", "Ek example solve karein, phir idea ka English naam batayen."),
    more_evidence: t("Try another independent example and explain your reasoning.", "एक और उदाहरण खुद हल करें और अपना तर्क समझाएँ।", "Ek aur example khud solve karein aur logic samjhayen."),
  };
  const misconceptionDetails: Record<string, string> = {
    reversed_gradient: t(
      "The response predicted net water movement toward the more dilute solution.",
      "उत्तर में पानी का शुद्ध बहाव कम सांद्रता वाले घोल की ओर बताया गया।",
      "Response mein paani ka net flow kam concentration wale solution ki taraf bataya gaya.",
    ),
    solute_crosses: t(
      "The response treated the solute as crossing a membrane that blocks it.",
      "उत्तर में विलेय को ऐसी झिल्ली से गुजरते हुए बताया गया जो उसे रोकती है।",
      "Response mein solute ko aisi membrane se guzarta bataya gaya jo use rokti hai.",
    ),
    distance_as_speed: t(
      "The response used distance where speed or velocity was needed.",
      "जहाँ चाल या वेग चाहिए था, वहाँ उत्तर में दूरी का उपयोग हुआ।",
      "Jahan speed ya velocity chahiye thi, wahan response mein distance use hua.",
    ),
    average: t(
      "The response used an average rate where an instantaneous rate was asked for.",
      "तात्कालिक दर पूछे जाने पर उत्तर में औसत दर का उपयोग हुआ।",
      "Instantaneous rate poochhe jaane par response mein average rate use hua.",
    ),
  };
  const evidenceMessages = insightEvidenceMessages(data.language);
  return {
    baseline: outcomes[data.baseline.outcome],
    reassessment: outcomes[data.reassessment.outcome],
    recommended: paths[journey.recommended][0],
    selected: journey.selected && paths[journey.selected][0],
    format: journey.format && formats[journey.format][0],
    completed: journey.completed.map((item) => paths[item][0]),
    concept: change[comparison.concept],
    terminology: change[comparison.terminology],
    summary: pattern[comparison.pattern],
    misconception: error[comparison.misconception],
    misconceptionDetail: (id: string | null) =>
      (id && misconceptionDetails[id]) ||
      t(
        "No specific reasoning pattern is available for this attempt.",
        "इस प्रयास के लिए कोई विशिष्ट तर्क-पैटर्न उपलब्ध नहीं है।",
        "Is attempt ke liye koi specific reasoning pattern available nahi hai.",
      ),
    ...evidenceMessages,
    suggestion: next[data.nextStep],
    limitation: t("These answers show what you demonstrated on two examples. They cannot tell us what caused a change.", "ये उत्तर दो उदाहरणों में आपकी समझ दिखाते हैं। इनसे बदलाव का कारण तय नहीं होता।", "Ye answers do examples mein aapki samajh dikhate hain. Inse badlav ka kaaran tay nahi hota."),
  };
}

export function reportMessages(language: Language) {
  const { t } = feedback(language);
  return {
    exportButton: t("Export PDF", "PDF निर्यात करें", "PDF export karein"),
    dialogTitle: t(
      "Before saving BridgeReport as a PDF",
      "BridgeReport को PDF के रूप में सहेजने से पहले",
      "BridgeReport ko PDF ke roop mein save karne se pehle",
    ),
    privacyWarning: t(
      "This report saves your recorded responses and diagnostic summary directly to your device. Once exported, it is outside BhashaBridge session expiry and deletion controls. Share it only with people you trust.",
      "यह रिपोर्ट आपके दर्ज उत्तरों और निदान सारांश को सीधे आपके डिवाइस पर सहेजती है। निर्यात के बाद यह BhashaBridge के सत्र-समाप्ति और हटाने के नियंत्रण से बाहर हो जाती है। इसे केवल भरोसेमंद लोगों के साथ साझा करें।",
      "Yeh report aapke record kiye answers aur diagnostic summary ko seedhe aapke device par save karti hai. Export hone ke baad yeh BhashaBridge ke session expiry aur delete controls se bahar hoti hai. Ise sirf bharosemand logon ke saath share karein.",
    ),
    saveInstructionsTitle: t(
      "How to save as PDF",
      "PDF के रूप में कैसे सहेजें",
      "PDF ke roop mein kaise save karein",
    ),
    saveInstructions: t(
      "Your browser’s print dialog will open. Choose “Save as PDF” as the destination, keep paper size on A4, and enable “Background graphics” for clear colour labels.",
      "आपके ब्राउज़र का प्रिंट डायलॉग खुलेगा। गंतव्य में “Save as PDF” चुनें, कागज़ का आकार A4 रखें और स्पष्ट रंग-लेबल के लिए “Background graphics” चालू रखें।",
      "Aapke browser ka print dialog khulega. Destination mein “Save as PDF” chunein, paper size A4 rakhein aur clear colour labels ke liye “Background graphics” on rakhein.",
    ),
    confirmPrint: t(
      "Continue to Save as PDF",
      "PDF सहेजने के लिए आगे बढ़ें",
      "PDF save karne ke liye aage badhein",
    ),
    preparingPrint: t(
      "Preparing fonts…",
      "फ़ॉन्ट तैयार हो रहे हैं…",
      "Fonts taiyaar ho rahe hain…",
    ),
    cancel: t("Cancel", "रद्द करें", "Cancel karein"),
    printError: t(
      "Unable to open the print dialog in this browser. Use your browser menu → Print → Save as PDF.",
      "इस ब्राउज़र में प्रिंट डायलॉग नहीं खुल सका। ब्राउज़र मेनू → Print → Save as PDF का उपयोग करें।",
      "Is browser mein print dialog nahi khul saka. Browser menu → Print → Save as PDF use karein.",
    ),
    reportTitle: "BridgeReport",
    reportSubtitle: t(
      "Two-Attempt Learning Insights Summary",
      "दो प्रयासों की सीखने की जानकारी का सारांश",
      "Do attempts ki Learning Insights ka summary",
    ),
    syntheticBanner: "OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT",
    syntheticNote: t(
      "Fixed synthetic example only. No live learner input was collected, scored, or saved.",
      "केवल स्थिर सिंथेटिक उदाहरण। कोई वास्तविक शिक्षार्थी उत्तर एकत्र, जाँचा या सहेजा नहीं गया।",
      "Sirf fixed synthetic example. Koi live learner input collect, score ya save nahi hua.",
    ),
    notAssessed: t("Not assessed", "आकलन नहीं हुआ", "Assessed nahi hua"),
    section1Title: t(
      "Section 1 · Summary, Provisional Diagnosis & Scores",
      "भाग 1 · सारांश, प्रारंभिक निदान और अंक",
      "Section 1 · Summary, Provisional Diagnosis aur Scores",
    ),
    section2Title: t(
      "Section 2 · Diagnostic Evidence, Scoring Rationale & SourceTrace",
      "भाग 2 · निदान प्रमाण, अंकन आधार और SourceTrace",
      "Section 2 · Diagnostic Evidence, Scoring Rationale aur SourceTrace",
    ),
    section3Title: t(
      "Section 3 · Intervention, Reassessment, Next Steps & Limitations",
      "भाग 3 · सहायता, पुनर्मूल्यांकन, अगले कदम और सीमाएँ",
      "Section 3 · Intervention, Reassessment, Next Steps aur Limitations",
    ),
    learningSummaryHeading: t("Learning summary", "सीखने का सारांश", "Learning summary"),
    provisionalDiagnosisHeading: t(
      "Provisional diagnosis",
      "प्रारंभिक निदान",
      "Provisional diagnosis",
    ),
    provisionalDisclaimer: t(
      "Provisional interpretation from two recorded examples only. Not a permanent label or mastery measure.",
      "यह केवल दो दर्ज उदाहरणों पर आधारित प्रारंभिक व्याख्या है। यह स्थायी पहचान या महारत का माप नहीं है।",
      "Yeh sirf do record kiye examples par based provisional interpretation hai. Permanent label ya mastery measure nahi hai.",
    ),
    separateScoresHeading: t(
      "Separate dimension scores",
      "अलग-अलग आयामों के अंक",
      "Alag-alag dimensions ke scores",
    ),
    separateScoresNote: t(
      "Conceptual reasoning and English terminology are scored independently (0–2) and never combined. Null scores appear as Not assessed.",
      "विचार पर तर्क और अंग्रेज़ी शब्दावली के अंक अलग-अलग (0–2) दिए जाते हैं और कभी जोड़े नहीं जाते। उपलब्ध न होने पर अंक “आकलन नहीं हुआ” दिखता है।",
      "Concept reasoning aur English terminology ke scores alag (0–2) diye jaate hain aur kabhi combine nahi hote. Null scores “Assessed nahi hua” dikhte hain.",
    ),
    colDimension: t("Dimension", "आयाम", "Dimension"),
    colBaseline: t("Baseline (BridgeCheck)", "प्रारंभिक (BridgeCheck)", "Baseline (BridgeCheck)"),
    colReassessment: t("Reassessment (BridgeBack)", "पुनर्मूल्यांकन (BridgeBack)", "Reassessment (BridgeBack)"),
    colComparison: t("Comparison", "तुलना", "Comparison"),
    scoringRationaleHeading: t(
      "Deterministic scoring rationale",
      "निर्धारित अंकन आधार",
      "Deterministic scoring rationale",
    ),
    scoringLegend: [
      {
        badge: "2 / 2",
        text: t(
          "Understanding demonstrated — clear evidence for this dimension on the recorded example.",
          "समझ दिखाई दी — दर्ज उदाहरण में इस आयाम का स्पष्ट प्रमाण।",
          "Samajh dikhi — record kiye example mein is dimension ka clear evidence.",
        ),
      },
      {
        badge: "1 / 2",
        text: t(
          "Partial evidence — incomplete reasoning or uncertain alignment on this example.",
          "आंशिक प्रमाण — इस उदाहरण में अधूरा तर्क या अस्पष्ट मिलान।",
          "Partial evidence — is example mein adhoora logic ya partial match.",
        ),
      },
      {
        badge: "0 / 2",
        text: t(
          "Reinforcement recommended — explicit incorrect understanding recorded on this example.",
          "दोबारा अभ्यास उपयोगी — इस उदाहरण में स्पष्ट गलत समझ दर्ज।",
          "Practice useful — is example mein explicit galat samajh record hui.",
        ),
      },
      {
        badge: t("Not assessed", "आकलन नहीं हुआ", "Assessed nahi hua"),
        text: t(
          "Null score — insufficient, blank, ambiguous, or contradictory evidence. Never converted to 0.",
          "रिक्त अंक — अपर्याप्त, खाली, अस्पष्ट या विरोधी प्रमाण। इसे कभी 0 नहीं माना जाता।",
          "Null score — kam, blank, ambiguous ya conflicting evidence. Ise kabhi 0 nahi maana jaata.",
        ),
      },
    ],
    evidenceHeading: t(
      "Verbatim diagnostic evidence",
      "यथावत निदान प्रमाण",
      "Verbatim diagnostic evidence",
    ),
    evidenceNote: t(
      "Learner responses and verified spans are quoted verbatim without translation. Missing fields are never fabricated.",
      "शिक्षार्थी के उत्तर और सत्यापित अंश बिना अनुवाद के यथावत दिखाए गए हैं। अनुपलब्ध जानकारी कभी गढ़ी नहीं जाती।",
      "Learner responses aur verified spans bina translate kiye verbatim dikhaye gaye hain. Missing fields kabhi banaye nahi jaate.",
    ),
    sourceTraceHeading: t(
      "SourceTrace · Original educational source",
      "SourceTrace · मूल शैक्षिक स्रोत",
      "SourceTrace · Original educational source",
    ),
    sourceTraceNote: t(
      "Deduplicated passages matching the pinned material. Factual accuracy requires separate educator review.",
      "मुख्य सामग्री से मेल खाने वाले अद्वितीय अंश। तथ्यों की जाँच अलग शिक्षक समीक्षा की मांग करती है।",
      "Pinned material se match karne wale deduplicated passages. Facts ki jaanch alag educator review maangti hai.",
    ),
    sourceTitleLabel: t("Source title", "स्रोत शीर्षक", "Source title"),
    sourcePageLabel: t("Page", "पृष्ठ", "Page"),
    noSourceTitle: t("Source title unavailable", "स्रोत शीर्षक उपलब्ध नहीं", "Source title available nahi"),
    interventionHeading: t(
      "Intervention & support record",
      "सहायता और गतिविधि का रिकॉर्ड",
      "Intervention aur support record",
    ),
    reassessmentSummaryHeading: t(
      "Reassessment summary (BridgeBack)",
      "पुनर्मूल्यांकन सारांश (BridgeBack)",
      "Reassessment summary (BridgeBack)",
    ),
    nextStepsHeading: t(
      "Deterministic next steps",
      "निर्धारित अगले कदम",
      "Deterministic next steps",
    ),
    nextStepsNote: t(
      "Optional recommendation derived deterministically from the BridgeBack outcome. No new check starts automatically.",
      "BridgeBack निष्कर्ष से निर्धारित वैकल्पिक सुझाव। कोई नई जाँच अपने आप शुरू नहीं होती।",
      "BridgeBack outcome se deterministically nikla optional suggestion. Koi naya check automatically start nahi hota.",
    ),
    limitationsHeading: t(
      "Limitations & unavailable fields",
      "सीमाएँ और अनुपलब्ध विवरण",
      "Limitations aur unavailable fields",
    ),
    limitationsList: [
      t(
        "No causal claim: Differences between the two examples do not establish what caused a change in score.",
        "कारण का दावा नहीं: दो उदाहरणों के बीच अंतर यह सिद्ध नहीं करता कि अंक बदलने का कारण क्या था।",
        "Causal claim nahi: Do examples ke beech antar yeh establish nahi karta ki score change ka kaaran kya tha.",
      ),
      t(
        "Unavailable metadata: Learner identity, assessment timestamps, and question prompts are not included in this session snapshot.",
        "अनुपलब्ध विवरण: इस सत्र रिकॉर्ड में शिक्षार्थी की पहचान, समय-चिह्न और प्रश्न-पाठ शामिल नहीं हैं।",
        "Unavailable metadata: Is session snapshot mein learner identity, timestamps aur question prompts shamil nahi hain.",
      ),
      t(
        "Format vs completion: A saved PersonaClass format records a choice, not proof that the lesson was completed.",
        "तरीका बनाम पूर्णता: सहेजा गया PersonaClass तरीका केवल चयन बताता है, पाठ पूरा होने का प्रमाण नहीं।",
        "Format vs completion: Saved PersonaClass format sirf choice record karta hai, lesson complete hone ka proof nahi.",
      ),
    ],
    footerPrivacy: t(
      "Local export only · Keep private · No causal claim",
      "केवल स्थानीय निर्यात · निजी रखें · कारण का दावा नहीं",
      "Sirf local export · Private rakhein · Causal claim nahi",
    ),
    footerAnonymous: t(
      "Anonymous session · No personal identifier stored",
      "गुमनाम सत्र · कोई व्यक्तिगत पहचान दर्ज नहीं",
      "Anonymous session · Koi personal identifier store nahi",
    ),
    pageHint: t(
      "Designed for 3 A4 pages; long verbatim evidence continues onto additional pages without clipping.",
      "3 A4 पृष्ठों के लिए डिज़ाइन किया गया; लंबे प्रमाण बिना कटे अगले पृष्ठों पर आगे बढ़ते हैं।",
      "3 A4 pages ke liye designed; lambe evidence bina clip hue agle pages par continue hote hain.",
    ),
  };
}
