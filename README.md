# AI Health Assistant (MediSense AI)

Symptom assessment, chatbot (text and voice), BMI, exercise, diet, medicine reminders,
first aid and weekly report. Educational project: not a medical diagnosis.

## Run (Python 3.9+)
    pip install -r requirements.txt
    python app.py
Open http://127.0.0.1:5000  (Windows: double-click run_windows.bat)

## Test
    python test_app.py

## Accounts
Open the site, choose **Create an account**, then log in. Each user's history, BMI,
reminders and water tracking are private. Passwords are stored hashed.

## Pages
Login /login | Register /register | Dashboard / | Chatbot /chat | Symptoms /check | BMI /bmi | Exercise /exercise | Diet /diet
Reminders /reminders | Weekly report /report | First aid /firstaid | History /history | AI insights /insights

## Files
app.py (server and database), model.py (data, ML, safety rules), chatbot.py (conversation),
knowledge.py (first aid, exercise, diet), templates/ and static/ (interface),
data/symptom_dataset.csv, screenshots/, Project_Report.docx

## Notes
- Voice input and output use the browser (Chrome or Edge). Voice recognition needs internet.
- Reminder pop-ups appear while the website is open.
- Colour theme (Ocean, Sunset, Mint) can be changed from the side menu; your choice is remembered.
- Training data is synthetic, so accuracy figures are not real medical accuracy.
