"""Conversation logic of the MediSense chatbot (works offline)."""
import re

import knowledge
import model

CRISIS = re.compile(r"suicid|kill(ing)? myself|end(ing)? my life|want to die|self[- ]?harm|hurt(ing)? myself")
POISON = re.compile(r"overdose|poison|swallowed|snake ?bite|seizure|fits\b")
MEDICINE = re.compile(r"medicine|tablet|dose|dosage|antibiotic|paracetamol|\bdrug")
DONE = re.compile(r"^\s*(no+|nope|nothing( else)?|done|that'?s all|no,? that'?s all)\s*[.!]*\s*$")

START = {"step": "symptoms", "symptoms": []}


def reply(text, state, options=(), result=None):
    return {"reply": text, "state": state, "options": list(options), "result": result}


AID = {"choking": r"chok", "burn": r"\bburn(s|t|ed)?\b", "cut": r"\bcut\b|wound", "nosebleed": r"nose ?bleed",
       "sprain": r"sprain|twisted (my )?ankle", "fainting": r"first aid.*faint"}
PAGES = {r"\bbmi\b|body mass": "Open the BMI page from the menu to calculate your BMI.",
         r"\bdiet\b|food plan|meal": "Open the Diet page for meal ideas.",
         r"exercise|workout|fitness": "Open the Exercise page for routines.",
         r"remind": "Open the Reminders page to add a medicine reminder."}


def parse_days(t):
    if "yesterday" in t:
        return 1
    if "today" in t or "morning" in t:
        return 0
    m = re.search(r"(\d+|\ba\b|\bone\b|\btwo\b|\bthree\b)\s*(day|week|month)?", t)
    if not m:
        return None
    n = {"a": 1, "one": 1, "two": 2, "three": 3}.get(m[1]) or int(m[1])
    n *= {"week": 7, "month": 30}.get(m[2], 1)
    return n if n <= 365 else None


def chat(message, state):
    t = (message or "").lower().replace("’", "'").strip()[:500]
    state = state if isinstance(state, dict) else {}
    step = state.get("step", "symptoms")
    symptoms = [s for s in state.get("symptoms", []) if s in model.LABELS]
    state = {**state, "step": step, "symptoms": symptoms}

    # Safety checks run on every message, at every step
    if CRISIS.search(t):
        return reply("I'm really sorry you're going through this. You deserve support right now. Please call Tele-MANAS on 14416 "
                     "(free, 24x7) or 112, and tell someone near you so you are not alone. Are you in immediate danger?", state)
    if POISON.search(t):
        return reply("This can be an emergency. Call 112 or 108 now, or go to the nearest hospital. Do not wait.", dict(START))
    for key, pattern in AID.items():
        if re.search(pattern, t) and (key != "fainting" or "first aid" in t):
            icon, title, steps = knowledge.FIRST_AID[key]
            return reply(f"{icon} {title}: " + " → ".join(steps) + ". In an emergency call 112.", state)
    new = model.extract_symptoms(t)
    symptoms += [s for s in new if s not in symptoms]
    if any(s in model.EMERGENCY for s in symptoms):
        r = model.assess(symptoms, 30, 0, "severe")
        return reply("⚠️ I noticed a danger sign. " + r["message"], dict(START), result=r)
    if not new:
        for pattern, answer in PAGES.items():
            if re.search(pattern, t):
                return reply(answer, state)
    if MEDICINE.search(t) and not new:
        return reply("I can't suggest medicines or doses. Please ask a doctor or pharmacist. I can help you check your symptoms.", state)
    if re.match(r"^(hi+|hello|hey|good (morning|evening))\b", t) and not new:
        return reply("Hello! 👋 Tell me what you are feeling, for example: “I have fever and headache”.", state)

    if step == "symptoms":
        names = ", ".join(model.LABELS[s] for s in symptoms)
        if DONE.match(t) and len(symptoms) >= 2:
            return reply("How many days have you had this?", {**state, "step": "days"}, options=["Today", "2 days", "5 days", "2 weeks"])
        if DONE.match(t) and symptoms:
            return reply("One symptom is not enough for me to assess. Please see a doctor if it worries you or continues.",
                         dict(START))
        if not new:
            return reply("Sorry, I didn't catch a new symptom. Try words like fever, cough, headache or stomach pain."
                         + (" Or choose “No, that's all”." if symptoms else ""), state,
                         options=["No, that's all"] if symptoms else ["I have fever and cough", "I have a headache"])
        ask = "Do you have anything else?" if len(symptoms) >= 2 else "What else are you feeling?"
        return reply(f"Noted: {names}. {ask}", state, options=["No, that's all"] if len(symptoms) >= 2 else [])

    if step == "days":
        days = parse_days(t)
        if days is None:
            return reply("Please tell me the number of days, such as “3 days” or “1 week”.", state)
        return reply("How bad is it?", {**state, "step": "severity", "days": days}, options=["Mild", "Moderate", "Severe"])

    if step == "severity":
        sev = next((s for s in ("severe", "moderate", "mild") if s in t), None)
        if not sev:
            return reply("Please choose mild, moderate or severe.", state, options=["Mild", "Moderate", "Severe"])
        return reply("Last question: what is your age?", {**state, "step": "age", "severity": sev})

    m = re.search(r"\b\d{1,3}\b", t)
    if not m or int(m[0]) > 120:
        return reply("Please type your age as a number.", state)
    r = model.assess(symptoms, int(m[0]), int(state.get("days", 0)), state.get("severity", "mild"))
    return reply("Here is your assessment. To check again, just type your symptoms.", dict(START), result=r)
