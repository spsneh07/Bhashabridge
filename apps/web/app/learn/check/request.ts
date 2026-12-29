import type { Language } from "../api";
import { feedback } from "./feedback";
import type { Command, Snapshot } from "./contracts";
export async function request(command?: Command): Promise<Snapshot> {
  const response = await fetch("/api/check", {
    method: command ? "POST" : "GET",
    body: command ? JSON.stringify(command) : undefined,
    headers: { "Content-Type": "application/json" },
    cache: "no-store",
    signal: AbortSignal.timeout(command ? 125000 : 15000),
  });
  if (!response.ok) throw await readFailure(response);
  return response.json();
}

// A page restored from the back/forward cache must reauthorize before redisplay.
export function protectHistory() {
  function conceal(event: PageTransitionEvent) {
    if (event.persisted) document.body.hidden = true;
  }
  function revisit(event: PageTransitionEvent) {
    if (event.persisted) window.location.reload();
  }
  window.addEventListener("pagehide", conceal);
  window.addEventListener("pageshow", revisit);
  return () => {
    window.removeEventListener("pagehide", conceal);
    window.removeEventListener("pageshow", revisit);
  };
}

export class WorkflowFailure extends Error {
  constructor(
    public status: number,
    public code: string,
    public language?: Language,
    public retryable?: boolean,
  ) {
    super(code);
  }
}

export function canRetryEvaluation(error: unknown): boolean {
  if (error instanceof WorkflowFailure) {
    if (error.code === "provider_configuration" || error.retryable === false) {
      return false;
    }
  }
  return true;
}

export async function readFailure(response: Response) {
  const data = await response.json().catch(() => null);
  return new WorkflowFailure(
    response.status,
    data?.code,
    data?.language,
    typeof data?.retryable === "boolean" ? data.retryable : undefined,
  );
}

export function explanation(
  error: unknown,
  fallback?: Language,
  responsesPreserved = false,
  operation: "BridgeCheck" | "BridgeBack" | "lesson" | "setup" | "other" = "other",
) {
  const problem = error instanceof WorkflowFailure ? error : undefined;
  const { t } = feedback(problem?.language ?? fallback ?? "en");
  const timeout = problem?.code === "provider_timeout";
  const evaluation = operation === "BridgeCheck" || operation === "BridgeBack";
  const quota = problem?.code === "provider_failure" && problem.status === 429;
  if (timeout || problem?.code === "service_unavailable" || (evaluation && quota)) {
    if (evaluation) {
      const reason = quota
        ? t(
            `${operation} reached its evaluation limit. Wait before retrying.`,
            `${operation} की मूल्यांकन सीमा पूरी हो गई है। कुछ देर बाद फिर प्रयास करें।`,
            `${operation} ki evaluation limit aa gayi hai. Thoda ruk kar retry karein.`,
          )
        : timeout
        ? t(
            `${operation} could not finish evaluating your answers in time.`,
            `${operation} में आपके उत्तरों का मूल्यांकन समय सीमा के भीतर पूरा नहीं हो सका।`,
            `${operation} mein answers ka evaluation time limit mein poora nahi hua.`,
          )
        : t(
            `${operation} evaluation is temporarily unavailable.`,
            `${operation} में अभी उत्तरों का मूल्यांकन नहीं हो पा रहा है।`,
            `${operation} mein abhi answers evaluate nahi ho pa rahe hain.`,
          );
      const recovery = responsesPreserved
        ? t(
            "Both answers are saved. When you retry, we’ll check for a result first. Retrying won’t extend your session.",
            "आपके दोनों उत्तर सुरक्षित हैं। फिर प्रयास करने पर हम पहले देखेंगे कि परिणाम तैयार है या नहीं। सत्र का समय नहीं बढ़ेगा।",
            "Dono answers saved hain. Retry par hum pehle check karenge ki result ready hai ya nahi. Session ka time nahi badhega.",
          )
        : t(
            "Check your saved progress before retrying.",
            "फिर प्रयास करने से पहले अपनी सहेजी हुई प्रगति जाँचें।",
            "Retry se pehle saved progress check karein.",
          );
      return reason + " " + recovery;
    }
    if (operation === "setup")
      return timeout
        ? t(
            "Preparing BridgeCheck timed out. Try again later.",
            "समय सीमा के भीतर BridgeCheck तैयार नहीं हो सका। थोड़ी देर बाद फिर प्रयास करें।",
            "BridgeCheck time limit mein ready nahi hua. Thodi der baad retry karein.",
          )
        : t(
            "BridgeCheck setup is temporarily unavailable. Try again later.",
            "अभी BridgeCheck तैयार नहीं हो पा रहा है। थोड़ी देर बाद फिर प्रयास करें।",
            "Abhi BridgeCheck ready nahi ho pa raha hai. Thodi der baad retry karein.",
          );
    if (operation !== "lesson")
      return t(
        "This step could not finish. Check your saved progress before retrying.",
        "यह चरण पूरा नहीं हो सका। फिर प्रयास करने से पहले अपनी सहेजी हुई प्रगति जाँचें।",
        "Yeh step poora nahi hua. Retry se pehle saved progress check karein.",
      );
  }
  switch (problem?.code) {
    case "active_bridgeback":
      return t(
        "Continue your current BridgeBack before reviewing earlier answers.",
        "पहले चल रहा BridgeBack पूरा करें। फिर पिछले उत्तर देख सकेंगे।",
        "Pehle current BridgeBack poora karein, phir purane answers dekhein.",
      );
    case "concurrent_request":
      return t(
        "Another request is saving. Wait a moment, then resume.",
        "एक अनुरोध सहेजा जा रहा है। थोड़ी देर बाद फिर से जारी रखें।",
        "Ek request save ho rahi hai. Thoda ruk kar Resume karein.",
      );
    case "expired_session":
      return t(
        "This session has expired or is no longer available. Set up a new check.",
        "यह सत्र अब उपलब्ध नहीं है। नई जाँच शुरू करें।",
        "Yeh session ab available nahi hai. Naya check shuru karein.",
      );
    case "missing_session":
      return t(
        "No session found. Use the original browser or set up a check.",
        "सत्र नहीं मिला। उसी ब्राउज़र में खोलें या नई जाँच शुरू करें।",
        "Session nahi mila. Wahi browser kholein ya naya check shuru karein.",
      );
    case "invalid_transition":
      return t(
        "This step is unavailable. Resume to see your saved step.",
        "यह चरण उपलब्ध नहीं है। सहेजे गए चरण से फिर शुरू करें।",
        "Yeh step available nahi hai. Saved step se Resume karein.",
      );
    case "provider_configuration":
      return t(
        "Generation is unavailable. Contact the operator before trying again.",
        "सेवा उपलब्ध नहीं है। फिर से प्रयास करने से पहले संचालक से संपर्क करें।",
        "Service available nahi hai. Retry se pehle operator se sampark karein.",
      );
    case "provider_timeout":
      return responsesPreserved
        ? t(
            "Lesson generation timed out before it could finish. Your answers and selected support path are saved. Retry this lesson when ready.",
            "समय सीमा के भीतर पाठ तैयार नहीं हो सका। आपके उत्तर और चुना हुआ सहायता-पथ सुरक्षित हैं। तैयार होने पर पाठ फिर से बनाने की कोशिश करें।",
            "Time limit mein lesson taiyaar nahi ho saka. Aapke answers aur chuna hua support path saved hain. Taiyaar hon to lesson dobara try karein.",
          )
        : t(
            "Lesson generation timed out before it could finish. Check your saved progress before retrying.",
            "समय सीमा के भीतर पाठ तैयार नहीं हो सका। फिर कोशिश करने से पहले अपनी सहेजी हुई प्रगति जाँचें।",
            "Time limit mein lesson taiyaar nahi ho saka. Retry se pehle saved progress check karein.",
          );
    case "service_unavailable":
      return responsesPreserved
        ? t(
            "Lesson generation is temporarily unavailable. Your answers and selected support path are saved. Retry this lesson later.",
            "पाठ बनाने की सेवा अभी उपलब्ध नहीं है। आपके उत्तर और चुना हुआ सहायता-पथ सुरक्षित हैं। बाद में फिर कोशिश करें।",
            "Lesson banane ki service abhi available nahi hai. Aapke answers aur chuna hua support path saved hain. Baad mein dobara try karein.",
          )
        : t(
            "Lesson generation is temporarily unavailable. Check your saved progress before retrying.",
            "पाठ बनाने की सेवा अभी उपलब्ध नहीं है। फिर कोशिश करने से पहले अपनी सहेजी हुई प्रगति जाँचें।",
            "Lesson banane ki service abhi available nahi hai. Retry se pehle saved progress check karein.",
          );
    case "provider_failure":
      if (problem.status === 429)
        return t(
          "Gemini reached a usage limit. Wait before retrying this step.",
          "Gemini की उपयोग सीमा आ गई है। कुछ देर बाद फिर प्रयास करें।",
          "Gemini ki usage limit aa gayi hai. Thodi der baad retry karein.",
        );
      return t(
        "Gemini could not verify a response. Wait and retry this step.",
        "Gemini उत्तर की पुष्टि नहीं कर सका। थोड़ी देर बाद फिर प्रयास करें।",
        "Gemini response verify nahi kar saka. Thoda ruk kar dobara try karein.",
      );
  }
  if (problem?.status === 404)
    return "No active check was found. It may have expired.";
  if (problem?.status === 409)
    return t(
      "Check your saved step before retrying.",
      "फिर प्रयास करने से पहले सहेजा गया चरण देखें।",
      "Retry se pehle saved step dekhein.",
    );
  return t(
    "The service didn’t respond. Check your connection and retry.",
    "सेवा से उत्तर नहीं मिला। कनेक्शन जाँचें और फिर प्रयास करें।",
    "Service ka response nahi mila. Connection check karke retry karein.",
  );
}
