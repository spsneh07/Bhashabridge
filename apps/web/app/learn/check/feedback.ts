import type { Language } from "../api";
export function feedback(lang: Language) {
  const t = (en: string, hi: string, mix: string) =>
    lang === "hi" ? hi : lang === "hinglish" ? mix : en;
  return {
    t,
    outcomes: {
      UNDERSTANDING_DEMONSTRATED: t(
        "Your explanation and English term both fit this example.",
        "इस उदाहरण में आपका तर्क और अंग्रेज़ी शब्द दोनों सही हैं।",
        "Is example mein aapka logic aur English term dono sahi hain.",
      ),
      LIKELY_LANGUAGE_GAP: t(
        "You explained the idea well. Let’s practise the English term.",
        "आपने विचार अच्छी तरह समझाया। अब अंग्रेज़ी शब्द का अभ्यास करें।",
        "Aapne idea achchhi tarah samjhaya. Ab English term ki practice karein.",
      ),
      POSSIBLE_CONCEPT_GAP: t(
        "You recognized the English term. Let’s revisit how the idea works.",
        "आपने अंग्रेज़ी शब्द पहचाना। आइए फिर समझें कि यह कैसे काम करता है।",
        "Aapne English term pehchana. Ab dekhein ki yeh idea kaise kaam karta hai.",
      ),
      POSSIBLE_MIXED_GAP: t(
        "Let’s explore the idea and its English term together.",
        "आइए विचार और उसके अंग्रेज़ी शब्द को साथ समझें।",
        "Chaliye idea aur uska English term saath samjhein.",
      ),
      INCONCLUSIVE: t(
        "There isn’t enough clear evidence yet. Choose what you’d like to explore.",
        "अभी स्पष्ट निष्कर्ष के लिए पर्याप्त जानकारी नहीं है। आप तय करें कि क्या दोहराना है।",
        "Abhi clear conclusion ke liye kaafi evidence nahi hai. Aap chunein kya revise karna hai.",
      ),
    },
    levels: [
      t(
        "Reinforcement recommended",
        "दोबारा अभ्यास उपयोगी होगा",
        "Practice se madad mil sakti hai",
      ),
      t("Partial evidence", "आंशिक प्रमाण", "Kuch evidence mila"),
      t("Understanding demonstrated", "समझ दिखाई दी", "Samajh dikh rahi hai"),
      t(
        "Insufficient evidence",
        "पर्याप्त जानकारी नहीं",
        "Kaafi evidence nahi mila",
      ),
    ],
    paths: {
      term_only: [
        "TermBridge",
        t(
          "Connect the English term to the idea in your own explanation.",
          "अपने तर्क को सही अंग्रेज़ी शब्द से जोड़ें।",
          "Apne explanation ko English term se jodein.",
        ),
      ],
      concept: [
        "PersonaClass",
        t(
          "Work through the reasoning in a format you choose.",
          "अपने चुने तरीके से तर्क को समझें।",
          "Apne pasand ke format mein reasoning samjhein.",
        ),
      ],
      both: [
        "PersonaClass + TermBridge",
        t(
          "Revisit the idea, then practise naming it in English.",
          "पहले विचार समझें, फिर उसका अंग्रेज़ी नाम दोहराएँ।",
          "Pehle idea samjhein, phir English naam ki practice karein.",
        ),
      ],
      extension: [
        t("Extension exercise", "नया अभ्यास", "Nayi exercise"),
        t(
          "Try applying what you know in a different situation.",
          "अपनी समझ को नई स्थिति में आज़माएँ।",
          "Apni samajh ek nayi situation mein aazmayein.",
        ),
      ],
      learner_choice: [
        t("Choose as you go", "आगे बढ़ते हुए चुनें", "Aage badhte hue chunein"),
        t(
          "Keep your options open and decide which activity to try later.",
          "अभी सभी विकल्प खुले रखें और अभ्यास बाद में चुनें।",
          "Options khule rakhein aur activity baad mein chunein.",
        ),
      ],
    },
    formats: {
      story: [
        t("Story Mode", "कहानी", "Kahani"),
        t(
          "Follow a short everyday scenario.",
          "रोज़मर्रा की कहानी से समझें।",
          "Roz ki kahani se samjhein.",
        ),
      ],
      visual: [
        t("Labelled Visual Mode", "नामांकित चित्र", "Labelled diagram"),
        t(
          "Explore a diagram with labels.",
          "नामांकित चित्र से समझें।",
          "Labels wale diagram se samjhein.",
        ),
      ],
      steps: [
        t("Step-by-Step Mode", "चरणों में हल", "Step-by-step solution"),
        t(
          "Follow a worked example one step at a time.",
          "हल किया हुआ उदाहरण चरणों में देखें।",
          "Solved example step by step dekhein.",
        ),
      ],
    },
  };
}
