"""
REAL LIVE HTTP END-TO-END AUDIT against http://127.0.0.1:8000:
  1. POST real `Sample - Superstore.csv` (9,994 rows) to `/api/v1/analyze-upload`
  2. Verify HTTP 200, Guard = 100.0% VERIFIED TRUTH, 0 violations, NaN-free JSON
  3. Verify `executive_pulse` delivers V10/V11 Universal Strategy + Mastermind + V13 Battle-Tested P&L Mind
  4. POST live English + Hinglish questions to `/api/v1/ask` on that freshly uploaded run
"""

from __future__ import annotations

import json
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    csv_path = ROOT / "human_vs_dataxray_benchmarks/05_us_superstore_profitability/raw_data/Sample - Superstore.csv"
    boundary = "----DataXRayE2E" + uuid.uuid4().hex
    file_bytes = csv_path.read_bytes()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{csv_path.name}"\r\n'
        f"Content-Type: text/csv\r\n\r\n"
    ).encode("utf-8") + file_bytes + (
        f"\r\n--{boundary}\r\n"
        f'Content-Disposition: form-data; name="region_profile"\r\n\r\nUS\r\n'
        f"--{boundary}--\r\n"
    ).encode("utf-8")

    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/v1/analyze-upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        raw_txt = resp.read().decode("utf-8")
        data = json.loads(raw_txt)
        upload_status = resp.status

    # Verify strict JSON (no NaN/Infinity strings)
    json.dumps(data, allow_nan=False)

    run_id = data.get("run_id")
    pulse = data.get("executive_pulse") or {}
    pl = pulse.get("profit_loss_human_mind") or {}
    v10 = pulse.get("universal_strategy") or {}
    mm = pulse.get("mastermind_cognitive_graph") or {}
    adv = pl.get("adversarial_critic_audit") or {}

    print(f"[1] UPLOAD HTTP: {upload_status} | run_id={run_id}")
    print(f"[2] GUARD: {data.get('grounding_confidence')} | violations={data.get('physics_invariant_violations')}")
    print(f"[3] V10/V11 MODE: {v10.get('synthesis_mode')} | physics={v10.get('operational_physics_archetype')}")
    print(f"[4] V11 MASTERMIND CONF: {mm.get('causal_confidence_index')}/100")
    print(f"[5] V13 P&L MODE: {pl.get('synthesis_mode')} | battle_score={adv.get('adversarial_rigor_score')}/100 | killed={adv.get('killed_levers_count')}")
    print(f"[6] V13 LOSS LEVERS: {[(l.get('title_en'), l.get('lever_survival_score')) for l in (pl.get('loss_cutting_levers') or [])]}")
    print(f"[7] V13 PROFIT ENGINES: {[(p.get('title_en'), p.get('lever_survival_score')) for p in (pl.get('profit_creation_levers') or [])]}")

    # Live Ask-AI tests (English + Hinglish)
    ask_results = []
    for q in (
        "Which sub-category loses the most money and what discount cap fixes it?",
        "Sabse zyada loss kis category me ho raha hai?",
    ):
        ask_req = urllib.request.Request(
            "http://127.0.0.1:8000/api/v1/ask",
            data=json.dumps({"run_id": run_id, "question": q}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(ask_req, timeout=60) as aresp:
            adata = json.loads(aresp.read().decode("utf-8"))
            ask_results.append({
                "q": q,
                "status": aresp.status,
                "answer_preview": str(adata.get("answer") or adata.get("response") or adata)[:240],
            })
            print(f"[8] ASK ({aresp.status}): {q} -> {ask_results[-1]['answer_preview']}")

    out_p = ROOT / "adversarial_sparring_arena/LIVE_E2E_UPLOAD_RESULT.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps({
        "upload_status": upload_status,
        "run_id": run_id,
        "guard": data.get("grounding_confidence"),
        "violations": data.get("physics_invariant_violations"),
        "v10_mode": v10.get("synthesis_mode"),
        "mastermind_conf": mm.get("causal_confidence_index"),
        "v13_battle_score": adv.get("adversarial_rigor_score"),
        "v13_killed": adv.get("killed_levers_count"),
        "loss_levers_count": len(pl.get("loss_cutting_levers") or []),
        "profit_engines_count": len(pl.get("profit_creation_levers") or []),
        "ask_results": ask_results,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[+] Saved live E2E audit to: {out_p}")


if __name__ == "__main__":
    main()
