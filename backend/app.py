import os, subprocess, uuid, asyncio
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import edge_tts

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
os.makedirs("tmp", exist_ok=True)
os.makedirs("voices", exist_ok=True)

VOICES = {
    "English": "en-US-GuyNeural",
    "Swahili": "sw-KE-RafikiNeural",
    # No perfect Runyankore/Luganda voice yet, Swahili voice pronounces closest
    "Runyankore-Rukiga": "sw-KE-RafikiNeural",
    "Luganda": "sw-KE-ZuriNeural",
}

FILTERS = {
    "Attractive Warm": "highpass=f=80,lowpass=f=12000,equalizer=f=200:width_type=o:width=2:g=3,equalizer=f=3000:width_type=o:width=2:g=2,acompressor=threshold=-18dB:ratio=3,loudnorm",
    "Clear and Loud": "highpass=f=100,afftdn=nf=-25,acompressor=threshold=-16dB:ratio=4,loudnorm",
    "Deep Man": "asetrate=44100*0.85,aresample=44100,atempo=1.176,equalizer=f=150:width_type=o:width=2:g=5,loudnorm",
    "Radio Presenter": "highpass=f=90,acompressor=threshold=-14dB:ratio=6,equalizer=f=4000:width_type=o:width=2:g=4,loudnorm",
    "Sweet Woman": "asetrate=44100*1.15,aresample=44100,atempo=0.87,equalizer=f=3000:width_type=o:width=2:g=3,loudnorm",
    "Church Echo": "aecho=0.8:0.7:120:0.35,loudnorm",
    "Phone Call": "highpass=f=400,lowpass=f=3400,loudnorm",
    "Robot": "afftfilt=real='hypot(re,im)*sin(0)':imag='hypot(re,im)*cos(0)':win_size=512:overlap=0.75,loudnorm",
}

def run(cmd):
    subprocess.run(cmd, shell=True, check=True)

async def speak(text, lang, out):
    voice = VOICES.get(lang, "en-US-GuyNeural")
    await edge_tts.Communicate(text, voice).save(out)

@app.get("/")
def home():
    return {"app": "Julius Voice Video AI", "status": "brain is working"}

@app.post("/process")
async def process(
    mode: str = Form(...), story: str = Form(""), lang: str = Form("English"),
    text: str = Form(""), voice_lang: str = Form("English"),
    voice_name: str = Form("Julius Voice"), filter: str = Form("Attractive Warm"),
    voice: UploadFile = File(None), photo1: UploadFile = File(None), photo2: UploadFile = File(None)
):
    uid = uuid.uuid4().hex
    out_mp3 = f"tmp/{uid}.mp3"

    # SPEAK: text to voice
    if mode == "speak":
        await speak(text, voice_lang, out_mp3)
        return FileResponse(out_mp3, media_type="audio/mpeg", filename="julius-voice.mp3")

    # FILTER / TRAIN: need uploaded or recorded voice
    if mode in ["filter", "train"]:
        raw = f"tmp/{uid}_raw"
        with open(raw, "wb") as f:
            f.write(await voice.read())
        clean = f"tmp/{uid}.wav"
        # afftdn = remove noise, works for WhatsApp opus/webm/mp3
        run(f'ffmpeg -y -i "{raw}" -af "highpass=f=80,afftdn=nf=-25,loudnorm" "{clean}"')
        if mode == "train":
            safe = "".join(c for c in voice_name if c.isalnum() or c in " -_").strip() or "voice"
            run(f'cp "{clean}" "voices/{safe}.wav"')
        af = FILTERS.get(filter, FILTERS["Attractive Warm"])
        run(f'ffmpeg -y -i "{clean}" -af "{af}" "{out_mp3}"')
        return FileResponse(out_mp3, media_type="audio/mpeg", filename="attractive-voice.mp3")

    # VIDEO: story voice + photo for now, mouth-moving model plugs here next
    if mode == "video":
        audio = f"tmp/{uid}.mp3"
        clean_story = story.replace("Julius:", "").replace("Agnes:", "")
        await speak(clean_story, lang, audio)
        img = f"tmp/{uid}.jpg"
        if photo1:
            with open(img, "wb") as f:
                f.write(await photo1.read())
        else:
            run(f'ffmpeg -y -f lavfi -i color=c=black:s=720x1280 -frames:v 1 "{img}"')
        out_mp4 = f"tmp/{uid}.mp4"
        run(f'ffmpeg -y -loop 1 -i "{img}" -i "{audio}" -vf "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280" -c:v libx264 -c:a aac -shortest "{out_mp4}"')
        return FileResponse(out_mp4, media_type="video/mp4", filename="julius-video.mp4")

    return {"error": "unknown mode"}