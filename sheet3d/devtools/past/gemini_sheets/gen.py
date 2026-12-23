import os,re,json,base64,time,threading,urllib.request as u,urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
O=Path(os.environ['SHEETS_OUT']); K=os.environ['GEMINI_API_KEY']; CAP=36
P=open(str(Path(__file__).resolve().parents[4]/'sheet3d/prompts/CHARACTER_SHEET_PROMPT.md'),encoding='utf-8').read()
sec=lambda n:re.search(rf'(?s)\n## {n}\. .*?(?=\n## )',P)[0]
block=lambda s,i=0:re.findall(r'(?s)```\n(.*?)```',s)[i]
CH,FO,PR=block(sec(1)),block(sec(2)),block(sec(5))
line=lambda s,k:re.search(rf'`({re.escape(k)}: .*?)`',s)[1] if re.search(rf'`({re.escape(k)}: .*?)`',s) else re.search(rf'`({re.escape(k)}, 45 degrees: .*?)`',s)[1]
V={'back':'BACK','left':'LEFT SIDE','right':'RIGHT SIDE','a45':'FRONT-LEFT','a-45':'FRONT-RIGHT','top':'TOP'}
def char(desc,tail):
    t=re.sub(r'(?m)^Character: \[.*?\]$','Character: '+desc,CH); t=re.sub(r'(?m)^Tail \(if any\): \[.*\]$','Tail: '+tail,t); return re.sub(r'(?m)^Style: .*$','Style: stylised 3D',t)
SUB={
 'goblin':(char('a short goblin pedlar, 1.2 m tall, big head, long pointed ears held straight out to the sides, green skin, bald, mustard-yellow sleeveless tunic to mid-thigh, brown belt, dark brown trousers, brown leather boots','none'),sec(2),['back','left','right','a45','a-45']),
 'beast':(char('a stout four-legged armoured beast the size of a pony: boar-like body, short thick legs with three blunt toes, slate-blue overlapping back plates, sand-coloured hide, short snout, two short curved horns, small round ears','short, thick, pointing straight back, level with the back'),sec(2),['back','left','a45','a-45']),
 'chest':(re.sub(r'(?m)^Object: \[.*\]$','Object: a wooden treasure chest, 0.8 m wide, 0.5 m deep, 0.55 m tall, rounded lid closed, dark oak planks, bronze bands and corner pieces, a bronze lock plate at the front, one ring handle on each side',PR),sec(5),['back','left','top']),
 'plan':('A floor plan of a small village house for a program that reads walls from the picture. Seen from straight above, flat 2D, no perspective. Pure white background, walls as solid black lines of one even thickness, all straight and only horizontal or vertical. Three rooms: a big main room, a bedroom and a kitchen. Each door is a plain white gap in the wall. Each window is a mid-grey stretch of the wall, the same thickness. No furniture, no door arcs, no text, no numbers, no measurements, no shading.',None,[])}
lock=threading.Lock(); n=[0]; log=[]
def call(model,tag,parts):
    for t in range(3):
        with lock:
            if n[0]>=CAP: raise SystemExit('cap')
            n[0]+=1
        a=time.time(); body=json.dumps({'contents':[{'role':'user','parts':parts}],'generationConfig':{'responseModalities':['IMAGE'],'imageConfig':{'aspectRatio':'1:1','imageSize':'1K'}}}).encode()
        try: r=json.load(u.urlopen(u.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',body,{'x-goog-api-key':K,'Content-Type':'application/json'}),timeout=100))
        except urllib.error.HTTPError as e:
            m=json.loads(e.read() or b'{}').get('error',{}).get('message','')[:220]
            with lock: log.append((model,tag,'HTTP %d %s'%(e.code,m)))
            if e.code in(429,500,503) and t<2: time.sleep(6); continue
            return None
        except Exception as e:
            with lock: log.append((model,tag,repr(e)[:200])); return None
        im=next((p['inlineData'] for c in r.get('candidates',[]) for p in c.get('content',{}).get('parts',[]) if 'inlineData' in p),None)
        with lock: log.append((model,tag,'ok' if im else 'no image '+str(r.get('candidates',[{}])[0].get('finishReason')),round(time.time()-a,1),r.get('usageMetadata',{})))
        if im: d=base64.b64decode(im['data']); return im['mimeType'],im['data'],d
        return None
def save(m,s,v,r):
    if r: d=O/m/s; d.mkdir(parents=True,exist_ok=True); (d/f"{v}.{'png' if 'png' in r[0] else 'jpg'}").write_bytes(r[2])
def subject(a):
    m,model,s=a; main,sc,views=SUB[s]; f=call(model,s+'/front',[{'text':main}]); save(m,s,'front',f)
    if not f or not views: return
    def view(v):
        t=main.rsplit('Now draw',1)[0]+'\n'+FO.replace('[VIEW LINE]',line(sc,V[v]))
        if s=='chest': t=t.replace('character','object')
        save(m,s,v,call(model,f'{s}/{v}',[{'inlineData':{'mimeType':f[0],'data':f[1]}},{'text':t}]))
    with ThreadPoolExecutor(5) as e: list(e.map(view,views))
M={'nb3':'gemini-nano-banana-3','lite':'gemini-3.1-flash-lite-image'}; t0=time.time()
with ThreadPoolExecutor(8) as e: list(e.map(subject,[(m,i,s) for m,i in M.items() for s in SUB]))
json.dump(log,open(O/'log.json','w'),indent=1)
for m,i in M.items():
    L=[l for l in log if l[0]==i]; ok=[l for l in L if l[2]=='ok']; tk=lambda k:sum(l[4].get(k,0) or 0 for l in ok)
    print(m,'ok',len(ok),'of',len(L),'| mean s %.1f max %.1f'%(sum(l[3] for l in ok)/max(1,len(ok)),max([l[3] for l in ok] or [0])),'| tokens in',tk('promptTokenCount'),'out',tk('candidatesTokenCount'),'thinking',tk('thoughtsTokenCount'))
    for l in L:
        if l[2]!='ok': print('   ',l[1],l[2])
print('calls',n[0],'%.0f s'%(time.time()-t0)); print(json.dumps(next((l[4] for l in log if l[2]=='ok'),{}))[:500])
