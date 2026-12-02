"""Record the original course runner and its evidence. Author: eula."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import threading
import hw5

ROOT=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--desk',type=Path,default=ROOT/'public_desk')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--rounds',type=int,default=5)
    parser.add_argument('--primary',action='store_true')
    args=parser.parse_args()
    desk=args.desk.resolve()
    out=args.out.resolve()
    if (out/'summary.json').exists():
        raise SystemExit('A completed run already exists in this directory.')
    out.mkdir(parents=True,exist_ok=True)
    (out/'evaluations').mkdir(exist_ok=True)
    hw5.load_env_file(ROOT/'.env')
    loaded=hw5.load_desk(desk)
    phases={frozenset(i['id'] for i in loaded[k]):k for k in ('learn','check','test')}
    original_score,original_make=hw5.score,hw5.make_llms
    models=[]
    evaluations=[]
    optimizer_lock=threading.Lock()
    optimizer_events=[]
    original_text=hw5._model_text

    def record_text(model,system,user,max_tokens):
        result=original_text(model,system,user,max_tokens)
        if max_tokens != 512:
            with optimizer_lock:
                optimizer_events.append({"system":system,"user":user,"reply":result})
                (out/"optimizer_trace.json").write_text(json.dumps({"author":"eula","events":optimizer_events},indent=2)+"\n",encoding="utf-8")
        return result


    def make(limit):
        pair=original_make(limit)
        models.append(pair[0])
        return pair

    def observe(model,instructions,items,answer_fn=None):
        before=model.calls()
        start=time.monotonic()
        accuracy,rows=original_score(model,instructions,items,answer_fn)
        phase=phases.get(frozenset(i['id'] for i in items),'other')
        entry={'author':'eula','evaluation':len(evaluations),'phase':phase,
               'accuracy':accuracy,'calls':model.calls()-before,
               'seconds':time.monotonic()-start,'instructions':instructions,'rows':rows}
        path=out/'evaluations'/f'{len(evaluations):02d}_{phase}.json'
        path.write_text(json.dumps(entry,indent=2)+'\n',encoding='utf-8')
        evaluations.append({k:v for k,v in entry.items() if k not in ('rows','instructions')})
        print(f'Evaluation {len(evaluations)-1}: {phase} {accuracy:.1f}% in {entry["seconds"]:.1f}s',flush=True)
        return accuracy,rows

    hw5.make_llms,hw5.score=make,observe
    hw5._model_text=record_text
    old_cwd=Path.cwd()
    old_args=sys.argv[:]
    started=time.monotonic()
    try:
        os.chdir(out)
        sys.argv=['hw5.py','--desk',str(desk),'--rounds',str(args.rounds)]
        code=hw5.main()
    finally:
        os.chdir(old_cwd)
        sys.argv=old_args
        hw5.make_llms,hw5.score=original_make,original_score
        hw5._model_text=original_text
    summary={'author':'eula','model':hw5.MODEL_NAME,'exit_code':code,
             'source_sha256':hashlib.sha256((ROOT/'hw5.py').read_bytes()).hexdigest(),
             'elapsed_seconds':time.monotonic()-started,
             'evaluations':evaluations,
             'models':[{'phase':'improve' if i==0 else 'test','calls':m.calls(),
                        'input_tokens':m.tokens()[0],'output_tokens':m.tokens()[1]} for i,m in enumerate(models)]}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    if args.primary:
        for name in ('best_instructions.txt','history.csv','results.csv'):
            shutil.copyfile(out/name,ROOT/name)
    print(json.dumps({k:v for k,v in summary.items() if k!='evaluations'},indent=2),flush=True)
    return code


if __name__=='__main__':
    raise SystemExit(main())
