"""
ai_llm_engine.py
Lightweight AI difficulty predictor + optional Gemini LLM integration.
Generates:
  1. Wake-up difficulty score (0-100)
  2. Personalized Hinglish/English wake-up motivation message
  3. Quick 1-question brain-check quiz (with offline fallback)
"""

import os
import random
from typing import Dict, List


_OFFLINE_QUIZZES = [
    {"q": "Binary Search works on which type of array?", "options": ["Sorted", "Unsorted", "Random"], "answer": "Sorted"},
    {"q": "Queue follows which principle?", "options": ["FIFO", "LIFO", "Random"], "answer": "FIFO"},
    {"q": "Stack follows which principle?", "options": ["LIFO", "FIFO", "Sorted"], "answer": "LIFO"},
    {"q": "What is the average lookup time of a Hash Map?", "options": ["O(1)", "O(n)", "O(n^2)"], "answer": "O(1)"},
]


def predict_wakeup_difficulty(history: List[Dict], target_hour: int, current_snoozes: int) -> Dict:
    """
    Simple explainable AI risk model (0-100 score) predicting how hard it is
    for the student to wake up right now, based on snooze history and hour.
    """
    if 4 <= target_hour <= 6:
        hour_factor = 35
    elif 7 <= target_hour <= 8:
        hour_factor = 20
    else:
        hour_factor = 10

    snooze_factor = min(40, current_snoozes * 15)

    if history:
        avg_snoozes = sum(r.get("snooze_count", 0) for r in history) / len(history)
        avg_seconds = sum(r.get("seconds_taken", 5.0) for r in history) / len(history)
        hist_factor = min(25, avg_snoozes * 8 + max(0, avg_seconds - 5) * 1.2)
    else:
        hist_factor = 5

    score = int(min(100, round(hour_factor + snooze_factor + hist_factor)))

    if score >= 70:
        level = "Hard"
        recommended_hold = 8
        recommended_activity = "Squats (5 reps)"
    elif score >= 40:
        level = "Medium"
        recommended_hold = 5
        recommended_activity = "Arm Raises (5 reps)"
    else:
        level = "Easy"
        recommended_hold = 3
        recommended_activity = "Hands Up Hold"

    return {
        "score": score,
        "level": level,
        "hour_factor": hour_factor,
        "snooze_factor": snooze_factor,
        "hist_factor": round(hist_factor, 1),
        "recommended_hold": recommended_hold,
        "recommended_activity": recommended_activity,
    }


def generate_llm_wakeup_message(
    label: str,
    difficulty: Dict,
    snooze_count: int,
    activity: str,
    hold_seconds: int,
) -> str:
    """
    Uses Gemini API (if GEMINI_API_KEY is set and google-genai is installed)
    to generate a short, motivating wake-up challenge message.
    Falls back cleanly to a smart template if no API key is present.
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        try:
            from google import genai  # type: ignore

            client = genai.Client(api_key=api_key)
            prompt = (
                f"You are a friendly Smart Alarm Clock coach for a student. "
                f"Alarm label: '{label}'. Snooze count: {snooze_count}. "
                f"AI wake-up difficulty: {difficulty['level']} ({difficulty['score']}/100). "
                f"To stop the alarm, the student must do '{activity}' for {hold_seconds} seconds in front of the camera. "
                f"Write a short 2-line motivating wake-up message in simple English."
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            if response and getattr(response, "text", None):
                return response.text.strip()
        except Exception:
            pass

    if difficulty["level"] == "Hard":
        return (
            f"Good morning! You snoozed '{label}' {snooze_count} time(s). "
            f"Time to get up — complete {activity} ({hold_seconds}s) in front of the camera to stop the alarm."
        )
    if difficulty["level"] == "Medium":
        return (
            f"Rise and shine! '{label}' is ringing. "
            f"Complete {activity} for {hold_seconds} seconds in front of the camera to start your day."
        )
    return (
        f"Good morning! It is time for '{label}'. "
        f"Do a quick {activity} ({hold_seconds}s) in front of the camera to turn off the alarm."
    )


def get_wakeup_quiz() -> Dict:
    """Return a quick basic-DSA brain-check quiz question."""
    return random.choice(_OFFLINE_QUIZZES)
