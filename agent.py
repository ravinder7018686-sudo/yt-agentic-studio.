import os, re, json, random, asyncio, subprocess, textwrap, sys, time
from pathlib import Path
from urllib.parse import quote
import requests
from PIL import Image, ImageDraw, ImageFont
import edge_tts

ROOT=Path(__file__).resolve().parents[1]
CFG=json.loads((ROOT/"config.json").read_text(encoding="utf-8"))
OUT=ROOT/CFG.get("output_dir","output")
OUT.mkdir(exist_ok=True)

def call_gemini(prompt):
    key=os.getenv("GEMINI_API_KEY")
    if not key: return None
    # Gemini REST API; model can be changed via GEMINI_MODEL repository variable.
    model=os.getenv("GEMINI_MODEL","gemini-2.5-flash")
    url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    r=requests.post(url,json={"contents":[{"parts":[{"text":prompt}]}],
        "generationConfig":{"temperature":0.7,"maxOutputTokens":5000}},timeout=90)
    r.raise_for_status()
    data=r.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]

def research_topic(kind):
    # Commons category search provides reusable visual candidates; topic itself is selected by Gemini.
    prompt=f"""You are a careful YouTube editorial researcher. Propose ONE original, useful video idea for this niche: {CFG['niche']}.
Audience: {CFG['audience']}. Format: {kind}. Language: {CFG['language']}.
Avoid get-rich-quick claims, fabricated statistics, copied scripts, sensational misinformation and topics requiring current facts you cannot verify.
Return exactly JSON with keys: topic, angle, viewer_problem, outline (array of 5 strings), search_terms (array of 4 strings), factual_checks (array of 3 strings), hook.
Prefer practical, specific, evergreen topics. Do not repeat generic 'top AI tools' listicles."""
    try:
        raw=call_gemini(prompt)
        if raw:
            raw=re.sub(r"^```(?:json)?|```$","",raw.strip(),flags=re.M).strip()
            return json.loads(raw)
    except Exception as e: print("Gemini topic fallback:",e)
    topic=("5 practical ways students can use AI to study smarter" if kind=="short"
           else "A beginner's practical guide to using AI tools for everyday study and small-business work")
    return {"topic":topic,"angle":"Demonstrate realistic workflows and limitations",
      "viewer_problem":"People know AI exists but do not know how to use it safely and practically",
      "outline":["Explain the problem","Show a simple workflow","Give a practical example","Explain limitations and verification","Summarise next steps"],
      "search_terms":["AI tools for students","AI productivity Hindi","digital skills India","AI for small business"],
      "factual_checks":["Verify tool names and current free-plan limits","Do not promise income or guaranteed results","Check copyright and privacy implications"],
      "hook":"AI ka use sirf prompts likhne tak limited nahi hai. Aaj ek practical workflow samajhte hain."}

def make_script(idea,kind):
    target="45–55 seconds" if kind=="short" else f"about {CFG['long_video_minutes']} minutes"
    prompt=f"""Write an original spoken Hindi/Hinglish YouTube narration for {target}.
Topic: {idea['topic']}; angle: {idea['angle']}; audience: {CFG['audience']}.
Hook: {idea.get('hook','')}. Outline: {idea.get('outline',[])}.
Rules: clear conversational Hindi/Hinglish; no fake personal experience; no invented stats, earnings, citations or claims; explain uncertainty; do not mention 'as an AI'; no copyrighted lyrics; avoid repetitive filler.
Include an opening hook, useful explanation, concrete example, caveat, and concise closing. Output only narration text."""
    try:
        result=call_gemini(prompt)
        if result and len(result)>250: return result.strip()
    except Exception as e: print("Gemini script fallback:",e)
    return (idea.get("hook","Aaj ek useful AI workflow samajhte hain.")+"\n\n"+
      "Sabse pehle apna kaam clearly define karein. Phir AI se ek rough plan banwayein, lekin uske jawab ko final sach na maanein. Important information ko official sources se verify karein.\n\n"+
      "Example ke liye, students apne topic ka outline bana sakte hain, difficult concepts ko simple language mein samajh sakte hain, aur phir apne words mein notes tayyar kar sakte hain. Small businesses product descriptions aur customer FAQs ka first draft bana sakte hain.\n\n"+
      "Dhyan rahe, personal data share na karein aur free plans ki limits check karein. AI helper hai, human judgement ka replacement nahi. Aise practical digital skills ke liye channel follow karein.")

def commons_images(query,limit=6):
    api="https://commons.wikimedia.org/w/api.php"
    params={"action":"query","generator":"search","gsrsearch":query+" filetype:bitmap",
      "gsrnamespace":6,"gsrlimit":limit,"prop":"imageinfo","iiprop":"url|extmetadata",
      "iiurlwidth":1280,"format":"json"}
    try:
        j=requests.get(api,params=params,headers={"User-Agent":"FreeYTAgent/1.0 (educational project)"},timeout=30).json()
        pages=j.get("query",{}).get("pages",{})
        result=[]
        for p in pages.values():
            ii=(p.get("imageinfo") or [{}])[0]
            url=ii.get("thumburl") or ii.get("url")
            if url and url.lower().split("?")[0].endswith((".jpg",".jpeg",".png",".webp")):
                result.append({"url":url,"title":p.get("title",""),"page":ii.get("descriptionurl",""),
                               "license":ii.get("extmetadata",{}).get("LicenseShortName",{}).get("value","unknown"),
                               "artist":ii.get("extmetadata",{}).get("Artist",{}).get("value","unknown")})
        return result
    except Exception as e:
        print("Commons lookup failed:",e); return []

def download_images(idea):
    candidates=[]
    for term in idea.get("search_terms",[])[:3]:
        candidates += commons_images(term,CFG.get("max_images",7))
    seen=set(); imgs=[]; credits=[]
    for item in candidates:
        if item["url"] in seen: continue
        seen.add(item["url"])
        try:
            b=requests.get(item["url"],timeout=30).content
            p=OUT/f"visual_{len(imgs)+1}.jpg"; p.write_bytes(b)
            im=Image.open(p).convert("RGB"); im.thumbnail((1280,720)); im.save(p,quality=88)
            imgs.append(p); credits.append(item)
            if len(imgs)>=CFG.get("max_images",7): break
        except Exception: continue
    return imgs,credits

def font(size):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"]:
        if Path(p).exists(): return ImageFont.truetype(p,size)
    return ImageFont.load_default()

def thumbnail(title,path):
    im=Image.new("RGB",(1280,720),(15,25,48)); d=ImageDraw.Draw(im)
    # simple high-contrast thumbnail; not a substitute for human design review
    d.rectangle((0,0,1280,720),fill=(14,25,48))
    d.rounded_rectangle((55,55,1225,665),radius=35,outline=(40,160,220),width=8)
    words=textwrap.wrap(title.upper(),width=20)[:4]
    y=190
    for line in words:
        d.text((95,y),line,font=font(76),fill="white",stroke_width=2,stroke_fill=(0,0,0)); y+=100
    d.text((100,590),"PRACTICAL AI • HINDI",font=font(30),fill=(90,210,240))
    im.save(path)

async def tts(text,path,voice):
    communicate=edge_tts.Communicate(text,voice)
    await communicate.save(str(path))

def run(cmd):
    subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)

def render(images,audio,output,seconds):
    # narrated slideshow with gentle zoom/pan. Requires ffmpeg on runner.
    if not images: raise RuntimeError("No Wikimedia Commons images found; cannot render video.")
    duration=max(8,seconds)
    per=duration/len(images)
    parts=[]
    for i,img in enumerate(images):
        seg=OUT/f"segment_{i}.mp4"
        frames=int(per*25)
        vf=f"scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,zoompan=z='min(zoom+0.0007,1.08)':d={frames}:s=1280x720:fps=25,setsar=1,format=yuv420p"
        run(["ffmpeg","-y","-loop","1","-i",str(img),"-t",str(per),"-vf",vf,"-an","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(seg)])
        parts.append(seg)
    concat=OUT/"concat.txt"
    concat.write_text("".join(f"file '{p.resolve()}'\n" for p in parts),encoding="utf-8")
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-i",str(audio),"-vf","scale=1280:720","-c:v","libx264","-preset","veryfast","-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",str(output)])

def metadata(idea,script,kind):
    title=idea["topic"][:95]
    desc=(f"{idea['topic']}\n\n{idea.get('angle','')}\n\n"
      "This video is for educational purposes. Verify current tool features and terms from their official websites.\n\n"
      f"Keywords: {', '.join(idea.get('search_terms',[]))}\n\n"
      "#AI #DigitalSkills #Hindi")
    return {"title":title,"description":desc,"tags":idea.get("search_terms",[])[:12]+["Hindi","AI tools","digital skills"],
            "categoryId":"27","privacyStatus":"private"}

def build(kind):
    idea=research_topic(kind); script=make_script(idea,kind)
    stem=time.strftime("%Y%m%d_%H%M%S")+("_short" if kind=="short" else "_long")
    (OUT/f"{stem}.txt").write_text(script,encoding="utf-8")
    (OUT/f"{stem}_idea.json").write_text(json.dumps(idea,ensure_ascii=False,indent=2),encoding="utf-8")
    imgs,credits=download_images(idea)
    if not imgs: raise RuntimeError("No reusable Commons images found. Retry with broader search terms.")
    audio=OUT/f"{stem}.mp3"
    voice=CFG["voice"] if kind=="short" else CFG["long_voice"]
    asyncio.run(tts(script,audio,voice))
    # duration from audio
    probe=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(audio)],text=True)
    duration=float(probe.strip())+1
    video=OUT/f"{stem}.mp4"; render(imgs,audio,video,duration)
    thumb=OUT/f"{stem}_thumbnail.jpg"; thumbnail(idea["topic"],thumb)
    meta=metadata(idea,script,kind)
    (OUT/f"{stem}_metadata.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/f"{stem}_credits.json").write_text(json.dumps(credits,ensure_ascii=False,indent=2),encoding="utf-8")
    print("BUILT:",video.name)

if __name__=="__main__":
    kind=sys.argv[1] if len(sys.argv)>1 else "short"
    build(kind)
