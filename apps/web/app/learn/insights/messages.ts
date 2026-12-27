import { feedback } from "../check/feedback";
import type { Language } from "../api";
import type { CompleteInsights } from "./contracts";

// Presentation only. Never derive a verdict, a change or a next step in the client.
export function offlineNextStepMessage(topic: string, language: Language): string {
  const { t } = feedback(language);
  switch (topic) {
    case "osmosis":
      return t(
        "A useful next synthetic example would test the same net-flow rule with a different pair of concentrations.",
        "एक उपयोगी अगला सिंथेटिक उदाहरण अलग सांद्रता जोड़ी के साथ उसी शुद्ध बहाव नियम की जाँच करेगा।",
        "Ek useful agla synthetic example alag concentration pair ke saath usi net-flow rule ko test karega.",
      );
    case "derivative":
      return t(
        "A useful next synthetic example would test instantaneous velocity using a different position-time function and time value.",
        "एक उपयोगी अगला सिंथेटिक उदाहरण किसी अलग स्थिति-समय फलन और समय मान के साथ तात्कालिक वेग की जाँच करेगा।",
        "Ek useful agla synthetic example alag position-time function aur time value ke saath instantaneous velocity ko test karega.",
      );
    case "ohms_law":
      return t(
        "A useful next synthetic example would apply Ohm's law (V = I × R) to a different circuit and solve for another unknown quantity.",
        "एक उपयोगी अगला सिंथेटिक उदाहरण किसी अलग परिपथ पर ओम के नियम (V = I × R) से किसी अन्य अज्ञात राशि को ज्ञात करने की जाँच करेगा।",
        "Ek useful agla synthetic example alag circuit par Ohm's law (V = I × R) laga kar kisi dusri unknown value ko test karega.",
      );
    case "limiting_reactant":
      return t(
        "A useful next synthetic example would compare moles ÷ stoichiometric coefficient on a different balanced equation, including an exact tie.",
        "एक उपयोगी अगला सिंथेटिक उदाहरण किसी अलग संतुलित समीकरण में मोल ÷ गुणांक अनुपात की तुलना करेगा, जिसमें सटीक बराबरी (tie) भी शामिल हो।",
        "Ek useful agla synthetic example alag balanced equation par moles ÷ coefficient ratio compare karega, exact tie ke saath.",
      );
    default:
      return t(
        "A useful next synthetic example would apply the same concept and English technical term to a fresh independent scenario.",
        "एक उपयोगी अगला सिंथेटिक उदाहरण उसी अवधारणा और अंग्रेज़ी तकनीकी शब्द को एक नई स्वतंत्र स्थिति में परखेगा।",
        "Ek useful agla synthetic example usi concept aur English technical term ko naye independent scenario mein test karega.",
      );
  }
}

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
    multiplied_vr: t(
      "The response multiplied voltage and resistance instead of dividing to find current.",
      "धारा निकालने के लिए भाग देने के बजाय वोल्टता और प्रतिरोध का गुणा किया गया।",
      "Current nikalne ke liye divide karne ke bajaye voltage aur resistance ko multiply kiya gaya.",
    ),
    inverted_ratio: t(
      "The response divided resistance by voltage instead of voltage by resistance.",
      "वोल्टता को प्रतिरोध से भाग देने के बजाय प्रतिरोध को वोल्टता से भाग दिया गया।",
      "Voltage ko resistance se divide karne ke bajaye resistance ko voltage se divide kiya gaya.",
    ),
    smaller_moles_only: t(
      "The response picked the reactant with fewer raw moles without dividing by stoichiometric coefficient.",
      "गुणांक से भाग दिए बिना केवल कम मोल वाले अभिकारक को सीमांत चुना गया।",
      "Stoichiometric coefficient se divide kiye bina sirf kam moles wale reactant ko limiting chuna gaya.",
    ),
    larger_amount_excess_only: t(
      "The response picked the reactant in excess as the limiting reactant.",
      "अतिरिक्त (excess) अभिकारक को सीमांत अभिकारक मान लिया गया।",
      "Excess reactant ko limiting reactant maan liya gaya.",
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
    outcomeLabels: {
      UNDERSTANDING_DEMONSTRATED: t(
        "Understanding demonstrated",
        "समझ दिखाई दी",
        "Samajh dikhi",
      ),
      LIKELY_LANGUAGE_GAP: t(
        "Likely language gap",
        "संभावित भाषा अंतर",
        "Sambhavit language gap",
      ),
      POSSIBLE_CONCEPT_GAP: t(
        "Possible concept gap",
        "संभावित अवधारणा अंतर",
        "Sambhavit concept gap",
      ),
      POSSIBLE_MIXED_GAP: t(
        "Possible mixed gap",
        "संभावित मिश्रित अंतर",
        "Sambhavit mixed gap",
      ),
      INCONCLUSIVE: t("Inconclusive", "अनिर्णायक", "Clear nahi"),
    },
    section1Title: t(
      "Section 1 · Summary, Provisional Diagnosis & Scores",
      "भाग 1 · सारांश, प्रारंभिक निदान और अंक",
      "Section 1 · Summary, Provisional Diagnosis aur Scores",
    ),
    section2Title: t(
      "Section 2 · Recorded Evidence, Scoring Guide & SourceTrace",
      "भाग 2 · दर्ज प्रमाण, अंकन मार्गदर्शिका और SourceTrace",
      "Section 2 · Record kiye Evidence, Scoring Guide aur SourceTrace",
    ),
    section3Title: t(
      "Section 3 · Support, Reassessment, Next Steps & Limitations",
      "भाग 3 · सहायता, पुनर्मूल्यांकन, अगले कदम और सीमाएँ",
      "Section 3 · Support, Reassessment, Next Steps aur Limitations",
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
      "Conceptual reasoning and English terminology are scored separately (0–2) and never combined. When there is not enough clear evidence, the score appears as Not assessed.",
      "विचार पर तर्क और अंग्रेज़ी शब्दावली के अंक अलग-अलग (0–2) दिए जाते हैं और कभी जोड़े नहीं जाते। पर्याप्त स्पष्ट जानकारी न होने पर अंक “आकलन नहीं हुआ” दिखता है।",
      "Concept reasoning aur English terminology ke scores alag (0–2) diye jaate hain aur kabhi combine nahi hote. Clear evidence na hone par score “Assessed nahi hua” dikhta hai.",
    ),
    colDimension: t("Dimension", "आयाम", "Dimension"),
    colBaseline: t("Baseline (BridgeCheck)", "प्रारंभिक (BridgeCheck)", "Baseline (BridgeCheck)"),
    colReassessment: t("Reassessment (BridgeBack)", "पुनर्मूल्यांकन (BridgeBack)", "Reassessment (BridgeBack)"),
    colComparison: t("Comparison", "तुलना", "Comparison"),
    scoringRationaleHeading: t(
      "How these scores are read",
      "इन अंकों को कैसे समझें",
      "In scores ko kaise samjhein",
    ),
    scoringLegend: [
      {
        badge: "2 / 2",
        text: t(
          "Understanding demonstrated — clear evidence for this idea or term on this example.",
          "समझ दिखाई दी — इस उदाहरण में इस विचार या शब्द का स्पष्ट प्रमाण।",
          "Samajh dikhi — is example mein is idea ya term ka clear evidence.",
        ),
      },
      {
        badge: "1 / 2",
        text: t(
          "Partial evidence — incomplete reasoning or a partial match on this example.",
          "आंशिक प्रमाण — इस उदाहरण में अधूरा तर्क या आंशिक मिलान।",
          "Partial evidence — is example mein adhoora logic ya partial match.",
        ),
      },
      {
        badge: "0 / 2",
        text: t(
          "Reinforcement recommended — a clear misunderstanding was shown on this example.",
          "दोबारा अभ्यास उपयोगी — इस उदाहरण में स्पष्ट गलतफ़हमी दिखी।",
          "Practice useful — is example mein clear galatfahmi dikhi.",
        ),
      },
      {
        badge: t("Not assessed", "आकलन नहीं हुआ", "Assessed nahi hua"),
        text: t(
          "No score recorded — there wasn’t enough clear information in this answer. Never counted as 0.",
          "कोई अंक दर्ज नहीं — इस उत्तर में पर्याप्त स्पष्ट जानकारी नहीं थी। इसे कभी 0 नहीं माना जाता।",
          "Koi score record nahi hua — is answer mein kaafi clear jaankari nahi thi. Ise kabhi 0 nahi maana jaata.",
        ),
      },
    ],
    evidenceHeading: t(
      "Recorded answers and evidence",
      "दर्ज उत्तर और प्रमाण",
      "Record kiye answers aur evidence",
    ),
    evidenceNote: t(
      "Your answers and highlighted spans are shown exactly as written without translation. Missing details are never invented.",
      "आपके उत्तर और चुने हुए अंश बिना अनुवाद के ठीक वैसे ही दिखाए गए हैं। अनुपलब्ध जानकारी कभी जोड़ी नहीं जाती।",
      "Aapke answers aur highlighted hisse bina translate kiye waise hi dikhaye gaye hain. Missing details kabhi banayi nahi jaati.",
    ),
    sourceTraceHeading: t(
      "SourceTrace · Original learning material",
      "SourceTrace · मूल शिक्षण सामग्री",
      "SourceTrace · Original learning material",
    ),
    sourceTraceNote: t(
      "Unique passages from your learning material. Facts should be checked separately with an educator.",
      "आपकी शिक्षण सामग्री से लिए गए अद्वितीय अंश। तथ्यों की जाँच अलग से शिक्षक के साथ करें।",
      "Aapke learning material se liye unique passages. Facts ko alag se teacher ke saath check karein.",
    ),
    sourceTitleLabel: t("Source title", "स्रोत शीर्षक", "Source title"),
    sourcePageLabel: t("Page", "पृष्ठ", "Page"),
    noSourceTitle: t("Source title unavailable", "स्रोत शीर्षक उपलब्ध नहीं", "Source title available nahi"),
    interventionHeading: t(
      "Support and activity record",
      "सहायता और गतिविधि का रिकॉर्ड",
      "Support aur activity record",
    ),
    reassessmentSummaryHeading: t(
      "Reassessment summary (BridgeBack)",
      "पुनर्मूल्यांकन सारांश (BridgeBack)",
      "Reassessment summary (BridgeBack)",
    ),
    nextStepsHeading: t(
      "Suggested next step",
      "सुझाया गया अगला कदम",
      "Suggested next step",
    ),
    nextStepsNote: t(
      "Optional suggestion based on your BridgeBack result. No new check starts automatically.",
      "आपके BridgeBack परिणाम पर आधारित वैकल्पिक सुझाव। कोई नई जाँच अपने आप शुरू नहीं होती।",
      "Aapke BridgeBack result par based optional suggestion. Koi naya check automatically start nahi hota.",
    ),
    limitationsHeading: t(
      "Limitations & unavailable details",
      "सीमाएँ और अनुपलब्ध विवरण",
      "Limitations aur unavailable details",
    ),
    limitationsList: [
      t(
        "No cause-and-effect claim: Differences between the two examples do not prove what caused a score to change.",
        "कारण का दावा नहीं: दो उदाहरणों के बीच अंतर यह सिद्ध नहीं करता कि अंक बदलने का कारण क्या था।",
        "Cause-and-effect claim nahi: Do examples ke beech antar yeh prove nahi karta ki score change ka kaaran kya tha.",
      ),
      t(
        "Not included here: Your name, test date/time, and original question prompts are not stored in this report.",
        "यहाँ शामिल नहीं: आपका नाम, जाँच की तारीख/समय और मूल प्रश्न इस रिपोर्ट में सहेजे नहीं गए हैं।",
        "Yahan shamil nahi: Aapka naam, test date/time aur original question prompts is report mein store nahi hain.",
      ),
      t(
        "Choice vs completion: A saved PersonaClass format records your choice, not proof that the lesson was finished.",
        "चयन बनाम पूर्णता: सहेजा गया PersonaClass तरीका केवल आपका चयन बताता है, पाठ पूरा होने का प्रमाण नहीं।",
        "Choice vs completion: Saved PersonaClass format sirf aapki choice record karta hai, lesson poora hone ka proof nahi.",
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
  };
}

export function profileMessages(language: Language) {
  const { t } = feedback(language);
  const report = reportMessages(language);
  return {
    outcomeLabels: report.outcomeLabels,
    notAssessed: report.notAssessed,
    heading: t("Session profile", "सत्र प्रोफ़ाइल", "Session profile"),
    syntheticHeading: t(
      "Synthetic demo profile",
      "सिंथेटिक डेमो प्रोफ़ाइल",
      "Synthetic demo profile",
    ),
    scopeChip: t("This session only", "केवल इस सत्र के लिए", "Sirf is session ke liye"),
    syntheticChip: "OFFLINE SYNTHETIC DEMO — NOT A LIVE PROFILE",
    subtitle: t(
      "A compact snapshot of these two examples only — not a permanent label or combined mastery score.",
      "केवल इन दो उदाहरणों का संक्षिप्त सारांश — यह स्थायी पहचान या कुल महारत अंक नहीं है।",
      "Sirf in do examples ka compact snapshot — permanent label ya combined mastery score nahi.",
    ),
    syntheticSubtitle: t(
      "Fixed synthetic example only. No live learner input was collected, scored, or saved.",
      "केवल स्थिर सिंथेटिक उदाहरण। कोई वास्तविक शिक्षार्थी उत्तर एकत्र, जाँचा या सहेजा नहीं गया।",
      "Sirf fixed synthetic example. Koi live learner input collect, score ya save nahi hua.",
    ),
    transitionLabel: t(
      "Provisional outcome transition",
      "प्रारंभिक निष्कर्ष का परिवर्तन",
      "Provisional outcome transition",
    ),
    dimensionsLabel: t(
      "Separate dimension comparison",
      "अलग-अलग आयामों की तुलना",
      "Alag-alag dimensions ki tulna",
    ),
    baselineShort: t("Before", "पहले", "Pehle"),
    reassessmentShort: t("New example", "नया उदाहरण", "Naya example"),
    changeShort: {
      improved: t("Higher", "अधिक", "Zyada"),
      lower: t("Lower", "कम", "Kam"),
      unchanged: t("Same", "समान", "Wahi"),
      insufficient: t("Not compared", "तुलना नहीं", "Compare nahi"),
    },
    strengthsHeading: t("Strengths evidenced", "दिखे हुए मजबूत पक्ष", "Dikhe hue strengths"),
    syntheticStrengthsHeading: t(
      "Evidenced in synthetic example",
      "सिंथेटिक उदाहरण में दिखे मजबूत पक्ष",
      "Synthetic example mein dikhe strengths",
    ),
    practiceHeading: t(
      "Practice and evidence needs",
      "अभ्यास और प्रमाण की ज़रूरत",
      "Practice aur evidence ki zaroorat",
    ),
    syntheticPracticeHeading: t(
      "Practice and evidence needs (synthetic example)",
      "अभ्यास और प्रमाण की ज़रूरत (सिंथेटिक उदाहरण)",
      "Practice aur evidence ki zaroorat (synthetic example)",
    ),
    toneLabel: {
      practice: t("Practice error", "अभ्यास त्रुटि", "Practice galti"),
      partial: t("Partial evidence", "आंशिक प्रमाण", "Partial evidence"),
      unknown: t("More evidence needed", "और प्रमाण ज़रूरी", "Aur evidence chahiye"),
    },
    emptyStrengths: t(
      "No dimension met the bar for strong evidence on the new example yet.",
      "नए उदाहरण में अभी किसी आयाम का मजबूत प्रमाण दर्ज नहीं हुआ।",
      "Naye example mein abhi kisi dimension ka strong evidence record nahi hua.",
    ),
    emptyPractice: t(
      "No explicit practice gap was flagged on the new example.",
      "नए उदाहरण में कोई स्पष्ट अभ्यास अंतर चिह्नित नहीं हुआ।",
      "Naye example mein koi explicit practice gap flag nahi hua.",
    ),
    strengthConcept: t(
      "Clear conceptual reasoning on the new example (2/2, verified correct).",
      "नए उदाहरण में स्पष्ट वैचारिक तर्क (2/2, सही सत्यापित)।",
      "Naye example mein clear concept reasoning (2/2, verified correct).",
    ),
    strengthTerm: t(
      "Accurate English technical term on the new example (2/2, verified correct).",
      "नए उदाहरण में सही अंग्रेज़ी तकनीकी शब्द (2/2, सही सत्यापित)।",
      "Naye example mein sahi English technical term (2/2, verified correct).",
    ),
    strengthErrorAbsent: t(
      "Earlier reasoning error did not appear in this correct example.",
      "इस सही उदाहरण में पिछली तर्क-गलती नहीं दिखी।",
      "Is sahi example mein pehli reasoning galti nahi dikhi.",
    ),
    scoreWithoutEvidence: (axisLabel: string, score: number) =>
      t(
        `${axisLabel}: ${score}/2 recorded, but evidence record is unavailable.`,
        `${axisLabel}: ${score}/2 दर्ज, पर प्रमाण रिकॉर्ड उपलब्ध नहीं है।`,
        `${axisLabel}: ${score}/2 record hua, par evidence record available nahi hai.`,
      ),
    practiceScoreZero: (axisLabel: string) =>
      t(
        `${axisLabel}: incorrect understanding recorded on the new example (0/2).`,
        `${axisLabel}: नए उदाहरण में गलत समझ दर्ज हुई (0/2)।`,
        `${axisLabel}: naye example mein galat samajh record hui (0/2).`,
      ),
    practicePartial: (axisLabel: string) =>
      t(
        `${axisLabel}: partial evidence (1/2) — revisit reasoning for clearer support.`,
        `${axisLabel}: आंशिक प्रमाण (1/2) — अधिक स्पष्टता के लिए फिर अभ्यास करें।`,
        `${axisLabel}: partial evidence (1/2) — clear support ke liye revise karein.`,
      ),
    practiceContradictory: (axisLabel: string) =>
      t(
        `${axisLabel}: conflicting evidence recorded — review this example directly.`,
        `${axisLabel}: विरोधी प्रमाण दर्ज हुआ — इस उदाहरण को सीधे दोबारा देखें।`,
        `${axisLabel}: conflicting evidence record hua — is example ko directly review karein.`,
      ),
    practiceMissing: (axisLabel: string) =>
      t(
        `${axisLabel}: no verified response recorded — more evidence needed.`,
        `${axisLabel}: सत्यापित उत्तर दर्ज नहीं — और प्रमाण ज़रूरी हैं।`,
        `${axisLabel}: verified response record nahi — aur evidence chahiye.`,
      ),
    practiceNotAssessed: (axisLabel: string) =>
      t(
        `${axisLabel}: Not assessed — not enough clear evidence (never counted as 0).`,
        `${axisLabel}: आकलन नहीं हुआ — पर्याप्त स्पष्ट जानकारी नहीं (0 नहीं माना गया)।`,
        `${axisLabel}: Assessed nahi hua — kaafi clear evidence nahi (0 nahi maana gaya).`,
      ),
    practiceDefinitionOnly: (axisLabel: string) =>
      t(
        `${axisLabel}: definition only recorded — independent application not established.`,
        `${axisLabel}: केवल परिभाषा दर्ज — स्वतंत्र प्रयोग सिद्ध नहीं हुआ।`,
        `${axisLabel}: sirf definition record hui — independent apply establish nahi hua.`,
      ),
    practiceSameError: t(
      "The earlier reasoning error appeared again on the new example.",
      "नए उदाहरण में वही पिछली तर्क-गलती फिर दिखी।",
      "Naye example mein wahi pehli reasoning galti phir dikhi.",
    ),
    practiceDifferentError: t(
      "A different reasoning error appeared on the new example.",
      "नए उदाहरण में एक अलग तर्क-गलती दिखी।",
      "Naye example mein ek alag reasoning galti dikhi.",
    ),
    skippedCaveat: t(
      "Clarification was skipped on BridgeBack; independently verified dimensions above remain shown as recorded.",
      "BridgeBack में स्पष्टीकरण छोड़ा गया; ऊपर दिए स्वतंत्र सत्यापित आयाम वैसे ही दिखाए गए हैं।",
      "BridgeBack mein clarification skip hui; upar diye independently verified dimensions waise hi dikhaye gaye hain.",
    ),
    inconclusiveCaveat: t(
      "Overall outcome is inconclusive; independently verified dimensions above are not invalidated.",
      "कुल निष्कर्ष अनिर्णायक है; ऊपर दिए स्वतंत्र सत्यापित आयाम अमान्य नहीं किए गए हैं।",
      "Overall outcome clear nahi hai; upar diye independently verified dimensions invalidate nahi kiye gaye hain.",
    ),
  };
}

export function pathMessages(language: Language) {
  const { t } = feedback(language);
  return {
    heading: t(
      "BridgePath learning roadmap",
      "BridgePath शिक्षण रोडमैप",
      "BridgePath learning roadmap",
    ),
    syntheticHeading: t(
      "BridgePath synthetic demo roadmap",
      "BridgePath सिंथेटिक डेमो रोडमैप",
      "BridgePath synthetic demo roadmap",
    ),
    choiceChip: t(
      "Optional · Learner choice",
      "वैकल्पिक · आपकी पसंद",
      "Optional · Learner choice",
    ),
    syntheticChip: "OFFLINE SYNTHETIC DEMO — FIXED EXAMPLE",
    optionalNote: t(
      "This is optional. You decide whether to continue; no new check starts automatically.",
      "यह वैकल्पिक है। आगे बढ़ना आपका निर्णय है; कोई नई जाँच अपने आप शुरू नहीं होती।",
      "Yeh optional hai. Aage badhna aapka decision hai; koi naya check automatically shuru nahi hota.",
    ),
    syntheticOptionalNote: t(
      "This walkthrough is fixed. No new check starts from this page.",
      "यह उदाहरण स्थिर है। इस पृष्ठ से कोई नई जाँच शुरू नहीं होती।",
      "Yeh walkthrough fixed hai. Is page se koi naya check start nahi hota.",
    ),
    advisoryNote: t(
      "TermBridge, PersonaClass, and Extension are focus areas for a future check. Completed sessions stay locked.",
      "TermBridge, PersonaClass और Extension भविष्य की जाँच के अभ्यास विषय हैं। पूरा हुआ सत्र लॉक रहता है।",
      "TermBridge, PersonaClass aur Extension future check ke focus areas hain. Complete session lock rehta hai.",
    ),
    replaceWarning: t(
      "Opening setup is safe; creating a new check there will replace this active session. Export PDF first if you want to keep a copy.",
      "सेटअप खोलना सुरक्षित है; वहाँ नई जाँच बनाने पर यह मौजूदा सत्र बदल जाएगा। कॉपी रखने के लिए पहले PDF निर्यात करें।",
      "Setup kholna safe hai; wahan naya check banane par yeh active session replace ho jayega. Copy rakhne ke liye pehle PDF export karein.",
    ),
    reviewEvidence: t(
      "Review recorded evidence",
      "दर्ज प्रमाण देखें",
      "Record kiye evidence dekhein",
    ),
    priorities: [
      t("1 · First", "1 · पहले", "1 · Pehle"),
      t("2 · Next", "2 · अगला", "2 · Agla"),
      t("3 · Re-check", "3 · पुनः जाँच", "3 · Dobara check"),
    ] as const,
    outcomes: {
      UNDERSTANDING_DEMONSTRATED: [
        {
          title: t("Extension focus (new context)", "विस्तार अभ्यास (नई स्थिति)", "Extension focus (nayi situation)"),
          body: t(
            "Apply the same rule when one condition changes so the explanation is tested beyond this pair of examples.",
            "एक शर्त बदलकर वही नियम लागू करें ताकि इन दो उदाहरणों के आगे भी तर्क की जाँच हो सके।",
            "Ek condition badal kar wahi rule apply karein taaki in do examples ke aage bhi logic test ho sake.",
          ),
        },
        {
          title: t("Keep term and reasoning paired", "शब्द और तर्क साथ रखें", "Term aur reasoning saath rakhein"),
          body: t(
            "Explain why the rule fits in everyday words, then pair it with the exact English technical term.",
            "नियम क्यों लागू होता है इसे सरल शब्दों में समझाएँ, फिर सही अंग्रेज़ी तकनीकी शब्द से जोड़ें।",
            "Rule kyun lagta hai ise simple words mein batayen, phir sahi English technical term se jodein.",
          ),
        },
        {
          title: t("Optional independent check", "वैकल्पिक स्वतंत्र जाँच", "Optional independent check"),
          body: t(
            "Try a fresh independent example later if fresh evidence on another scenario is helpful.",
            "जब किसी नए परिदृश्य पर प्रमाण चाहिए हो, तब एक नया स्वतंत्र उदाहरण आज़माएँ।",
            "Jab kisi naye scenario par fresh evidence chahiye ho, tab naya independent example try karein.",
          ),
        },
      ],
      LIKELY_LANGUAGE_GAP: [
        {
          title: t("TermBridge focus (English term)", "TermBridge अभ्यास (अंग्रेज़ी शब्द)", "TermBridge focus (English term)"),
          body: t(
            "Link the verified idea to its exact English technical term and recall it without hints.",
            "सही विचार को उसके सटीक अंग्रेज़ी तकनीकी शब्द से जोड़ें और बिना संकेत याद करने का अभ्यास करें।",
            "Verified idea ko uske exact English technical term se jodein aur bina hint recall karein.",
          ),
        },
        {
          title: t("Hold the reasoning steady", "तर्क को मज़बूत रखें", "Reasoning steady rakhein"),
          body: t(
            "Keep explaining the cause in your own words rather than memorizing only the label.",
            "केवल शब्द रटने के बजाय कारण को अपने शब्दों में समझाना जारी रखें।",
            "Sirf label ratne ke bajaye reason ko apne words mein samjhana jaari rakhein.",
          ),
        },
        {
          title: t("Optional independent check", "वैकल्पिक स्वतंत्र जाँच", "Optional independent check"),
          body: t(
            "Test a new example later to check conceptual reasoning and English terminology separately.",
            "बाद में एक नए उदाहरण पर विचार और अंग्रेज़ी शब्द दोनों को अलग-अलग जाँचें।",
            "Baad mein ek naye example par concept aur English term dono alag-alag check karein.",
          ),
        },
      ],
      POSSIBLE_CONCEPT_GAP: [
        {
          title: t("PersonaClass focus (core rule)", "PersonaClass अभ्यास (मुख्य नियम)", "PersonaClass focus (core rule)"),
          body: t(
            "Walk through how the core rule works using a preferred format (Story, Visual, or Step-by-Step) on a future check.",
            "भविष्य की जाँच में अपनी पसंद के तरीके (कहानी, चित्र या चरणों में हल) से मुख्य नियम समझें।",
            "Future check mein apni pasand ke format (Kahani, Diagram ya Steps) se core rule samjhein.",
          ),
        },
        {
          title: t("Check the reasoning error", "तर्क की गलती जाँचें", "Reasoning galti check karein"),
          body: t(
            "Explain step by step why the rule predicts the outcome on a new example.",
            "चरणों में समझाएँ कि नए उदाहरण में यह नियम वह परिणाम क्यों देता है।",
            "Step by step batayen ki naye example mein yeh rule wahi result kyun deta hai.",
          ),
        },
        {
          title: t("Optional independent check", "वैकल्पिक स्वतंत्र जाँच", "Optional independent check"),
          body: t(
            "Try a fresh independent scenario with both a prediction and a clear written reason.",
            "अनुमान और स्पष्ट लिखित कारण के साथ एक नया स्वतंत्र परिदृश्य आज़माएँ।",
            "Prediction aur clear written reason ke saath ek naya independent scenario try karein.",
          ),
        },
      ],
      POSSIBLE_MIXED_GAP: [
        {
          title: t("PersonaClass focus (reasoning first)", "PersonaClass अभ्यास (पहले तर्क)", "PersonaClass focus (pehle reasoning)"),
          body: t(
            "Work through one clear example to solidify the underlying rule before focusing on naming.",
            "नाम याद करने से पहले एक स्पष्ट उदाहरण हल करके मूल नियम को समझें।",
            "Naam yaad karne se pehle ek clear example solve karke core rule samjhein.",
          ),
        },
        {
          title: t("TermBridge focus (term second)", "TermBridge अभ्यास (फिर शब्द)", "TermBridge focus (phir term)"),
          body: t(
            "Once the idea is clear, connect that explanation directly to the exact English technical term.",
            "विचार स्पष्ट होने के बाद उस तर्क को सीधे सही अंग्रेज़ी तकनीकी शब्द से जोड़ें।",
            "Idea clear hone ke baad us explanation ko seedhe exact English technical term se jodein.",
          ),
        },
        {
          title: t("Optional independent check", "वैकल्पिक स्वतंत्र जाँच", "Optional independent check"),
          body: t(
            "Check a fresh example later so reasoning and English terminology are seen separately.",
            "बाद में एक नए उदाहरण पर तर्क और अंग्रेज़ी शब्द को अलग-अलग देखें।",
            "Baad mein naye example par reasoning aur English term ko alag dekhein.",
          ),
        },
      ],
      INCONCLUSIVE: [
        {
          title: t("Clarify missing or conflicting evidence", "अधूरे या विरोधी प्रमाण स्पष्ट करें", "Missing ya conflicting evidence clear karein"),
          body: t(
            "Open the recorded evidence panel first using Review recorded evidence. Missing, ambiguous, or conflicting answers are not treated as incorrect understanding.",
            "पहले “दर्ज प्रमाण देखें” चुनकर प्रमाण पैनल खोलें। अनुपस्थित, अस्पष्ट या विरोधी उत्तरों को गलत समझ नहीं माना जाता।",
            "Pehle “Record kiye evidence dekhein” se evidence panel kholein. Missing, ambiguous ya conflicting answers ko galat samajh nahi maana jaata.",
          ),
        },
        {
          title: t("Keep verified strengths", "सत्यापित मजबूत पक्ष बनाए रखें", "Verified strengths banaye rakhein"),
          body: t(
            "Focus only on the dimension that still needs clearer evidence rather than restarting verified parts.",
            "सत्यापित हिस्सों को दोहराने के बजाय केवल उसी आयाम पर ध्यान दें जहाँ स्पष्ट प्रमाण चाहिए।",
            "Verified parts ko restart karne ke bajaye sirf usi dimension par focus karein jahan clear evidence chahiye.",
          ),
        },
        {
          title: t("Optional independent check", "वैकल्पिक स्वतंत्र जाँच", "Optional independent check"),
          body: t(
            "Try another independent example later with a complete prediction, reason, and English term.",
            "बाद में पूरे अनुमान, कारण और अंग्रेज़ी शब्द के साथ एक और स्वतंत्र उदाहरण आज़माएँ।",
            "Baad mein complete prediction, reason aur English term ke saath ek aur independent example try karein.",
          ),
        },
      ],
    },
    syntheticNextLead: t(
      "A useful next synthetic example would test the same net-flow rule with a different pair of concentrations.",
      "एक उपयोगी अगला सिंथेटिक उदाहरण अलग सांद्रता जोड़ी के साथ उसी शुद्ध बहाव नियम की जाँच करेगा।",
      "Ek useful agla synthetic example alag concentration pair ke saath usi net-flow rule ko test karega.",
    ),
    modConflicting: (axis: string) =>
      t(
        `Caution: ${axis} shows conflicting evidence — review the recorded text carefully before deciding next practice.`,
        `सावधानी: ${axis} में विरोधी प्रमाण हैं — अगला अभ्यास तय करने से पहले दर्ज पाठ ध्यान से देखें।`,
        `Savdhani: ${axis} mein conflicting evidence hai — agla practice tay karne se pehle record text dhyan se dekhein.`,
      ),
    modNull: (axis: string) =>
      t(
        `${axis} was Not assessed (no score recorded; not treated as 0).`,
        `${axis}: आकलन नहीं हुआ (कोई अंक दर्ज नहीं; 0 नहीं माना गया)।`,
        `${axis}: Assessed nahi hua (koi score record nahi; 0 nahi maana gaya).`,
      ),
    modPartial: (axis: string) =>
      t(
        `${axis} showed partial evidence (1/2) — add a clearer reason on the next example.`,
        `${axis} में आंशिक प्रमाण (1/2) दिखे — अगले उदाहरण में अधिक स्पष्ट कारण लिखें।`,
        `${axis} mein partial evidence (1/2) mila — agle example mein clearer reason likhein.`,
      ),
    modVerifiedStrength: (axis: string) =>
      t(
        `Verified strength preserved: ${axis} (2/2, correct).`,
        `सत्यापित मजबूत पक्ष सुरक्षित: ${axis} (2/2, सही)।`,
        `Verified strength preserved: ${axis} (2/2, sahi).`,
      ),
    modMisconceptionStill: t(
      "Earlier reasoning error appeared again on this example — focus here first.",
      "इस उदाहरण में पिछली तर्क-गलती फिर दिखी — पहले इसी पर ध्यान दें।",
      "Is example mein pehli reasoning galti phir dikhi — pehle yahan focus karein.",
    ),
    modMisconceptionDiff: t(
      "A different reasoning error appeared on this example — review the new explanation.",
      "इस उदाहरण में अलग तर्क-गलती दिखी — नया तर्क ध्यान से देखें।",
      "Is example mein alag reasoning galti dikhi — naya explanation review karein.",
    ),
    modSkipped: t(
      "Clarification was skipped on BridgeBack; adding a short follow-up next time can clarify uncertain responses.",
      "BridgeBack में स्पष्टीकरण छोड़ा गया; अगली बार छोटा उत्तर देने से अस्पष्ट जवाब स्पष्ट हो सकते हैं।",
      "BridgeBack mein clarification skip hui; agli baar chhota follow-up dene se uncertain response clear ho sakte hain.",
    ),
  };
}
