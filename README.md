# Smart AI Alarm Clock (DSA + Python + AI + LLM + OpenCV + MediaPipe)

Ek student-friendly, innovative project jisme alarm **sirf tabhi band hota hai** jab aap uthkar camera ke samne required physical activity complete karte hain.

## Features (All 4 Pillars + Computer Vision)
- **Basic DSA (`dsa_engine.py`)**:
  - **Sorting** (Insertion Sort): alarms ko time aur priority ke hisab se sort karta hai.
  - **Binary Search**: sorted alarm list se next upcoming alarm aur insert position turant nikalta hai.
  - **Hash Map (`dict`)**: alarm details aur snooze count ka O(1) lookup.
  - **Queue (`deque`) & Stack (`list`)**: upcoming alarms (FIFO) aur snoozed history (LIFO).
- **AI (`ai_llm_engine.py`)**: Snooze history + time of day se wake-up difficulty score (0–100) predict karta hai aur activity adjust karta hai.
- **LLM (`ai_llm_engine.py`)**: Personalized morning motivation / challenge message (Gemini API optional via `GEMINI_API_KEY`; offline fallback built-in).
- **OpenCV + MediaPipe (`vision_activity.py`)**: Webcam se real-time body pose track karke **Hands Up Hold** ya **Arm Raises (reps)** verify karta hai.

## Quick Start
```bash
pip install -r requirements.txt
streamlit run app.py
```

### Optional: Enable Live Gemini LLM Messages
```powershell
$env:GEMINI_API_KEY="YOUR_API_KEY"
streamlit run app.py
```
