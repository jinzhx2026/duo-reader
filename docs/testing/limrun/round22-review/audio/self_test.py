"""Small synthetic non-speech tests. Requires ffmpeg/ffprobe/libx264, Python 3."""
import json,pathlib,hashlib,subprocess,tempfile,sys
checker=pathlib.Path(__file__).with_name("check_audio.py").resolve()
win={'baseline':[.3,1.5],'play1':[2.1,3.5],'pause':[4.1,5.5],
     'play2':[6.1,7.5],'natural_end':[8.1,9.5],'settings_stop':[10.1,11.5]}
cases={'gated_non_speech':"0.1*random(0)*(between(t,2,3.8)+between(t,6,7.8))",
       'silent':"0", 'contaminated':"0.06*random(0)",
       'pause_leak':"0.1*random(0)*(between(t,2,3.8)+between(t,4,5.8)+between(t,6,7.8))",
       'missing_resume':"0.1*random(0)*between(t,2,3.8)"}
def audit(video,receipt):
    j=video.with_suffix(".json"); j.write_text(json.dumps(receipt))
    r=subprocess.run([sys.executable,'-B',str(checker),str(video),str(j)],capture_output=True,text=True)
    return r.returncode,json.loads(r.stdout)
with tempfile.TemporaryDirectory() as root:
    for name,expr in cases.items():
        p=pathlib.Path(root)/(name+'.mp4')
        subprocess.run(['ffmpeg','-y','-v','error','-f','lavfi','-i','color=c=black:s=128x128:r=5:d=12',
                        '-f','lavfi','-i',f"aevalsrc='{expr}':s=16000:d=12",'-c:v','libx264','-c:a','aac','-shortest',str(p)],check=True)
        rec={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'windows':win}
        code,out=audit(p,rec)
        assert code==(0 if name=='gated_non_speech' else 2),(name,out)
        assert out['speech_identity']=='NOT_VERIFIED'
        print(name,code,out['status'])
        if name=='gated_non_speech':
            code,out=audit(p,{**rec,'sha256':'0'*64})
            assert code==2 and out['reason']=='original SHA mismatch'
            print('hash mismatch',code,out['status'])
            code,out=audit(p,{**rec,'windows':{**win,'settings_stop':None}})
            assert code==2 and out['status']=='PARTIAL_ACTIVITY_ONLY' and out['missing_phases']==['settings_stop']
            print('missing settings phase',code,out['status'])
