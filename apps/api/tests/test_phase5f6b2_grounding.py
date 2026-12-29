"""Phase 5F.6B.2: Semantic S1 verbatim grounding & browser fail-fast regressions."""
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import semantic
from app.adapters import MATH, _derivative_passage, _derivative_rule_context, get_adapter
from app.content import CANDIDATE_DEMOS
from app.limiting_reactant import _reaction_rule_context
from app.materials import FailureKind, Problem
from app.ohms_law import _ohm_rule_context


class _CaptureAI:
    def __init__(self, obs):
        self.obs = obs
        self.seen_data = None
        self.seen_task = None
        self.calls = []
        self.repair_used = False

    def ask(self, task, data, schema):
        self.seen_task = task
        self.seen_data = data
        return self.obs


def _make_pair(concept, quote, term, excerpt_id="demo:1"):
    return SimpleNamespace(
        concept=concept,
        term=term,
        quote=quote,
        excerpt_id=excerpt_id,
        application="Q?",
        terminology="Term?",
        scenario=None,
        expected_application="expected",
        misconceptions={},
        variants=[],
    )


def _valid_semantics(relevant=True, supports_rule=True):
    return semantic.Semantics(
        source_key="S1",
        relevant=relevant,
        supports_rule=supports_rule,
        student_answer_span="12 m/s",
        prediction="12",
        prediction_correct=False,
        reasoning_present=True,
        reasoning_quote="Position hi velocity hai",
        reasoning="wrong",
        misconception="distance_as_speed",
        contradictory=False,
        unsupported_guess=False,
    )


def test_math_merges_verbatim_rule_context_into_s1_and_preserves_source_quote():
    ctx = _derivative_rule_context(MATH)
    base = _derivative_passage(MATH, True)
    assert ctx in MATH and ctx not in base
    pair = _make_pair("derivative", MATH, "derivative")
    pair.misconceptions = {"distance_as_speed": "Treats position as instantaneous velocity."}
    ai = _CaptureAI(_valid_semantics(relevant=True, supports_rule=True))

    ev = semantic.observe(pair, "Position hi velocity hai isliye 12 m/s", None, ai, applied=True)
    # Complete verbatim rule appears inside S1 with no split sibling field
    assert "rule_context" not in ai.seen_data
    assert base in ai.seen_data["sources"]["S1"]
    assert ctx in ai.seen_data["sources"]["S1"]
    # Provenance source_quote remains a strict substring of pair.quote (insights.py contract)
    assert ev.source_quote == base
    assert ev.source_quote in pair.quote
    assert ev.source_id == pair.excerpt_id


@pytest.mark.parametrize("relevant,supports_rule,expected_kind", [
    (True, False, FailureKind.UNSUPPORTED),
    (False, True, FailureKind.IRRELEVANT),
    (False, False, FailureKind.IRRELEVANT),
])
def test_math_still_fails_closed_on_unsupported_or_irrelevant(relevant, supports_rule, expected_kind):
    pair = _make_pair("derivative", MATH, "derivative")
    pair.misconceptions = {"distance_as_speed": "Treats position as instantaneous velocity."}
    ai = _CaptureAI(_valid_semantics(relevant=relevant, supports_rule=supports_rule))
    with pytest.raises(Problem) as exc:
        semantic.observe(pair, "Position hi velocity hai isliye 12 m/s", None, ai, applied=True)
    assert exc.value.status == 502 and exc.value.kind == expected_kind


def test_non_verbatim_physics_and_chemistry_rule_context_stays_separate():
    for concept, ctx_fn in [
        ("ohms_law", _ohm_rule_context),
        ("limiting_reactant", _reaction_rule_context),
    ]:
        doc_text = CANDIDATE_DEMOS[concept].pages[0].text
        ctx = ctx_fn(doc_text)
        assert ctx is not None and ctx not in doc_text
        if get_adapter(concept) is None:
            continue
        pair = _make_pair(concept, doc_text, concept)
        ai = _CaptureAI(_valid_semantics(relevant=True, supports_rule=True))
        semantic.observe(pair, "Position hi velocity hai isliye 12 m/s", None, ai, applied=True)
        assert ai.seen_data.get("rule_context") == ctx
        assert ctx not in ai.seen_data["sources"]["S1"]


def test_click_and_wait_eval_fails_fast_on_terminal_502():
    root = Path(__file__).resolve().parents[3]
    qa_browser = (root / "scripts" / "qa_browser.mjs").read_text(encoding="utf-8")
    start = qa_browser.index("export async function clickAndWaitEval(")
    end = qa_browser.index("export async function complete(", start)
    fn = qa_browser[start:end].replace("export ", "")
    js = f"""
    const EventEmitter = require('node:events');
    {fn}
    (async () => {{
      const page = new EventEmitter();
      page.locator = () => ({{ waitFor: ({'{'}timeout{'}'}) => new Promise(() => {{}}) }});
      const t0 = Date.now();
      let errMsg = null;
      try {{
        await clickAndWaitEval(
          page,
          async () => {{
            page.emit('response', {{
              url: () => 'http://127.0.0.1:13000/api/check',
              status: () => 502,
              request: () => ({{ method: () => 'POST' }}),
              text: () => Promise.resolve('SENTINEL_RAW_BODY'),
            }});
          }},
          '/api/check',
          '.finding',
          105000,
        );
      }} catch (e) {{
        errMsg = e.message;
      }}
      console.log(JSON.stringify({{ elapsed: Date.now() - t0, errMsg }}));
    }})();
    """
    proc = subprocess.run(["node", "-e", js], check=True, capture_output=True, text=True)
    assert "SENTINEL_" not in proc.stdout
    import json
    result = json.loads(proc.stdout)
    assert result["errMsg"] == "Evaluate failed: HTTP 502"
    assert result["elapsed"] < 2000


def _make_plan_session():
    return SimpleNamespace(
        language="hinglish",
        live=True,
        pair=SimpleNamespace(
            concept="derivative",
            excerpt_id="demo:math",
            expected_application="11 m/s",
            misconceptions={"distance_as_speed": "Treats position as instantaneous velocity."},
            scenario=SimpleNamespace(model_dump=lambda: {"a": 2, "b": 3, "c": 1, "seconds": 2}),
        ),
        finding=SimpleNamespace(concept=SimpleNamespace(misconception="distance_as_speed")),
        evidence=SimpleNamespace(
            application=SimpleNamespace(status="incorrect"),
            terminology=SimpleNamespace(status="incorrect"),
        ),
    )


def test_plan_for_prompt_and_valid_general_rule_grounding():
    from app import teaching

    s = _make_plan_session()
    sources = {"rule": "Derivative is instantaneous velocity.", "example": "Position itself is not velocity."}
    plan = teaching.Plan(source_id="demo:math", focus="distance_as_speed",
                         setting="lab", emphasis="contrast", supported=True)
    ai = _CaptureAI(plan)
    out = teaching.plan_for(s, "steps", ai, sources)
    assert out == plan
    assert "general governing relationship" in ai.seen_task
    assert "exact numbers from the independently verified scenario" in ai.seen_task
    assert "Set supported false only if excerpts lack the general rule or contrast" in ai.seen_task


def test_plan_for_unsupported_logs_sanitized_reason_and_fails_closed(caplog):
    from app import teaching

    s = _make_plan_session()
    plan = teaching.Plan(source_id="demo:math", focus="distance_as_speed",
                         setting="lab", emphasis="contrast", supported=False)
    ai = _CaptureAI(plan)
    with caplog.at_level("WARNING", logger="bridge.teaching"):
        with pytest.raises(Problem) as exc:
            teaching.plan_for(s, "steps", ai, {"rule": "Unrelated"})
    assert exc.value.status == 502 and exc.value.kind == FailureKind.SEMANTIC
    assert any("plan_rejected operation=lesson reason=plan_unsupported concept=derivative" in r.message
               for r in caplog.records)


def test_plan_for_mismatched_identifiers_fail_with_evidence_error():
    from app import teaching

    s = _make_plan_session()
    bad = teaching.Plan(source_id="wrong", focus="distance_as_speed",
                        setting="lab", emphasis="contrast", supported=True)
    ai = _CaptureAI(bad)
    with pytest.raises(Problem) as exc:
        teaching.plan_for(s, "steps", ai, {"rule": "Derivative is instantaneous velocity."})
    assert exc.value.status == 502 and exc.value.kind == FailureKind.EVIDENCE


def test_click_and_wait_eval_function_target_and_no_unhandled_rejection():
    import json

    root = Path(__file__).resolve().parents[3]
    qa_browser = (root / "scripts" / "qa_browser.mjs").read_text(encoding="utf-8")
    start = qa_browser.index("export async function clickAndWaitEval(")
    end = qa_browser.index("export async function complete(", start)
    fn = qa_browser[start:end].replace("export ", "")
    js = f"""
    const EventEmitter = require('node:events');
    let unhandled = 0;
    process.on('unhandledRejection', () => {{ unhandled += 1; }});
    {fn}
    (async () => {{
      // 1. Function target success + listener cleanup
      let page = new EventEmitter();
      await clickAndWaitEval(page, async () => {{}}, '/api/lesson',
        () => ({{ waitFor: () => new Promise(r => setTimeout(r, 15)) }}), 1000);
      const okListeners = page.listenerCount('response');

      // 2. clickFn throws AFTER >=400 response -> no unhandledRejection
      page = new EventEmitter();
      let clickErr = null;
      try {{
        await clickAndWaitEval(page, async () => {{
          page.emit('response', {{
            url: () => 'http://127.0.0.1:13000/api/lesson',
            status: () => 502,
            request: () => ({{ method: () => 'POST' }}),
          }});
          throw new Error('click detached');
        }}, '/api/lesson', () => ({{ waitFor: () => new Promise(() => {{}}) }}), 1000);
      }} catch (e) {{
        clickErr = e.message;
      }}
      await new Promise(r => setTimeout(r, 25));
      console.log(JSON.stringify({{ okListeners, throwListeners: page.listenerCount('response'), clickErr, unhandled }}));
    }})();
    """
    proc = subprocess.run(["node", "-e", js], check=True, capture_output=True, text=True)
    assert json.loads(proc.stdout) == {
        "okListeners": 0,
        "throwListeners": 0,
        "clickErr": "click detached",
        "unhandled": 0,
    }


@pytest.mark.parametrize("target,heading", [
    (".finding", "Clarify your English term"),
    ("a[href='/learn/insights']", "Apna reason samjhayen"),
])
def test_stage2c_aborts_on_clarification(target, heading):
    scripts = Path(__file__).resolve().parents[3] / "scripts"
    helper = (scripts / "qa_browser.mjs").read_text(encoding="utf-8")
    helper = helper[helper.index("export const CLARIFICATION_RE"):helper.index("export async function complete")]
    journey = (scripts / "stage2c_browser_journey.mjs").read_text(encoding="utf-8")
    start = journey.rindex("await clickAndWaitEval(", 0, journey.index(f'"{target}"'))
    call = journey[start:journey.index(");", start) + 2]
    js = f"""
    const page = new (require('node:events').EventEmitter)();
    const pending = () => new Promise(() => {{}});
    page.locator = () => ({{waitFor: pending}});
    page.getByRole = (role, options) => role === 'button' ? {{click: async () => {{}}}} :
      {{waitFor: options.name.test('{heading}') ? async () => {{}} : pending}};
    {helper.replace("export ", "")}
    process.exitCode = 1;
    (async () => {{ {call} }})().catch(error => {{
      if (error.message === 'Unexpected clarification state' && !page.listenerCount('response'))
        process.exitCode = 0;
    }});
    """
    subprocess.run(["node", "-e", js], check=True, timeout=5)
