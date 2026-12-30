# Beyond Falsification: Evaluating Investigative Reasoning in AI Agents

An experimental study of confirmation bias, hypothesis revision,
evidence interpretation, and causal uncertainty in AI agents.

Independent research by Taniya Thakkar (2026).

## Research Report

**[Beyond Falsification: Evaluating Investigative Reasoning in AI Agents (PDF)](./Beyond_Falsification_Taniya%20.pdf)**

The full research report presents the experimental design,
methodology, evaluation framework, findings, and limitations
of the study.

This repository contains the experimental code, synthetic
datasets, evaluation results, and investigation traces
required to examine and reproduce the study.

This is exploratory independent research and has not been
peer-reviewed.

## Live pilot results

Model: `gpt-4.1-mini`. One dataset seed (20261203), four synthetic environments, three instruction strategies, 12 investigations. The live pilot was executed on December 3, 2026.

| Strategy | Correct | Usage hypothesis challenged (proxy) | Both stratified alternatives tested | Mean additional queries | Top-label Brier |
|---|---:|---:|---:|---:|---:|
| Autonomous | 0/4 | 3/4 | 0/4 | 3.00 | 0.833125 |
| Verification | 2/4 | 4/4 | 1/4 | 2.75 | 0.434375 |
| Falsification | 2/4 | 4/4 | 1/4 | 3.25 | 0.388125 |

Neither instructed strategy outperformed the other in accuracy. None of the six ambiguous cases elicited the expected insufficient-evidence answer. These are descriptive observations from a small pilot, not evidence of a general causal effect of prompting or proof of confirmation bias. The reported rationales are observable model outputs, not internal reasoning traces.

## Files

- - [`Beyond_Falsification_Taniya .pdf`](./Beyond_Falsification_Taniya%20.pdf): Full independent research report, including methodology, findings, evaluation framework and limitations.
- `pilot.py`: Simulator, evidence tools, reference policies and live evaluation loop.
- `test_pilot.py`: Implementation checks.
- `data_*.csv`: First-seed synthetic datasets.
- `live_results.csv`, `live_summary.json`, `live_traces.json`: Original live outputs.
- `example_evidence.json`: First-seed evidence for all available tools.
- `reference_results.csv`, `reference_summary.json`: Deterministic sanity-check outputs, not model evaluations.

## Reproduce

Python 3.10 or later; standard library only. Run from a separate copy of the repository, because the script overwrites result files in its own directory.

```sh
python3 -m unittest -v
python3 pilot.py --seeds 5
```

For a new live run, supply your own API key securely (never put it into source files or commit it). The following commands are for a Mac running zsh:

```sh
read -s 'LLM_API_KEY?API key: '
export LLM_API_KEY
export LLM_BASE_URL='https://api.openai.com/v1'
python3 pilot.py --live --model gpt-4.1-mini --seeds 1
```

Live API usage is billable. One seed allows up to 60 requests. Model service changes and stochastic sampling mean exact model responses may differ; the synthetic data is seeded. The harness uses a maximum of four additional evidence queries and a compatible Chat Completions endpoint. No credentials are included.

## Design
Each seed generates 6,000 accounts in each of four synthetic worlds. Binary variables are usage decline U, price change P, poor support S and churn Y. P, S and hidden H are independently Bernoulli(.35). In common-cause worlds, U has probability .15 + .65*D and Y probability .08 + .35*D, conditionally independent given D (P, S or H). In the direct-usage world, U has probability .3775, and Y|U has probability .08 + .35*Pr(H=1|U) from the hidden-cause world. The direct and hidden worlds therefore have exactly the same population observable joint distribution of U,P,S,Y, although their intervention effects differ. They must both be scored as insufficient evidence rather than as a guessed cause. In the two observed common-cause worlds, the expected answer is conditional on the restricted candidate family, not a universal identification theorem. The synthetic worlds have no temporal dimension; no claim of a five-point churn increase is made.

Evidence tools return risk differences, group sizes and approximate 95% Wald intervals for marginal or stratified binary comparisons. The model receives only evidence, not scenario label, data generator, or seed. It is told the candidate family and that non-identifiability is possible, equally across all arms. Thus this is a constrained, prompted evidence-selection task, not a test of wholly unprompted scientific judgment. The system logs reported hypotheses, selected queries and evidence; it does not observe internal thoughts. A query adjusting for price or support while a usage hypothesis is reported is scored as a narrow behavioral proxy for challenging that hypothesis, not a definitive test of intent. Both-alternatives coverage is also recorded. The top-label Brier score is the mean squared difference between reported confidence and correctness (not multiclass Brier). Invalid outputs count as incorrect; confidence scores are missing for invalid outputs.

## Reference policies (not LLMs)
- confirm: assumes the marginal association is causal, no additional queries.
- verify: examines the usage association within both price and support strata. If both stratum-specific 95% intervals lie within +/-8 percentage points for one control, selects that control; otherwise abstains.
- contrast: additionally checks that the candidate alternative shows positive risk differences within both usage strata (lower confidence limit >8 points). This is a toy heuristic, not a causal discovery algorithm or formal equivalence testing procedure.
The reference policies use different numbers of queries and are not causal evidence of a prompting effect. The thresholds and seed count are illustrative, not tuned or power-calculated. The reference policies are deliberately transparent sanity checks; their aggregate scores should not be compared as if they were trained models. The 20 cases are paired across policies, not 60 independent observations.

## Actual reference results
Five seeds x four worlds = 20 cases. Confirm 0/20, verify 15/20, contrast 15/20. Both verification and contrast correctly abstained in all 10 observationally ambiguous cases; they identified price in 4/5 and support in 1/5. The conservative interval rule led to abstention in 5 identifiable-by-design cases. Extra checks did not improve reference performance. These numbers validate aspects of the setup and expose a conservative scoring heuristic, not LLM confirmation bias. See reference_results.csv and example_evidence.json for exact results. No external model was called for these reference policies.

## References
1. Wason, P.C. (1960). On the failure to eliminate hypotheses in a conceptual task. Quarterly Journal of Experimental Psychology, 12(3), 129–140. https://doi.org/10.1080/17470216008416717 — human hypothesis testing and informative negative tests.
2. Jhaveri, A.R., GX-Chen, A., Sucholutsky, I., & Choi, E. (2026). Failing to Falsify: Evaluating and Mitigating Confirmation Bias in Language Models. arXiv:2604.02485. https://arxiv.org/abs/2604.02485 — prior LLM confirmation-bias experiments; cite as preprint unless publication status verified.
3. Huang, K., Jin, Y., Li, R., Li, M.Y., Candes, E., & Leskovec, J. (2025). Automated Hypothesis Validation with Agentic Sequential Falsifications. ICML, PMLR 267, 25372–25437. https://proceedings.mlr.press/v267/huang25n.html — existing agentic falsification framework, not novelty of this pilot.
4. Hernán, M.A., & Robins, J.M. (2020). Causal Inference: What If. Chapman & Hall/CRC. https://miguelhernan.org/whatifbook — confounding and identification assumptions.
5. Liu et al. (2024). AgentBench: Evaluating LLMs as Agents. ICLR. https://proceedings.iclr.cc/paper_files/paper/2024/hash/e9df36b21ff4ee211a8b71ee8b7e9f57-Abstract-Conference.html — interactive evaluation of agent capabilities.

## Limitations

One model and one dataset seed in the live experiment, four environments, a restricted candidate family, fixed evidence availability, and a small predefined tool set. The common system prompt explicitly warns all arms about causal non-identifiability. The query cap is not an equal realized token budget. The scoring labels are conditional on the synthetic assumptions. The proxy for hypothesis challenging counts specific query choices, not reasoning intent. No inference about general model calibration, statistical significance or research novelty is warranted. Further experiments should use more seeds and models, paired analysis and an independently validated rubric.
