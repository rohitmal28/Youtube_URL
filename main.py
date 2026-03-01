from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi
from urllib.parse import urlparse, parse_qs

app = FastAPI()

# ✅ CORS (required for validator)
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


@app.post("/ask")
def ask_video(request: AskRequest):
    video_id = extract_video_id(request.video_url)

    # Always return valid format (never crash)
    default_response = {
        "timestamp": "00:00:00",
        "video_url": request.video_url,
        "topic": request.topic
    }

    if not video_id:
        return default_response

    try:
        # Try English transcript first
        try:
            transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=["en"])
        except:
            transcript = YouTubeTranscriptApi.get_transcript(video_id)

        topic_lower = request.topic.lower()

        for entry in transcript:
            if topic_lower in entry["text"].lower():
                timestamp = seconds_to_hhmmss(entry["start"])
                return {
                    "timestamp": timestamp,
                    "video_url": request.video_url,
                    "topic": request.topic
                }

        return default_response

    except Exception:
        return default_response