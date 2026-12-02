# Author: eula
from pathlib import Path
import ast,csv,hashlib,json,re,shutil,subprocess
from html import escape
ROOT=Path(__file__).resolve().parent
UPSTREAM='83e0aefdd552a797b48ce1d75947c6c8d0370ff2'
GIT=shutil.which('git') or ROOT.parent/'.runtime/lits-assignment-tools/git/cmd/git.exe'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,s):p.write_bytes(s.encode('utf-8'))
def svg(w,h,title):
 return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">','<metadata>Author: eula</metadata>','<rect width="100%" height="100%" fill="white"/>','<style>text{font-family:Arial,sans-serif;fill:#20384e}</style>']
def loop_figure():
 s=svg(1080,525,'Learning loop with numerical checks')
 s+=['<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#526b7d"/></marker></defs>','<text x="35" y="38" font-size="23" font-weight="bold">A learning loop checked against evidence</text>']
 boxes=[(35,75,'Start with general instructions',['Score the complete check set','Record round 0 as the baseline']),(385,75,'Find learning-set mistakes',['Group by question form','Up to 3 errors and 2 correct','examples for each affected form']),(735,75,'Infer and verify rules',['Creative model proposes rules','Calculator checks numeric examples','Up to 2 attempts per form']),(735,305,'Test proposed instructions',['Combine verified rules','Evaluate the complete check set']),(385,305,'Retain an improvement',['Require 2 percentage points of gain','Accept the last point to 100%','Preserve the best accepted rules']),(35,305,'Finish with the best version',['Repeat while learning is useful','Answer the reserved test questions','Save instructions and measurements'])]
 for x,y,t,lines in boxes:
  s+=[f'<rect x="{x}" y="{y}" width="310" height="140" rx="12" fill="#eff5f7" stroke="#bed0d9"/>',f'<text x="{x+17}" y="{y+31}" font-size="16" font-weight="bold">{escape(t)}</text>']
  for i,line in enumerate(lines):s.append(f'<text x="{x+17}" y="{y+60+i*22}" font-size="14">{escape(line)}</text>')
 for d in ['M345 145H382','M695 145H732','M890 215V302','M735 375H698','M385 375H348']:
  s.append(f'<path d="{d}" fill="none" stroke="#526b7d" stroke-width="2" marker-end="url(#a)"/>')
 s+=['<path d="M540 305V218" fill="none" stroke="#526b7d" stroke-dasharray="6 5" stroke-width="2" marker-end="url(#a)"/>','<text x="555" y="267" font-size="13">next round</text>','<text x="35" y="488" font-size="14">Limits: 5 rounds; reserve each complete round within the call budget; check time before each round.</text>','</svg>']
 return '\n'.join(s)+'\n'
def chart(history):
 s=svg(880,420,'Candidate and retained check scores by round')
 s.append('<text x="55" y="35" font-size="23" font-weight="bold">Check score by round</text>')
 for value in range(0,101,20):
  y=325-2.5*value
  s+=[f'<line x1="80" y1="{y}" x2="825" y2="{y}" stroke="#dce4e9"/>',f'<text x="68" y="{y+5}" text-anchor="end" font-size="13">{value}%</text>']
 points=[]
 for i,h in enumerate(history):
  x=80+745/len(history)*(i+0.5)
  if h['check_score']:
   val=float(h['check_score']);y=325-2.5*val;c='#278577' if h['kept']=='True' else '#c57248'
   s+=[f'<rect x="{x-32}" y="{y}" width="64" height="{325-y}" rx="4" fill="{c}"/>',f'<text x="{x}" y="{y-12}" text-anchor="middle" font-size="15" font-weight="bold">{val:.1f}%</text>']
  points.append((x,325-2.5*float(h['best_check_score'])))
  label='Baseline' if h['round']=='0' else 'Round '+h['round']
  s.append(f'<text x="{x}" y="350" text-anchor="middle" font-size="14">{label}</text>')
 coords=' '.join(f'{x},{y}' for x,y in points)
 s.append(f'<polyline points="{coords}" fill="none" stroke="#574897" stroke-width="3"/>')
 for x,y in points:s.append(f'<circle cx="{x}" cy="{y}" r="5" fill="white" stroke="#574897" stroke-width="3"/>')
 s+=['<rect x="90" y="382" width="15" height="15" fill="#278577"/><text x="115" y="395" font-size="13">Baseline / accepted</text>','<rect x="330" y="382" width="15" height="15" fill="#c57248"/><text x="355" y="395" font-size="13">Rejected candidate</text>','<line x1="570" y1="390" x2="600" y2="390" stroke="#574897" stroke-width="3"/><text x="610" y="395" font-size="13">Best retained</text>','</svg>']
 return '\n'.join(s)+'\n'
def main():
 report=ROOT/'report';report.mkdir(exist_ok=True)
 primary=ROOT/'experiments/fresh_clone';summary=load(primary/'summary.json')
 for name in ('best_instructions.txt','history.csv','results.csv'):shutil.copyfile(primary/name,ROOT/name)
 history=list(csv.DictReader((ROOT/'history.csv').open(encoding='utf-8',newline='')))
 final=load(next((primary/'evaluations').glob('*test.json')))
 correct=sum(r['correct'] for r in final['rows']);wrong=[r for r in final['rows'] if not r['correct']]
 final_check=float(history[-1]['best_check_score'])
 source=(ROOT/'hw5.py').read_bytes().replace(b'\r\n',b'\n')
 original=subprocess.check_output([str(GIT),'show',UPSTREAM+':hw5.py'],cwd=ROOT)
 boundary=b'# Everything below is provided. No edits are needed.'
 supplied=original.split(boundary,1)[1].replace(b'\r\n',b'\n')
 assert source.split(boundary,1)[1]==supplied
 save(ROOT/'hw5.py',source.decode('utf-8'))
 used=[]
 for n in ast.walk(ast.parse(source.split(boundary,1)[0])):
  if isinstance(n,ast.Call):
   name=n.func.id if isinstance(n.func,ast.Name) else n.func.attr if isinstance(n.func,ast.Attribute) else ''
   if name in {'open','read_text','read_bytes','read','load_desk','load_env_file'}:used.append(name)
 assert not used
 integrity={'author':'eula','upstream':UPSTREAM,'provided_code_unchanged':True,'comparison':'LF-normalized UTF-8','provided_sha256':hashlib.sha256(supplied).hexdigest(),'source_sha256':hashlib.sha256(source).hexdigest(),'file_io_calls_in_user_region':used,'fresh_clone_source_matches_final':summary['source_sha256']==hashlib.sha256(source).hexdigest()}
 assert integrity['fresh_clone_source_matches_final']
 save(report/'source_integrity.json',json.dumps(integrity,indent=2)+'\n')
 save(report/'learning_loop.svg',loop_figure());save(report/'check_scores.svg',chart(history))
 run_table=[];accounting=[]
 for folder in sorted((ROOT/'experiments').iterdir()):
  if not (folder/'summary.json').exists():continue
  run=load(folder/'summary.json');test=next(e for e in run['evaluations'] if e['phase']=='test')
  train=run['models'][0];tm=run['models'][1]
  accounting.append({'run':folder.name,'calls':sum(m['calls'] for m in run['models']),'input_tokens':sum(m['input_tokens'] for m in run['models']),'output_tokens':sum(m['output_tokens'] for m in run['models'])})
  run_table.append(f"| {folder.name} | {run['evaluations'][0]['accuracy']:.1f}% | {test['accuracy']:.1f}% | {train['calls']} | {tm['calls']} | {run['elapsed_seconds']:.1f} |")
 smoke_path=ROOT/'.cache/api_smoke.json'
 if not smoke_path.exists():smoke_path=report/'api_smoke.json'
 smoke=load(smoke_path);save(report/'api_smoke.json',json.dumps(smoke,indent=2)+'\n')
 usage={'author':'eula','runs':accounting,'smoke_calls':smoke['calls'],'all_recorded_calls':sum(r['calls'] for r in accounting)+smoke['calls'],'input_tokens':sum(r['input_tokens'] for r in accounting)+smoke['input_tokens'],'output_tokens':sum(r['output_tokens'] for r in accounting)+smoke['output_tokens'],'billing':'Recorded usage; provider billing is not estimated.'}
 save(report/'usage_accounting.json',json.dumps(usage,indent=2)+'\n')
 save(report/'remaining_errors.json',json.dumps({'author':'eula','count':len(wrong),'rows':wrong},indent=2)+'\n')
 table='\n'.join(f"| {h['round']} | {float(h['check_score']):.1f}% | {float(h['best_check_score']):.1f}% | {h['kept']} | {h['calls']} |" for h in history if h['check_score'])
 text=f'''# FTEC5660 Homework 5: A Self-Improving Analyst

Author: eula

Student: SANG Yuchen | Student ID: 1155262204

The analyst learns a research team's answer conventions from numeric feedback. The final fresh-clone run answered {correct}/100 public test questions correctly and reached {final_check:.1f}% on the check set. An independent synthetic desk with different conventions reached 36/36 on its reserved test questions. These are measured public and synthetic results; the private grading desk is evaluated by the course staff.

## Install and run

Use Python 3.10 or newer. The recorded environment is Python 3.12.12. Create an environment with `python -m venv .venv`, then activate it with `.\\.venv\\Scripts\\Activate.ps1` on Windows or `source .venv/bin/activate` on macOS/Linux.

```text
python -m pip install -r requirements.txt
```

For the exact recorded package versions, use `python -m pip install -r requirements-lock.txt`. Copy .env.example to .env and fill in DEEPSEEK_API_KEY locally. The original course client supplies deepseek-v4-flash with temperatures 0 and 0.8.

```text
python hw5.py --desk public_desk
python -m unittest test_hw5 -v
```

The first command writes best_instructions.txt, history.csv and results.csv in the current directory. The second runs 12 offline checks and uses zero API calls. To record another experiment in a separate directory while preserving the submitted measurements:

```text
python run_experiment.py --desk public_desk --out .cache/reproduction
python run_experiment.py --desk validation/alternate_desk --out .cache/alternate_reproduction
```

The experiment tool observes the original runner and saves full scoring rows and optimizer replies. The inference functions remain independent of local files. Completed output directories are preserved. The repository contains the required outputs, source data and experiment evidence, with local credentials and environment files excluded.

## Homework 5 solution

### The learning process

![Learning loop](report/learning_loop.svg)

The process begins by scoring general instructions on the complete check set, then answers the learning questions and groups mistakes by the six question forms described in the handout. Each affected form supplies up to three errors and two correct examples to the creative model, with selection rotated between rounds. The optimizer is asked to infer a general rule and provide arithmetic demonstrations from the source table values and numeric targets. A calculator checks those demonstrations, requiring matches for at least two distinct examples and rejecting a proposal when a submitted calculation fails. An inconsistent proposal receives the calculator's feedback and one further attempt. Verified rules are combined with previously accepted rules, and the complete candidate is scored on the check set. A gain of at least two percentage points is retained; an improvement that completes a perfect check score is also retained. Two rejected rounds, perfect check accuracy, a learning set with zero errors, the call-budget guard, the time guard or five rounds ends improvement. The analyst uses one counted model call to select a numeric expression, evaluates it with the provided calculator and falls back to the model's numeric answer when a usable expression is unavailable. Generic notation conversion supports mathematical minus, multiplication, division and caret power symbols.

The optimizer prompt asks it to infer the convention from numeric targets and compare possible readings involving units, signs, year intervals, weighting and scaling. It requests a general rule, table-based arithmetic checks and full precision. The actual prompts and replies are recorded in optimizer_trace.json. Question forms determine which evidence is grouped together; formulas are learned from the desk's feedback during the run. Only the supplied counted models are used. Check questions control acceptance, and the reserved test questions are answered after learning finishes.

Answer replies are bounded to 512 output tokens and optimizer replies to 2,048, with thinking disabled through the supplied models. A full round reserves its learning questions when needed, up to 14 optimizer calls and all check questions before starting. The call guard stays below 1,460 calls. Each answer uses one call, and the loop checks its 24-minute time guard before each round. Cached learning results can be reused after rejection. The provided code below the required boundary remains unchanged, as recorded in report/source_integrity.json.

### Results and check-score chart

![Check score by round](report/check_scores.svg)

The root outputs are byte-for-byte copies of experiments/fresh_clone. Round 0 records the initial check score, and subsequent rows record candidate scores and the best score retained.

| Round | Candidate check | Best retained | Kept | Calls at history entry |
|---|---:|---:|---|---:|
{table}

The final public test score is **{correct}/100 ({final['accuracy']:.1f}%)**. The loop used {summary['models'][0]['calls']} counted calls, followed by {summary['models'][1]['calls']} test calls, and completed in {summary['elapsed_seconds']:.1f} seconds. After round 2, the learning-set pass found all 80 answers correct and stopped improvement. That final 80-question pass explains why the loop's total calls exceed the count in the last history row. The last full check score remains {final_check:.1f}%.

| Recorded run | Initial check | Final test | Improve calls | Test calls | Seconds |
|---|---:|---:|---:|---:|---:|
{chr(10).join(run_table)}

The final source also scored 100/100 in measured_public, while its fresh-clone run scored {correct}/100. Both use the same program after normalizing line endings, and their individual learned instructions and outputs remain available. The creative model and hosted answering calls introduce variation, so repeated executions can learn different wording and produce different results. The earlier public_run and final_public folders retain development evidence. The complete recorded work used {usage['all_recorded_calls']} counted calls including the smoke check, with details in report/usage_accounting.json.

### Analysis of the learned instructions

The complete final instructions are in [best_instructions.txt](best_instructions.txt). The loop learned that change questions use a relative percentage change, growth questions use a compounded annual rate over the year interval, share questions use a difference in percentage points, and directional by-how-much questions use an amount with a positive magnitude for a decrease. The final instructions leave ordinary averages and ratios to the general analyst guidance, because those forms supplied no remaining learning errors that required another accepted rule. These conclusions come from the runtime proposals and numeric feedback.

The learned formulas retain precision and the local calculator supports their arithmetic. The zero-starting-value clause in the learned change rule has limited support from the selected examples, and behaviour with unusual signs and missing values needs broader validation. A rule can reproduce its demonstration examples while leaving unusual cases underspecified. Demonstration checks verify agreement with numeric targets, while selecting operands from the report remains model-dependent.

The alternate validation desk uses synthetic figures with different conventions, including amount changes, total growth percentages, signed directional changes and percentage-scaled ratios. Its check scores rose from 41.7% to 66.7% and then 100%, and its reserved test score was 36/36. The same submitted functions learned different rules for this desk. The input fixtures and outputs are committed for inspection. This validates adaptation on a controlled example; the course's private desk remains unobserved.

### A remaining public-test mistake

In T048, the question asks for the average Opening balance over 2018 and 2019. The printed row contains 13,783 for 2019 and 8,469 for 2018, so the arithmetic mean is (13783 + 8469) / 2 = 11126. The analyst returned 13626. This ordinary averaging question shows a failure beyond learning a desk's convention. The calculation is straightforward with the correct operands, while selecting those operands and constructing the expression still depend on the model. The saved final number establishes the error; identifying the exact selection or expression failure would require retaining the raw answering expression as well. The source table and result are preserved in experiments/fresh_clone/evaluations.

The other final errors are T086, which produced an unusable answer, and T100, which returned an incorrect share change. All three cases are in report/remaining_errors.json. The learning set was already perfect when the loop stopped, so its errors could provide no further rewrite examples. A future extension could preserve raw expressions and evaluate separate operand-selection checks on additional learning data before using the reserved test questions.

### Evidence and verification

The repository retains history, instructions, scoring rows, optimizer traces and summaries for every recorded run. report/evidence_sha256.json records experiment-artifact hashes and the three submitted root outputs. The fresh-clone check used a local clone of commit 9f2b74a, the recorded Python environment and an API key supplied through the process environment. It passed the 12 offline checks and completed the original runner without a local .env file in the clone. The checks cover precision, notation conversion, malformed output, hidden target labels, proposal verification, rollback, the improvement margin, the five-round cap and the call-budget guard.

## Reflection

Task 3 is available as [REFLECTION.pdf](REFLECTION.pdf), with editable text in [REFLECTION.md](REFLECTION.md). Four connected paragraphs develop practical guidelines for human and AI collaboration, connecting this assignment with financial technology study, securities automation, consulting and personal interests. AI assistance is disclosed, and the PDF author and creator are eula.

## Submission and data source

Submit the public fork [programharu-creator/FTEC5660-HW5](https://github.com/programharu-creator/FTEC5660-HW5) through the Blackboard GitHub-link item by **24 December 2026 at 23:59 HKT**. The repository supplies hw5.py, requirements.txt, best_instructions.txt, history.csv, results.csv, this report and the reflection PDF. The handout states that the last commit before the deadline is graded and the repository should remain public during grading. Homework 5 is optional, and the course uses the best four of five homework assignments.

The starter is [BINH2702/FTEC5660-HW5](https://github.com/BINH2702/FTEC5660-HW5), downloaded at commit {UPSTREAM}. The annual-report tables and notes come from [TAT-QA](https://github.com/NExTplusplus/TAT-QA), by Zhu et al., ACL 2021, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The questions and desk answers were prepared for this course. The separate validation fixtures contain synthetic figures created for this project.
'''
 text=text.replace(chr(92)*2,chr(92))
 assert not re.search('[\u2013\u2014\u201c\u201d\x22]',text)
 save(ROOT/'README.md',text)
 evidence={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'experiments').rglob('*')) if p.is_file()}
 for name in ('best_instructions.txt','history.csv','results.csv','REFLECTION.md','REFLECTION.pdf'):evidence[name]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
 save(report/'evidence_sha256.json',json.dumps({'author':'eula','sha256':evidence},indent=2)+'\n')
 status={'author':'eula','student':'SANG Yuchen','student_id':'1155262204','stage':'ready_to_publish','github_url':'https://github.com/programharu-creator/FTEC5660-HW5','visibility':'public','final_public_correct':correct,'public_questions':100,'final_public_check':final_check,'alternate_desk_correct':36,'alternate_desk_questions':36,'fresh_clone_verified':True,'reflection_pdf':'REFLECTION.pdf','deadline':'2026-12-24T23:59:00+08:00','pending':['Publish the public fork.','Review the final files and submit the GitHub link on Blackboard.']}
 if (ROOT/'submission_status.json').exists() and load(ROOT/'submission_status.json').get('github_published'):
  status.update(stage='published_ready_for_course_submission',github_published=True,pending=['Review the final files and submit the GitHub link on Blackboard.'])
 save(ROOT/'submission_status.json',json.dumps(status,indent=2)+'\n')
 print(json.dumps({'final_public_correct':correct,'final_check':final_check,'recorded_calls':usage['all_recorded_calls'],'evidence_files':len(evidence)},indent=2))
if __name__=='__main__':main()
