"""Knowledge base: first aid, exercise, diet and daily health tips (general guidance only)."""

FIRST_AID = {
    "burn": ("🔥", "Minor burn", ["Cool under running water for 20 minutes", "Remove rings or tight items nearby", "Cover loosely with a clean cloth or cling film", "Do not apply ice, butter or toothpaste", "See a doctor for large, deep, face or electrical burns"]),
    "cut": ("🩹", "Cut or wound", ["Press firmly with a clean cloth", "Rinse with clean running water", "Cover with a clean dressing", "See a doctor if it is deep, dirty or keeps bleeding", "Ask about a tetanus shot"]),
    "nosebleed": ("👃", "Nosebleed", ["Sit up and lean slightly forward", "Pinch the soft part of the nose for 10-15 minutes", "Breathe through the mouth", "Get help if it lasts over 20 minutes or follows a head injury"]),
    "sprain": ("🦶", "Sprain", ["Rest the injured part", "Apply a cold pack wrapped in cloth for 15-20 minutes", "Wrap with a bandage, not too tight", "Keep it raised", "See a doctor if you cannot put weight on it"]),
    "fainting": ("😵", "Someone fainted", ["Check that they are breathing; if not, call 112 and start CPR", "Lay them on their back and raise the legs", "Loosen tight clothing", "Call 112 if they do not wake within one minute"]),
    "choking": ("🆘", "Choking (adult)", ["Call 112 if they cannot speak, cough or breathe", "Encourage coughing if they still can", "Give up to 5 back blows between the shoulder blades", "Then up to 5 abdominal thrusts, and repeat"]),
}

EXERCISE = {
    "Beginner": [("🚶", "Brisk walk", "20 minutes"), ("🧘", "Full body stretching", "10 minutes"), ("🪑", "Chair squats", "2 sets of 10"), ("🌬️", "Deep breathing", "5 minutes")],
    "Intermediate": [("🏃", "Jogging", "20 minutes"), ("🏋️", "Squats", "3 sets of 15"), ("💪", "Push-ups", "3 sets of 10"), ("🧘", "Yoga: Surya Namaskar", "6 rounds")],
    "Desk break": [("🙆", "Neck and shoulder rolls", "2 minutes"), ("🚶", "Walk around", "5 minutes"), ("👀", "20-20-20 eye rest", "every 20 minutes"), ("🤸", "Standing back stretch", "1 minute")],
}

DIET = {
    "Balanced": {"veg": ["Idli or oats with sambar and fruit", "Rice or roti, dal, vegetables and curd", "Roasted chana or a fruit", "Roti with paneer or dal and salad"],
                 "nonveg": ["Eggs with whole wheat bread and fruit", "Rice or roti, chicken curry, vegetables and curd", "Buttermilk and a handful of nuts", "Roti with fish or egg curry and salad"]},
    "Weight management": {"veg": ["Vegetable oats or pesarattu", "Brown rice or millet, dal and plenty of vegetables", "Fruit or sprouts", "Vegetable soup, roti and paneer"],
                          "nonveg": ["Boiled eggs and fruit", "Millet or roti, grilled chicken and vegetables", "Sprouts or buttermilk", "Soup, roti and fish"]},
    "Healthy weight gain": {"veg": ["Milk, banana, nuts and upma", "Rice, dal, ghee, vegetables and curd", "Peanut chikki and a fruit shake", "Roti, paneer curry and rice"],
                            "nonveg": ["Eggs, banana and milk", "Rice, chicken curry, vegetables and curd", "Nuts and a fruit shake", "Roti, egg or fish curry and rice"]},
}

TIPS = ["Drink water regularly through the day.", "Sleep 7 to 9 hours every night.", "Walk for at least 30 minutes on most days.",
        "Wash your hands with soap before eating.", "Eat a variety of vegetables and fruits.", "Take short screen breaks to rest your eyes.",
        "Share your worries with someone you trust."]
