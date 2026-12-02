# FTEC5660 Homework 5: A Self-Improving Analyst

Author: eula

Student: SANG Yuchen | Student ID: 1155262204

The analyst learns a research team's answer conventions from numeric feedback. The final fresh-clone run answered 97/100 public test questions correctly and reached 97.0% on the check set. An independent synthetic desk with different conventions reached 36/36 on its reserved test questions. These are measured public and synthetic results; the private grading desk is evaluated by the course staff.

## Install and run

Use Python 3.10 or newer. The recorded environment is Python 3.12.12. Create an environment with `python -m venv .venv`, then activate it with `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on macOS/Linux.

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
| 0 | 33.0% | 33.0% | True | 100 |
| 1 | 79.0% | 79.0% | True | 285 |
| 2 | 97.0% | 97.0% | True | 468 |

The final public test score is **97/100 (97.0%)**. The loop used 548 counted calls, followed by 100 test calls, and completed in 45.5 seconds. After round 2, the learning-set pass found all 80 answers correct and stopped improvement. That final 80-question pass explains why the loop's total calls exceed the count in the last history row. The last full check score remains 97.0%.

| Recorded run | Initial check | Final test | Improve calls | Test calls | Seconds |
|---|---:|---:|---:|---:|---:|
| alternate_desk | 41.7% | 100.0% | 188 | 36 | 25.8 |
| final_public | 34.0% | 80.0% | 370 | 100 | 40.5 |
| fresh_clone | 33.0% | 97.0% | 548 | 100 | 45.5 |
| measured_public | 35.0% | 100.0% | 285 | 100 | 22.8 |
| public_run | 33.0% | 54.0% | 464 | 100 | 65.8 |

The final source also scored 100/100 in measured_public, while its fresh-clone run scored 97/100. Both use the same program after normalizing line endings, and their individual learned instructions and outputs remain available. The creative model and hosted answering calls introduce variation, so repeated executions can learn different wording and produce different results. The earlier public_run and final_public folders retain development evidence. The complete recorded work used 2292 counted calls including the smoke check, with details in report/usage_accounting.json.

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

The starter is [BINH2702/FTEC5660-HW5](https://github.com/BINH2702/FTEC5660-HW5), downloaded at commit 83e0aefdd552a797b48ce1d75947c6c8d0370ff2. The annual-report tables and notes come from [TAT-QA](https://github.com/NExTplusplus/TAT-QA), by Zhu et al., ACL 2021, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The questions and desk answers were prepared for this course. The separate validation fixtures contain synthetic figures created for this project.
