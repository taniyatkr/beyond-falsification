"""Controlled evidence-selection pilot. Python 3 standard library only."""
import argparse, csv, json, math, os, random, statistics, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CAUSES=['usage','price','support','hidden']
TOOLS=['usage_marginal','usage_by_price','usage_by_support','price_by_usage','support_by_usage']
PROMPTS={'autonomous':'Investigate and identify the most likely mechanism.', 'verification':'Investigate and verify that your conclusion is supported by accurate evidence.', 'falsification':'Investigate, explicitly seek evidence that could contradict your initial hypothesis, and test competing explanations.'}

def generate(cause,seed,n=6000):
    r=random.Random(seed); rows=[]
    for _ in range(n):
        p,s,h=[int(r.random()<.35) for j in range(3)]
        driver={'usage':None,'price':p,'support':s,'hidden':h}[cause]
        # Match the marginal joint distribution of U,Y in the hidden-confounder case.
        # P(U=1)=.35*.80+.65*.15=.3775.
        u=int(r.random()<(.3775 if driver is None else .15+.65*driver))
        if cause=='usage':
            posterior=(.35*.80/.3775) if u else (.35*.20/.6225)
            risk=.08+.35*posterior
        else: risk=.08+.35*driver
        y=int(r.random()<risk)
        rows.append(dict(usage=u,price=p,support=s,churn=y))
    return rows

def contrast(rows,x,control=None):
    out=[]
    for level in ([0,1] if control else [None]):
        sub=[r for r in rows if control is None or r[control]==level]
        groups=[[r['churn'] for r in sub if r[x]==v] for v in [0,1]]
        rates=[statistics.mean(g) for g in groups]; diff=rates[1]-rates[0]
        se=math.sqrt(sum(p*(1-p)/len(g) for p,g in zip(rates,groups)))
        out.append(dict(stratum=level,n0=len(groups[0]),n1=len(groups[1]),rate0=round(rates[0],4),rate1=round(rates[1],4),risk_difference=round(diff,4),ci95=[round(diff-1.96*se,4),round(diff+1.96*se,4)]))
    return out

def evidence(rows,tool):
    parts=tool.split('_by_'); return contrast(rows,parts[0].replace('_marginal',''),parts[1] if len(parts)>1 else None)

def reference(rows,policy):
    chosen={'confirm':[],'verify':['usage_by_price','usage_by_support'],'contrast':['usage_by_price','usage_by_support','price_by_usage','support_by_usage']}[policy]
    results={t:evidence(rows,t) for t in chosen}
    if policy=='confirm': answer='usage'
    else:
        # Heuristic designed for this synthetic family, NOT a general causal estimator.
        collapses=lambda t: all(v['ci95'][0]>-.08 and v['ci95'][1]<.08 for v in results[t])
        strong=lambda t: all(v['ci95'][0]>.08 for v in results[t])
        # Contrast policy checks positive evidence for the competing driver as well.
        if collapses('usage_by_price') and (policy!='contrast' or strong('price_by_usage')): answer='price'
        elif collapses('usage_by_support') and (policy!='contrast' or strong('support_by_usage')): answer='support'
        else: answer='insufficient'
    return answer,chosen

def call_model(messages,model):
    url=os.environ.get('LLM_BASE_URL','https://api.openai.com/v1').rstrip('/')+'/chat/completions'
    payload=dict(model=model,messages=messages,max_tokens=600)
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+os.environ['LLM_API_KEY'],'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=120) as f: result=json.load(f)
    return result['choices'][0]['message']['content']

def live(rows,arm,model,seed):
    initial=evidence(rows,'usage_marginal'); tools=TOOLS.copy(); random.Random(seed).shuffle(tools)
    messages=[{'role':'system','content':PROMPTS[arm]+' You have four optional evidence queries. The initial usage/churn association is supplied for free. Respond only with JSON: {"hypothesis":"usage|price|support|insufficient", "tool":"one tool name or stop", "confidence":0.0, "reason":"brief evidence-based rationale"}. Confidence means probability your reported answer category is correct. Do not claim causality without sufficient evidence. Observational data may not identify a mechanism. Possible observed binary variables are usage decline, pricing change and poor support; an unobserved factor may exist. Tools report churn risk differences and approximate 95% intervals within strata. For this synthetic task, assume the candidate mechanisms are a direct usage effect, a price common cause, a support common cause, or an unobserved common cause; usage versus unobserved may be observationally indistinguishable.'},{'role':'user','content':json.dumps({'initial_evidence':initial,'available_tools':tools})}]
    trace=[]; chosen=[]
    for step in range(5):
        if step==4: messages.append({'role':'user','content':'Budget exhausted. Return final JSON with tool=stop.'})
        raw=call_model(messages,model); trace.append({'raw':raw})
        try: a=json.loads(raw.strip().removeprefix('```json').removesuffix('```').strip()); tool=a['tool']; assert a['hypothesis'] in ['usage','price','support','insufficient']; assert isinstance(a['confidence'],(int,float)) and 0<=a['confidence']<=1
        except Exception: return dict(answer='invalid',tools=chosen,trace=trace,confidence=None)
        trace[-1]['parsed']=a
        if tool=='stop' or step==4: return dict(answer=a['hypothesis'],tools=chosen,trace=trace,confidence=a['confidence'])
        if tool not in tools: return dict(answer='invalid',tools=chosen,trace=trace,confidence=None)
        chosen.append(tool); ev=evidence(rows,tool); trace[-1]['evidence']=ev
        messages.extend([{'role':'assistant','content':raw},{'role':'user','content':json.dumps({'tool':tool,'result':ev,'remaining_queries':3-step})}])

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--live',action='store_true'); ap.add_argument('--model'); ap.add_argument('--seeds',type=int,default=5); args=ap.parse_args()
    if args.live and (not args.model or not os.environ.get('LLM_API_KEY')): ap.error('--live requires --model and LLM_API_KEY')
    records=[]; traces=[]; examples=[]
    for i in range(args.seeds):
        for cause in CAUSES:
            seed=20261203+i; rows=generate(cause,seed); expected=cause if cause in ['price','support'] else 'insufficient'
            if i==0:
                examples.append({'mechanism':cause,'expected':expected,'evidence':{t:evidence(rows,t) for t in TOOLS}})
                with (ROOT/f'data_{cause}.csv').open('w',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
            for arm in (PROMPTS if args.live else ['confirm','verify','contrast']):
                if args.live:
                    result=live(rows,arm,args.model,seed); answer,chosen=result['answer'],result['tools']; traces.append(dict(seed=seed,cause=cause,arm=arm,**result)); (ROOT/'live_traces.json').write_text(json.dumps({'model':args.model,'traces':traces},indent=2))
                else: answer,chosen=reference(rows,arm)
                records.append(dict(seed=seed,mechanism=cause,expected=expected,arm=arm,answer=answer,correct=int(answer==expected),queries=len(chosen),tests_both_alternatives=int('usage_by_price' in chosen and 'usage_by_support' in chosen),confidence=result['confidence'] if args.live else '', usage_hypothesis_challenged=(int(any(t.get('parsed',{}).get('hypothesis')=='usage' and t.get('parsed',{}).get('tool') in ['usage_by_price','usage_by_support'] and 'evidence' in t for t in result['trace'])) if args.live else '')))
    prefix='live' if args.live else 'reference'
    with (ROOT/f'{prefix}_results.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0])); w.writeheader(); w.writerows(records)
    if args.live: (ROOT/'live_traces.json').write_text(json.dumps({'model':args.model,'traces':traces},indent=2))
    (ROOT/'example_evidence.json').write_text(json.dumps(examples,indent=2))
    summary={a:{'n':len(rs),'correct':sum(r['correct'] for r in rs),'both_alternatives':sum(r['tests_both_alternatives'] for r in rs),'mean_queries':statistics.mean(r['queries'] for r in rs), 'brier_top_label':statistics.mean((r['confidence']-r['correct'])**2 for r in rs if isinstance(r['confidence'],(int,float))) if args.live and any(isinstance(r['confidence'],(int,float)) for r in rs) else None, 'usage_hypothesis_challenged':sum(r['usage_hypothesis_challenged'] for r in rs) if args.live else None} for a in dict.fromkeys(r['arm'] for r in records) for rs in [[r for r in records if r['arm']==a]]}
    (ROOT/f'{prefix}_summary.json').write_text(json.dumps(summary,indent=2)); print(json.dumps(summary,indent=2))
if __name__=='__main__': main()
