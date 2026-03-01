from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi
from urllib.parse import urlparse, parse_qs
import re

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AskRequest(BaseModel):
    video_url: str
    topic: str


def extract_video_id(url: str):
    parsed = urlparse(url)
    if "youtu.be" in parsed.netloc:
        return parsed.path[1:]
    elif "youtube.com" in parsed.netloc:
        return parse_qs(parsed.query).get("v", [None])[0]
    return None


def seconds_to_hhmmss(seconds: float):
    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours:02}:{minutes:02}:{secs:02}"


def clean_text(text):
    return re.sub(r'[^a-z0-9 ]', '', text.lower())


@app.post("/ask")
def ask_video(request: AskRequest):
    video_id = extract_video_id(request.video_url)

    default_response = {
        "timestamp": "00:00:00",
        "video_url": request.video_url,
        "topic": request.topic
    }

    if not video_id:
        return default_response

    try:
        transcript = YouTubeTranscriptApi.get_transcript(video_id)
    except Exception:
        return default_response

    topic_words = clean_text(request.topic).split()

    best_match_time = None
    best_score = 0

    for entry in transcript:
        text = clean_text(entry["text"])
        score = sum(1 for word in topic_words if word in text)

        if score > best_score:
            best_score = score
            best_match_time = entry["start"]

    if best_match_time is not None and best_score > 0:
        return {
            "timestamp": seconds_to_hhmmss(best_match_time),
            "video_url": request.video_url,
            "topic": request.topic
        }

    return default_response