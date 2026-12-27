import json, subprocess, sys
import make_video as m, importlib.metadata as md
print("PROBE kokoro", md.version("kokoro-onnx"), "onnxruntime", md.version("onnxruntime"))
for vid in ("20261225-090802","20261226-095929","20261227-045559"):
    v=json.loads((m.VIDEOS/f"{vid}.json").read_text())
    b=subprocess.run(["gh","issue","view",str(v["issue"]),"--json","body","--jq",".body"],capture_output=True,text=True,check=True).stdout
    L=[l[2:].strip() for l in b.splitlines() if l.startswith("> ")]
    for r in range(2):
        t=0; out=[]
        for x in L:
            w,sr=m.speak(x); t+=len(w)/sr+int(sr*m.GAP)/sr; out.append(round(t,2))
        print("PROBE",vid,v["seconds"],out)
