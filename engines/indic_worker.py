"""Long-running helper for Hindi and Kannada. Keeps NLLB (translation) and MMS-TTS (Kannada) loaded.
Reads one JSON request per line on stdin, answers one line starting with @@ on stdout.
Requests: {"op":"kokoro",...}  {"op":"translate","text":..,"lang":"h"|"kn"}  {"op":"mms","text":..,"speed":..,"out":path}"""
import sys,re,json,torch,numpy as np,soundfile as sf
from transformers import AutoTokenizer,AutoModelForSeq2SeqLM,VitsModel
NL="facebook/nllb-200-distilled-600M";MM="facebook/mms-tts-kan"
T={"h":("hin_Deva",r"[\u0900-\u097F]"),"kn":("kan_Knda",r"[\u0C80-\u0CFF]")}
S={}
def load(k):
    if k not in S:
        if k=="nllb":S[k]=(AutoTokenizer.from_pretrained(NL,src_lang="eng_Latn"),AutoModelForSeq2SeqLM.from_pretrained(NL).eval())
        else:S[k]=(AutoTokenizer.from_pretrained(MM),VitsModel.from_pretrained(MM).eval())
    return S[k]
def translate(text,lang):
    code,pat=T[lang]
    if len(re.findall(pat,text))>=len(re.findall(r"[A-Za-z]",text)):return text
    tok,mod=load("nllb");out=[]
    for s in [s for s in re.split(r"(?<=[.!?])\s+",text.strip()) if s]:
        with torch.no_grad():y=mod.generate(**tok(s,return_tensors="pt"),forced_bos_token_id=tok.convert_tokens_to_ids(code),max_new_tokens=256,num_beams=4)
        out.append(tok.batch_decode(y,skip_special_tokens=True)[0])
    return " ".join(out)
def kokoro(text,lang,voice,speed,out):
    from kokoro import KPipeline
    if ("k",lang) not in S:S[("k",lang)]=KPipeline(lang_code=lang,repo_id="hexgrad/Kokoro-82M")
    parts=[a for _,_,a in S[("k",lang)](text,voice=voice,speed=float(speed)) if a is not None]
    if not parts:raise ValueError("No audio made.")
    sf.write(out,np.concatenate([p.numpy() for p in parts]),24000)
def mms(text,speed,out):
    tok,mod=load("mms");mod.speaking_rate=float(speed)
    with torch.no_grad():w=mod(**tok(text,return_tensors="pt")).waveform[0].numpy()
    sf.write(out,w,mod.config.sampling_rate)
for line in sys.stdin:
    try:
        r=json.loads(line)
        res={"text":translate(r["text"],r["lang"])} if r["op"]=="translate" else (mms(r["text"],r["speed"],r["out"]) if r["op"]=="mms" else kokoro(r["text"],r["lang"],r["voice"],r["speed"],r["out"])) or {"ok":True}
    except Exception as e:res={"error":repr(e)}
    print("@@"+json.dumps(res),flush=True)
