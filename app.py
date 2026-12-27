import os, subprocess, uuid
from flask import Flask, request, send_file, render_template_string
from PIL import Image, ImageDraw, ImageFont

app=Flask(__name__)
os.makedirs('out',exist_ok=True)

HTML="""
<meta name=viewport content='width=device-width,initial-scale=1'>
<body style='font-family:Arial;background:#0f172a;color:white;text-align:center;padding:20px'>
<h2>🎤 Julius Voice AI</h2>
<p>Filter Runyankore Rukiga voice + Make video</p>
<form method=post enctype=multipart/form-data>
<input type=file name=voice accept='audio/*' required style='width:92%;padding:13px'><br><br>
<input name=word placeholder='Word e.g. Agandiire' required style='width:92%;padding:13px;font-size:17px'><br><br>
<input name=meaning placeholder='Meaning e.g. Hello' style='width:92%;padding:13px;font-size:17px'><br><br>
<input name=say placeholder='Say it e.g. ah-gahn-dee-reh' style='width:92%;padding:13px;font-size:17px'><br><br>
<button style='width:95%;padding:15px;background:#22c55e;color:white;border:none;border-radius:10px;font-size:18px;font-weight:bold'>✨ FILTER VOICE + MAKE VIDEO</button>
</form>
<p>After tap, wait. Video will download.</p>
</body>
"""

@app.route('/',methods=['GET','POST'])
def home():
    if request.method=='GET':
        return render_template_string(HTML)
    f=request.files['voice']
    word=request.form.get('word','Word')
    meaning=request.form.get('meaning','')
    say=request.form.get('say','')
    uid=uuid.uuid4().hex[:8]
    raw=f'out/{uid}_raw'
    clean=f'out/{uid}.mp3'
    img=f'out/{uid}.png'
    video=f'out/{uid}.mp4'
    f.save(raw)
    # Filter voice: remove low noise, denoise, make loud clear, cut silence
    subprocess.run(['ffmpeg','-y','-i',raw,'-af','highpass=f=120,afftdn=nf=-25,loudnorm,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.2',clean],check=True)
    # Make picture 720x1280 for Status/TikTok
    im=Image.new('RGB',(720,1280),(15,23,42))
    d=ImageDraw.Draw(im)
    def font(size):
        try:
            return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',size)
        except:
            return ImageFont.load_default()
    d.text((360,260),'Julius Voice AI',fill=(250,204,21),font=font(42),anchor='mm')
    d.text((360,500),word,fill=(255,255,255),font=font(72),anchor='mm')
    d.text((360,620),'= '+meaning,fill=(34,197,94),font=font(52),anchor='mm')
    d.text((360,760),'Say it: '+say,fill=(148,163,184),font=font(40),anchor='mm')
    d.text((360,1050),'Runyankore Rukiga',fill=(255,255,255),font=font(38),anchor='mm')
    im.save(img)
    # Make video picture + filtered voice
    subprocess.run(['ffmpeg','-y','-loop','1','-i',img,'-i',clean,'-c:v','libx264','-tune','stillimage','-c:a','aac','-b:a','192k','-pix_fmt','yuv420p','-shortest',video],check=True)
    return send_file(video,as_attachment=True,download_name=word+'.mp4')

if __name__=='__main__':
    app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)))