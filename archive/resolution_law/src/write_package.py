"""Assemble the study documents from audited receipts and reader-facing prose."""
import json
import os
import re
from pathlib import Path

from bank_common import guard
from report_tables import (ANALYSIS,EvidenceText,atlas_table,baseline_table,display,extension_table,
                          paired_table,smoke_table,theory_evidence)


def relative_link(doc,path,title):
    return "["+title+"]("+os.path.relpath(path,doc.path.parent)+")"


def cifar_result(doc):
    name="atlas/paired_condition_contrasts.json"
    _,source=doc.source(name)
    i=next(i for i,p in enumerate(source["pairs"]) if (p["from_cell"],p["to_cell"])==("D1.E1","D1.E2"))
    keys=[f"pairs.{i}.{k}" for k in ("n_common","area_difference","paired_ci95")]
    doc.fact(name,keys,lambda n,d,ci:f"On the same {n} CIFAR diffusion roots, the signed-area classification "
             f"was above the compute diagonal for luminance and below it for red–green variability. Changing from luminance "
             f"to red–green variability shifted the signed area by {display(d)} "
             f"(paired 95% interval {display(ci)}). "+doc.cite(name,"Paired event comparison"))


def paper_opening(doc):
    doc.add("# The resolution law of test-time steering")
    doc.add("")
    doc.add("## Abstract")
    doc.add("")
    doc.add("Reusing a generated prefix saves work. When success probabilities vary across prefix states, two "
            "continuations from the same state fail together more often than two fresh trajectories. "
            "The probability of eventual success at an intermediate state connects "
            "these effects. Its within-problem variance, normalized by terminal outcome variance, traces how "
            "much the trajectory has disclosed at each fraction of expected compute. For a pair of continuations, "
            "that variance and the fresh success rate give the exact break-even condition under matched expected "
            "cost. Larger branches require higher moments. Early coupling has a covariance bound whose "
            "attainability depends on the joint sampler.")
    cifar_result(doc)


def paper_argument(doc):
    proof=guard.REPO/"theory/proofs/resolution_law.md"
    doc.add("## Scientific argument")
    doc.add("")
    doc.add("### When does a shared prefix pay for itself?")
    doc.add("")
    doc.add("Fix a problem, a sampler, a cap and a terminal event. Two suffixes sampled independently given the "
            "common state buy another chance at success without paying again for the prefix. Dependence enters through "
            "the variance of the conditional success probability. For checked failure, the cost comparison also "
            "depends on the expected remaining length of a newly sampled suffix selected by failure. This gives "
            "a concrete role to the compute diagonal and an exact finite-success correction for pair branching. "
            +relative_link(doc,proof,"Identities and counterexamples"))
    doc.add("")
    doc.add("### Does a sampler have a single resolution regime?")
    doc.add("")
    doc.add("The strongest controlled comparison changes the event on the same CIFAR paths. The weights, "
            "noise, diffusion horizon and network-evaluation cost all agree across the two measurements. "
            "The sign reversal makes the terminal event part of the definition of a regime. Each event also "
            "has a different prevalence, so the paired experiment identifies their joint change.")
    doc.add("")
    doc.add("### Which interventions require information beyond a variance curve?")
    doc.add("")
    doc.add("A larger sibling group depends on the probability that every conditional continuation fails. "
            "Early coupling depends on the covariance of the two frontier values. Selection depends on their "
            "upper tail, the number of suffixes that can be purchased, and whether the selection rule may "
            "replicate a state. Contrasting these quantities explains how two problems with the same pooled "
            "profile can favor different policies. Retain the per-problem moments and costs until the final "
            "aggregation.")
    doc.add("")
    doc.add("### When can a measured profile support a decision?")
    doc.add("")
    doc.add("Nest independently seeded suffixes at causal stopping times and count an already terminated trace "
            "as absorbed. Estimate a shared-prefix success pair and an independent success pair separately. "
            "Their difference estimates resolved variance. A finite bank can reverse their order, and a degenerate "
            "terminal outcome can make normalization undefined. The atlas shows the full signed estimates and "
            "uncertainty. Its precision rule determines when a cell can support the next prediction test.")
    doc.add("")


def evaluation_contract(doc):
    doc.add("## What the measurements compare")
    doc.add("")
    doc.add("Within each language problem, the terminal label comes from a fixed math, arithmetic or code "
            "grader under the frozen generation cap. Diffusion uses a fixed feature threshold on a final image. "
            "The horizontal coordinate is the expected amount of work spent reaching a causal cut, divided by "
            "the mean fresh-trajectory cost. The vertical coordinate pools estimated within-problem resolved "
            "variance before dividing by pooled Bernoulli variance. Directly pooling successes across easy and "
            "hard problems would introduce an unrelated difficulty signal.")
    doc.add("")
    protocol="reporting/protocol.json"
    doc.fact(protocol,["area_low","area_high","confidence_percent","classification_max_halfwidth",
                       "bootstrap_counts","roots_per_cluster"],lambda lo,hi,level,width,reps,block:
             f"Signed area integrates the gap from the diagonal over compute fractions {display(lo)} to {display(hi)}. "
             f"A cell must have a {level}% interval with half-width at most {display(width)} to receive a class. "
             f"The atlas used {', '.join(str(n) for n in reps)} bootstrap replicates, resampling whole language "
             f"problems or blocks of {block} diffusion roots. "+doc.cite(protocol,"Registered rules and units"))
    doc.add("Between measured depths the curve is linearly interpolated. Outside the measured grid, the integral "
            "uses the nearest measured value. The same resampled indices apply across depths, costs and "
            "policies. Negative finite-bank variance estimates remain visible.")
    doc.add("")
    doc.add("Intervention gain compares the probability of at least one success with independent sampling at "
            "the same expected budget. The replay spends generated tokens for language or image network "
            "evaluations for diffusion. A fractional number of independent policy units interpolates between "
            "whole repeats. Prompt prefill and wall time are separate measurements. Checked math answers use "
            "an oracle verifier. The prefix, discarded lanes and any pilot count toward the applicable cost.")
    doc.add("")
    doc.add("The Thought Anchors consistency diagnostic reproduced its archived statistic, but retrospective "
            "chunk construction, string replacement, character-based costs and new suffix caps change the "
            "conditional experiment. The Prefix Consistency cuts also depend on realized final length. "
            "Both archives describe regeneration behavior. The prospective gate counts use the live banks. "
            +doc.cite("archives/thought_anchors.json","Thought Anchors audit")+" · "
            +doc.cite("archives/prefix_consistency.json","Prefix Consistency audit"))
    doc.add("")


def proposed_question(doc):
    doc.add("# Proposed research question")
    doc.add("")
    doc.add("**When is the cost saved by sharing a partial trajectory worth the risk of inheriting its failure?** "
            "For a fixed generation problem, terminal event and compute budget, which measurements of the "
            "current state identify that trade-off well enough to choose between a fresh start and intervention?")
    doc.add("")
    doc.add("An intermediate state has a probability of eventual success under the original generator. The "
            "spread of those probabilities measures how much has been disclosed about the outcome. The "
            "generator also incurs a measurable cost to reach the state. Predicting an intervention requires "
            "putting those quantities on the same budget and specifying what the intervention can do. "
            "Sharing saves the work already spent on the prefix. For a pair, the resolved variance measures "
            "the resulting excess probability that both continuations fail.")
    doc.add("")
    doc.add("The exact finite-success boundary for pairs provides the simplest quantitative test of this "
            "question. Larger sibling groups require additional failure moments. Coupling and resampling require "
            "their own joint-law or selection information. Pooling after the per-problem cost calculation "
            "keeps task difficulty distinct from information revealed along a trajectory.")
    doc.add("")
    cifar_result(doc)
    doc.add("")
    doc.add("A subsequent controlled study could hold the image feature fixed and vary its terminal threshold, "
            "then compare distinct features at matched prevalence. This would separate event identity from "
            "rarity. For language tasks, a pilot can estimate the probability that the stated grader receives "
            "an admissible final response and the precision of the within-problem variance denominator. "
            "Those quantities can guide an independently preregistered sample size and endpoint before a new "
            "cohort is generated.")


def pipeline_section(doc):
    doc.add("## Integrity of the smoke decision")
    doc.add("")
    doc.fact("gates/G0.json",["verdict"],lambda verdict:
             f"G0 received **{verdict}** under D01. Both original language-model duplicate-string controls failed. "
             "The original receipt is preserved alongside the decision. "
             +doc.cite("gates/G0_unadjudicated.json","Original smoke result"))
    doc.add("")
    smoke_table(doc)
    doc.add("")
    doc.add("The diagnostic rationale was recorded before a smoke bank sealed. Its promotion to a gate criterion "
            "occurred after the original failures were visible. R1 independently reproduced both calculations. "
            +relative_link(doc,guard.RUNS/"reviews/auditor/G0.json","Independent G0 audit")+" · "
            +relative_link(doc,guard.WS/"DEVIATIONS.md","Amendments and engineering repairs"))
    doc.add("")


def language_evidence(doc):
    name="atlas/paired_condition_contrasts.json"
    _,pairs=doc.source(name)
    q=next(i for i,r in enumerate(pairs["pairs"]) if r["from_cell"]=="L5" and r["to_cell"]=="L2")
    def mode_result(n,d,ci):
        if ci is None:
            return f"The Q3 mode comparison used {n} common problems. Its paired area difference was unidentified."
        direction=("The interval includes zero." if ci[0]<=0<=ci[1] else
                   "The thinking configuration had a lower signed area." if ci[1]<0 else
                   "The thinking configuration had a higher signed area.")
        return (f"Moving from Q3 non-thinking to thinking on {n} common math problems changed signed area by "
                f"{display(d)} (paired 95% interval {display(ci)}). {direction} The contrast includes the "
                "registered changes in prompt, temperature and cap. "+doc.cite(name,"Common-problem comparison"))
    doc.fact(name,[f"pairs.{q}.{k}" for k in ("n_common","area_difference","paired_ci95")],mode_result)
    doc.add("")
    source="baselines/L2_dev.json"
    doc.fact(source,["truncation_fraction","truncation_ci95","cap"],lambda f,ci,cap:
             f"In the final Q3 thinking bank, the independent-sample cap-hit fraction was {display(f)} "
             f"(95% interval {display(ci)}) at {cap} generated tokens. The terminal success rate includes "
             "those capped generations. "+doc.cite(source,"Thinking-mode control"))
    raw="atlas/pre_extension/L2_dev_moments.json"
    if (ANALYSIS/raw).is_file():
        _,moments=doc.source(raw)
        if moments["resolution_components"]["resolved_variance"][1]<0:
            doc.add("At the primary bank’s earliest positive cut, the estimated rate of joint success was lower in shared-prefix "
                    "pairs than in independent pairs. Their signed difference explains the negative empirical "
                    "resolution estimate in this bank. "+doc.cite(raw,"Original moment decomposition"))
    doc.add("")
    source="diagnostics/L3b_bank_dev_extension_v1_format.json"
    if not (ANALYSIS/source).is_file():source="diagnostics/L3b_bank_dev_v1_format.json"
    doc.fact(source,["independent_samples","results.all.missing_marker","results.all.malformed_expression",
                     "results.all.success"],lambda n,missing,malformed,hit:
             f"The short-reasoning Countdown bank had {hit} successes in {n} independent outputs. "
             f"Of these outputs, {missing} omitted the required `Equation:` marker and {malformed} supplied "
             "a malformed expression. Re-decoding reproduced every recorded endpoint. The comparison "
             "with direct answering therefore lacked an identifiable variance denominator. "
             +doc.cite(source,"Frozen-format diagnostic"))
    doc.add("")
    source="bootstrap/mbpp_reference.json"
    doc.fact(source,["all_passed","n"],lambda ok,n:
             f"On MBPP, {ok} of {n} published dev reference programs passed every assertion in the restricted "
             "local execution environment. The original tasks and assertions remain in the evaluation. "
             "Its success rate measures compliance with this execution contract. "
             +doc.cite(source,"Reference-program diagnostic"))
    doc.add("")

def related_work(doc):
    path=guard.RUNS/"reviews/prior_art/occupied_sources.json"
    records={r["arxiv_id"]:r for r in json.loads(path.read_text())["records"]}
    occupied=(guard.WS/"GRAVEYARD.md").read_text().split("## Occupied by published work",1)[1]
    required=set(re.findall(r"\b[0-9]{4}\.[0-9]{5}\b",occupied))
    used=set()
    def sources(*entries):
        links=[]
        for label,key in entries:
            used.add(key);links.append("["+label+"]("+records[key]["full_text_url"]+")")
        return " · ".join(links)
    doc.add("## Related work")
    doc.add("")
    doc.add("**Resolution, restart and splitting.** Murphy’s resolution term and Tjur’s discrimination "
            "coefficient already quantify variation in calibrated event probabilities. Classical splitting and "
            "nested conditional Monte Carlo allocate work between a common prefix and independent continuations "
            "to control estimation error. Here the comparison concerns the chance of at least one verified "
            "success at a matched expected generation cost. Bulut’s matched-token restart curves provide a "
            "direct language baseline. The conditional cost after a checked failure enters the present identity. "
            "[Murphy](https://journals.ametsoc.org/view/journals/apme/12/4/1520-0450_1973_012_0595_anvpot_2_0_co_2.xml) · "
            "[Tjur](https://doi.org/10.1198/tast.2009.08210) · "
            "[Glasserman et al.](https://pubsonline.informs.org/doi/10.1287/opre.47.4.585) · "
            "[Dickmann and Schweizer](https://arxiv.org/abs/1402.0243) · "+sources(("Bulut","2609.03436")))
    doc.add("")
    doc.add("**Language interventions.** Thought Anchors and Thought Branches use regenerated continuations to "
            "localize consequential reasoning steps or study their conditional outcome distributions. Cinquin "
            "et al. compare process-reward tree search with terminal-score best-of-N on mathematical reasoning. "
            "QuasiMoTTo constructs coordinated samples with the correct marginal distribution and evaluates "
            "coverage on short symbolic outputs. These comparisons motivate the separate treatment of resampling, "
            "scored search and marginal-preserving coupling. "
            +sources(("Thought Anchors","2506.19143"),("Thought Branches","2510.27484"),("Cinquin et al.","2510.20272"),
                     ("QuasiMoTTo","2607.01179")))
    doc.add("")
    doc.add("**Likelihood sharpening.** Sequence-level power sampling changes the target distribution. "
            "Suffix Metropolis–Hastings, future-aware proposal correction, particle resampling and "
            "query-dependent sharpening are distinct implementations. Evaluations of their finite-compute "
            "accuracy have separated target fidelity, correct-answer mass and majority-vote performance. "
            "The continuation values used here refer to the original conditional sampler and a stated terminal "
            "success event. "+sources(("Karan and Du","2510.14901"),("Ji et al.","2601.21590"),
                     ("Power-SMC","2602.10273"),("Xiao et al.","2610.08563"),
                     ("Malkani Talwar et al.","2610.13653"),("Yang et al.","2608.14420")))
    doc.add("")
    doc.add("**Selection and diffusion.** DireSMC studies rare-event probability estimation. PATHS examines "
            "how tempering at initialization changes exploration. VASR allocates offspring to reduce estimator "
            "variance, Strasman et al. analyze approximation to a conditional target, and interacting particle "
            "guidance uses transport to steer a generative prior. A matched-budget any-hit comparison has to "
            "retain both the number of purchased particles and their dependence after selection. "
            +sources(("DireSMC","2610.08652"),("PATHS","2605.30991"),("VASR","2604.06779"),
                     ("Strasman et al.","2607.04780"),("Interacting particle guidance","2609.37227")))
    doc.add("")
    doc.add("Existing prefix-guided selection and FK steering already rank intermediate states or resample "
            "using terminal-reward proxies. The committor also supplies a classical rare-event ranking score. "
            "The derivations here specify which upper-tail quantity controls a single selection step, how "
            "replication changes the oracle and when a multistage bound can be informative. "
            "[PreG](https://arxiv.org/html/2611.14965v2) · "
            "[Thought Pruning](https://arxiv.org/html/2610.31667v1) · "
            "[FK steering](https://arxiv.org/html/2501.06848v5) · [Lucente et al.](https://arxiv.org/abs/2110.05050)")
    doc.add("")
    doc.add("The bibliographic register records the checked versions, relevant passages and confirmed conference "
            "or workshop records. "+relative_link(doc,path,"Verified source register"))
    if used!=required or set(records)!=required:raise ValueError("Related-work citations differ from the occupied list")


def atlas_decision(doc,compact=False):
    name="gates/G1.json"
    _,g=doc.source(name)
    index={r["name"]:i for i,r in enumerate(g["checks"])}
    n=f"checks.{index['min_cells_measured']}.value"
    k=f"checks.{index['min_cells_classified']}.value"
    goal=f"checks.{index['min_cells_classified']}.threshold"
    if not compact and g["extension_usage"] is not None:
        primary="gates/G1_pending_extension.json"
        _,old=doc.source(primary)
        indices={r["name"]:i for i,r in enumerate(old["checks"])}
        doc.fact(primary,[f"checks.{indices['min_cells_classified']}.value",f"checks.{indices['min_cells_measured']}.value"],
                 lambda precise,identified:f"The original dev banks identified {identified} profiles. "
                 f"Of these, {precise} met the registered precision criterion. "
                 +doc.cite(primary,"Primary G1 calculation"))
        doc.add("")
    after="After the fixed precision extension, " if g["extension_usage"] is not None else "Across the registered dev banks, "
    doc.fact(name,[k,n,goal,"verdict"],lambda precise,identified,required,verdict:
             f"{after}{precise} of {identified} identifiable profiles met the signed-area precision criterion, "
             f"against a preregistered requirement of {required}. G1 returned **{verdict}**. "
             +doc.cite(name,"Final G1 calculation"))


def package_map(doc,through):
    doc.add("## Reproduction and artifacts")
    doc.add("")
    doc.add("Run this command from the repository root with its recorded local environment. It re-derives the "
            "accepted numerical artifacts from sealed inputs, compares them with the published JSON and verifies "
            "the claims register.")
    doc.add("")
    doc.add("```sh")
    doc.add("env OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 "
            "PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader "
            f"nice -n 10 python3 -B experiments/resolution_law/src/reproduce.py --through {through}")
    doc.add("```")
    doc.add("")
    paths=[(guard.WS/"claims.json","Claim-to-source register"),(guard.WS/"PREREG_GATES.json","Frozen gate definitions"),
           (guard.WS/"LEDGER.md","Acquisition and decision ledger"),(guard.WS/"ASSUMPTIONS.md","Analysis conventions"),
           (guard.WS/"DEVIATIONS.md","Protocol changes"),(guard.REPO/"theory/proofs/resolution_law.md","Verified proofs"),
           (guard.RUNS/"reviews/auditor/G1.json","Independent atlas audit"),
           (guard.RUNS/"reviews/prior_art/occupied_sources.json","Primary literature records"),
           (guard.RUNS/"reviews/auditor/FINAL_SIGNOFF.json","Final independent sign-off")]
    doc.add(" · ".join(relative_link(doc,path,title) for path,title in paths))
    doc.add("")


def figure_list(doc,heldout=False):
    doc.add("## Figures")
    doc.add("")
    figures=[("atlas_dev.png","Resolution curves","Each live panel shows the measured curve against the compute diagonal. "
              "The archive panels use reasoning characters and are explicitly descriptive."),
             ("atlas_precision.png","Precision of the regime assignments","The original and combined intervals make "
              "visible which additional cohorts changed precision and which comparisons remain unidentified."),
             ("archive_prefix_consistency.png","What regeneration inherits","Paired archive contrasts distinguish "
              "repeating the original wrong answer from reaching a correct one.")]
    if heldout:
        figures.extend([("pred_vs_real.png","Frozen forecasts against test gains","Points are registered triples. "
                         "The coordinates and their intervals come from independent dev and test cohorts."),
                        ("bounds.png","Coupling and resampling bounds","Each point compares a purchased test arm "
                         "with its frozen upper bound."),
                        ("allocator.png","The charged allocator","The deployment comparison includes the pilot "
                         "and retains the held-out oracle as a descriptive ceiling.")])
    for filename,title,caption in figures:
        doc.add("- "+title+". "+caption+" "+doc.cite("figures/"+filename,"Figure"))
    doc.add("")

def signed_state():
    s=json.loads((guard.WS/"STATE.json").read_text())
    for name,entry in s["gates"].items():
        if entry["verdict"] is None:continue
        evidence=guard.REPO/entry["evidence"];audit=guard.REPO/entry["auditor"]
        g=json.loads(evidence.read_text());a=json.loads(audit.read_text())
        assert g["gate"]==a["gate"]==name and a["agree"] is True and g["verdict"]==entry["verdict"]
        if a.get("main_evidence_sha256"):assert guard.sha256_file(evidence)==a["main_evidence_sha256"]
    return s


def gate_table(doc,state):
    doc.add("## Gate decisions")
    doc.add("")
    doc.add("| Gate | Decision | Evidence |")
    doc.add("|---|---|---|")
    for name,entry in state["gates"].items():
        if entry["verdict"] is None:
            doc.add(f"| {name} | Closed by the atlas stop before held-out acquisition | "+doc.cite("gates/G1.json","G1 decision")+" |")
            continue
        source="gates/"+name+".json"
        audit=relative_link(doc,guard.REPO/entry["auditor"],"Raw-row audit")
        doc.fact(source,["verdict"],lambda verdict:f"| {name} | {verdict} | "+doc.cite(source,"Gate receipt")+" · "+audit+" |")
    doc.add("")


def verified_theorems(doc):
    name="reporting/protocol.json"
    proof=relative_link(doc,guard.REPO/"theory/proofs/resolution_law.md","Proofs and check scripts")
    doc.fact(name,["proved_checked_count"],lambda n:f"The theory file contains {n} results marked proved and checked. "
             "Each has a numerical check and an independent theory-review memo. "+proof)
    doc.add("")


def fk_calibration(doc):
    name="diagnostics/D1_lambda_choice.json"
    _,cal=doc.source(name)
    entries=[(i,r) for i,r in enumerate(cal["events"])]
    doc.add("## Diffusion resampling calibration")
    doc.add("")
    for i,r in entries:
        doc.fact(name,[f"events.{i}.event",f"events.{i}.selected_strength",f"events.{i}.width","roots"],
                 lambda e,strength,width,n:f"For CIFAR {e}, the fixed dev rule selected FK strength {display(strength)} "
                 f"using {width} particles on {n} roots.")
    doc.add("")
    doc.fact(name,["sealed_image_nfe"],lambda work:f"The sealed strength grid used {work} image-NFE. "
             "The receipt includes every strength and its interval. It also records the earlier failed "
             "device-cast attempt and its submitted work separately. Moving the unchanged log weights to CPU "
             "before the double-precision cast allowed the registered resampling computation to complete. "
             +doc.cite(name,"Calibration and cost receipt"))
    doc.add("")


def stop_reason(doc):
    source="reporting/protocol.json"
    doc.fact(source,["reduced_g2_minimum_classified"],lambda n:f"The plan requires at least {n} classified cells "
             "after the extension to open even a reduced blind prediction test. The completed atlas fell below "
             "that floor. K3 closed the freeze, held-out generation and allocator evaluation. "
             +relative_link(doc,guard.REPO/"WEEKEND_MASTER_PLAN.md","Registered decision tree"))


def write_k3(state):
    if state["gates"]["G1"]["verdict"]!="KILL_ATLAS" or any(state["gates"][g]["verdict"] is not None for g in ("G2","G3")):
        raise ValueError("The audited state does not authorize the K3 measurement package")
    official=json.loads((ANALYSIS/"gates/G1.json").read_text())
    if not official["extension_usage"] or guard.FREEZE.exists():raise ValueError("Incomplete extension or incompatible freeze")
    from evidence_summary import calculate
    calculate()
    report=EvidenceText(guard.WS/"FINAL_REPORT.md")
    report.add("# The resolution law of test-time steering")
    report.add("")
    report.add("**Weekend verdict · K3, atlas precision stop.** The same diffusion model resolves different "
               "terminal events at different stages of computation. This matched-path contrast and the "
               "action-specific theory survive the registered atlas stop.")
    report.add("")
    cifar_result(report);report.add("");atlas_decision(report);report.add("");stop_reason(report);report.add("")
    gate_table(report,state)
    report.add("## Claims and measurement evidence");report.add("")
    atlas_table(report);report.add("")
    final_cells={r["cell"]:r for r in json.loads((ANALYSIS/"atlas/atlas.json").read_text())["cells"]}
    if all(final_cells[c]["regime"]=="unclassified" and final_cells[c]["A_ci"] is not None and
           final_cells[c]["A_ci"][0]>0 for c in ("D2.E1","L3")):
        report.add("Butterfly luminance and direct-answer Countdown both had positive signed-area intervals. "
                   "Each interval remained wider than the registered precision limit, so neither cell earned "
                   "an above-diagonal classification. "+report.cite("figures/atlas_precision.png","Original and final intervals"))
        report.add("")
    paired_table(report);report.add("");language_evidence(report)
    report.add("## Precision purchased by the extension");report.add("");extension_table(report);report.add("")
    evaluation_contract(report)
    report.add("## Independent sampling controls");report.add("");baseline_table(report,"dev");report.add("")
    fk_calibration(report)
    report.add("## What the theory establishes");report.add("");verified_theorems(report);theory_evidence(report);report.add("")
    pipeline_section(report)
    report.add("## Interpretation");report.add("")
    report.add("The matched CIFAR paths establish that resolution timing can change with the terminal event "
               "even when generation cost stays fixed. The theory explains which additional quantities are "
               "needed to turn a measured profile into a policy comparison. A confidence interval wider than "
               "the registered precision target leaves the regime open. The calibrated FK strengths and "
               "synthetic pilot checks are development artifacts. Empirical support for transfer to blind "
               "problems and for a charged allocation rule would require a separately frozen study.")
    report.add("");figure_list(report);package_map(report,"G1");report.publish()

    paper=EvidenceText(guard.WS/"PAPER_SKELETON.md")
    paper_opening(paper);atlas_decision(paper,compact=True)
    paper.add("The resulting measurement study locates a within-generator reversal and specifies the "
              "precision needed before a cross-task policy prediction can be tested.")
    paper.add("");paper_argument(paper);figure_list(paper);related_work(paper);paper.publish()

    question=EvidenceText(guard.WS/"RESEARCH_QUESTION_PROPOSAL.md")
    proposed_question(question);question.add("");question.add("## Decision for this study");question.add("")
    atlas_decision(question,compact=True);question.add("");stop_reason(question)
    question.add("");question.add("A follow-up test should commit to its population, cost axis, power target, "
                "scoreable terminal format and action family together. Choose the policy from dev moments "
                "and charge its pilot before measuring coverage on different problems. The existing study "
                "supplies the within-generator "
                "contrast and the mathematical conditions that such a test can build on.")
    question.publish()

    kill=EvidenceText(guard.WS/"KILL_REPORT.md")
    kill.add("# K3 · Atlas precision stop");kill.add("");kill.add("## What was tested");kill.add("")
    kill.add("The registered development experiment asked whether nested continuations could locate distinct "
             "resolution regimes precisely enough to support a blinded test of steering gains. The atlas "
             "measured language problems and diffusion reward events under frozen samplers, caps and graders.")
    kill.add("");kill.add("## Evidence");kill.add("");atlas_decision(kill);kill.add("")
    extension_table(kill);kill.add("");kill.add("## Why killed");kill.add("");stop_reason(kill)
    kill.add("");kill.add("## What survives");kill.add("");cifar_result(kill);kill.add("");verified_theorems(kill)
    kill.add("## Next step");kill.add("")
    kill.add("Use the observed parent-to-parent variation and format-compliance diagnostic to design an "
             "independent study with adequate power. Preserve the within-generator event contrast and the "
             "difference between a point forecast, an upper bound and an unidentified quantity.")
    kill.add("");kill.add("## Fallback");kill.add("")
    kill.add("F1 is the completed measurement note on the dev atlas and action-specific identities. Its "
             "claims table, complete uncertainty intervals, proof checks and paper outline are in this package. "
             +relative_link(kill,guard.WS/"FINAL_REPORT.md","Measurement report")+" · "
             +relative_link(kill,guard.WS/"PAPER_SKELETON.md","Paper outline")+" · "
             +relative_link(kill,guard.RUNS/"reviews/auditor/G1.json","Independent G1 agreement"))
    kill.publish()


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("branch",choices=["K3"])
    parser.parse_args()
    write_k3(signed_state())
