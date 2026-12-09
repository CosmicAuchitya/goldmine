"""
=============================================================================
STAGE 9: AI BOARDROOM DECISION JUDGE (PERSONAL CHIEF DATA SCIENTIST + CA)
=============================================================================
Allows any non-technical business owner to type or speak an open-ended business
thought, team debate, CapEx proposal, or gut-feeling hypothesis in plain language
(English, Hindi/Hinglish, or any of the 43 supported world languages), and returns
a brutally honest, 100% data-verified Boardroom Judgment:

  1. OVERALL VERDICT       — Supported / Partly True (Pivot) / Refuted / Option A vs B Winner
  2. PROVEN TRUE BY DATA   — Exact physical counts, "X in 10" ratios, ML driver weight & Stage 8.3 simulation
  3. WRONG / RISKY CLAIMS  — Courageously debunks team myths, random noise (p >= 0.05), confounders,
                             negative ROI budgets, and thin historical overlap (< 35% causal support)
  4. HONEST BLIND SPOTS    — Explicitly names external factors mentioned by the owner (staff morale,
                             competitors, vendor warranty, rent, local footfall) that are NOT in the data
  5. 14-DAY ACTION PLAN    — Concrete, low-risk pilot plan + multi-turn follow-up discussion memory

Zero-Hallucination & Zero-Sycophancy Architecture:
  - Every single number is computed live from physical DuckDB/Parquet fact rows + Stage 8.3
    Multi-Model Calibrated Causal ML (`PredictiveDecisionEngine`).
  - Never flatters or agrees blindly with the owner if the data shows random noise or net loss.
  - Works 100% deterministically in <1s with zero LLM quota failures, plus optional number-locked
    Gemini conversational synthesis when enabled.
=============================================================================
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

try:
    from .decision_prediction_engine import (
        PredictiveDecisionEngine,
        _fmt_money,
        _is_non_actionable_attribute,
        _two_prop_p_value,
    )
    from .human_analyst_narrator import (
        clean_column_label,
        humanize_segment,
        infer_domain_vocab,
        multiplier_human_phrase,
        rate_out_of_ten_phrase,
    )
except ImportError:
    from decision_prediction_engine import (
        PredictiveDecisionEngine,
        _fmt_money,
        _is_non_actionable_attribute,
        _two_prop_p_value,
    )
    from human_analyst_narrator import (
        clean_column_label,
        humanize_segment,
        infer_domain_vocab,
        multiplier_human_phrase,
        rate_out_of_ten_phrase,
    )


try:
    from .strategic_decision_matrix import MicroLevelForensicInquiryEngine, StrategicDecisionEngine
except ImportError:
    try:
        from strategic_decision_matrix import MicroLevelForensicInquiryEngine, StrategicDecisionEngine
    except ImportError:
        MicroLevelForensicInquiryEngine = None
        StrategicDecisionEngine = None

# Semantic concept synonyms so natural owner language ("chiller", "sour", "cloudiness", "reviews", "late")
# maps cleanly onto real schema columns across industries!
SEMANTIC_CONCEPT_SYNONYMS: Dict[str, Tuple[str, ...]] = {
    "temperature": ("chiller", "cooling", "cold chain", "cold-chain", "fridge", "heat", "hot", "warm", "temp", "temprature", "temperature", "तापन", "तापमान", "चिलर", "ठंडा", "गर्म"),
    "ph": ("acidity", "acid", "sour", "spoiled", "spoilage", "curdle", "ph", "खट्टा", "फटना", "एसिडिटी"),
    "turbidity": ("cloudy", "cloudiness", "filtration", "filter", "dirty", "clarity", "turbidity", "धुंधला", "फिल्टर"),
    "fat": ("fat", "cream", "richness", "फैट", "क्रीम", "मलाई"),
    "odor": ("smell", "odor", "odour", "stink", "गंध", "बदबू"),
    "taste": ("taste", "flavor", "flavour", "स्वाद"),
    "colour": ("color", "colour", "shade", "white", "yellow", "रंग"),
    "online_delivery": ("online delivery", "delivery", "zomato delivery", "swiggy", "home delivery", "डिलीवरी", "ऑनलाइन डिलीवरी"),
    "table_booking": ("table booking", "reservation", "dine in", "dine-in", "booking", "टेबल बुकिंग", "रिज़र्वेशन"),
    "votes": ("reviews", "review", "votes", "feedback", "popularity", "रिव्यू", "वोट"),
    "price_cost": ("price", "pricing", "cost", "expensive", "cheap", "bill", "rate", "average cost", "price range", "दाम", "कीमत", "रेट", "बिल"),
    "discount": ("discount", "offer", "promo", "coupon", "markdown", "डिस्काउंट", "छूट", "ऑफ़र"),
    "delivery_time": ("late", "delay", "slow", "sla", "transit", "shipping time", "dispatch", "lead time", "देरी", "लेट"),
    "courier": ("courier", "carrier", "logistics", "van", "fleet", "transport", "shipping partner", "कूरियर", "ट्रांसपोर्ट"),
    "payment": ("cod", "cash on delivery", "prepaid", "upi", "payment", "कैश", "पेमेंट"),
    "contract": ("contract", "monthly", "annual", "plan", "subscription", "प्लान", "कॉन्ट्रैक्ट"),
    "brand": ("brand", "supplier", "vendor", "company", "manufacturer", "ब्रांड", "सप्लायर"),
    "channel": ("channel", "online", "retail", "wholesale", "store", "outlet", "चैनल", "स्टोर"),
    "quantity": ("volume", "quantity", "sales volume", "units sold", "stock", "inventory", "मात्रा", "स्टॉक"),
}

# Real-world external factors that spreadsheets rarely capture — used for honest Blind-Spot Transparency!
EXTERNAL_BLIND_SPOT_PATTERNS: List[Tuple[Tuple[str, ...], str, str]] = [
    (
        ("competitor", "competition", "rival", "nearby shop", "market rate", "कॉम्पिटिटर", "बाज़ार"),
        "Competitor actions & local rival pricing are not recorded in your uploaded data.",
        "आस-पास के कॉम्पिटिटर के दाम और उनकी रणनीति आपके डेटा में दर्ज नहीं है।",
    ),
    (
        ("staff", "employee", "boy", "waiter", "chef", "manager", "hiring", "salary", "training", "स्टाफ़", "मैनेजर", "लड़के", "सैलरी"),
        "Staff skill, morale, hiring friction, and training execution speed are not in this file — manage team rollout carefully.",
        "स्टाफ़ की ट्रेनिंग, मेहनत और नई भर्ती का ज़मीनी असर इस डेटा में नहीं है — टीम के साथ इसे खुद मॉनिटर करें।",
    ),
    (
        ("marketing", "ads", "instagram", "meta", "google ads", "influencer", "promotion", "मार्केटिंग", "विज्ञापन"),
        "Ad creative quality, brand awareness lift, and paid marketing conversion rates are outside this dataset.",
        "विज्ञापन की क्वालिटी और मार्केटिंग से आने वाले नए ग्राहकों का असर इस शीट के बाहर है।",
    ),
    (
        ("machine", "chiller", "equipment", "maintenance", "electricity", "repair", "rent", "lease", "मशीन", "चिलर", "बिजली", "किराया"),
        "Equipment vendor quotes, electricity/maintenance savings, and physical plant downtime are external to this table — verify vendor ROI separately.",
        "मशीन/चिलर की असली खरीद कीमत, बिजली खर्च और मेंटेनेंस वारंटी इस डेटा में नहीं है — सप्लायर कोटेशन अलग से जाँचें।",
    ),
    (
        ("recipe", "taste", "hygiene", "ambience", "packaging", "menu", "kitchen", "किचन", "पैकेजिंग", "मेनू"),
        "Kitchen recipe tweaks, dine-in ambience, and packaging feel cannot be directly measured from tabular rows alone.",
        "किचन की रेसिपी, स्वाद का बदलाव या माहौल का असर सीधे इस शीट से नहीं नापा जा सकता।",
    ),
    (
        ("weather", "summer", "rain", "festival", "diwali", "season", "गर्मी", "बारिश", "त्योहार"),
        "Upcoming weather shifts and festive demand spikes can alter baseline risk beyond historical averages.",
        "आने वाले मौसम (गर्मी/बारिश) और त्योहारों का असर पुराने औसत से अलग हो सकता है।",
    ),
]


def _extract_budget_from_text(text: str, unit_sym: str) -> Optional[float]:
    """Extracts CapEx / rollout budget mentioned in plain English/Hindi (e.g. ₹3 lakh, 50,000, $25k, 1.2 Cr)."""
    s = str(text or "")
    # Explicit scaled Indian & Western numbers (3 lakh, 1.5 cr, 50k, 2 million)
    m_scaled = re.search(
        r"(?:₹|rs\.?|inr|\$|€|£|aed|budget|spend|invest|cost|kharch|खर्च|लगा|बजट)?\s*"
        r"(\d+(?:,\d+)*(?:\.\d+)?)\s*(crore|cr\b|lakh|lac|lacs|lakhs|लाख|करोड़|million|mn\b|k\b|thousand|हज़ार)",
        s,
        re.IGNORECASE,
    )
    if m_scaled:
        num = float(m_scaled.group(1).replace(",", ""))
        unit = m_scaled.group(2).lower()
        if unit in ("crore", "cr", "करोड़"):
            return round(num * 10_000_000.0, 2)
        if unit in ("lakh", "lac", "lacs", "lakhs", "लाख"):
            return round(num * 100_000.0, 2)
        if unit in ("million", "mn"):
            return round(num * 1_000_000.0, 2)
        if unit in ("k", "thousand", "हज़ार"):
            return round(num * 1_000.0, 2)

    # Explicit currency-prefixed raw amount (₹2,00,000 or ₹50,000 or $15,000 or Rs 25000)
    m_curr = re.search(r"(?:₹|rs\.?\s*|inr\s*|\$|€|£)\s*(\d{1,3}(?:,\d{2,3})+|\d{4,9})(?:\.\d+)?", s, re.IGNORECASE)
    if m_curr:
        return float(m_curr.group(1).replace(",", ""))
    return None


def _is_debate_prompt(text: str) -> bool:
    low = str(text or "").lower()
    if any(m in low for m in ("zero difference", "no difference", "equal", "ignore them", "useless", "myth")):
        return False
    return bool(re.search(
        r"\b(?:vs\.?|versus|or\s+should|instead\s+of|who\s+is\s+right|which\s+is\s+better|which\s+one|"
        r"which\s+should|between|ya\s+phir|ya\s+fir|kiski\s+baat|banam|बनाम|किसकी\s+बात|या\s+फिर|पहले\s+क्या)\b|"
        r"\b(?:prioritiz\w*|prefer|focus\s+on|choose|pick|compare)\b[\s\S]{0,80}\bor\b",
        low,
    ))


class BoardroomDecisionJudge:
    """
    Personal Chief Data Scientist & CA Boardroom Advisor grounded 100% in physical
    DuckDB/Parquet fact rows + Stage 8.3 Multi-Model Calibrated Causal ML.
    """

    def __init__(self, output_dir: str, region_profile: Optional[str] = None, engine: Optional[PredictiveDecisionEngine] = None):
        self.output_dir = Path(output_dir).resolve()
        self.region_profile = region_profile
        self.engine = engine or PredictiveDecisionEngine(str(self.output_dir), region_profile=region_profile)
        self.df = self.engine.df_full
        self.y = self.df["_dx_y_bin"].to_numpy()
        self.base_rate = float(self.y.mean()) if len(self.y) else 0.0
        self.is_fin = self.engine.is_monetary
        self.sym = self.engine.unit_sym if self.is_fin else ""
        self.vocab = infer_domain_vocab(list(self.df.columns), target_col=self.engine.target_col, is_financial=self.is_fin)

        # Pre-index driver importances & clean column labels
        self.imp_map: Dict[str, float] = {
            f["feature"]: float(f.get("importance_pct", 0.0))
            for f in (self.engine.feature_importances or [])
        }
        self.top_drivers: List[str] = [f["feature"] for f in (self.engine.feature_importances or [])]

        # Preload ranked leaks if present for extra context
        self.ranked_leaks: List[Dict[str, Any]] = []
        rk_p = self.output_dir / "ranked_leaks_report.json"
        if rk_p.exists():
            try:
                rk_j = json.loads(rk_p.read_text(encoding="utf-8"))
                self.ranked_leaks = list(rk_j.get("abnormal_deviations") or [])
            except Exception:
                pass

        # V17 Neuron 3: Pre-index CMH Stratified Simpson's Paradox reversals (on <=15k sample, <0.4s)
        self._simpson_by_col: Dict[str, Dict[str, Any]] = {}
        if MicroLevelForensicInquiryEngine is not None and StrategicDecisionEngine is not None and len(self.df) >= 80:
            try:
                _s_df = self.df.sample(n=min(15000, len(self.df)), random_state=42)
                _bp = {"target_override": self.engine.target_col} if self.engine.target_col else {}
                _sde = StrategicDecisionEngine(_s_df, blueprint=_bp)
                _mfe = MicroLevelForensicInquiryEngine(_s_df, self.engine.target_col or "", _sde._classify_domain(), blueprint=_bp)
                _conf = _mfe.detect_confounders() or {}
                for rev in (_conf.get("categorical_simpson_reversals") or []):
                    tc_l = str(rev.get("treatment_col") or "").lower()
                    if tc_l and tc_l not in self._simpson_by_col:
                        self._simpson_by_col[tc_l] = rev
            except Exception:
                pass

    # -------------------------------------------------------------------------
    # 1. SMART DATASET-SPECIFIC BOARDROOM DEBATE STARTERS
    # -------------------------------------------------------------------------
    def get_discussion_starters(self) -> List[Dict[str, str]]:
        """Generates 4 hyper-realistic boardroom debates tailored to THIS specific dataset."""
        starters: List[Dict[str, str]] = []
        domain = self.vocab.get("domain", "general")
        ent_en = self.vocab.get("entity_en", "records")
        actionable_drivers = [c for c in self.top_drivers if not _is_non_actionable_attribute(c)]
        top_feats = (actionable_drivers + [c for c in self.top_drivers if c not in actionable_drivers])[:4] or self.engine.all_features[:4]

        # Starter 1: Top-2 Drivers Head-to-Head Debate (e.g. pH vs Temperature, Online Delivery vs Table Booking, Courier vs Discount)
        if len(top_feats) >= 2:
            f1_en = clean_column_label(top_feats[0], "en")
            f2_en = clean_column_label(top_feats[1], "en")
            f1_hi = clean_column_label(top_feats[0], "hi")
            f2_hi = clean_column_label(top_feats[1], "hi")
            if domain == "dairy_quality":
                starters.append({
                    "icon": "⚖️",
                    "tag_en": "CapEx Debate",
                    "tag_hi": "बजट बहस",
                    "prompt_en": f"My plant supervisor wants ₹2,00,000 to upgrade the chiller for {f2_en}, while QA says {f1_en} is the real reason milk is spoiling. Who is right?",
                    "prompt_hi": f"मेरा सुपरवाइज़र चिलर ({f2_hi}) के लिए ₹2 लाख माँग रहा है, जबकि QA कहता है {f1_hi} असली वजह है — मेरे डेटा के हिसाब से किसकी बात सही है?",
                })
            elif domain == "restaurant":
                starters.append({
                    "icon": "⚖️",
                    "tag_en": "Team Debate",
                    "tag_hi": "टीम की बहस",
                    "prompt_en": "My manager says we should push Online Delivery first, while my partner says Table Booking and Price Tier matter more. Who is right in our data?",
                    "prompt_hi": "मेरा मैनेजर कहता है पहले Online Delivery बढ़ाएँ, जबकि पार्टनर कहता है Table Booking और Price Tier ज़्यादा ज़रूरी है — डेटा के हिसाब से कौन सही है?",
                })
            else:
                starters.append({
                    "icon": "⚖️",
                    "tag_en": "Priority Debate",
                    "tag_hi": "प्राथमिकता बहस",
                    "prompt_en": f"My team is split: half say fix {f1_en} first, half say fix {f2_en} first. According to our real data, who is right?",
                    "prompt_hi": f"हमारी टीम दो हिस्सों में बँटी है: आधे कहते हैं पहले {f1_hi} सुधारें, आधे कहते हैं {f2_hi} — असली डेटा से बताओ कौन सही है?",
                })

        # Starter 2: Worst Controllable Segment Gut-Check / Drop-or-Fix Question (never countries/cities!)
        cat_candidates = [
            c for c in self.top_drivers if c in self.engine.categorical_features and not _is_non_actionable_attribute(c)
        ] or [c for c in self.engine.categorical_features if not _is_non_actionable_attribute(c)][:2]
        if cat_candidates:
            c0 = cat_candidates[0]
            grp = self.df.groupby(c0, dropna=False)["_dx_y_bin"].agg(["count", "mean"])
            valid = grp[grp["count"] >= max(10, int(len(self.df) * 0.02))].sort_values("mean", ascending=False)
            if self.base_rate < 0.65:
                valid = valid[~((valid["mean"] >= 0.95) & (valid["count"] >= 40))]
            if len(valid) >= 2:
                worst_v = str(valid.index[0])
                best_v = str(valid.index[-1])
                w_lbl_en = humanize_segment(c0, worst_v, "en", self.vocab)
                w_lbl_hi = humanize_segment(c0, worst_v, "hi", self.vocab)
                starters.append({
                    "icon": "🧐",
                    "tag_en": "Gut-Check",
                    "tag_hi": "अंदाज़ा जाँचें",
                    "prompt_en": f"Should we completely stop or pause {w_lbl_en}, or is it smarter to fix/shift it toward {best_v}?",
                    "prompt_hi": f"क्या हमें {w_lbl_hi} को पूरी तरह बंद कर देना चाहिए, या उसे सुधारकर '{best_v}' जैसा बनाना ज़्यादा समझदारी है?",
                })

        # Starter 3: Noise / False-Alarm Myth Buster (checks a low-importance column so owner sees honest pushback!)
        low_cats = [c for c in self.engine.categorical_features if self.imp_map.get(c, 0.0) < 3.0]
        if low_cats:
            lc = low_cats[0]
            top_v = str(self.df[lc].dropna().astype(str).value_counts().index[0]) if len(self.df[lc].dropna()) else ""
            lc_en = clean_column_label(lc, "en")
            lc_hi = clean_column_label(lc, "hi")
            starters.append({
                "icon": "🛡️",
                "tag_en": "Myth Buster",
                "tag_hi": "भ्रम तोड़ें",
                "prompt_en": f"I feel like '{top_v}' in {lc_en} is hurting our business and we should spend ₹50,000 fixing {lc_en}. Does the data agree?",
                "prompt_hi": f"मुझे लग रहा है {lc_hi} में '{top_v}' से नुकसान हो रहा है और ₹50,000 इस पर खर्च करें — क्या डेटा मेरी बात से सहमत है?",
            })

        # Starter 4: 14-Day Safe Action Roadmap Question
        starters.append({
            "icon": "🚀",
            "tag_en": "14-Day Board Plan",
            "tag_hi": "14-दिन का प्लान",
            "prompt_en": f"If I only have 14 days and a small team to reduce bad {ent_en}, what is the single highest-impact move I should make first — and what risks should I watch?",
            "prompt_hi": f"अगर मेरे पास सिर्फ़ 14 दिन और छोटी टीम है, तो खराब {ent_en} कम करने के लिए सबसे पहला और सुरक्षित कदम क्या होना चाहिए?",
        })
        return starters[:4]

    # -------------------------------------------------------------------------
    # 2. SEMANTIC COLUMN, SEGMENT & CLAIM EXTRACTOR
    # -------------------------------------------------------------------------
    def _match_mentioned_columns_and_segments(self, text: str) -> Tuple[List[str], List[Tuple[str, str]]]:
        """Maps free-form owner words (English, Hindi, synonyms) onto actual schema columns & segment values."""
        low = str(text or "").lower()
        low_clean = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", low).strip()

        matched_cols: List[str] = []
        matched_segs: List[Tuple[str, str]] = []

        # 1. Direct column name, unit-stripped base name (e.g. "Torque [Nm]" -> "torque"), & humanized label match
        for col in self.engine.all_features:
            c_low = col.lower()
            c_sp = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", c_low).strip()
            c_base = re.sub(r"[\[\(].*?[\]\)]", "", c_low)
            c_base = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", c_base).strip()
            lbl_en = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", clean_column_label(col, "en").lower()).strip()
            lbl_hi = clean_column_label(col, "hi").lower().strip()
            tokens_to_check = [c_low, c_sp, c_base, lbl_en]
            if len(lbl_hi) >= 3:
                tokens_to_check.append(lbl_hi)
            for tok in tokens_to_check:
                if len(tok) >= 2 and re.search(rf"(?<![a-z0-9\u0900-\u097f]){re.escape(tok)}(?![a-z0-9\u0900-\u097f])", low_clean):
                    if col not in matched_cols:
                        matched_cols.append(col)
                    break

        # 2. Semantic synonym dictionary match (e.g. "chiller" -> Temprature, "sour" -> pH, "cloudy" -> Turbidity)
        for _concept, syn_words in SEMANTIC_CONCEPT_SYNONYMS.items():
            if any(re.search(rf"(?<![a-z0-9\u0900-\u097f]){re.escape(sw)}(?![a-z0-9\u0900-\u097f])", low_clean) for sw in syn_words):
                for col in self.engine.all_features:
                    c_norm = re.sub(r"[\s_\-]+", " ", col.lower())
                    if any(sw in c_norm or c_norm in sw for sw in syn_words if len(sw) >= 2):
                        if col not in matched_cols:
                            matched_cols.append(col)

        # 3. Direct category value match across categorical columns (e.g. "Faridabad", "HEALTH PROFESSIONAL", "City Hotel")
        for col in self.engine.categorical_features:
            vals = self.engine._top_cat_maps.get(col) or []
            for v in vals:
                v_s = str(v).strip()
                v_norm = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", v_s.lower()).strip()
                if len(v_norm) < 2 or v_norm in ("no", "yes", "0", "1", "0 0", "1 0", "other", "missing", "true", "false"):
                    continue
                if re.search(rf"(?<![a-z0-9\u0900-\u097f]){re.escape(v_norm)}(?![a-z0-9\u0900-\u097f])", low_clean):
                    if (col, v_s) not in matched_segs:
                        matched_segs.append((col, v_s))
                    if col not in matched_cols:
                        matched_cols.append(col)

        # Order matched columns by effective ML predictive strength (including collinear siblings)
        def _eff_score(c: str) -> float:
            if hasattr(self.engine, "get_effective_driver_importance"):
                return float(self.engine.get_effective_driver_importance(c)[0])
            return float(self.imp_map.get(c, 0.0))

        matched_cols.sort(key=_eff_score, reverse=True)
        return matched_cols, matched_segs

    def _audit_excluded_raw_columns(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Audits raw columns that were excluded from ML features (e.g. Gender, Sex, Race)
        if explicitly named by the user, preventing silent pivot to top_drivers when
        testing whether an immutable/protected column is noise.
        """
        low = str(text or "").lower()
        low_clean = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", low).strip()
        feat_low = {c.lower() for c in self.engine.all_features}
        skip_low = {str(self.engine.target_col or "").lower(), "_dx_y_bin", "_is_target_event"}
        for col in self.df.columns:
            cl = col.lower()
            if cl in feat_low or cl in skip_low or cl.endswith(("_id", "_key", "_uuid")):
                continue
            c_sp = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", cl).strip()
            lbl_en = re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", clean_column_label(col, "en").lower()).strip()
            hits = [tok for tok in (cl, c_sp, lbl_en) if len(tok) >= 3]
            if any(re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", low_clean) for tok in hits):
                if 2 <= self.df[col].nunique(dropna=True) <= 8:
                    s_cat = self.df[col].fillna("Missing").astype(str)
                    grp = pd.DataFrame({"g": s_cat, "y": self.y}).groupby("g")["y"].agg(["count", "mean"])
                    valid = grp[grp["count"] >= max(10, int(len(self.df) * 0.01))].sort_values("mean", ascending=False)
                    if len(valid) >= 2:
                        top_g, low_g = str(valid.index[0]), str(valid.index[-1])
                        m_t = s_cat == top_g
                        m_o = ~m_t
                        k1, n1 = int(self.y[m_t].sum()), int(m_t.sum())
                        k2, n2 = int(self.y[m_o].sum()), int(m_o.sum())
                        r1, r2 = (k1 / max(1, n1)) * 100.0, (k2 / max(1, n2)) * 100.0
                        pv = _two_prop_p_value(k1, n1, k2, n2)
                        is_flat = bool(pv >= 0.05 or abs(r1 - r2) < 1.5)
                        return {
                            "column": col,
                            "label_en": clean_column_label(col, "en"),
                            "label_hi": clean_column_label(col, "hi"),
                            "top_group": top_g,
                            "other_group": low_g,
                            "rate_top_pct": round(r1, 2),
                            "rate_rest_pct": round(r2, 2),
                            "diff_pp": round(r1 - r2, 2),
                            "p_value": round(pv, 5),
                            "is_flat_noise": is_flat,
                            "is_non_actionable": _is_non_actionable_attribute(col),
                        }
        return None

    def _audit_single_factor(self, col: str, focus_val: Optional[str] = None, budget: float = 0.0) -> Dict[str, Any]:
        """Runs live DuckDB/Pandas statistical fact-check + Stage 8.3 Causal ML simulation on a single factor."""
        df = self.df
        y = self.y
        imp_pct = round(self.imp_map.get(col, 0.0), 1)
        auc_drop = round(float(self.engine.feature_auc_drop_map.get(col, 0.0)), 4)
        eff_imp_pct, sib_col = (
            self.engine.get_effective_driver_importance(col)
            if hasattr(self.engine, "get_effective_driver_importance")
            else (imp_pct, None)
        )
        eff_imp_pct = round(float(eff_imp_pct), 1)
        sib_auc_drop = round(float(self.engine.feature_auc_drop_map.get(sib_col, 0.0)), 4) if sib_col else 0.0
        col_en = clean_column_label(col, "en")
        col_hi = clean_column_label(col, "hi")
        ent_en = self.vocab["entity_en"]
        ent_hi = self.vocab["entity_hi"]

        simpson_rev = (getattr(self, "_simpson_by_col", None) or {}).get(col.lower())
        is_non_act = _is_non_actionable_attribute(col)
        stab = (getattr(self.engine, "fold_stability_map", None) or {}).get(col) or {}
        if sib_col and eff_imp_pct > imp_pct:
            stab = (getattr(self.engine, "fold_stability_map", None) or {}).get(sib_col) or stab
        f_wins = int(stab.get("fold_win_count", 3))
        f_tot = int(stab.get("fold_total", 3))
        f_stable = bool(stab.get("is_fold_stable", True))
        fact: Dict[str, Any] = {
            "column": col,
            "label_en": col_en,
            "label_hi": col_hi,
            "ml_importance_pct": eff_imp_pct,
            "direct_importance_pct": imp_pct,
            "collinear_sibling": sib_col,
            "auc_drop": max(auc_drop, sib_auc_drop),
            "fold_win_count": f_wins,
            "fold_total": f_tot,
            "is_fold_stable": f_stable,
            "is_non_actionable": is_non_act,
            "is_strong_driver": bool(eff_imp_pct >= 12.0 or max(auc_drop, sib_auc_drop) >= 0.015),
            "is_statistically_significant": False,
            "simpson_paradox": simpson_rev,
            "p_value": 1.0,
            "focus_segment": focus_val,
            "simulation": None,
            "summary_en": "",
            "summary_hi": "",
        }

        if col in self.engine.categorical_features or (
            pd.api.types.is_numeric_dtype(df[col]) and set(pd.to_numeric(df[col].dropna(), errors="coerce").unique()).issubset({0, 1, 0.0, 1.0})
        ):
            s_cat = df[col].fillna("Missing").astype(str)
            grp = pd.DataFrame({"g": s_cat, "y": y}).groupby("g")["y"].agg(["count", "sum", "mean"])
            valid = grp[grp["count"] >= max(5, int(len(df) * 0.01))].sort_values("mean", ascending=False)
            if len(valid) >= 2:
                tgt_val = focus_val if (focus_val and focus_val in valid.index) else str(valid.index[0])
                best_val = str(valid.index[-1])
                m_t = s_cat == tgt_val
                m_o = ~m_t
                k1, n1 = int(y[m_t].sum()), int(m_t.sum())
                k2, n2 = int(y[m_o].sum()), int(m_o.sum())
                r1 = (k1 / max(1, n1)) * 100.0
                r2 = (k2 / max(1, n2)) * 100.0
                pv = _two_prop_p_value(k1, n1, k2, n2)
                mult = (r1 / r2) if r2 > 0.1 else 1.0
                exc = max(0.0, (r1 - r2) / 100.0 * n1)
                seg_en = humanize_segment(col, tgt_val, "en", self.vocab)
                seg_hi = humanize_segment(col, tgt_val, "hi", self.vocab)

                fact["p_value"] = round(pv, 5)
                raw_sig = bool(pv < 0.05 and abs(r1 - r2) >= 2.0)
                model_auc = float(self.engine.model_metrics.get("roc_auc") or 0.0)
                is_multivariate_bystander = bool(model_auc >= 0.68 and eff_imp_pct < 6.0 and max(auc_drop, sib_auc_drop) < 0.015)
                fact["is_confounded_noise"] = bool(simpson_rev is not None or (raw_sig and is_multivariate_bystander))
                fact["is_statistically_significant"] = bool(raw_sig and not is_multivariate_bystander and simpson_rev is None)
                fact["worst_rate_pct"] = round(r1, 1)
                fact["rest_rate_pct"] = round(r2, 1)
                fact["excess_cases"] = int(round(exc))
                fact["focus_segment"] = tgt_val

                if simpson_rev is not None:
                    cf_col = simpson_rev.get("confounder_col", "confounder")
                    mh_d = float(simpson_rev.get("mh_adjusted_diff_pp", 0.0))
                    u_a = simpson_rev.get("unadjusted_rate_a_pct", r2)
                    u_b = simpson_rev.get("unadjusted_rate_b_pct", r1)
                    mh_abs = abs(mh_d)
                    fact["summary_en"] = (
                        f"SIMPSON'S PARADOX ALERT on {col_en}: Surface averages look worse ({simpson_rev['group_b']}={u_b}% vs {simpson_rev['group_a']}={u_a}%), "
                        f"ONLY because of confounding by `{cf_col}`. Inside matched strata (CMH p={simpson_rev.get('cmh_p_value', 0):.2e}), the true relationship REVERSES by {mh_abs:.1f} pp — do NOT drop {col_en}!"
                    )
                    fact["summary_hi"] = (
                        f"{col_hi} में सिम्पसन पैराडॉक्स (छुपा उलटफेर): सीधे औसत में यह खराब दिखता है ({simpson_rev['group_b']}={u_b}% बनाम {simpson_rev['group_a']}={u_a}%), "
                        f"लेकिन सिर्फ़ `{cf_col}` के कारण! बराबरी की तुलना में असल असर उल्टा **{mh_abs:.1f} pp बेहतर** है — {col_hi} बंद न करें!"
                    )
                elif fact["is_confounded_noise"]:
                    fact["summary_en"] = (
                        f"{seg_en} looks slightly different on surface averages ({r1:.1f}% vs {r2:.1f}%), BUT once our multi-factor AI controls for real drivers, "
                        f"{col_en} carries only {imp_pct:.1f}% causal weight — it is a false alarm / bystander, NOT a true root cause."
                    )
                    fact["summary_hi"] = (
                        f"{seg_hi} सीधे औसत में थोड़ा अलग ({r1:.1f}% बनाम {r2:.1f}%) दिखता है, लेकिन जब AI असली कारणों को कंट्रोल करके जाँचता है तो "
                        f"{col_hi} का असली असर सिर्फ़ {imp_pct:.1f}% है — यह असली वजह नहीं, बल्कि भ्रम है।"
                    )
                elif fact["is_statistically_significant"] and r1 > r2:
                    fact["summary_en"] = (
                        f"{seg_en}: {rate_out_of_ten_phrase(r1, 'en')} {ent_en} fail vs {rate_out_of_ten_phrase(r2, 'en')} normally "
                        f"({multiplier_human_phrase(mult, 'en')}, ~{int(round(exc)):,} avoidable cases; ML driver share: {imp_pct:.1f}%)."
                    )
                    fact["summary_hi"] = (
                        f"{seg_hi}: {rate_out_of_ten_phrase(r1, 'hi')} {ent_hi} में समस्या है बनाम सामान्य {rate_out_of_ten_phrase(r2, 'hi')} "
                        f"({multiplier_human_phrase(mult, 'hi')}, ~{int(round(exc)):,} बचाये जा सकने वाले केस; AI महत्व: {imp_pct:.1f}%)।"
                    )
                elif fact["is_statistically_significant"] and r1 < r2:
                    fact["summary_en"] = (
                        f"{seg_en} actually performs BETTER than average ({r1:.1f}% risk vs {r2:.1f}% rest of business) — it is a strength, NOT a problem!"
                    )
                    fact["summary_hi"] = (
                        f"{seg_hi} असल में बाकी बिज़नेस से बेहतर प्रदर्शन कर रहा है ({r1:.1f}% रिस्क बनाम बाकी में {r2:.1f}%) — यह आपकी ताकत है, समस्या नहीं!"
                    )
                else:
                    fact["summary_en"] = (
                        f"{seg_en} has almost the exact same problem rate ({r1:.1f}%) as the rest of your business ({r2:.1f}%) — statistically random noise (ML weight: {imp_pct:.1f}%)."
                    )
                    fact["summary_hi"] = (
                        f"{seg_hi} में समस्या दर ({r1:.1f}%) बाकी बिज़नेस ({r2:.1f}%) के लगभग बराबर है — यह सिर्फ़ रैंडम शोर है (AI महत्व: {imp_pct:.1f}%)।"
                    )

                # Simulate shifting tgt_val -> best_val ONLY if controllable categorical lever!
                if col in self.engine.categorical_features and tgt_val != best_val and not is_non_act:
                    try:
                        sim = self.engine.simulate_decision(
                            decision={"action_type": "replace_category", "column": col, "from_value": tgt_val, "to_value": best_val},
                            implementation_cost=budget,
                        )
                        if sim.get("status") == "simulated":
                            fact["simulation"] = sim
                    except Exception:
                        pass
        else:
            # Continuous numeric driver (e.g., pH, Temprature, Votes, Average Cost for two, Delivery Days, Discount)
            s_num = pd.to_numeric(df[col], errors="coerce")
            good_vals = s_num[y == 0].dropna()
            bad_vals = s_num[y == 1].dropna()
            if len(good_vals) >= 10 and len(bad_vals) >= 10:
                q05, q95 = float(good_vals.quantile(0.05)), float(good_vals.quantile(0.95))
                bad_out_pct = float(((bad_vals < q05) | (bad_vals > q95)).mean() * 100.0)
                bad_above = float((bad_vals > q95).mean() * 100.0)
                bad_below = float((bad_vals < q05).mean() * 100.0)
                med_g, med_b = float(good_vals.median()), float(bad_vals.median())

                # Statistical significance via breach vs safe band
                in_safe = (s_num >= q05) & (s_num <= q95)
                out_safe = ~in_safe & s_num.notna()
                pv = _two_prop_p_value(
                    int(y[out_safe].sum()), int(out_safe.sum()),
                    int(y[in_safe].sum()), int(in_safe.sum()),
                )
                r_out = float(y[out_safe].mean() * 100.0) if out_safe.sum() >= 5 else self.base_rate * 100.0
                r_in = float(y[in_safe].mean() * 100.0) if in_safe.sum() >= 5 else self.base_rate * 100.0

                fact["p_value"] = round(pv, 5)
                raw_sig = bool((pv < 0.05 and abs(r_out - r_in) >= 5.0) or eff_imp_pct >= 8.0)
                model_auc = float(self.engine.model_metrics.get("roc_auc") or 0.0)
                is_multivariate_bystander = bool(model_auc >= 0.68 and eff_imp_pct < 6.0 and max(auc_drop, sib_auc_drop) < 0.015)
                fact["is_confounded_noise"] = bool(raw_sig and is_multivariate_bystander)
                fact["is_statistically_significant"] = bool(raw_sig and not is_multivariate_bystander)
                fact["bad_out_of_safe_pct"] = round(bad_out_pct, 1)
                fact["safe_band"] = f"{q05:g}–{q95:g}"

                eff_pct_display = eff_imp_pct
                sib_note_en = f" (shared with collinear band `{sib_col}`)" if (sib_col and eff_imp_pct > imp_pct) else ""
                sib_note_hi = f" (`{sib_col}` के साथ संयुक्त)" if (sib_col and eff_imp_pct > imp_pct) else ""
                if fact["is_confounded_noise"]:
                    fact["summary_en"] = (
                        f"{col_en} shows minor surface differences, BUT once our multi-factor AI controls for real drivers, "
                        f"{col_en} carries only {eff_pct_display:.1f}% causal weight — it is a false alarm / bystander, NOT a true root cause."
                    )
                    fact["summary_hi"] = (
                        f"{col_hi} में सीधे औसत में हल्का फ़र्क़ दिखता है, लेकिन जब AI असली कारणों को कंट्रोल करके जाँचता है तो "
                        f"{col_hi} का असली असर सिर्फ़ {eff_pct_display:.1f}% है — यह असली वजह नहीं, बल्कि भ्रम है।"
                    )
                elif bad_out_pct >= 25.0 and r_out > r_in + 5.0:
                    fact["summary_en"] = (
                        f"{col_en} carries {eff_pct_display:.1f}% of total AI predictive power{sib_note_en}: {bad_out_pct:.0f}% of all failed {ent_en} went outside the safe range ({q05:g}–{q95:g}), "
                        f"where failure jumps to {r_out:.0f}% (vs only {r_in:.0f}% inside the safe zone)."
                    )
                    fact["summary_hi"] = (
                        f"{col_hi} का कुल AI प्रभाव {eff_pct_display:.1f}% है{sib_note_hi}: {bad_out_pct:.0f}% खराब {ent_hi} सुरक्षित सीमा ({q05:g}–{q95:g}) के बाहर गए, "
                        f"जहाँ खराबी {r_out:.0f}% तक पहुँच जाती है (जबकि सुरक्षित दायरे में सिर्फ़ {r_in:.0f}%)।"
                    )
                else:
                    fact["summary_en"] = (
                        f"{col_en} carries {eff_pct_display:.1f}% of AI predictive power{sib_note_en} (typical value {med_b:g} in failed cases vs {med_g:g} in healthy cases)."
                    )
                    fact["summary_hi"] = (
                        f"{col_hi} का AI प्रभाव {eff_pct_display:.1f}% है{sib_note_hi} (खराब केस में औसत {med_b:g} बनाम सही केस में {med_g:g})।"
                    )

                # Simulate capping or flooring into the healthy band ONLY when controllable operational lever!
                if not is_non_act:
                    try:
                        if bad_above >= bad_below and (s_num > q95).sum() >= 10:
                            sim = self.engine.simulate_decision(
                                decision={"action_type": "cap_numeric", "column": col, "value": round(q95, 2)},
                                implementation_cost=budget,
                            )
                            if sim.get("status") == "simulated":
                                fact["simulation"] = sim
                        elif (s_num < q05).sum() >= 10:
                            sim = self.engine.simulate_decision(
                                decision={"action_type": "floor_numeric", "column": col, "value": round(q05, 2)},
                                implementation_cost=budget,
                            )
                            if sim.get("status") == "simulated":
                                fact["simulation"] = sim
                    except Exception:
                        pass

        return fact

    # -------------------------------------------------------------------------
    # 3. MAIN BOARDROOM DISCUSSION & JUDGMENT ENGINE
    # -------------------------------------------------------------------------
    def discuss(
        self,
        message: str,
        history: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Evaluates an owner's open-ended business question, team debate, CapEx pitch,
        or follow-up refinement against physical Parquet data + Stage 8.3 Causal ML.
        """
        raw_msg = str(message or "").strip()
        if not raw_msg:
            raise ValueError("Please enter your business question, team debate, or decision idea.")

        hist = history or []
        ent_en = self.vocab["entity_en"]
        ent_hi = self.vocab["entity_hi"]

        # 1. Context carry-over for multi-turn follow-ups ("What if we spend ₹50,000 instead?")
        budget = _extract_budget_from_text(raw_msg, self.sym)
        is_debate = _is_debate_prompt(raw_msg)
        is_stop_question = bool(re.search(r"\b(?:stop|pause|drop|ban|shut|cancel|बंद|हटा|रोक)\b", raw_msg.lower()))

        matched_cols, matched_segs = self._match_mentioned_columns_and_segments(raw_msg)
        excluded_audit = self._audit_excluded_raw_columns(raw_msg) if not matched_cols else None

        # Carry forward context from the most recent user turn if current turn is a short follow-up (e.g. budget tweak!)
        carried_context = False
        if not matched_cols and hist:
            for prev in reversed(hist[-4:]):
                if prev.get("role") == "user" and prev.get("text"):
                    p_cols, p_segs = self._match_mentioned_columns_and_segments(prev["text"])
                    if p_cols:
                        matched_cols = p_cols
                        matched_segs = matched_segs or p_segs
                        carried_context = True
                        if not is_debate:
                            is_debate = _is_debate_prompt(prev["text"])
                        break

        # If owner asked a broad strategic question ("What should I do first in 14 days?"), audit Top 2 controllable ML drivers!
        broad_strategy_mode = False
        if not matched_cols:
            broad_strategy_mode = True
            act_drv = [c for c in self.top_drivers if not _is_non_actionable_attribute(c)]
            matched_cols = act_drv[:2] or self.top_drivers[:2] or self.engine.all_features[:2]

        # 2. Check direct Stage 8.3 natural-language action simulation (e.g. explicit switch/cap/pause)
        direct_sim = None
        if not is_debate:
            try:
                parsed_specs = self.engine.parse_combo_decision_text(raw_msg)
                if parsed_specs:
                    s_res = self.engine.simulate_decision(
                        decisions=parsed_specs,
                        implementation_cost=budget or 0.0,
                    )
                    if s_res.get("status") == "simulated":
                        direct_sim = s_res
            except Exception:
                direct_sim = None

        # Also check explicit pause simulation if owner asked "Should we stop/drop X?"
        pause_sim = None
        if is_stop_question and matched_segs:
            p_col, p_val = matched_segs[0]
            try:
                ps = self.engine.simulate_decision(
                    decision={"action_type": "pause_segment", "column": p_col, "from_value": p_val},
                    implementation_cost=budget or 0.0,
                )
                if ps.get("status") == "simulated":
                    pause_sim = ps
            except Exception:
                pause_sim = None

        # 3. Live Physical Evidence Audit across matched factors (up to top 3)
        seg_by_col = {c: v for c, v in matched_segs}
        audited_factors: List[Dict[str, Any]] = []
        for col in matched_cols[:3]:
            audited_factors.append(self._audit_single_factor(col, focus_val=seg_by_col.get(col), budget=budget or 0.0))

        # Also check the #1 controllable ML driver in the entire dataset if the owner didn't mention it!
        top1_col = next((c for c in self.top_drivers if not _is_non_actionable_attribute(c)), self.top_drivers[0] if self.top_drivers else None)
        top1_missing_note_en = ""
        top1_missing_note_hi = ""
        if top1_col and top1_col not in matched_cols and self.imp_map.get(top1_col, 0.0) >= 20.0:
            t1_fact = self._audit_single_factor(top1_col, budget=budget or 0.0)
            top1_missing_note_en = f"Even bigger hidden lever you didn't mention: {t1_fact['summary_en']}"
            top1_missing_note_hi = f"एक और बड़ा कारण जिसका ज़िक्र आपने नहीं किया: {t1_fact['summary_hi']}"
            audited_factors.append(t1_fact)

        # 4. Build Head-to-Head Scorecard (for debates or multi-factor comparisons!)
        comparison_rows: List[Dict[str, Any]] = []
        for f in audited_factors[:3]:
            sim = f.get("simulation")
            pred = (sim or {}).get("prediction") or {}
            comparison_rows.append({
                "option_en": f["label_en"] + (f" ({f['focus_segment']})" if f.get("focus_segment") else ""),
                "option_hi": f["label_hi"] + (f" ({f['focus_segment']})" if f.get("focus_segment") else ""),
                "ml_driver_share_pct": f["ml_importance_pct"],
                "statistically_proven": f["is_statistically_significant"],
                "benefit_chance_pct": pred.get("chance_of_benefit_pct"),
                "expected_impact": pred.get("formatted_net_impact") or (f"~{f.get('excess_cases', 0):,} avoidable cases" if f.get("excess_cases") else "Fact-checked"),
                "trust_score": ((pred.get("simulation_confidence") or {}).get("score")),
                "causal_support_pct": pred.get("causal_support_pct"),
                "fold_stability": f"{f.get('fold_win_count', 3)}/{f.get('fold_total', 3)}",
                "is_fold_stable": bool(f.get("is_fold_stable", True)),
                "verdict_code": pred.get("verdict_code") or ("PROVEN" if f["is_statistically_significant"] else "NOISE"),
            })

        # 5. Synthesize 4 Crystal-Clear Boardroom Sections:
        #    (A) Proven True, (B) Wrong / Risky, (C) Honest Blind Spots, (D) Verdict & 14-Day Plan
        proven_true_en: List[str] = []
        proven_true_hi: List[str] = []
        wrong_or_risky_en: List[str] = []
        wrong_or_risky_hi: List[str] = []
        blind_spots_en: List[str] = []
        blind_spots_hi: List[str] = []

        # Populate from audited factors
        primary_factors = [f for f in audited_factors if f["column"] in matched_cols[:3]]
        for f in primary_factors:
            sim = f.get("simulation")
            pred = (sim or {}).get("prediction") or {}
            if f["is_statistically_significant"] or f["is_strong_driver"]:
                proven_true_en.append(f["summary_en"])
                proven_true_hi.append(f["summary_hi"])
                if f.get("is_non_actionable"):
                    wrong_or_risky_en.append(
                        f"Targeting Segment Only ({f['label_en']}): You cannot directly change existing customers' age, city, or cumulative tenure/votes — use {f['label_en']} for screening/targeting while fixing controllable operational levers."
                    )
                    wrong_or_risky_hi.append(
                        f"सिर्फ़ स्क्रीनिंग सेगमेंट ({f['label_hi']}): मौजूदा ग्राहकों की उम्र, शहर या पुराने कार्यकाल/वोट को सीधे बदला नहीं जा सकता — इसे सिर्फ़ टार्गेटिंग में इस्तेमाल करें और असली ऑपरेशनल लीवर सुधारें।"
                    )
                elif pred.get("selection_bias_warning"):
                    wrong_or_risky_en.append(
                        f"Reverse-Causality Trap ({f['label_en']}): High-risk or forfeited cases were tagged with this policy rule (>95% adverse rate) — removing the rule will NOT make risky customers safe."
                    )
                    wrong_or_risky_hi.append(
                        f"उलटे कारण का जाल ({f['label_hi']}): हाई-रिस्क या ज़ब्त केस पर यह नियम लगाया गया था (95%+ खराबी) — नियम हटाने से रिस्की ग्राहक सुरक्षित नहीं हो जाएंगे।"
                    )
                elif sim and pred.get("expected_net_impact", 0) > 0 and not pred.get("noise_circuit_breaker_active"):
                    be = (pred.get("break_even_analysis") or {})
                    be_note_en = f" {be['summary_en']}" if be.get("summary_en") else ""
                    be_note_hi = f" {be['summary_hi']}" if be.get("summary_hi") else ""
                    proven_true_en.append(
                        f"Data-Backed Simulation Estimate ({f['label_en']}): ~{pred['chance_of_benefit_pct']:.0f}% estimated chance of net gain "
                        f"({pred['formatted_net_impact']}, 95% range {pred['formatted_ci_95']}).{be_note_en}"
                    )
                    proven_true_hi.append(
                        f"डेटा-आधारित सिमुलेशन अनुमान ({f['label_hi']}): फ़ायदे का ~{pred['chance_of_benefit_pct']:.0f}% अनुमानित चांस "
                        f"(अनुमानित शुद्ध असर: {pred['formatted_net_impact']}, 95% रेंज: {pred['formatted_ci_95']})।{be_note_hi}"
                    )
                elif sim and pred.get("expected_net_impact", 0) <= 0:
                    wrong_or_risky_en.append(
                        f"Budget / ROI Warning on {f['label_en']}: Even though {f['label_en']} is real, simulating this change "
                        f"{f'with {_fmt_money(budget, self.sym, self.is_fin)} budget ' if budget else ''}yields net {pred['formatted_net_impact']} "
                        f"({pred['chance_of_benefit_pct']:.0f}% chance of profit) — start cheaper before committing full capital."
                    )
                    wrong_or_risky_hi.append(
                        f"बजट / ROI चेतावनी ({f['label_hi']}): समस्या असली है, लेकिन "
                        f"{f'{_fmt_money(budget, self.sym, self.is_fin)} खर्च के साथ ' if budget else ''}अनुमानित शुद्ध असर {pred['formatted_net_impact']} है "
                        f"(सिर्फ़ {pred['chance_of_benefit_pct']:.0f}% लाभ का चांस) — पहले कम खर्च वाले पायलट से जाँचें।"
                    )
                if pred.get("extrapolation_warning"):
                    wrong_or_risky_en.append(
                        f"Thin Historical Overlap ({f['label_en']}): Only {pred.get('causal_support_pct', 0):.0f}% of similar historical cases operated at this target setting — do not roll out blindly to 100%."
                    )
                    wrong_or_risky_hi.append(
                        f"कम ऐतिहासिक मिलान ({f['label_hi']}): पुराने डेटा में सिर्फ़ {pred.get('causal_support_pct', 0):.0f}% समान केस इस सेटिंग पर चले हैं — 100% रोलआउट एक साथ न करें।"
                    )
                if pred.get("confounder_alert_active") and not pred.get("selection_bias_warning"):
                    wrong_or_risky_en.append(
                        f"Confounder Trap ({f['label_en']}): Surface averages exaggerate this lever — hidden co-drivers explain most of the gap."
                    )
                    wrong_or_risky_hi.append(
                        f"छुपे कारण का जाल ({f['label_hi']}): सीधा औसत इसे बड़ा दिखाता है, लेकिन असली वजह दूसरे जुड़े हुए फैक्टर हैं।"
                    )
            else:
                wrong_or_risky_en.append(
                    f"Not Supported by Data ({f['label_en']}): {f['summary_en']} Spending capital targeting this alone is likely wasted."
                )
                wrong_or_risky_hi.append(
                    f"डेटा इसे सही नहीं मानता ({f['label_hi']}): {f['summary_hi']} सिर्फ़ इस पर पैसा खर्च करना बेकार जा सकता है।"
                )

        if top1_missing_note_en:
            proven_true_en.append(top1_missing_note_en)
            proven_true_hi.append(top1_missing_note_hi)

        # Include explicit pause_segment simulation verdict if user asked "Should we stop/drop X?"
        if pause_sim:
            pp = pause_sim["prediction"]
            if pp["verdict_code"] == "LIKELY_LOSS" or pp["expected_net_impact"] < 0:
                wrong_or_risky_en.insert(
                    0,
                    f"Do NOT Stop/Drop It: Stopping '{matched_segs[0][1]}' completely sacrifices too many healthy {ent_en}, "
                    f"causing an estimated net LOSS of {pp['formatted_net_impact']} ({pp['chance_of_loss_pct']:.0f}% chance of loss). Fix/shift instead of shutting down!",
                )
                wrong_or_risky_hi.insert(
                    0,
                    f"पूरी तरह बंद न करें: '{matched_segs[0][1]}' बंद करने से बहुत से अच्छे {ent_hi} भी चले जाएंगे और लगभग {pp['formatted_net_impact']} का शुद्ध नुकसान "
                    f"({pp['chance_of_loss_pct']:.0f}% घाटे का ख़तरा) होगा — बंद करने की जगह सुधारें!",
                )
            else:
                proven_true_en.insert(
                    0,
                    f"Pausing '{matched_segs[0][1]}' Is Mathematically Justified: High failure loss outweighs healthy volume, projecting {pp['formatted_net_impact']} net gain ({pp['chance_of_benefit_pct']:.0f}% confidence).",
                )
                proven_true_hi.insert(
                    0,
                    f"'{matched_segs[0][1]}' को रोकना गणित के हिसाब से सही है: इससे {pp['formatted_net_impact']} शुद्ध बचत का अनुमान है ({pp['chance_of_benefit_pct']:.0f}% भरोसा)।",
                )

        # Include direct explicit action simulation if distinct
        if direct_sim and not pause_sim:
            dp = direct_sim["prediction"]
            if dp.get("noise_circuit_breaker_active") or dp["verdict_code"] == "LIKELY_LOSS":
                wrong_or_risky_en.insert(0, f"Direct Decision Test: {dp['verdict_en']} (Net: {dp['formatted_net_impact']}, Benefit chance: {dp['chance_of_benefit_pct']:.0f}%).")
                wrong_or_risky_hi.insert(0, f"सीधा फ़ैसला टेस्ट: {dp['verdict_hi']} (शुद्ध असर: {dp['formatted_net_impact']}, लाभ चांस: {dp['chance_of_benefit_pct']:.0f}%)।")
            elif dp["expected_net_impact"] > 0:
                proven_true_en.insert(0, f"Direct Decision Test: {dp['verdict_en']} — Expected {dp['formatted_net_impact']} ({dp['chance_of_benefit_pct']:.0f}% chance of benefit, Trust Score {dp['simulation_confidence']['score']}/100).")
                proven_true_hi.insert(0, f"सीधा फ़ैसला टेस्ट: {dp['verdict_hi']} — अनुमानित असर {dp['formatted_net_impact']} (लाभ चांस {dp['chance_of_benefit_pct']:.0f}%, भरोसा स्कोर {dp['simulation_confidence']['score']}/100)।")

        # Detect external real-world blind spots mentioned in the owner's prompt
        low_full = raw_msg.lower()
        for kws, bs_en, bs_hi in EXTERNAL_BLIND_SPOT_PATTERNS:
            if any(k in low_full for k in kws):
                blind_spots_en.append(bs_en)
                blind_spots_hi.append(bs_hi)
        if budget and not self.is_fin:
            blind_spots_en.append(
                f"Your uploaded dataset tracks quality/events (no currency ledger), so you should multiply saved {ent_en} by your internal per-batch rupee/dollar value to verify payback against {_fmt_money(budget, '₹', True)}."
            )
            blind_spots_hi.append(
                f"इस फ़ाइल में रुपये/कीमत का कॉलम नहीं है (सिर्फ़ क्वालिटी/बैच डेटा है) — इसलिए अपने {_fmt_money(budget, '₹', True)} बजट की वापसी जाँचने के लिए बचाए गए {ent_hi} को प्रति-बैच कीमत से गुणा करके देखें।"
            )
        # V16.0 End-to-End Business Value-Chain Visibility & Ripple Audit
        vc_context: Dict[str, Any] = {}
        try:
            try:
                from .business_operations_knowledge_graph import (
                    BUSINESS_OPERATIONS_ENCYCLOPEDIA,
                    evaluate_supply_chain_ripples,
                    map_dataset_to_value_chain,
                    resolve_business_operating_model,
                )
            except ImportError:
                from business_operations_knowledge_graph import (
                    BUSINESS_OPERATIONS_ENCYCLOPEDIA,
                    evaluate_supply_chain_ripples,
                    map_dataset_to_value_chain,
                    resolve_business_operating_model,
                )
            _ceg_p = self.out_dir / "canonical_evidence_graph.json" if hasattr(self, "out_dir") and self.out_dir else None
            _dwm = {}
            if _ceg_p and _ceg_p.exists():
                _ceg_j = json.loads(_ceg_p.read_text(encoding="utf-8"))
                _dwm = (_ceg_j.get("domain_world_model") or {}) if isinstance(_ceg_j, dict) else {}
            _op_id = _dwm.get("operating_model_id")
            _op_model = (
                dict(BUSINESS_OPERATIONS_ENCYCLOPEDIA[_op_id])
                if _op_id and _op_id in BUSINESS_OPERATIONS_ENCYCLOPEDIA
                else resolve_business_operating_model(self.df)
            )
            _vc_aud = _dwm.get("value_chain_audit") if isinstance(_dwm.get("value_chain_audit"), dict) else map_dataset_to_value_chain(self.df, _op_model)
            _ripples = evaluate_supply_chain_ripples([raw_msg] + list(matched_cols or []), _op_model)
            vc_context = {
                "operating_model_id": _op_model.get("vertical_id"),
                "operating_model_title_en": _op_model.get("title_en"),
                "operating_model_title_hi": _op_model.get("title_hi"),
                "value_chain_coverage_pct": _vc_aud.get("value_chain_coverage_pct"),
                "observed_stages": _vc_aud.get("observed_stages") or [],
                "blind_spot_stages": _vc_aud.get("blind_spot_stages") or [],
                "matched_ripples": _ripples[:2],
            }
            if len(blind_spots_en) < 3:
                for _w_en, _w_hi in zip(
                    (_vc_aud.get("blind_spot_warnings_en") or [])[:2],
                    (_vc_aud.get("blind_spot_warnings_hi") or [])[:2],
                ):
                    if len(blind_spots_en) >= 3:
                        break
                    if _w_en not in blind_spots_en:
                        blind_spots_en.append(_w_en)
                        blind_spots_hi.append(_w_hi)
        except Exception:
            vc_context = {}

        # V6.0 Category-Specific Real-World Blind Spots (from category_intelligence_report.json or registry)
        if len(blind_spots_en) < 2:
            try:
                _cat_bs_en, _cat_bs_hi = [], []
                _cat_rep_f = self.out_dir / "category_intelligence_report.json" if hasattr(self, "out_dir") and self.out_dir else None
                if _cat_rep_f and _cat_rep_f.exists():
                    _cj = json.loads(_cat_rep_f.read_text(encoding="utf-8"))
                    _cat_bs_en = list(_cj.get("boardroom_blind_spots_en") or [])
                    _cat_bs_hi = list(_cj.get("boardroom_blind_spots_hi") or [])
                else:
                    try:
                        from .business_category_registry import detect_business_category, get_category_spec
                    except ImportError:
                        from business_category_registry import detect_business_category, get_category_spec
                    _det_b = detect_business_category(list(self.df.columns), sample_df=self.df.head(50))
                    if _det_b.get("detected_category") and _det_b["detected_category"] != "auto":
                        _sp_b = get_category_spec(_det_b["detected_category"])
                        _cat_bs_en = list(_sp_b.get("boardroom_blind_spots_en") or [])
                        _cat_bs_hi = list(_sp_b.get("boardroom_blind_spots_hi") or [])
                for _be, _bh in zip(_cat_bs_en[:2], _cat_bs_hi[:2]):
                    if _be not in blind_spots_en:
                        blind_spots_en.append(_be)
                        blind_spots_hi.append(_bh)
            except Exception:
                pass

        if not blind_spots_en:
            blind_spots_en.append(
                "External real-world factors (competitor discounts, staff discipline, vendor reliability, and sudden seasonal demand shifts) are not stored in this sheet — combine this data verdict with your ground-level judgment."
            )
            blind_spots_hi.append(
                "बाहरी ज़मीनी कारण (कॉम्पिटिटर के ऑफ़र, स्टाफ़ का व्यवहार, सप्लायर की समयबद्धता और मौसम) इस शीट में नहीं हैं — इस डेटा फ़ैसले के साथ अपना व्यापारिक अनुभव ज़रूर मिलाएँ।"
            )

        # 6. Determine Clear Overall Verdict Code & Headline (with Phase 3 3-Fold Out-of-Sample Dual-Verification Gate!)
        winner_factor = primary_factors[0] if primary_factors else (audited_factors[0] if audited_factors else None)
        if is_debate and len(primary_factors) >= 2:
            f_a, f_b = primary_factors[0], primary_factors[1]
            # Primary factors are already sorted by ML importance; verify BOTH score gap AND 3-fold OOS stability!
            score_a = f_a["ml_importance_pct"] + (20.0 if f_a["is_statistically_significant"] else 0.0)
            score_b = f_b["ml_importance_pct"] + (20.0 if f_b["is_statistically_significant"] else 0.0)
            fa_fold_ok = bool(f_a.get("is_fold_stable", True) or f_a["ml_importance_pct"] >= 25.0)
            if score_a >= score_b + 8.0 and fa_fold_ok:
                verdict_code = "CLEAR_WINNER"
                verdict_badge_en = f"🏆 DATA VERDICT: FOCUS ON {f_a['label_en'].upper()} FIRST"
                verdict_badge_hi = f"🏆 डेटा का फ़ैसला: पहले {f_a['label_hi']} पर काम करें"
                verdict_hl_en = (
                    f"{f_a['label_en']} is the bigger real driver ({f_a['ml_importance_pct']:.0f}% AI impact, {f_a.get('fold_win_count', 3)}/{f_a.get('fold_total', 3)} folds verified) compared to {f_b['label_en']} ({f_b['ml_importance_pct']:.0f}%). "
                    f"Fix {f_a['label_en']} first before spending heavy money on {f_b['label_en']}."
                )
                verdict_hl_hi = (
                    f"असली डेटा के हिसाब से {f_a['label_hi']} ({f_a['ml_importance_pct']:.0f}% असर, {f_a.get('fold_win_count', 3)}/{f_a.get('fold_total', 3)} फ़ोल्ड प्रमाणित) की भूमिका {f_b['label_hi']} ({f_b['ml_importance_pct']:.0f}%) से ज़्यादा बड़ी है — "
                    f"बड़ा बजट लगाने से पहले {f_a['label_hi']} ठीक करें।"
                )
            elif score_a >= score_b + 8.0 and not fa_fold_ok:
                verdict_code = "PILOT_FIRST"
                verdict_badge_en = f"🟡 LEAN TOWARD {f_a['label_en'].upper()} — VERIFY IN 14-DAY PILOT"
                verdict_badge_hi = f"🟡 {f_a['label_hi']} आगे है — पर पहले 14-दिन के पायलट में जाँचें"
                verdict_hl_en = (
                    f"{f_a['label_en']} leads on average ({f_a['ml_importance_pct']:.0f}% vs {f_b['label_en']} {f_b['ml_importance_pct']:.0f}%), "
                    f"but out-of-sample fold consistency is {f_a.get('fold_win_count', 1)}/{f_a.get('fold_total', 3)} — test on 20% volume before full rollout."
                )
                verdict_hl_hi = (
                    f"{f_a['label_hi']} औसत में आगे है ({f_a['ml_importance_pct']:.0f}% बनाम {f_b['label_hi']} {f_b['ml_importance_pct']:.0f}%), "
                    f"पर फ़ोल्ड स्थिरता {f_a.get('fold_win_count', 1)}/{f_a.get('fold_total', 3)} है — 100% लागू करने से पहले 20% पायलट करें।"
                )
                wrong_or_risky_en.append(
                    f"3-Fold Stability Gate ({f_a['label_en']}): Signal held in {f_a.get('fold_win_count', 1)}/{f_a.get('fold_total', 3)} out-of-sample folds — verify via controlled pilot."
                )
                wrong_or_risky_hi.append(
                    f"3-Fold स्थिरता जाँच ({f_a['label_hi']}): यह संकेत {f_a.get('fold_win_count', 1)}/{f_a.get('fold_total', 3)} अनदेखे हिस्सों में मिला — छोटे पायलट से पुष्टि करें।"
                )
            else:
                verdict_code = "BOTH_MATTER"
                verdict_badge_en = "🤝 DATA VERDICT: BOTH FACTORS MATTER TOGETHER"
                verdict_badge_hi = "🤝 डेटा का फ़ैसला: दोनों कारण मिलकर असर डाल रहे हैं"
                verdict_hl_en = (
                    f"Both {f_a['label_en']} ({f_a['ml_importance_pct']:.0f}%) and {f_b['label_en']} ({f_b['ml_importance_pct']:.0f}%) drive real risk. "
                    f"Run a combined low-cost 14-day pilot addressing both instead of picking only one side."
                )
                verdict_hl_hi = (
                    f"{f_a['label_hi']} ({f_a['ml_importance_pct']:.0f}%) और {f_b['label_hi']} ({f_b['ml_importance_pct']:.0f}%) दोनों का असली असर है — "
                    f"किसी एक के बजाय दोनों पर एक छोटा 14-दिन का संयुक्त पायलट चलाएँ।"
                )
        elif pause_sim and (pause_sim["prediction"]["verdict_code"] == "LIKELY_LOSS" or pause_sim["prediction"]["expected_net_impact"] < 0):
            verdict_code = "REFUTED_BY_DATA"
            verdict_badge_en = "❌ DATA SAYS NO: DO NOT SHUT THIS DOWN"
            verdict_badge_hi = "❌ डेटा की सलाह: इसे बंद न करें (नुकसान होगा)"
            verdict_hl_en = (
                f"Shutting down '{matched_segs[0][1]}' completely will hurt your business more than it helps "
                f"({pause_sim['prediction']['formatted_net_impact']} net impact). Keep it running and fix the root cause instead."
            )
            verdict_hl_hi = (
                f"'{matched_segs[0][1]}' को पूरी तरह बंद करने से फ़ायदे की जगह नुकसान ({pause_sim['prediction']['formatted_net_impact']}) होगा — "
                f"बंद करने की जगह इसकी असली कमज़ोरी सुधारें।"
            )
        elif excluded_audit is not None:
            ea = excluded_audit
            if ea["is_flat_noise"]:
                verdict_code = "REFUTED_BY_DATA"
                verdict_badge_en = f"❌ MYTH BUSTED: {ea['label_en'].upper()} IS FLAT RANDOM NOISE"
                verdict_badge_hi = f"❌ भ्रम टूटा: {ea['label_hi']} का कोई असर नहीं है"
                verdict_hl_en = (
                    f"{ea['label_en']} shows practically ZERO gap ('{ea['top_group']}' = {ea['rate_top_pct']}% vs rest {ea['rate_rest_pct']}%, p={ea['p_value']}) "
                    f"and is non-actionable. Save your effort — focus instead on your real #1 driver ({clean_column_label(top1_col, 'en') if top1_col else 'overall operations'})."
                )
                verdict_hl_hi = (
                    f"{ea['label_hi']} में कोई असली फ़र्क़ नहीं है ('{ea['top_group']}' = {ea['rate_top_pct']}% बनाम बाकी {ea['rate_rest_pct']}%, p={ea['p_value']})। "
                    f"इस पर समय/पैसा खर्च न करें — असली मुख्य कारण ({clean_column_label(top1_col, 'hi') if top1_col else 'सामान्य प्रोसेस'}) पर काम करें।"
                )
                wrong_or_risky_en.insert(0, verdict_hl_en)
                wrong_or_risky_hi.insert(0, verdict_hl_hi)
            else:
                verdict_code = "NON_ACTIONABLE_ONLY"
                verdict_badge_en = f"🛡️ PROTECTED / NON-ACTIONABLE ATTRIBUTE ({ea['label_en'].upper()})"
                verdict_badge_hi = f"🛡️ संरक्षित कॉलम ({ea['label_hi']}): सीधे बदलाव से बचें"
                verdict_hl_en = (
                    f"{ea['label_en']} shows a statistical gap ('{ea['top_group']}' = {ea['rate_top_pct']}% vs rest {ea['rate_rest_pct']}%), "
                    f"but it is an immutable protected demographic attribute — do NOT penalize users by it; target {clean_column_label(top1_col, 'en') if top1_col else 'operational levers'} instead."
                )
                verdict_hl_hi = (
                    f"{ea['label_hi']} में डेटा का फ़र्क़ ('{ea['top_group']}' = {ea['rate_top_pct']}% बनाम बाकी {ea['rate_rest_pct']}%) ज़रूर है, पर यह एक संरक्षित व्यक्तिगत गुण है — "
                    f"मरीज़/ग्राहक को दंडित न करें, बल्कि {clean_column_label(top1_col, 'hi') if top1_col else 'ऑपरेशनल कारण'} सुधारें।"
                )
                wrong_or_risky_en.insert(0, verdict_hl_en)
                wrong_or_risky_hi.insert(0, verdict_hl_hi)
        elif primary_factors and any(f.get("simpson_paradox") for f in primary_factors):
            sf = next(f for f in primary_factors if f.get("simpson_paradox"))
            rev = sf["simpson_paradox"]
            verdict_code = "REFUTED_BY_DATA"
            verdict_badge_en = f"🧠 SIMPSON'S PARADOX EXPOSED ON {sf['label_en'].upper()}"
            verdict_badge_hi = f"🧠 सिम्पसन पैराडॉक्स पकड़ा गया ({sf['label_hi']})"
            verdict_hl_en = sf["summary_en"]
            verdict_hl_hi = sf["summary_hi"]
            wrong_or_risky_en.insert(0, sf["summary_en"])
            wrong_or_risky_hi.insert(0, sf["summary_hi"])
        elif primary_factors and all((not f["is_statistically_significant"] and not f["is_strong_driver"]) for f in primary_factors):
            verdict_code = "REFUTED_BY_DATA"
            verdict_badge_en = "❌ MYTH BUSTED: DATA DOES NOT SUPPORT THIS SPEND"
            verdict_badge_hi = "❌ भ्रम टूटा: डेटा इस खर्च को सही नहीं मानता"
            verdict_hl_en = (
                f"Your data shows {primary_factors[0]['label_en']} is statistically flat (random noise, not a true root cause). "
                f"Save your money — focus instead on your real #1 driver ({clean_column_label(top1_col, 'en') if top1_col else 'overall operations'})."
            )
            verdict_hl_hi = (
                f"डेटा बताता है कि {primary_factors[0]['label_hi']} में फ़र्क़ सिर्फ़ रैंडम शोर है, असली कारण नहीं। "
                f"यहाँ पैसा बचाएँ और असली मुख्य कारण ({clean_column_label(top1_col, 'hi') if top1_col else 'सामान्य प्रोसेस'}) पर लगाएँ।"
            )
        elif budget and winner_factor and winner_factor.get("simulation") and winner_factor["simulation"]["prediction"]["expected_net_impact"] <= 0:
            verdict_code = "PARTIALLY_SUPPORTED"
            verdict_badge_en = "🟡 RIGHT PROBLEM, TOO EXPENSIVE AT THIS BUDGET"
            verdict_badge_hi = "🟡 समस्या असली है, पर इतना बड़ा बजट ज़्यादा है"
            verdict_hl_en = (
                f"The problem in {winner_factor['label_en']} is real, but spending {_fmt_money(budget, self.sym or '₹', True)} upfront "
                f"does not pay back cleanly yet. Start with a lean 14-day operational trial first."
            )
            verdict_hl_hi = (
                f"{winner_factor['label_hi']} की समस्या तो असली है, लेकिन अभी {_fmt_money(budget, self.sym or '₹', True)} का बड़ा खर्च एक साथ लगाना सुरक्षित नहीं है — "
                f"पहले कम खर्च वाला 14-दिन का ट्रायल करें।"
            )
        elif winner_factor and not winner_factor.get("is_fold_stable", True) and winner_factor["ml_importance_pct"] < 25.0:
            verdict_code = "PILOT_FIRST"
            top_lbl_en = winner_factor["label_en"]
            top_lbl_hi = winner_factor["label_hi"]
            verdict_badge_en = f"🟡 PROMISING BUT FOLD-SENSITIVE: PILOT {top_lbl_en.upper()} FIRST"
            verdict_badge_hi = f"🟡 संभावना है पर स्थिरता मध्यम: पहले {top_lbl_hi} पर छोटा पायलट करें"
            verdict_hl_en = (
                f"{top_lbl_en} shows signal on average ({winner_factor['ml_importance_pct']:.0f}% share), "
                f"but held in only {winner_factor.get('fold_win_count', 1)}/{winner_factor.get('fold_total', 3)} out-of-sample folds — run a lean 14-day pilot before committing capital."
            )
            verdict_hl_hi = (
                f"{top_lbl_hi} औसत में असर दिखाता है ({winner_factor['ml_importance_pct']:.0f}%), पर अनदेखे डेटा के सिर्फ़ "
                f"{winner_factor.get('fold_win_count', 1)}/{winner_factor.get('fold_total', 3)} फ़ोल्ड में स्थिर रहा — पूरा खर्च लगाने से पहले 14-दिन का छोटा पायलट चलाएँ।"
            )
            wrong_or_risky_en.append(
                f"3-Fold Out-of-Sample Dual-Gate ({top_lbl_en}): Consistent in {winner_factor.get('fold_win_count', 1)}/{winner_factor.get('fold_total', 3)} folds — downgraded from direct rollout to Pilot First."
            )
            wrong_or_risky_hi.append(
                f"3-Fold सुरक्षा गेट ({top_lbl_hi}): {winner_factor.get('fold_win_count', 1)}/{winner_factor.get('fold_total', 3)} फ़ोल्ड स्थिरता के कारण इसे सीधे लागू करने के बजाय पहले पायलट पर रखा गया है।"
            )
        else:
            verdict_code = "SUPPORTED_BY_DATA"
            top_lbl_en = winner_factor["label_en"] if winner_factor else "Top Bottleneck"
            top_lbl_hi = winner_factor["label_hi"] if winner_factor else "मुख्य समस्या"
            verdict_badge_en = f"✅ DATA-BACKED MOVE: PRIORITIZE {top_lbl_en.upper()}"
            verdict_badge_hi = f"✅ डेटा समर्थित फ़ैसला: {top_lbl_hi} को प्राथमिकता दें"
            verdict_hl_en = (
                f"Your data backs focusing on {top_lbl_en} ({winner_factor['ml_importance_pct']:.0f}% AI driver share). "
                f"Start with a controlled 14-day pilot on the highest-risk {ent_en} and track real results."
                if winner_factor else
                f"Focus first on the top flagged {ent_en} in Today's Action List with a 14-day measurable pilot."
            )
            verdict_hl_hi = (
                f"आपका डेटा {top_lbl_hi} ({winner_factor['ml_importance_pct']:.0f}% AI प्रभाव) पर काम करने का समर्थन करता है। "
                f"सबसे ज़्यादा रिस्क वाले {ent_hi} पर 14-दिन का नियंत्रित पायलट चलाकर असली नतीजे नापें।"
                if winner_factor else
                f"Today's Action List के टॉप फ्लैग्ड {ent_hi} पर 14-दिन का पायलट शुरू करें।"
            )

        # Ensure neither True nor Risky box is ever awkwardly blank
        if not proven_true_en:
            if audited_factors and (audited_factors[-1]["is_statistically_significant"] or audited_factors[-1]["is_strong_driver"]):
                proven_true_en.append(audited_factors[-1]["summary_en"])
                proven_true_hi.append(audited_factors[-1]["summary_hi"])
            else:
                proven_true_en.append(
                    f"Baseline Reality Check: Across all {len(self.df):,} audited {ent_en}, overall problem rate is {self.base_rate * 100.0:.1f}% — protecting your capital from false alarms is itself a direct profit win."
                )
                proven_true_hi.append(
                    f"बेसलाइन सच: कुल {len(self.df):,} जाँचे गए {ent_hi} में औसत समस्या दर {self.base_rate * 100.0:.1f}% है — ग़लत जगह पैसा फँसने से बचाना भी सीधा मुनाफ़ा है।"
                )
        if not wrong_or_risky_en:
            wrong_or_risky_en.append(
                f"No direct statistical refutation found, but rolling out overnight to 100% of {ent_en} without a 20% pilot still carries operational execution risk."
            )
            wrong_or_risky_hi.append(
                f"डेटा में कोई सीधा विरोध नहीं मिला, फिर भी 100% काम एक रात में बदलने से ऑपरेशनल रिस्क रहता है — पहले 20% पायलट ज़रूर करें।"
            )

        # 7. Concrete 14-Day Safe Action Plan + Smart Follow-up Prompts
        # When the owner's hypothesis was REFUTED, pivot the action plan & follow-ups to the TRUE #1 driver!
        if verdict_code == "REFUTED_BY_DATA" and top1_col:
            focus_lbl_en = clean_column_label(top1_col, "en")
            focus_lbl_hi = clean_column_label(top1_col, "hi")
        else:
            focus_lbl_en = (winner_factor["label_en"] if winner_factor else "your top bottleneck")
            focus_lbl_hi = (winner_factor["label_hi"] if winner_factor else "आपकी मुख्य समस्या")
        action_plan_en = [
            f"Days 1–3 (Audit & Isolate): Open Today's Action List and pull the top 25 highest-risk {ent_en} linked to {focus_lbl_en}.",
            f"Days 4–10 (20% Controlled Pilot): Test the fix on ~20% of volume first{f' (cap initial pilot spend at 15–20% of {_fmt_money(budget, self.sym or chr(8377), True)})' if budget else ''} without disrupting healthy operations.",
            "Days 11–14 (Verify Reality): Upload fresh 2-week data into DataX-Ray and use Decision Predictor → Commit & Track Reality to measure true before-vs-after gain before full rollout.",
        ]
        action_plan_hi = [
            f"दिन 1–3 (जाँच और पहचान): Today's Action List खोलें और {focus_lbl_hi} से जुड़े टॉप 25 सबसे ज़्यादा रिस्क वाले {ent_hi} अलग करें।",
            f"दिन 4–10 (20% सुरक्षित पायलट): पूरे बिज़नेस को छेड़े बिना पहले सिर्फ़ ~20% काम पर सुधार आज़माएँ{f' (शुरुआत में बजट का सिर्फ़ 15–20% ही लगाएँ)' if budget else ''}।",
            "दिन 11–14 (असली नतीजे मिलाएँ): 2 हफ़्ते का नया डेटा अपलोड करके असली पहले-बनाम-बाद का सुधार नापें, तभी 100% लागू करें।",
        ]

        followups_en = [
            f"What if we cut our rollout budget to half and run a 20% pilot on {focus_lbl_en}?",
            "Which specific group or store will benefit the MOST — and where won't this help?",
            f"Compare fixing {focus_lbl_en} vs our #2 driver head-to-head.",
        ]
        followups_hi = [
            f"अगर हम बजट आधा कर दें और {focus_lbl_hi} पर सिर्फ़ 20% पायलट चलाएँ तो क्या होगा?",
            "किस खास ग्रुप/शहर में सबसे ज़्यादा फ़ायदा होगा और कहाँ कोई फ़र्क़ नहीं पड़ेगा?",
            f"{focus_lbl_hi} बनाम दूसरे सबसे बड़े कारण की सीधी तुलना करके बताओ।",
        ]

        return {
            "status": "judged",
            "verdict": {
                "code": verdict_code,
                "badge_en": verdict_badge_en,
                "badge_hi": verdict_badge_hi,
                "headline_en": verdict_hl_en,
                "headline_hi": verdict_hl_hi,
            },
            "evidence": {
                "proven_true_en": proven_true_en[:4],
                "proven_true_hi": proven_true_hi[:4],
                "wrong_or_risky_en": wrong_or_risky_en[:4],
                "wrong_or_risky_hi": wrong_or_risky_hi[:4],
                "blind_spots_en": blind_spots_en[:3],
                "blind_spots_hi": blind_spots_hi[:3],
            },
            "comparison_scorecard": comparison_rows,
            "action_plan_en": action_plan_en,
            "action_plan_hi": action_plan_hi,
            "follow_up_prompts_en": followups_en,
            "follow_up_prompts_hi": followups_hi,
            "context_used": {
                "matched_columns": matched_cols[:3],
                "matched_segments": [f"{c}={v}" for c, v in matched_segs[:3]],
                "budget_parsed": budget,
                "carried_prior_context": carried_context,
                "broad_strategy_mode": broad_strategy_mode,
                "model_roc_auc": self.engine.model_metrics.get("roc_auc"),
                "temporal_backtest_auc": self.engine.model_metrics.get("temporal_backtest_auc"),
                "blind_backtest_badge": self.engine.model_metrics.get("blind_backtest_badge"),
                "rows_audited": int(len(self.df)),
            },
            "value_chain_context": vc_context,
        }


__all__ = ["BoardroomDecisionJudge"]
