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
