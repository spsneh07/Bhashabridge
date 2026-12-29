import type { Language } from "./api";

export function topicLabel(topic: string, language: Language) {
  switch (topic) {
    case "osmosis":
      return language === "hi" ? "परासरण" : "Osmosis";
    case "derivative":
      return language === "hi" ? "अवकलज" : "Derivative";
    case "ohms_law":
    case "Ohm's law":
      return language === "hi" ? "ओम का नियम" : "Ohm's law";
    case "limiting_reactant":
    case "limiting reactant":
      return language === "hi" ? "सीमांत अभिकारक" : "Limiting reactant";
    default:
      return topic.replaceAll("_", " ");
  }
}
