"""Voice Studio: local web page for OpenVoice V2. Listens on 127.0.0.1 only."""
import os,re,json,time,uuid,shutil,subprocess,threading,tempfile
from pathlib import Path
from urllib.parse import unquote
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
os.environ.setdefault("HF_HUB_OFFLINE","1");os.environ.setdefault("TRANSFORMERS_OFFLINE","1")
HERE=Path(__file__).resolve().parent
OV=Path(os.environ.get("OPENVOICE_DIR",Path.home()/"R&D"/"OpenVoice"))
VOICES,OUT,LOG=HERE/"voices",HERE/"outputs",HERE/"logs"/"activity.jsonl"
PORT=int(os.environ.get("PORT",8765));MAXC=500;LOCK=threading.Lock()
os.chdir(OV)
import torch,soundfile as sf
torch.backends.mps.is_available=lambda:False
from openvoice import se_extractor
from openvoice.api import ToneColorConverter
from melo.api import TTS
MODELS=[("EN_NEWEST","English, newest","EN_NEWEST",[("EN-Newest","Newest")]),
 ("EN","English, regional","EN",[("EN-US","American"),("EN-BR","British"),("EN_INDIA","Indian"),("EN-AU","Australian"),("EN-Default","Default")]),
 ("ES","Spanish","ES",[("ES","Spanish")]),("FR","French","FR",[("FR","French")]),("ZH","Chinese","ZH",[("ZH","Chinese")]),
 ("JP","Japanese","JP",[("JP","Japanese")]),("KR","Korean","KR",[("KR","Korean")])]
KPY=HERE/"engines/kokoro/.venv/bin/python"
if KPY.exists():
    K=[("a","English, US",[("af_heart","Heart"),("af_bella","Bella"),("af_nicole","Nicole"),("af_sarah","Sarah"),("af_sky","Sky"),("am_adam","Adam"),("am_michael","Michael"),("am_eric","Eric")]),
     ("b","English, UK",[("bf_emma","Emma"),("bf_isabella","Isabella"),("bm_george","George"),("bm_lewis","Lewis"),("bm_daniel","Daniel")]),
     ("e","Spanish",[("ef_dora","Dora"),("em_alex","Alex")]),("f","French",[("ff_siwis","Siwis")]),
     ("h","Hindi",[("hf_alpha","Alpha"),("hf_beta","Beta"),("hm_omega","Omega"),("hm_psi","Psi")]),
     ("i","Italian",[("if_sara","Sara"),("im_nicola","Nicola")]),("p","Portuguese",[("pf_dora","Dora"),("pm_alex","Alex")])]
    MODELS+=[("K_"+c,l,c,sp) for c,l,sp in K]
MOD={m[0]:m for m in MODELS};tts={}
print("Loading voice converter...",flush=True)
tc=ToneColorConverter(str(OV/"checkpoints_v2/converter/config.json"),device="cpu");tc.load_ckpt(str(OV/"checkpoints_v2/converter/checkpoint.pth"))
def log(**k):
    with open(LOG,"a") as f:f.write(json.dumps(dict(ts=time.strftime("%Y-%m-%d %H:%M:%S"),**k))+"\n")
def voices():
    v=[dict(id="sample",name="Sample voice (project demo)")]
    for d in sorted(VOICES.glob("*/meta.json"),key=lambda p:p.stat().st_mtime):v.append(dict(id=d.parent.name,name=json.loads(d.read_text())["name"]))
    return v
def voice_se(vid):
    d=VOICES/("_sample" if vid=="sample" else vid);d.mkdir(exist_ok=True)
    if (d/"se.pth").exists():return torch.load(d/"se.pth",map_location="cpu")
    src=OV/"resources/example_reference.mp3" if vid=="sample" else d/"ref.wav"
    se,_=se_extractor.get_se(str(src),tc,target_dir=str(d/"processed"),vad=True);torch.save(se,d/"se.pth");return se
def speak(p):
    mod=MOD.get(p.get("model"))
    if not mod or p.get("speaker") not in [k for k,_ in mod[3]]:raise ValueError("Unknown model or speaker.")
    spk=p["speaker"]
    text=p["text"].strip()[:MAXC];speed=min(1.6,max(0.6,float(p.get("speed",1))))
    if not text:raise ValueError("Write some text first.")
    t=time.time();gid=uuid.uuid4().hex[:10];base,final=OUT/f"{gid}_base.wav",OUT/f"{gid}.wav"
    if p["model"].startswith("K_"):
        if p.get("clone"):raise ValueError("Kokoro voices cannot be cloned. Choose Standard voice.")
        with LOCK:
            r=subprocess.run([str(KPY),str(HERE/"engines/kokoro_say.py"),text,mod[2],spk,str(speed),str(final)],capture_output=True,timeout=300,env={**os.environ,"HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1"})
        if r.returncode:print("KOKORO ERROR",r.stderr.decode()[-400:],flush=True);raise RuntimeError("kokoro")
        dur=sf.info(str(final)).duration;took=round(time.time()-t,1)
        log(action="speak",model=p["model"],speaker=spk,clone=False,voice=None,chars=len(text),duration=round(dur,1),took=took,file=final.name)
        return dict(id=final.name,duration=round(dur,1),took=took)
    with LOCK:
        if mod[2] not in tts:tts[mod[2]]=TTS(language=mod[2],device="cpu")
        m=tts[mod[2]];m.tts_to_file(text,m.hps.data.spk2id[spk],str(base),speed=speed)
        if p.get("clone"):
            vid=p.get("voice","sample")
            if vid!="sample" and not (VOICES/vid/"meta.json").exists():raise ValueError("Voice not found.")
            se=voice_se(vid);sse=torch.load(OV/f"checkpoints_v2/base_speakers/ses/{spk.lower().replace('_','-')}.pth",map_location="cpu")
            wm=tc.watermark_model
            if not p.get("watermark",True):tc.watermark_model=None
            try:tc.convert(audio_src_path=str(base),src_se=sse,tgt_se=se,output_path=str(final),message="@MyShell")
            finally:tc.watermark_model=wm
            base.unlink()
        else:base.rename(final)
    dur=sf.info(str(final)).duration;took=round(time.time()-t,1)
    log(action="speak",model=p["model"],speaker=spk,clone=bool(p.get("clone")),voice=p.get("voice") if p.get("clone") else None,chars=len(text),duration=round(dur,1),took=took,file=final.name)
    return dict(id=final.name,duration=round(dur,1),took=took)
def add_voice(name,raw):
    vid=uuid.uuid4().hex[:8];d=VOICES/vid;d.mkdir()
    try:
        tmp=d/"upload.bin";tmp.write_bytes(raw)
        r=subprocess.run(["ffmpeg","-y","-i",str(tmp),"-t","60","-ac","1","-ar","22050",str(d/"ref.wav")],capture_output=True)
        if r.returncode:raise ValueError("Could not read this audio file.")
        tmp.unlink()
        with LOCK:
            try:voice_se(vid)
            except NotImplementedError:raise ValueError("No clear speech found. Record 20 to 30 seconds in a quiet room.")
        (d/"meta.json").write_text(json.dumps(dict(name=name[:40] or "My voice",created=time.strftime("%F"))))
        log(action="voice_added",voice=vid,consent=True);return dict(id=vid)
    except Exception:shutil.rmtree(d,ignore_errors=True);raise
class H(BaseHTTPRequestHandler):
    def send(self,code,body,ct="application/json"):
        b=body if isinstance(body,bytes) else json.dumps(body).encode()
        self.send_response(code);self.send_header("Content-Type",ct);self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(b)
    def ok(self):
        if self.headers.get("Host","").split(":")[0] not in("127.0.0.1","localhost"):self.send(403,{"error":"Local only."});return False
        return True
    def do_GET(self):
        if not self.ok():return
        p=self.path.split("?")[0]
        if p=="/":return self.send(200,(HERE/"static/index.html").read_bytes(),"text/html; charset=utf-8")
        if p=="/api/models":return self.send(200,dict(models=[dict(id=i,label=l,speakers=[list(s) for s in sp],group="Kokoro" if i.startswith("K_") else "OpenVoice + MeloTTS",clone=not i.startswith("K_")) for i,l,_,sp in MODELS],voices=voices(),max_chars=MAXC))
        if p=="/api/history":
            rows=[json.loads(l) for l in LOG.read_text().splitlines()] if LOG.exists() else []
            return self.send(200,[r for r in reversed(rows) if r["action"]=="speak" and (OUT/r["file"]).exists()][:20])
        m=re.fullmatch(r"/out/([a-f0-9]{10}\.wav)",p)
        if m and (OUT/m[1]).exists():return self.send(200,(OUT/m[1]).read_bytes(),"audio/wav")
        self.send(404,{"error":"Not found."})
    def do_POST(self):
        if not self.ok():return
        if self.headers.get("X-Studio")!="1":return self.send(403,{"error":"Blocked."})
        n=int(self.headers.get("Content-Length",0));
        if n>30_000_000:return self.send(413,{"error":"File too large."})
        body=self.rfile.read(n)
        try:
            if self.path=="/api/speak":return self.send(200,speak(json.loads(body)))
            if self.path=="/api/voice":
                if self.headers.get("X-Consent")!="yes":return self.send(400,{"error":"Consent is required."})
                return self.send(200,add_voice(unquote(self.headers.get("X-Name","")),body))
            self.send(404,{"error":"Not found."})
        except (ValueError,KeyError) as e:self.send(400,{"error":str(e).strip("'") or "Bad request."})
        except Exception as e:print("ERROR",repr(e),flush=True);self.send(500,{"error":"Generation failed. See the terminal."})
    def do_DELETE(self):
        if not self.ok():return
        m=re.fullmatch(r"/api/voice/([a-f0-9]{8})",self.path)
        if self.headers.get("X-Studio")!="1" or not m:return self.send(403,{"error":"Blocked."})
        shutil.rmtree(VOICES/m[1],ignore_errors=True);log(action="voice_deleted",voice=m[1]);self.send(200,{"ok":True})
    def log_message(self,*a):pass
print(f"Voice Studio ready: http://127.0.0.1:{PORT}",flush=True)
ThreadingHTTPServer(("127.0.0.1",PORT),H).serve_forever()
