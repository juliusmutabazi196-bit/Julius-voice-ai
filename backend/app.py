import os, subprocess, uuid, asyncio
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
import edge_tts

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
os.makedirs("work", exist_ok=True)
os.makedirs("voices", exist_ok=True)

FILTERS = {
    "Attractive Warm": "highpass=f=80,acompressor=threshold=-18dB:ratio=3,equalizer=f=200:width_type=o:width=2:g=3,equalizer=f=4000:width_type=o:width=2:g=4,loudnorm",
    "Clear and Loud": "highpass=f=100,afftdn,equalizer=f=3000:width_type=o:width=2:g=5,loudnorm",
    "Deep Man": "asetrate=44100*0.85,aresample=44100,atempo=1.176,equalizer=f=150:width_type=o:width=2:g=6,loudnorm",
    "Radio Presenter": "highpass=f=90,acompressor=threshold=-16dB:ratio=4,equalizer=f=250:width_type=o:width=2:g=4,equalizer=f=5000:width_type=o:width=2:g=5,loudnorm",
    "Sweet Woman": "asetrate=44100*1.15,aresample=44100,atempo=0.87,equalizer=f=4000:width_type=o:width=2:g=4,loudnorm",
    "Church Echo": "aecho=0.8:0.7:120:0.35,loudnorm",
    "Phone Call": "highpass=f=400,lowpass=f=3400,loudnorm",
    "Robot": "afftfilt=real='hypot(re,im)*sin(0)':imag='hypot(re,im)*cos(0)':win_size=512:overlap=0.75,loudnorm",
}
VOICES = {"English":"en-US-GuyNeural","Swahili":"sw-KE-RafikiNeural",
          "Luganda":"sw-KE-RafikiNeural","Runyankore-Rukiga":"sw-KE-RafikiNeural"}

def run(cmd): subprocess.run(cmd, check=True, capture_output=True)

async def save(upload, ext="bin"):
    path = f"work/{uuid.uuid4()}.{ext}"
    with open(path,"wb") as f: f.write(await upload.read())
    return path

def clean_filter(src, filter_name):
    out = f"work/{uuid.uuid4()}.mp3"
    af = FILTERS.get(filter_name, FILTERS["Attractive Warm"])
    run(["ffmpeg","-y","-i",src,"-af",af,"-ar","44100",out])
    return out

async def tts(text, lang):
    out = f"work/{uuid.uuid4()}.mp3"
    await edge_tts.Communicate(text, VOICES.get(lang, VOICES["English"])).save(out)
    return out

@app.get("/")
def home(): return {"app":"Julius Voice Video AI","status":"brain working"}

@app.post("/")
async def brain(mode:str=Form(...), story:str=Form(""), lang:str=Form("English"),
    text:str=Form(""), voice_lang:str=Form("English"), voice_name:str=Form("Julius Voice"),
    filter:str=Form("Attractive Warm"), voice:UploadFile=File(None),
    photo1:UploadFile=File(None), photo2:UploadFile=File(None)):

    try:
        if mode == "filter":
            if not voice: return JSONResponse({"error":"Upload a WhatsApp voice first"},400)
            src = await save(voice, "opus")
            return FileResponse(clean_filter(src, filter), media_type="audio/mpeg", filename="julius-attractive-voice.mp3")

        if mode == "train":
            if not voice: return JSONResponse({"error":"Upload or record your voice first"},400)
            src = await save(voice, "opus")
            clean = clean_filter(src, "Clear and Loud")
            safe = "".join(c for c in voice_name if c.isalnum() or c in " -_").strip() or "Julius Voice"
            saved = f"voices/{safe}.mp3"
            run(["ffmpeg","-y","-i",clean,saved])
            # Voice saved clean for XTTS cloning in next upgrade
            return FileResponse(saved, media_type="audio/mpeg", filename=f"{safe}-trained-sample.mp3")

        if mode == "speak":
            audio = await tts(text, voice_lang)
            return FileResponse(clean_filter(audio, filter), media_type="audio/mpeg", filename="julius-voice.mp3")

        if mode == "video":
            if not photo1: return JSONResponse({"error":"Upload Character 1 photo"},400)
            img = await save(photo1, "jpg")
            lines = [l.split(":",1)[-1].strip() for l in story.splitlines() if l.strip()]
            audio = await tts(". ".join(lines), lang)
            audio = clean_filter(audio, filter)
            out = f"work/{uuid.uuid4()}.mp4"
            # Test video now. SadTalker mouth-moving replaces this block on GPU.
            run(["ffmpeg","-y","-loop","1","-i",img,"-i",audio,
                 "-vf","scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,zoompan=z='min(zoom+0.0015,1.2)':d=10000:s=720x1280",
                 "-c:v","libx264","-c:a","aac","-shortest",out])
            return FileResponse(out, media_type="video/mp4", filename="julius-video.mp4")

        return JSONResponse({"error":"Unknown mode"},400)
    except Exception as e:
        return JSONResponse({"error":str(e)},500)