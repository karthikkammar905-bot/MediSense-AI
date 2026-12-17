"""Data generation, model training and the assessment logic of MediSense AI."""
import csv, os, random, re

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import BernoulliNB
from sklearn.tree import DecisionTreeClassifier

BASE = os.path.dirname(os.path.abspath(__file__))

# Symptoms grouped by body area: key -> label shown to the user
GROUPS = {
    "General": {"fever": "Fever", "chills": "Chills", "fatigue": "Tiredness",
                "body_ache": "Body ache", "sweating": "Sweating", "loss_of_appetite": "Loss of appetite"},
    "Head": {"headache": "Headache", "dizziness": "Dizziness", "light_sensitivity": "Light sensitivity",
             "stiff_neck": "Stiff neck", "confusion": "Confusion", "fainting": "Fainting"},
    "Nose, throat, eyes": {"runny_nose": "Runny nose", "sneezing": "Sneezing", "sore_throat": "Sore throat",
                           "itchy_eyes": "Itchy eyes", "loss_of_smell": "Loss of smell or taste"},
    "Chest": {"cough": "Cough", "breathlessness": "Difficulty breathing", "chest_pain": "Chest pain",
              "wheezing": "Wheezing", "palpitations": "Fast heartbeat"},
    "Stomach": {"nausea": "Nausea", "vomiting": "Vomiting", "diarrhea": "Loose motions",
                "stomach_pain": "Stomach pain", "heartburn": "Heartburn", "bloating": "Bloating"},
    "Skin, urine, other": {"rash": "Skin rash", "joint_pain": "Joint pain", "burning_urination": "Burning urination",
                           "frequent_urination": "Frequent urination", "excess_thirst": "Excessive thirst",
                           "blurred_vision": "Blurred vision", "pale_skin": "Pale skin",
                           "one_side_weakness": "Weakness on one side", "severe_bleeding": "Heavy bleeding"},
}
LABELS = {k: v for g in GROUPS.values() for k, v in g.items()}
SYMPTOMS = list(LABELS)

# condition: (specialist, {symptom: chance of appearing}, general care advice)
CONDITIONS = {
    "Common Cold": ("General Physician", {"runny_nose": .9, "sneezing": .85, "sore_throat": .7, "cough": .6, "headache": .3, "fatigue": .3, "fever": .2},
        ["Rest and drink warm fluids", "Steam inhalation may ease a blocked nose", "See a doctor if it lasts over 10 days"]),
    "Influenza (Flu)": ("General Physician", {"fever": .95, "body_ache": .85, "fatigue": .85, "chills": .75, "cough": .7, "headache": .65, "sore_throat": .45},
        ["Rest well and stay hydrated", "Stay away from others while feverish", "Consult a doctor early if you are elderly, pregnant or have a long-term illness"]),
    "COVID-19-like Illness": ("General Physician", {"fever": .75, "cough": .75, "loss_of_smell": .8, "fatigue": .7, "sore_throat": .45, "body_ache": .45, "headache": .4, "breathlessness": .12},
        ["Get tested and wear a mask", "Isolate until you know the result", "Seek urgent care if breathing becomes hard"]),
    "Allergic Rhinitis": ("ENT / Allergy Specialist", {"sneezing": .95, "itchy_eyes": .85, "runny_nose": .85, "cough": .2, "headache": .2, "wheezing": .1},
        ["Avoid dust, pollen and other triggers", "Keep rooms clean and wash bedding often", "Ask a doctor about allergy testing"]),
    "Asthma-like Condition": ("Pulmonologist", {"wheezing": .92, "breathlessness": .8, "cough": .75, "fatigue": .3, "chest_pain": .15},
        ["Avoid smoke and dust", "Use only inhalers prescribed to you", "Breathing trouble that does not settle is an emergency"]),
    "Migraine": ("Neurologist", {"headache": .97, "light_sensitivity": .85, "nausea": .7, "vomiting": .35, "dizziness": .35, "blurred_vision": .3},
        ["Rest in a dark, quiet room", "Keep a diary of triggers", "A sudden, worst-ever headache needs emergency care"]),
    "Gastroenteritis": ("General Physician", {"diarrhea": .92, "vomiting": .7, "stomach_pain": .75, "nausea": .75, "fever": .4, "fatigue": .45, "loss_of_appetite": .5},
        ["Sip ORS or clean fluids often", "Eat light, freshly cooked food", "See a doctor if there is blood or very little urine"]),
    "Acid Reflux (GERD)": ("Gastroenterologist", {"heartburn": .95, "bloating": .6, "nausea": .4, "stomach_pain": .4, "cough": .15, "sore_throat": .2},
        ["Eat smaller meals", "Do not lie down right after eating", "Limit spicy and oily food"]),
    "Urinary Tract Infection": ("General Physician / Urologist", {"burning_urination": .95, "frequent_urination": .85, "stomach_pain": .45, "fever": .35, "chills": .2},
        ["Drink plenty of water", "Get a urine test", "Fever with back pain needs prompt care"]),
    "Possible Dengue": ("General Physician", {"fever": .97, "joint_pain": .8, "body_ache": .8, "headache": .75, "rash": .55, "nausea": .45, "fatigue": .65, "chills": .35},
        ["Get a blood test today", "Drink fluids", "Avoid self-medication with painkillers; ask a doctor first"]),
    "Possible Typhoid": ("General Physician", {"fever": .95, "stomach_pain": .65, "loss_of_appetite": .8, "fatigue": .75, "headache": .55, "diarrhea": .3, "sweating": .25},
        ["Get a blood test", "Drink only safe water", "Take antibiotics only when a doctor prescribes them"]),
    "High Blood Sugar (Diabetes risk)": ("Endocrinologist", {"excess_thirst": .92, "frequent_urination": .85, "fatigue": .65, "blurred_vision": .55, "dizziness": .2},
        ["Get a fasting sugar / HbA1c test", "Cut down sugary drinks", "Do not start or stop medicines on your own"]),
    "Possible Anaemia": ("General Physician", {"fatigue": .9, "pale_skin": .8, "dizziness": .7, "palpitations": .45, "headache": .35},
        ["Get a haemoglobin (CBC) test", "Include iron-rich foods", "A doctor should find the cause before any supplements"]),
}

EMERGENCY = {"chest_pain": "Chest pain", "breathlessness": "Difficulty breathing", "confusion": "Confusion",
             "fainting": "Fainting", "one_side_weakness": "Weakness on one side", "severe_bleeding": "Heavy bleeding"}

SYNONYMS = {
    "fever": ["fever", "temperature"], "chills": ["chills", "shivering"], "fatigue": ["tired", "fatigue", "weakness"],
    "body_ache": ["body ache", "body pain", "muscle pain"], "headache": ["headache", "head pain"],
    "dizziness": ["dizzy", "giddiness"], "runny_nose": ["runny nose", "running nose", "blocked nose"],
    "sneezing": ["sneez"], "sore_throat": ["sore throat", "throat pain"], "itchy_eyes": ["itchy eyes", "watery eyes"],
    "loss_of_smell": ["loss of smell", "cannot smell", "can't smell", "no smell", "loss of taste"],
    "cough": ["cough"], "breathlessness": ["breathless", "short of breath", "breathing problem", "shortness of breath", "difficulty breathing", "trouble breathing", "hard to breathe", "can't breathe", "cannot breathe"],
    "chest_pain": ["chest pain", "chest tightness", "pain in chest", "pain in my chest", "chest hurts", "chest is paining", "heart pain"], "wheezing": ["wheez"],
    "nausea": ["nausea", "feel like vomiting"], "vomiting": ["vomiting", "vomited", "throwing up"],
    "diarrhea": ["diarrhea", "diarrhoea", "loose motion"], "stomach_pain": ["stomach pain", "stomach ache", "abdominal pain"],
    "heartburn": ["heartburn", "acidity"], "rash": ["rash"], "joint_pain": ["joint pain"],
    "burning_urination": ["burning urin", "burning while urin", "pain while urin"],
    "frequent_urination": ["frequent urin"], "excess_thirst": ["thirst"], "blurred_vision": ["blurred vision", "blurry"],
    "fainting": ["faint", "passed out", "unconscious"], "confusion": ["confus"], "severe_bleeding": ["bleeding heavily", "heavy bleeding"],
    "one_side_weakness": ["one side weak", "weakness on one side", "weak on one side", "numbness on one side", "face drooping", "slurred speech"],
}


def extract_symptoms(text):
    """Find symptoms in a sentence, skipping simple negations such as 'no fever'."""
    found = []
    text = (text or "").lower().replace("’", "'")
    for clause in re.split(r"[.,;!?]|\bbut\b|\band\b", text):
        for key, phrases in SYNONYMS.items():
            for p in phrases:
                m = re.search(r"\b" + re.escape(p), clause)
                if not m:
                    continue
                negated = re.search(r"\b(no|not|without|don't have|do not have)\s+(\w+\s)?$", clause[:m.start()])
                if not negated and key not in found:
                    found.append(key)
                break
    return found


def make_dataset(per_class=300, seed=42):
    """Create an educational (synthetic) symptom dataset with a little noise."""
    rng = random.Random(seed)
    X, y = [], []
    for name, (_, profile, _) in CONDITIONS.items():
        made = 0
        while made < per_class:
            row = [int(rng.random() < profile.get(s, .02)) for s in SYMPTOMS]
            if sum(row) >= 2:
                X.append(row); y.append(name); made += 1
    return np.array(X), np.array(y)


def train():
    X, y = make_dataset()
    with open(os.path.join(BASE, "data", "symptom_dataset.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(SYMPTOMS + ["condition"])
        w.writerows([list(r) + [c] for r, c in zip(X, y)])
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.2, random_state=42, stratify=y)
    models = {
        "Logistic Regression": LogisticRegression(max_iter=2000),
        "Naive Bayes": BernoulliNB(),
        "Random Forest": RandomForestClassifier(n_estimators=150, random_state=42),
        "Decision Tree": DecisionTreeClassifier(max_depth=10, random_state=42),
    }
    scores = {}
    for name, m in models.items():
        pred = m.fit(Xtr, ytr).predict(Xte)
        scores[name] = {"accuracy": round(100 * accuracy_score(yte, pred), 1),
                        "precision": round(100 * precision_score(yte, pred, average="macro"), 1),
                        "recall": round(100 * recall_score(yte, pred, average="macro"), 1),
                        "f1": round(100 * f1_score(yte, pred, average="macro"), 1)}
    best = max(scores, key=lambda n: scores[n]["accuracy"])
    return models[best], best, scores


MODEL, MODEL_NAME, SCORES = train()


def assess(symptoms, age, days, severity):
    symptoms = [s for s in dict.fromkeys(symptoms) if s in LABELS]
    alerts = [EMERGENCY[s] for s in symptoms if s in EMERGENCY]
    result = {"symptoms": [LABELS[s] for s in symptoms], "alerts": alerts, "predictions": []}
    if alerts:  # safety rule runs before the AI model
        result.update(level="Emergency", color="red",
                      message="Call 112 or 108 (ambulance) or go to the nearest hospital now. Do not wait for an online result.")
        return result
    if len(symptoms) < 2:
        result.update(level="Need more information", color="grey",
                      message="Select at least two symptoms. If you feel very unwell, see a doctor without waiting.")
        return result
    row = np.array([[int(s in symptoms) for s in SYMPTOMS]])
    probs = MODEL.predict_proba(row)[0]
    for i in np.argsort(probs)[::-1][:3]:
        name = MODEL.classes_[i]
        specialist, profile, advice = CONDITIONS[name]
        result["predictions"].append({"name": str(name), "score": round(float(probs[i]) * 100, 1),
            "specialist": specialist, "advice": advice,
            "matched": [LABELS[s] for s in symptoms if s in profile]})
    top = result["predictions"][0]["name"]
    if severity == "severe" or top == "Possible Dengue" or ("fever" in symptoms and days >= 3) or "stiff_neck" in symptoms:
        level, color, msg = "See a doctor today", "orange", "Your answers suggest you should be checked by a doctor today."
    elif severity == "moderate" or days >= 7 or age < 5 or age >= 65:
        level, color, msg = "Book a doctor visit", "yellow", "Arrange a doctor visit in the next day or two."
    else:
        level, color, msg = "Self-care and watch", "green", "Rest and monitor. See a doctor if symptoms worsen or continue."
    result.update(level=level, color=color, message=msg)
    return result
