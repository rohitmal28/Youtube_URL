from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi
from urllib.parse import urlparse, parse_qs
import re

app = FastAPI()

class AskRequest(BaseModel):
    video_url: str
    topic: str

def extract_video_id(url: str):
    """
    Extract video ID from normal or short YouTube URL
    """
    parsed = urlparse(url)

    if "youtu.be" in parsed.netloc:
        return parsed.path[1:]
    elif "youtube.com" in parsed.netloc:
        return parse_qs(parsed.query).get("v", [None])[0]
    else:
        return None

def seconds_to_hhmmss(seconds: float):
    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours:02}:{minutes:02}:{secs:02}"

@app.post("/ask")
def ask_video(request: AskRequest):
    video_id = extract_video_id(request.video_url)

    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")

    try:
        transcript = YouTubeTranscriptApi.get_transcript(video_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Transcript not available")

    topic_lower = request.topic.lower()

    for entry in transcript:
        if topic_lower in entry["text"].lower():
            timestamp = seconds_to_hhmmss(entry["start"])
            return {
                "timestamp": timestamp,
                "video_url": request.video_url,
                "topic": request.topic
            }

    raise HTTPException(status_code=404, detail="Topic not found")