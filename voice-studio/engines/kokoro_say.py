"""Make one WAV with Kokoro. Usage: kokoro_say.py "text" lang_code voice speed out.wav"""
import sys,numpy as np,soundfile as sf
from kokoro import KPipeline
text,lang,voice,speed,out=sys.argv[1:6]
parts=[a for _,_,a in KPipeline(lang_code=lang)(text,voice=voice,speed=float(speed)) if a is not None]
if not parts:sys.exit("No audio made.")
sf.write(out,np.concatenate([p.numpy() for p in parts]),24000)
