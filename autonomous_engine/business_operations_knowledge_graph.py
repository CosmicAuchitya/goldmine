"""
=============================================================================
DATAX-RAY V16.0 — 20-INDUSTRY BUSINESS OPERATIONS & SUPPLY-CHAIN KNOWLEDGE GRAPH
=============================================================================
Zero-dependency, leaf-level domain knowledge engine teaching DataX-Ray how every
real-world business operates from raw sourcing to final cash collection:
  1. 20 Complete Real-World Industry Verticals (`BUSINESS_OPERATIONS_ENCYCLOPEDIA`):
     - Where goods/services originate (`sourcing_and_supply_origin`),
     - 5 ordered Value-Chain Stages (`sourcing_procurement`,
       `inbound_inventory_storage`, `core_production_fulfillment`,
       `sales_channel_pricing`, `billing_cash_aftersales`),
     - Cash Conversion Cycle & Working Capital Physics,
     - Unit Economics, Benchmark Margin/Friction Ranges & Hidden Leaks,
     - Human Behavior Mechanics (customer, staff, supplier, dealer reactions),
     - 2nd-Order Supply-Chain Ripple Rules (upstream & downstream effects).
  2. Physical Schema-to-Value-Chain Mapper (`map_dataset_to_value_chain`):
     Audits which stages of a real business are visible in the uploaded sheet vs.
     which stages are blind spots (e.g., orders/RTO visible, COGS/supplier missing).
  3. Supply-Chain Ripple Evaluator (`evaluate_supply_chain_ripples`):
     Surfaces practical upstream/downstream consequences of any lever or driver.
=============================================================================
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import pandas as pd


CANONICAL_STAGE_IDS: Tuple[str, ...] = (
    "sourcing_procurement",
    "inbound_inventory_storage",
    "core_production_fulfillment",
    "sales_channel_pricing",
    "billing_cash_aftersales",
)


def _bokg_norm(name: str) -> str:
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(name or "").strip())
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def _bokg_tokens(items: Sequence[str]) -> Tuple[List[str], set]:
    norms = [_bokg_norm(x) for x in items if str(x or "").strip()]
    toks = set()
    for n in norms:
        toks.update(t for t in n.split("_") if t)
    return norms, toks


def _bokg_stage(
    stage_id: str,
    name_en: str,
    name_hi: str,
    how_en: str,
    how_hi: str,
    typical_columns: Sequence[str],
    common_bottlenecks: Sequence[str],
    hidden_costs: Sequence[str],
) -> Dict[str, Any]:
    return {
        "stage_id": stage_id,
        "stage_name_en": name_en,
        "stage_name_hi": name_hi,
        "how_it_works_en": how_en,
        "how_it_works_hi": how_hi,
        "typical_columns": list(typical_columns),
        "common_bottlenecks": list(common_bottlenecks),
        "hidden_costs": list(hidden_costs),
    }


def _bokg_make_vertical(
    *,
    vertical_id: str,
    title_en: str,
    title_hi: str,
    linked_playbooks: Sequence[str],
    schema_signals: Sequence[str],
    sourcing_en: str,
    sourcing_hi: str,
    stages: List[Dict[str, Any]],
    cash_formula: str,
    cash_trap_en: str,
    cash_trap_hi: str,
    working_capital_days: str,
    unit_economics_formula: str,
    benchmark_ranges: Dict[str, str],
    hidden_operational_leaks: Sequence[str],
    human_behavior_mechanics: Sequence[str],
    supply_chain_ripple_rules: List[Dict[str, Any]],
    blind_spot_prompts: Dict[str, Tuple[str, str]],
) -> Dict[str, Any]:
    return {
        "vertical_id": vertical_id,
        "title_en": title_en,
        "title_hi": title_hi,
        "linked_playbooks": list(linked_playbooks),
        "schema_signals": list(schema_signals),
        "sourcing_and_supply_origin_en": sourcing_en,
        "sourcing_and_supply_origin_hi": sourcing_hi,
        "value_chain_stages": stages,
        "cash_conversion_physics": {
            "formula": cash_formula,
            "cash_trap_en": cash_trap_en,
            "cash_trap_hi": cash_trap_hi,
            "working_capital_days_typical": working_capital_days,
        },
        "unit_economics_formula": unit_economics_formula,
        "benchmark_ranges": dict(benchmark_ranges),
        "hidden_operational_leaks": list(hidden_operational_leaks),
        "human_behavior_mechanics": list(human_behavior_mechanics),
        "supply_chain_ripple_rules": supply_chain_ripple_rules,
        "blind_spot_prompts": dict(blind_spot_prompts),
    }


# =============================================================================
# 20-VERTICAL COMPLETE BUSINESS OPERATIONS & SUPPLY-CHAIN ENCYCLOPEDIA
# =============================================================================
BUSINESS_OPERATIONS_ENCYCLOPEDIA: Dict[str, Dict[str, Any]] = {
    "retail_pos_inventory": _bokg_make_vertical(
        vertical_id="retail_pos_inventory",
        title_en="Retail, Kirana, Supermarket & FMCG Store Operations",
        title_hi="रिटेल, किराना, सुपरमार्केट और FMCG स्टोर संचालन",
        linked_playbooks=["retail_pos_inventory", "retail_pos"],
        schema_signals=["pos", "cashier", "barcode", "upc", "ean", "aisle", "shelf", "mrp", "supermarket", "product_line", "tax_5", "branch", "sub_category", "tpr_only", "avg_weekly_baskets", "sales_area_size", "net_item_earnings", "gross_bill_amt", "promo_rebate_pct", "shuddh_munafa", "kul_bikri", "chhoot_dar", "samaan_varg", "merch_group", "merch_line", "dispatch_tier"],
        sourcing_en="Goods arrive from FMCG brand distributors, C&F depots, regional wholesalers/mandis, or direct OEMs on 7-30 day supplier credit with 1-7 day replenishment lead times.",
        sourcing_hi="माल कंपनी डिस्ट्रीब्यूटर, C&F डिपो, थोक मंडी या सीधे ब्रांड से आता है — आम तौर पर 1-7 दिन में डिलीवरी और 7-30 दिन की उधारी शर्त होती है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Distributor Sourcing & Landing Cost", "डिस्ट्रीब्यूटर खरीद व लैंडिंग कॉस्ट", "Negotiate PTR, distributor schemes, free-goods slabs, and supplier credit days.", "डीलर से PTR रेट, फ्री-गुड्स स्कीम और सप्लायर उधारी के दिन तय करना।", ["supplier", "vendor", "cogs", "buying_price", "purchase_cost", "mrp", "ptr"], ["Over-buying slow schemes for freebies", "Distributor fill-rate shortages on fast SKUs"], ["Unclaimed scheme credit notes", "Invoice rate mismatch vs PO"]),
            _bokg_stage("inbound_inventory_storage", "Backroom Receiving & Shelf Planogram", "गोदाम, स्टॉक गिनती व शेल्फ लेआउट", "GRN inspection, expiry FEFO rotation, reorder point monitoring, and end-cap shelf placement.", "माल की एंट्री, एक्सपायरी चेक (FEFO), री-ऑर्डर अलर्ट और शेल्फ डिस्प्ले।", ["stock", "inventory", "qty", "quantity", "shelf", "aisle", "expiry", "reorder", "store_id", "store_num", "sales_area_size"], ["Stockouts on Grade-A fast movers", "Capital trapped in Grade-C dead SKUs"], ["Shelf shrinkage & pilferage", "Expired write-offs from poor FIFO"]),
            _bokg_stage("core_production_fulfillment", "Store Checkout, Billing & Counter Queue", "काउंटर बिलिंग व ग्राहक सेवा", "Barcode scanning accuracy, cashier billing speed, weight verification, and bag packing.", "बारकोड स्कैनिंग, तेज बिलिंग और वजन/पैकिंग की शुद्धता।", ["branch", "cashier", "pos", "invoice", "invoiceno", "receipt", "billing", "shift", "avg_weekly_baskets"], ["Slow peak-hour checkout lines", "Cashier wrong-SKU punch errors"], ["Unscanned items / wrong barcode overrides", "Peak-hour basket abandonment"]),
            _bokg_stage("sales_channel_pricing", "Markdowns, Promos & Basket Attachment", "ऑफ़र, छूट और बास्केट सेल", "Pairing circular features/end-cap displays with traffic builders while protecting unit margin.", "डिस्प्ले ऑफर व बंडल सेल से औसत बिल बढ़ाना और बिना सोचे छूट रोकना।", ["discount", "tpr_only", "base_price", "unit_price", "price", "sales", "gross_income", "category", "sub_category", "product_line", "customer_type", "member"], ["Silent price cuts (TPR) without display visibility", "Deep markdowns on loss-making categories"], ["Promo margin erosion from organic buyers", "Loss-leader cherry-picking without basket attach"]),
            _bokg_stage("billing_cash_aftersales", "Collections, Credit Notes & Returns", "भुगतान, क्रेडिट नोट व रिटर्न", "Cash/UPI/Card reconciliation, GST credit notes, exchange abuse control, and loyalty win-back.", "कैश/UPI मिलान, रिटर्न वाउचर और ग्राहक संतुष्टि/रिटेंशन।", ["payment", "profit", "net_profit", "margin", "credit_note", "returned", "rating", "csat", "refund"], ["Cashier tender variance & UPI delays", "Repeated loss-making returns on specific SKUs"], ["Payment gateway TDR drain", "Fraudulent return-for-cash leakage"]),
        ],
        cash_formula="Cash Cycle = Inventory_Days + Customer_Credit_Days - Supplier_Payable_Days",
        cash_trap_en="Buying excess slow-moving stock ties up cash on shelves while distributor bills come due before dead stock sells.",
        cash_trap_hi="धीमे बिकने वाले सामान में ज़्यादा पैसा फँसने से नकद पूँजी रुक जाती है और डिस्ट्रीब्यूटर का बिल पहले चुकाना पड़ता है।",
        working_capital_days="12 - 35 days",
        unit_economics_formula="Net Store Margin = (Selling_Price - COGS - Discount_Burn - Shrinkage - Payment_Fee)",
        benchmark_ranges={"gross_margin_pct": "18% - 32%", "shrinkage_pct": "1.0% - 2.5%", "dead_stock_share": "< 10%"},
        hidden_operational_leaks=["Silent TPR discounts given without shelf display/feature support", "Discount slabs above category gross margin turning net profit negative", "Stockout on A-class traffic builders driving whole-basket customer defection"],
        human_behavior_mechanics=["Shoppers anchor on daily staples (milk, oil) for price perception and buy high-margin impulse items only if checkout queues move quickly.", "Cut-price silent promotions train regular shoppers to stockpile only during discounts without attracting new footfall."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["discount", "markdown", "tpr", "promo", "price"], "action_pattern": "blanket_discount_cut", "upstream_ripple_en": "Margin drops immediately while supplier COGS stays fixed unless distributor scheme support is co-funded.", "downstream_ripple_en": "Existing buyers hoard discounted stock causing post-promo demand dip and empty shelves on fast SKUs.", "ripple_warning_hi": "बिना सप्लायर स्कीम और डिस्प्ले के छूट बढ़ाने से मौजूदा ग्राहक सस्ते में माल जमा कर लेते हैं और अगले हफ्ते बिक्री गिरती है।"},
            {"trigger_keywords": ["stock", "inventory", "reorder", "sub_category", "delist"], "action_pattern": "drop_low_margin_sku", "upstream_ripple_en": "Dropping loss-leader SKUs cuts supplier volume rebates across the brand.", "downstream_ripple_en": "Regular family shoppers shift their entire weekly basket to a rival store if staple traffic-builders vanish.", "ripple_warning_hi": "लो-मार्जिन जरूरी सामान हटाने से ग्राहक पूरा हफ़्ते का बिल दूसरी दुकान पर ले जा सकता है — पहले बास्केट लिंक जाँचें।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Supplier cost (COGS) & credit days are absent — cannot verify true unit margin after discounts.", "खरीद लागत (COGS) व सप्लायर उधारी कॉलम नहीं है — असली मार्जिन और नुकसान की सीमा बाहर है।"),
            "inbound_inventory_storage": ("Physical stock-on-hand, expiry & shelf shrinkage are absent — hidden dead-stock cash lockup stays invisible.", "बचा हुआ स्टॉक, एक्सपायरी और चोरी/टूट-फूट का डेटा नहीं होने से गोदाम में फँसा पैसा नहीं दिख रहा।"),
            "core_production_fulfillment": ("Wait times, staffing shifts & checkout delays are unmeasured.", "स्टाफ़ शिफ़्ट और बिलिंग कतार की देरी का समय शीट में नहीं है।"),
            "sales_channel_pricing": ("Competitor local pricing & footfall weather/festival spikes sit outside this sheet.", "पड़ोसी दुकानों की कीमतें और त्योहारों का फुटफ़ॉल असर डेटा में दर्ज नहीं है।"),
            "billing_cash_aftersales": ("Return reasons & cash-drawer variance require POS audit logs.", "रिटर्न का असली कारण और गल्ले का मिलान अलग POS लॉग में देखना होगा।"),
        },
    ),

    "d2c_marketplace": _bokg_make_vertical(
        vertical_id="d2c_marketplace",
        title_en="D2C Brands & Marketplace E-Commerce (Shopify / Amazon / Flipkart / Meesho)",
        title_hi="D2C ब्रांड व ई-कॉमर्स मार्केटप्लेस ऑपरेशंस",
        linked_playbooks=["d2c_marketplace", "d2c_ecommerce"],
        schema_signals=["rto", "is_rto", "cod", "courier", "awb", "waybill", "reverse_shipping", "roas", "ad_spend", "pin_code", "pincode", "delivery_status", "shiprocket", "marketplace"],
        sourcing_en="Inventory comes from contract OEM manufacturers or wholesale suppliers with 15-60 day production lead times and advance/milestone payments.",
        sourcing_hi="माल कॉन्ट्रैक्ट फैक्ट्री (OEM) या ब्रांड वेंडर से 15-60 दिन के लीड-टाइम और एडवांस/माइलस्टोन पेमेंट पर बनकर वेयरहाउस आता है।",
        stages=[
            _bokg_stage("sourcing_procurement", "OEM Production & Vendor PO", "OEM निर्माण व सप्लायर खरीद", "Minimum Order Quantity (MOQ) commits, quality QC at factory gate, and landed cost.", "MOQ ऑर्डर, फैक्ट्री क्वालिटी जांच व लैंडिंग कॉस्ट।", ["cogs", "unit_cogs", "buying_price", "product_cost", "supplier", "vendor"], ["Stockout after viral ad scale", "Defective batch shipped straight to warehouse"], ["Freight-in surge on air restocks", "Damaged goods absorbed by brand"]),
            _bokg_stage("inbound_inventory_storage", "Warehouse Putaway & Packaging", "वेयरहाउस स्टोरेज व पैकिंग", "SKU binning, multi-warehouse hub split (North/South/West), and tamper-proof box prep.", "ज़ोन-वाइज स्टॉक बांटना व सुरक्षित पैकिंग।", ["warehouse", "hub", "inventory", "weight", "package", "box", "packaging"], ["Single-warehouse air freight cost", "Wrong SKU/size pick-pack"], ["Volumetric weight surcharges from bulky boxes", "Dead inventory storage fees on FBA/3PL"]),
            _bokg_stage("core_production_fulfillment", "Checkout Confirmation & Courier Dispatch", "ऑर्डर कन्फर्मेशन व कूरियर डिस्पैच", "WhatsApp/IVR COD confirmation, AWB carrier allocation by pin-code, and SLA pickup.", "COD कॉल/ओटीपी कन्फर्मेशन व सही पिनकोड के लिए कूरियर चुनना।", ["courier", "awb", "dispatch", "delivery", "sla", "pickup", "shipped", "rto", "is_rto", "zone"], ["Fake/impulse COD orders never confirmed", "Slow carrier pickup causing buyer cancellation"], ["Delayed dispatch penalty", "Idle warehouse labor"]),
            _bokg_stage("sales_channel_pricing", "Performance Ads, Marketplace Commissions & Offers", "एड्स (CAC), मार्केटप्लेस कमीशन व कूपन", "Meta/Google ROAS acquisition, marketplace commission slabs (15-28%), and prepaid discounts.", "विज्ञापन खर्च, मार्केटप्लेस फीस और प्रीपेड/कूपन ऑफर।", ["ad_spend", "cac", "roas", "utm", "channel", "campaign", "discount", "coupon", "order_total", "order_amount", "cod", "payment_mode"], ["Scaling ads onto high-RTO Tier-3 audiences", "Stacking coupons on low-margin items"], ["Wasted Meta ad spend on zero-margin RTO orders", "Platform closing/weight-dispute deductions"]),
            _bokg_stage("billing_cash_aftersales", "COD Remittance, Reverse Logistics & CM3", "COD सेटलमेंट, रिवर्स रिटर्न व CM3 मुनाफ़ा", "10-18 day COD remittance cycle recovery, reverse pickup inspection, and net CM3 after returns.", "COD का पैसा 10-18 दिन में आना, रिटर्न सामान की जांच व असली CM3 कमाई।", ["reverse_shipping", "shipping_cost", "net_contribution_margin", "rto_failed", "returned", "refund", "remittance", "profit"], ["Courier fake-attempt RTO loops", "Customer size/color return abuse"], ["1.5x-2.0x forward + reverse freight loss on every RTO", "Damaged/unsellable returned inventory"]),
        ],
        cash_formula="Cash Cycle = Mfg_Lead_Days + Warehouse_Days + Courier_Transit_Days + COD_Remittance_Days (10-18d) - Supplier_Credit",
        cash_trap_en="Scaling ad spend upfront (Day 0 cash out) while 30-45% COD orders take 21 days to remit or bounce back as RTOs drains working capital rapidly.",
        cash_trap_hi="एड का पैसा पहले ही दिन कट जाता है, जबकि COD का पैसा 15-21 दिन में आता है — और RTO होने पर फॉरवर्ड + रिवर्स दोनों किराया जेब से जाता है।",
        working_capital_days="25 - 65 days",
        unit_economics_formula="CM3 = Delivered_Share × (Net_AOV - COGS - Forward_Ship - Gateway_Fee) - RTO_Share × (Forward_Ship + Reverse_Ship) - Ad_Spend_Per_Order",
        benchmark_ranges={"prepaid_share_pct": "35% - 60%", "cod_rto_pct": "15% - 35%", "cm3_margin_pct": "8% - 22%"},
        hidden_operational_leaks=["Unadjusted Meta/Google CAC divided by gross orders instead of delivered-only orders", "High-RTO couriers triggering fake 'Customer Not Available' NDR scans", "Volumetric shipping weight slabs inflating courier bills by 20-35%"],
        human_behavior_mechanics=["Tier-2/3 first-time buyers pick COD due to trust fear and cancel mentally if delivery crosses 4-5 days.", "Sudden overnight COD bans cut 25-40% genuine conversion instead of pushing users to prepaid — small ₹25-₹50 UPI discounts + OTP check convert fence-sitters cleanly."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["cod", "rto", "payment", "prepaid"], "action_pattern": "disable_cod_globally", "upstream_ripple_en": "Warehouse stock velocity drops suddenly, stalling planned OEM reorders.", "downstream_ripple_en": "Tier-2/3 trustworthy first-time buyers abandon checkout (-25% to -40% top-line drop).", "ripple_warning_hi": "पूरे देश में COD एक झटके में बंद करने से 25-40% असली ऑर्डर भी गिर जाते हैं — सिर्फ़ रिस्की पिनकोड/कूरियर पर OTP और UPI छूट लगाएँ।"},
            {"trigger_keywords": ["courier", "delay", "sla", "dispatch"], "action_pattern": "slow_courier_retention", "upstream_ripple_en": "Stuck transit ties up COD working capital remittance.", "downstream_ripple_en": "Every extra 2 days in transit spikes customer impulse-cancellation RTO by 5-12 percentage points.", "ripple_warning_hi": "डिलीवरी 2 दिन भी लेट होने पर ग्राहक का मन बदल जाता है और RTO तेज़ी से बढ़ता है।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Product COGS & OEM lead time missing — net CM3 margin per delivered order cannot be certified.", "सामान की असल खरीद कीमत (COGS) न होने से असली शुद्ध मुनाफ़ा (CM3) केवल अनुमान रहेगा।"),
            "inbound_inventory_storage": ("Warehouse SKU stock & damaged-return restock rates are outside this file.", "वेयरहाउस स्टॉक और वापस आए माल की सही हालत (sellable vs damaged) अलग शीट में देखनी होगी।"),
            "core_production_fulfillment": ("Courier NDR call recordings & pin-code SLA breach logs explain why fake RTOs happen.", "कूरियर NDR कॉल लॉग और पिनकोड वार देरी न होने से नकली RTO की वजह छिपी रहती है।"),
            "sales_channel_pricing": ("Meta/Google ad spend & creative CTR are required to measure Delivered-ROAS cleanly.", "एड्स खर्च (CAC/ROAS) जुड़ा न हो तो कौन सा विज्ञापन RTO ग्राहक ला रहा है यह नहीं दिखेगा।"),
            "billing_cash_aftersales": ("Reverse freight invoices & courier weight disputes determine hidden cash leak.", "रिवर्स कूरियर बिल और वजन विवाद का पैसा अलग कूरियर चालान से मिलाना होगा।"),
        },
    ),

    "b2b_wholesale_udhaar": _bokg_make_vertical(
        vertical_id="b2b_wholesale_udhaar",
        title_en="B2B Wholesale, Trade Distribution & Credit (Udhaar / DSO)",
        title_hi="B2B थोक व्यापार, डिस्ट्रीब्यूशन और उधारी (Udhaar/DSO)",
        linked_playbooks=["b2b_wholesale_udhaar", "b2b_wholesale"],
        schema_signals=["udhaar", "dso", "days_overdue", "dpd", "receivable", "outstanding", "credit_limit", "dealer", "distributor", "gstin", "tally", "ledger", "voucher", "credit_days", "invoice_status"],
        sourcing_en="Bulk stock is sourced from factories, mills, or agricultural mandis via bulk Lorry Receipts (LR), often financed on CC/OD limits with 7-21 day supplier settlements.",
        sourcing_hi="माल बड़े मिल, फैक्ट्री या मंडी से ट्रक/LR द्वारा थोक में खरीदा जाता है, जहाँ सप्लायर को 7-21 दिन में भुगतान व बैंक CC/OD लिमिट का उपयोग होता है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Bulk Procurement & Mill Contracts", "मिल/मंडी से थोक खरीद", "Lock bulk volume rates, seasonal hedging, and inward freight negotiation.", "थोक रेट लॉक करना, मौसमी स्टॉक खरीद और भाड़ा तय करना।", ["purchase", "mill", "supplier", "cogs", "freight_in", "bulk_qty"], ["Over-leveraged bulk inventory when market rates drop", "Delayed mill dispatch"], ["Working capital CC interest while stock awaits haulage", "Grade variation disputes"]),
            _bokg_stage("inbound_inventory_storage", "Godown Stock & Batch Aging", "गोदाम भंडारण व एजिंग", "Bulk pallet stacking, moisture/spoilage checks, and slow-moving lot liquidation.", "गोदाम रखरखाव, नमी/खराबी बचाव और पुराने लॉट निकालना।", ["godown", "warehouse", "batch", "lot", "aging", "weight"], ["Godown space congestion on old batches", "Spoilage/breakage"], ["Bank interest on slow-aging lots", "Godown rent per stagnant ton"]),
            _bokg_stage("core_production_fulfillment", "Dealer Dispatch, E-Way Bill & LR", "डीलर डिस्पैच व ई-वे बिल", "Truck load consolidation, GST e-way bill compliance, and POD delivery sign-off.", "ट्रक लोडिंग, GST ई-वे बिल और डिलीवरी साइन-ऑफ (POD)।", ["dispatch", "lr_no", "eway", "truck", "qty", "weight", "route", "dealer"], ["Half-empty partial truckloads cutting margin", "Missing signed POD leading to payment disputes"], ["Detention/demurrage truck charges", "Disputed shortage deductions by dealers"]),
            _bokg_stage("sales_channel_pricing", "Dealer Slab Discounts & Credit Terms", "डीलर स्लैब रेट व उधारी शर्तें", "Balancing trade cash discounts (2/10 Net 30) vs 45-90 day udhaar credit expansion.", "नकद छूट बनाम 45-90 दिन उधारी की शर्तें व टारगेट इंसेंटिव तय करना।", ["credit_limit", "credit_days", "discount", "scheme", "sales_rep", "territory", "account_manager", "tier"], ["Field reps dumping end-of-month billing onto risky dealers", "Unenforced credit limit breaches"], ["Interest cost eaten by 90-day unpaid udhaar", "Margin lost to undocumented salesman rebates"]),
            _bokg_stage("billing_cash_aftersales", "Receivable Recovery, DSO & Bad Debt", "उधारी वसूली (DSO) व डूबा पैसा", "Monitoring 30/60/90+ DPD buckets, follow-up cadence, GST dispute reconciliation, and write-offs.", "30/60/90+ दिन की बकाया वसूली, GST विवाद निपटान व डूबे कर्ज पर रोक।", ["dso", "dpd", "days_overdue", "overdue", "outstanding", "receivable", "credit_note", "bad_debt", "collected"], ["Loyal dealers waiting silently while overdue ages >90d", "GST/shortage invoice holds blocking full payment"], ["14-18% p.a. hidden interest bleed on overdue bills", "Silent customer defection to competitors while old balance sits unpaid"]),
        ],
        cash_formula="Working Capital Lockup = (Overdue_Receivables × DSO / 365) + Godown_Stock_Days",
        cash_trap_en="A single 90-day overdue dealer wipes out the net margin of 4-6 paying dealers via bank CC interest (~14-18% p.a.) and bad-debt risk.",
        cash_trap_hi="एक बड़ा डिफॉल्टर डीलर जिसका पैसा 90 दिन अटका है, बैंक ब्याज (14-18% सालाना) और डूबने के जोखिम से 5 सही ग्राहकों का पूरा मुनाफ़ा खा जाता है।",
        working_capital_days="45 - 110 days",
        unit_economics_formula="Net Dealer Margin = Trade_Margin - (Credit_Days / 365 × Cost_of_Capital) - Expected_Bad_Debt_Provision",
        benchmark_ranges={"dso_days": "30 - 55 days", "overdue_90_pct": "< 5%", "gross_trade_margin_pct": "6% - 16%"},
        hidden_operational_leaks=["Field sales teams rewarded on gross billing even when receivables turn 90+ days overdue", "Small disputed shortage/rate lines holding back 100% payment of huge invoices", "Dealers ordering elsewhere on cash while using you as a zero-interest bank"],
        human_behavior_mechanics=["Dealers pay whoever follows up firmly AND settles legitimate credit-note disputes within 7 days first.", "Cutting off shipments abruptly to a good dealer over a tiny disputed GST error burns the long-term relationship."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["credit_limit", "overdue", "udhaar", "dso", "hold"], "action_pattern": "abrupt_credit_freeze", "upstream_ripple_en": "Warehouse stock piles up if top-volume dealers freeze concurrently.", "downstream_ripple_en": "Dealers whose invoice delay is due to an unresolved GST/shortage dispute defect permanently to a rival distributor.", "ripple_warning_hi": "बिना छोटे विवाद (GST/शॉर्टेज) सुलझाए बड़े डीलर का माल एक साथ बंद करने से वह हमेशा के लिए कॉम्पिटिटर से जुड़ जाता है।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Supplier credit terms & bank CC/OD interest rate are absent — exact working-capital cost per invoice uses benchmark assumption.", "बैंक CC/OD ब्याज दर और सप्लायर उधारी के दिन न होने से ब्याज नुकसान का अनुमान केवल बेंचमार्क से लगता है।"),
            "inbound_inventory_storage": ("Godown batch age & damaged transit stock are outside the ledger.", "गोदाम में पुराने माल की उम्र और टूट-फूट अलग स्टॉक रजिस्टर में है।"),
            "core_production_fulfillment": ("Missing signed POD / LR proof makes payment disputes hard to spot in invoice totals alone.", "बिल के साथ डिलीवरी रसीद (POD/LR) न जुड़ने से अटके बिलों की असल वजह डेटा में नहीं दिखती।"),
            "sales_channel_pricing": ("Salesman verbal promises & off-invoice trade schemes often explain overdue delays.", "सेल्समैन द्वारा मौखिक तय की गई छूट शीट में नहीं होती।"),
            "billing_cash_aftersales": ("Cheque bounce logs & legal demand notices mark true bad-debt escalation.", "बाउंस चेक व कानूनी नोटिस की तारीखें वसूली की गंभीरता दिखाती हैं।"),
        },
    ),

    "manufacturing_scada": _bokg_make_vertical(
        vertical_id="manufacturing_scada",
        title_en="Industrial Manufacturing, Factory Floor, SCADA & Quality Control",
        title_hi="मैन्युफैक्चरिंग, फैक्ट्री प्रोडक्शन, SCADA व क्वालिटी कंट्रोल",
        linked_playbooks=["manufacturing_scada", "manufacturing_qc"],
        schema_signals=["rotational_speed", "tool_wear", "machine_failure", "torque", "air_temperature", "process_temperature", "udf", "twf", "hdf", "pwf", "osf", "rnf", "scrap", "yield", "fixed_acidity", "volatile_acidity", "oee"],
        sourcing_en="Raw materials, alloys, resins, chemical feedstock, or semi-finished sub-assemblies come from Tier-1/Tier-2 industrial vendors under spec tolerance certificates (COA/MTC) and 15-60 day MOQ lead times.",
        sourcing_hi="कच्चा माल, रसायन या पुर्जे Tier-1/Tier-2 सप्लायरों से क्वालिटी सर्टिफिकेट (COA) व 15-60 दिन के MOQ लीड-टाइम पर आते हैं।",
        stages=[
            _bokg_stage("sourcing_procurement", "Raw Feedstock Spec & Vendor QC", "कच्चा माल जांच व सप्लायर क्वालिटी", "Incoming batch lab assays, impurity screening, and raw vendor price escalation.", "कच्चे माल की लैब जांच, शुद्धता परीक्षण और सप्लायर रेट तय करना।", ["supplier", "batch", "lot", "grade", "acidity", "purity", "density", "moisture", "raw_cost"], ["Off-spec raw batch slipping past gate QC", "Single-vendor bottleneck delay"], ["Rework chemical/energy boost required to save off-spec inputs", "Emergency spot buying premium"]),
            _bokg_stage("inbound_inventory_storage", "WIP Buffer, Tooling & Calibration Store", "कच्चा भंडार, WIP व टूल्स", "Raw silo/ambient storage stability, cutting tool life crib, and sensor calibration.", "गोदाम तापमान/नमी नियंत्रण, कटिंग टूल्स लाइफ और मशीन सेंसर कैलिब्रेशन।", ["tool_wear", "tool", "calibration", "storage", "wip", "temperature", "humidity"], ["Humidity spoiling hygroscopic feedstock", "Delayed tool-crib replenishment"], ["Idle line downtime waiting for tool bits", "Raw material shelf degradation"]),
            _bokg_stage("core_production_fulfillment", "Shop Floor Processing, SCADA & Cycle Time", "फैक्ट्री उत्पादन, SCADA मशीनें व ऑपरेटर", "Controlling temperature, torque, RPM, chemical dosage, and preventive maintenance before breakdown.", "मशीन तापमान, टॉर्क, स्पीड (RPM) और टाइम पर टूल बदलना ताकि मशीन फेल न हो।", ["rotational_speed", "torque", "process_temperature", "air_temperature", "pressure", "rpm", "line", "shift", "machine", "type", "cycle_time"], ["High Torque × Tool_Wear compound overstrain failures", "Operator running past red-line speed for shift bonus"], ["Unplanned breakdown halting entire downstream line", "Heavy scrap batch dumps"]),
            _bokg_stage("sales_channel_pricing", "Contract Spec Fulfillment & Grading", "ग्रेडिंग, कस्टमर स्पेक्स व डिलीवरी टाइम", "Grading finished lots (Premium vs Standard vs Re-cut/Discount) and meeting OEM OTIF penalties.", "तैयार माल की ग्रेडिंग व OEM ग्राहक को समय पर डिलीवरी।", ["quality", "cut", "clarity", "rating", "tier", "contract", "otif", "oem", "price"], ["Premium grade downgrade to secondary discount lot", "Missed OEM JIT window"], ["Air-freight expedite cost paid by plant", "OEM chargeback penalties"]),
            _bokg_stage("billing_cash_aftersales", "Warranty Claims, Scrap Salvage & Plant ROI", "वारंटी क्लेम, स्क्रैप नुकसान व प्लांट ROI", "Comparing preventive tool-swap/QA cost vs catastrophic failure downtime & customer warranty recalls.", "रोकथाम खर्च (टूल बदलना/जांच) बनाम स्क्रैप, री-वर्क और वारंटी क्लेम का हिसाब।", ["machine_failure", "defect", "scrap", "rework", "warranty", "downtime", "maintenance_cost"], ["Zero preventive interlocks running machines till failure", "Triage gates throwing away passable batches (false scrap)"], ["Lost customer trust from field failure recall", "Capital burn in emergency spare air-shipping"]),
        ],
        cash_formula="Plant Cash Velocity = Raw_Material_Days + WIP_Production_Days + Finished_Dispatch_Days - Vendor_Payables",
        cash_trap_en="Maximizing machine speed/bonus shifts triggers compound tool-wear failures where 1 hour of unplanned breakdown costs 10x more than a preventive swap.",
        cash_trap_hi="शिफ़्ट टारगेट के लिए मशीनों को तय सीमा से तेज़ चलाने या टूल समय पर न बदलने से 1 घंटे का ब्रेकडाउन रोकथाम की तुलना में 10 गुना महँगा पड़ता है।",
        working_capital_days="35 - 90 days",
        unit_economics_formula="Net Manufacturing Margin = Good_Units × (Price - Raw_COGS - Conversion_Cost) - Scrap_Waste - Unplanned_Downtime_Loss",
        benchmark_ranges={"first_pass_yield_pct": "94% - 99.2%", "oee_pct": "65% - 85%", "unplanned_downtime_pct": "< 4%"},
        hidden_operational_leaks=["Rewarding operators on output volume only so they push Torque/RPM past red-line boundaries", "Using post-failure fault flags (`HDF`, `OSF`) in dashboards instead of upstream sensor triggers", "Over-tight inspection thresholds scrapping acceptable batches"],
        human_behavior_mechanics=["Shop-floor operators skip 10-minute preventive tool swaps near shift end if piece-rate pay penalizes stoppages.", "Tightening QA limits blindly slows lines and forces night-shift workarounds unless engineering balances yield vs false scrap."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["speed", "rpm", "torque", "tool_wear", "derate", "threshold"], "action_pattern": "blind_speed_reduction", "upstream_ripple_en": "WIP buffers before bottleneck machines back up if derated across all shifts unnecessarily.", "downstream_ripple_en": "Uniform throttling cuts hourly throughput on healthy Type-H/M runs; limit derating strictly to high-Torque × worn-tool risk bands.", "ripple_warning_hi": "हर मशीन की स्पीड हमेशा कम करने से उत्पादन घटता है — सिर्फ़ ज़्यादा टूल-वियर और हाई-टॉर्क ज़ोन में इंटरलॉक लगाएँ।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Raw vendor batch lot IDs & COA lab specs are needed to separate raw impurity from machine wear.", "कच्चे माल का वेंडर बैच नंबर न होने पर मशीन की खराबी बनाम खराब कच्चे माल का फर्क छिप जाता है।"),
            "inbound_inventory_storage": ("Spare-part availability & tool-crib lead times dictate real downtime length.", "स्पेयर पार्ट्स व टूल बदलने के इंतजार का समय अलग मेंटेनेंस लॉग में रहता है।"),
            "core_production_fulfillment": ("Sub-second PLC vibration/current logs supplement aggregated sensor rows.", "तेज़ PLC वाइब्रेशन लॉग औसत सेंसर रीडिंग से पहले खराबी दिखाते हैं।"),
            "sales_channel_pricing": ("OEM OTIF penalty & grade price-spread dictate true economic scrap threshold.", "ग्रेड गिरने या देर से सप्लाई का असली जुर्माना ERP कॉन्ट्रैक्ट से जुड़ता है।"),
            "billing_cash_aftersales": ("Hourly downtime cost + preventive tool cost are absent unless uploaded cleanly.", "मशीन बंद होने का प्रति-घंटा खर्च न होने से ROI केवल भौतिक घटनाओं में दिखेगा।"),
        },
    ),

    "qsr_cloud_kitchen": _bokg_make_vertical(
        vertical_id="qsr_cloud_kitchen",
        title_en="Restaurants, QSR, Cafes & Cloud Kitchen Operations",
        title_hi="रेस्टोरेंट, कैफ़े, QSR व क्लाउड किचन संचालन",
        linked_playbooks=["qsr_cloud_kitchen"],
        schema_signals=["restaurant", "table_booking", "online_order", "zomato", "swiggy", "dine_in", "dish", "menu", "kitchen", "prep_time", "tip", "smoker", "dinner", "lunch", "cuisines", "aggregate_rating"],
        sourcing_en="Perishable produce, dairy, meat, and dry pantry staples arrive daily/bi-daily from local wholesale mandis, dairy cooperatives, and foodservice distributors on 0-14 day credit.",
        sourcing_hi="सब्जी, डेयरी, मांस व सूखा राशन रोज़ या हर 2 दिन में मंडी और फूड डिस्ट्रीब्यूटर से नकद या 7-14 दिन की उधारी पर आता है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Daily Mandi & Vendor Purchasing", "ताज़ा मंडी खरीद व रेट", "Lock portion weights, daily spoilage grades, and seasonal ingredient cost buffers.", "सब्जी/कच्चे माल की ताज़गी, सही वज़न और मौसमी महंगाई पर नियंत्रण।", ["food_cost", "raw_material", "ingredient", "vendor", "cost"], ["Morning vendor short-weight", "Seasonal tomato/dairy inflation"], ["Unbilled kitchen waste on spoilt produce", "Emergency retail run price premium"]),
            _bokg_stage("inbound_inventory_storage", "Cold-Room Prep & Par-Level Stock", "कोल्ड स्टोरेज व मेन्यू प्रेप", "FEFO cold-room rotation, Friday/weekend batch prep mise-en-place, and zero stale leftovers.", "फ्रिज स्टॉक रोशन, वीकेंड पीक से पहले कटिंग/ग्रेवी तैयारी।", ["prep", "storage", "spoilage", "wastage", "stock", "shift"], ["Over-prep causing Sunday night dump", "Under-prep causing 8pm Friday out-of-stock"], ["Electricity compressor waste", "Cross-contamination throwaways"]),
            _bokg_stage("core_production_fulfillment", "Kitchen KDS Speed, Packaging & Service", "किचन स्पीड, पैकिंग व टेबल सर्विस", "Order fire-to-pack time under 12-18 mins, leak-proof packaging, and dine-in host hospitality.", "12-18 मिनट में खाना पैक, लीक-प्रूफ बॉक्स और डाइन-इन टेबल सर्विस।", ["day", "time", "wait", "prep_time", "kitchen", "table_booking", "online_order", "size", "smoker", "service"], ["Friday/Saturday dinner bottleneck overloading line cooks", "Spilled curry / cold fries in delivery"], ["Aggregator wrong-order penalty refunds", "Cancelled table turns from slow checks"]),
            _bokg_stage("sales_channel_pricing", "Dine-In vs Aggregator Mix & Menu Engineering", "डाइन-इन बनाम Zomato/Swiggy और मेन्यू मूल्य", "Managing 22-30% aggregator commission + ad-bid burn vs higher-margin direct dine-in/QR.", "Zomato/Swiggy के 22-30% कमीशन के मुकाबले डायरेक्ट डाइन-इन व हाई-मार्जिन कॉम्बो बढ़ाना।", ["total_bill", "price", "votes", "cuisines", "discount", "channel", "aggregator", "commission"], ["Selling 35%-cost dishes at 40% aggregator discount", "Deep-discount hunters never returning full-price"], ["Net negative margin on BOGO combo promos", "Sponsored listing spend exceeding ticket margin"]),
            _bokg_stage("billing_cash_aftersales", "Outlet Net Margin, Tips & Repeat Guests", "आउटलेट मुनाफ़ा, टिप व रिपीट ग्राहक", "Daily cash/UPI/aggregator payout audit, customer rating recovery, and staff tip retention.", "रोज़ाना गल्ला/ऐप पेआउट मिलान, 1-स्टार रिव्यू सुधार और स्टाफ़ रिटेंशन।", ["tip", "rating", "aggregate_rating", "net_profit", "margin", "refund", "complaint"], ["Late payout deductions from aggregator complaints", "High front-of-house churn hurting table tips"], ["Unreconciled aggregator TDS/penalties", "Rating drop killing organic discovery rank"]),
        ],
        cash_formula="Cash Cycle = Negative or 2-5 days (Dine-in pays instantly; aggregator settles weekly; vendor credit 3-10 days)",
        cash_trap_en="Boosting top-line via 30-40% Zomato/Swiggy discount coupons creates busy kitchens that lose cash on every packed box after food cost + packaging + 28% commission.",
        cash_trap_hi="ऐप पर 30-40% कूपन चलाकर ऑर्डर बढ़ाने से किचन तो व्यस्त दिखता है पर फूड कॉस्ट, पैकिंग व 28% कमीशन के बाद हर पार्सल पर जेब से पैसे जाते हैं।",
        working_capital_days="-2 to +10 days",
        unit_economics_formula="Outlet Contribution = Menu_Price - Raw_Food_Cost (28-35%) - Packaging - Aggregator_Commission (22-30%) - Promo_Share",
        benchmark_ranges={"food_cost_pct": "28% - 35%", "packaging_pct": "4% - 7%", "aggregator_take_pct": "22% - 30%"},
        hidden_operational_leaks=["Kitchen under-staffing on Friday/Saturday rush causing prep delays and 1-star cold-food penalties", "Subsidizing food delivery aggregators without separate higher online menu pricing", "High variance in portioning (extra cheese/oil) eroding food cost silently"],
        human_behavior_mechanics=["Hungry diners accept a 15-minute wait if communicated warmly at seating, but abandon/1-star silently at 35+ mins without updates.", "Overworked line cooks rush plating during Friday peaks causing quality & mistake spikes."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["discount", "online", "zomato", "swiggy", "promo", "commission"], "action_pattern": "aggregator_promo_spike", "upstream_ripple_en": "Cold-room prep surges for low-margin promo items, leaving fresh staples depleted for full-margin dine-in dinner.", "downstream_ripple_en": "Kitchen delays spike dine-in wait times and downgrade ratings on your profitable direct guests.", "ripple_warning_hi": "ऑनलाइन भारी छूट वाले ऑर्डर बढ़ने से किचन व्यस्त होकर डाइन-इन ग्राहकों की सर्विस धीमी करता है और मुख्य रेटिंग गिरती है।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Recipe-level raw food cost & wastage % are unrecorded — cannot compute dish-level contribution.", "डिश के हिसाब से कच्चे माल की लागत (Food Cost %) न होने से कौन सी डिश घाटे में बिक रही है यह बाहर रह जाता है।"),
            "inbound_inventory_storage": ("Daily cold-room spoilage & Friday evening stockouts sit in kitchen registers.", "रसोई में रोज़ खराब होने वाले माल व स्टॉकआउट की गिनती अलग किचन शीट में रहती है।"),
            "core_production_fulfillment": ("KOT fire-to-ready kitchen minutes pinpoint exact Friday bottleneck shifts.", "ऑर्डर बनने में लगे असल मिनट (KOT टाइम) से किचन रुकावट पकड़ में आती है।"),
            "sales_channel_pricing": ("Aggregator ad spend & sponsored clicks are billed on payout statements.", "ऐप एड खर्च और कमीशन कटौती अलग पेआउट स्टेटमेंट में दिखती है।"),
            "billing_cash_aftersales": ("Dish-level refund reasons ('missing item/spilled') explain rating drops.", "ग्राहक रिफंड का कारण (सामान छूटना/ठंडा खाना) रिव्यू डेटा को समझाता है।"),
        },
    ),

    "pharmacy_pharma_dist": _bokg_make_vertical(
        vertical_id="pharmacy_pharma_dist",
        title_en="Pharmacy, Medical Store, Stockist & Pharma Distribution",
        title_hi="फार्मेसी, मेडिकल स्टोर व दवा डिस्ट्रीब्यूशन",
        linked_playbooks=["retail_pos_inventory", "b2b_wholesale_udhaar"],
        schema_signals=["pharma", "medicine", "drug", "batch_no", "expiry_date", "ptr", "pts", "chemist", "stockist", "prescription", "rx", "tablet", "capsule", "molecule", "schedule_h"],
        sourcing_en="Medicines move from Pharma Manufacturers → CFA/Super-Stockist → City Stockist → Retail Chemist under strict DPCO/MRP caps, GST slabs, and batch expiry tracking.",
        sourcing_hi="दवाइयाँ कंपनी CFA → शहर स्टॉकिस्ट → मेडिकल स्टोर तक बैच नंबर, एक्सपायरी व तय PTR/PTS और कानूनी MRP के नियम से आती हैं।",
        stages=[
            _bokg_stage("sourcing_procurement", "Stockist Sourcing & Bonus Schemes", "स्टॉकिस्ट खरीद व बोनस स्कीम", "Balance 10+1 bonus deals against 9-12 month remaining shelf-life before accepting stock.", "बोनस स्कीम लेते वक्त दवा की बची एक्सपायरी (कम से कम 9-12 महीने) जांचना।", ["ptr", "pts", "stockist", "supplier", "scheme", "mrp", "purchase_cost"], ["Accepting near-expiry dump for free scheme strips", "Frequent distributor bounce on acute molecules"], ["Dead near-expiry capital locked on shelves", "Lost chronic prescription bill when 1 molecule is missing"]),
            _bokg_stage("inbound_inventory_storage", "Batch FEFO, Cold-Chain & Near-Expiry Alerts", "बैच FEFO, फ्रिज कोल्ड-चेन व एक्सपायरी", "Strict 90-day pre-expiry return window management and 2-8°C insulin/vaccine cold storage.", "90 दिन पहले एक्सपायरी वापसी करना व इंसुलिन/वैक्सीन के लिए 2-8°C कोल्ड-चेन बनाए रखना।", ["batch", "expiry", "expiry_date", "cold_chain", "temperature", "stock", "qty"], ["Missed 90-day stockist expiry return cutoff", "Power cut spoiling refrigerator biologics"], ["100% write-off loss on unreturnable expired batches", "Regulatory drug-inspector non-compliance"]),
            _bokg_stage("core_production_fulfillment", "Counter Dispensing & Generic Substitution", "पर्ची मिलान व विकल्प सुझाव", "Accurate molecule matching, Schedule-H compliance, and home delivery within 45 mins.", "डॉक्टर की पर्ची के सटीक सॉल्ट/विकल्प देना और बीमार मरीज़ को तेज़ होम डिलीवरी।", ["rx", "prescription", "pharmacist", "molecule", "salt", "substitute", "delivery", "wait"], ["Single missed Rx drug causing customer to buy entire ₹3,000 list next door", "Wrong dose dispensing risk"], ["Lost lifetime chronic patient value (diabetes/BP)", "Manual entry errors vs barcode scan"]),
            _bokg_stage("sales_channel_pricing", "Generic vs Branded Mix & Discount Matching", "जेनेरिक बनाम ब्रांडेड मार्जिन व छूट", "Protect retail margins (16-20% branded vs 45-65% ethical generic/OTC) instead of matching 18% online discounts on acute Rx.", "ब्रांडेड (16-20% मार्जिन) बनाम जेनेरिक/OTC में संतुलन; हर पर्ची पर 18% छूट देने से बचना।", ["discount", "margin", "generic", "branded", "otc", "loyalty", "sales", "price"], ["Giving 15-20% flat discount on low-margin branded drugs", "Ignoring high-margin wellness/OTC cross-sell"], ["Negative net store profit on heavy-discount chronic bills", "Credit-card/UPI fees eating 2% of razor-thin branded margins"]),
            _bokg_stage("billing_cash_aftersales", "Expiry Breakage Recovery & Chronic Refills", "एक्सपायरी क्लेम व मंथली रिफिल", "Collecting stockist expiry credit notes and automated 28-day WhatsApp refill nudges for chronic patients.", "स्टॉकिस्ट से एक्सपायरी क्रेडिट नोट वसूलना व बीपी/शुगर मरीज़ों को 28 दिन पर रिफिल याद दिलाना।", ["credit_note", "expired", "refund", "refill", "patient", "net_profit", "udhaar"], ["Stockist sitting on unsettled expiry credit notes", "Forgetting chronic 30-day refill reminders"], ["Silent churn to e-pharmacies on chronic refills", "Breakage capital loss"]),
        ],
        cash_formula="Cash Cycle = Inventory_Days (35-65d) + Chronic/Hospital_Credit_Days - Stockist_Credit_Days (14-21d)",
        cash_trap_en="Buying slow-moving specialty medicines without return agreements while handing out 15%+ discounts destroys cash flow and creates silent expiry write-offs.",
        cash_trap_hi="बिना एक्सपायरी वापसी समझौते के महँगी धीमी दवाइयाँ खरीदना और ऊपर से 15%+ छूट बाँटने से कैश एक्सपायर्ड माल में फँसकर डूब जाता है।",
        working_capital_days="25 - 60 days",
        unit_economics_formula="Net Rx Margin = (Brand_Mix × 18% + Generic_OTC_Mix × 50%) - Discount_% - Expiry_Writeoff_%",
        benchmark_ranges={"branded_margin_pct": "16% - 20%", "generic_otc_margin_pct": "40% - 65%", "expiry_writeoff_pct": "< 1.5%"},
        hidden_operational_leaks=["Missing 90-day pre-expiry stockist return cutoff turning recoverable stock into 100% loss", "Matching online 18% discounts on 18%-margin branded strips leaving 0% net after rent/salary", "Bounce loss when 1 missing medicine loses the entire 8-item monthly prescription"],
        human_behavior_mechanics=["Patients rarely switch chemists for price alone once trusted, but leave immediately if an urgent evening prescription has 1 missing medicine.", "Chronic patients refill reliably on day 27-29 if gently reminded on WhatsApp before running out."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["discount", "margin", "branded", "rx"], "action_pattern": "blanket_rx_discount", "upstream_ripple_en": "Stocking fast branded lines creates high working-capital turnover with razor-thin gross profit.", "downstream_ripple_en": "Flat 15%+ Rx discounts drop store profit negative unless paired with OTC/wellness basket attachment.", "ripple_warning_hi": "ब्रांडेड दवा पर 15%+ छूट देने से दुकान का किराया व सैलरी नहीं निकलती — केवल मंथली क्रॉनिक रिफिल व जेनेरिक मिक्स से संतुलन रखें।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("PTR purchase rates vs scheme free-goods affect true landing margin heavily.", "असली खरीद रेट (PTR) और फ्री-स्कीम अलग खरीद बिल में होते हैं।"),
            "inbound_inventory_storage": ("Batch expiry dates & fridge logs are essential to catch looming 90-day expiry losses.", "बैच एक्सपायरी तारीख न होने से अगले 90 दिन में खराब होने वाला माल नहीं दिखता।"),
            "core_production_fulfillment": ("Rx 'bounce register' (missed prescriptions) reveals hidden lost sales.", "दुकान पर जो दवा नहीं मिली (Bounce Register) उसका डेटा न होने से छूटी बिक्री छिपी रहती है।"),
            "sales_channel_pricing": ("E-pharmacy local promo pressure vs walk-in trust dynamics sit outside POS bills.", "ऑनलाइन फार्मेसी के लोकल ऑफर और मरीज़ के भरोसे का संदर्भ बाहर रहता है।"),
            "billing_cash_aftersales": ("Unsettled distributor expiry credit notes lock cash silently.", "डिस्ट्रीब्यूटर के पास अटके एक्सपायरी क्रेडिट नोट अलग लेजर में मिलते हैं।"),
        },
    ),

    "apparel_fashion_retail": _bokg_make_vertical(
        vertical_id="apparel_fashion_retail",
        title_en="Apparel, Fashion, Footwear & Lifestyle Retail",
        title_hi="कपड़ा, फ़ैशन, जूते व लाइफस्टाइल रिटेल",
        linked_playbooks=["d2c_marketplace", "retail_pos_inventory"],
        schema_signals=["apparel", "garment", "fabric", "size", "sleeve", "fit", "collar", "footwear", "shoe_size", "collection", "season", "style_id", "alteration", "lookbook"],
        sourcing_en="Styles come from seasonal fabric mills → cutting/stitching job-workers or OEM garment factories 45-120 days ahead of festive/weather seasons.",
        sourcing_hi="डिज़ाइन, कपड़ा मिल और सिलाई कारखानों/जॉब-वर्क से सीज़न/त्योहार से 45-120 दिन पहले एडवांस प्लानिंग में बनकर आते हैं।",
        stages=[
            _bokg_stage("sourcing_procurement", "Fabric Sourcing & Seasonal Design Commit", "कपड़ा खरीद व सीज़नल डिज़ाइन", "Lock fabric GSM/shrinkage specs, MOQ per colorway, and 60-90 day production lead times.", "कपड़े की क्वालिटी, कलर-रन व सीज़न से पहले प्रोडक्शन तय करना।", ["fabric", "style", "supplier", "cogs", "moq", "vendor"], ["Long factory delays missing Diwali/Wedding peak", "Color bleed or shrinkage fabric defect"], ["Sampling & dead fabric roll waste", "Air-freight rush charges on late drops"]),
            _bokg_stage("inbound_inventory_storage", "Size-Ratio Broken Sets & Season Aging", "साइज़ अनुपात (S/M/L/XL) व डेड सीज़न", "Maintaining size curve balance (S-XXL); once M & L sell out, leftover XS/XXL stall sell-through.", "हर डिज़ाइन में S-M-L-XL साइज़ संतुलन — बीच के साइज़ खत्म होते ही बाकी साइज़ फँस जाते हैं।", ["size", "color", "qty", "inventory", "season", "warehouse", "stock"], ["Broken size curves locking 35% of capital", "Last-season colors aging beyond 120 days"], ["Heavy end-of-season clearance losses", "Warehouse binning errors on close shades"]),
            _bokg_stage("core_production_fulfillment", "Size Guidance, Alteration & Pack Finish", "सही साइज़ गाइड, ऑल्टरेशन व पैकिंग", "Pre-purchase fit guides, quality thread/zip checks, and crisp presentation.", "खरीदने से पहले सटीक साइज़ चार्ट, सिलाई/ज़िप जांच व साफ पैकिंग।", ["fit", "alteration", "tailor", "dispatch", "courier", "quality"], ["Inconsistent sizing between two vendors under same brand", "Stain/button defects forcing returns"], ["Repeat exchange shipping cycles", "Store alteration bottlenecks on weekends"]),
            _bokg_stage("sales_channel_pricing", "Full-Price Sell-Through vs EOSS Markdown", "फ़ुल-प्राइस बिक्री बनाम एंड-ऑफ़-सीज़न सेल", "Achieve >=65% full-price sell-through in first 8 weeks before steep EOSS markdowns kick in.", "शुरुआती 8 हफ़्तों में ज़्यादा माल फ़ुल रेट पर बेचना ताकि भारी डिस्काउंट सेल में कम माल बचे।", ["mrp", "discount", "markdown", "price", "sales", "collection", "campaign", "channel"], ["Discounting fresh arrivals too early", "Heavy catalog return styles pushed aggressively via ads"], ["Brand equity erosion from permanent sale tags", "Meta ads pushing styles with 40% fit return rate"]),
            _bokg_stage("billing_cash_aftersales", "Fit-Issue Returns, Exchanges & Wardrobe Churn", "फ़िटिंग रिटर्न, एक्सचेंज व रिफ़ंड", "Track 'Size too small/large' vs 'Color/fabric mismatch' to prevent serial returners & wardrobe rentals.", "खराब फिटिंग बनाम कपड़ा क्वालिटी के कारण हो रहे रिटर्न अलग कर सीरियल रिटर्नर पर कंट्रोल।", ["returned", "return_reason", "exchange", "refund", "rto", "net_profit", "margin"], ["Wardrobing (worn once & returned after weekend)", "High reverse logistics burn on wrong size charts"], ["Dry-clean/repack write-off on returned garments", "Size-level profit illusion before return deduction"]),
        ],
        cash_formula="Cash Cycle = Fabric_Lead (45d) + Shelf_Hold (60-120d) - Supplier_Credit",
        cash_trap_en="Buying deep quantities of trendy styles with wide size curves leaves 30-40% cash trapped in broken XS/XXL leftovers that must be dumped below cost.",
        cash_trap_hi="हर स्टाइल में गलत साइज़ अनुपात मंगवाने से M/L तो तुरंत बिक जाते हैं पर 30-40% पूँजी बचे हुए XS/XXL कपड़ों में फँसकर सेल में सस्ते बेचने पड़ते हैं।",
        working_capital_days="60 - 150 days",
        unit_economics_formula="Net Style Profit = Gross_Revenue × (1 - Return_Rate) - Total_Purchased_Units_Cost - Reverse_Logistics - EOSS_Writeoff",
        benchmark_ranges={"gross_margin_pct": "55% - 72%", "ecomm_return_pct": "18% - 35%", "full_price_sellthrough": "60% - 75%"},
        hidden_operational_leaks=["Celebrating top-selling designs by gross dispatch while forgetting 38% size-fit returns wipe out net profit", "Broken size ratio locking working capital on non-core sizes", "Vendors silently changing fabric GSM or stitching template mid-season"],
        human_behavior_mechanics=["Online shoppers order 2 sizes intending to return 1 when size charts feel vague.", "Store shoppers rarely buy broken-size clearance racks unless styled cleanly or paired with alterations."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["return", "size", "fit", "exchange"], "action_pattern": "scale_high_return_style", "upstream_ripple_en": "Reordering a 'bestseller' with a broken size template scales defective sizing inventory.", "downstream_ripple_en": "Every 10% jump in fit returns slashes net style contribution by 20-35% via reverse freight and damaged repackaging.", "ripple_warning_hi": "जिस डिज़ाइन पर ज़्यादा ऑर्डर आ रहे हैं अगर उसमें फिटिंग रिटर्न ज़्यादा है तो री-ऑर्डर करने पर नुकसान दोगुना होगा।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Vendor-by-vendor fabric defect & factory delay metrics live outside sales CSVs.", "किस कारखाने का कपड़ा या सिलाई खराब आ रही है यह सिर्फ़ बिक्री डेटा में नहीं दिखता।"),
            "inbound_inventory_storage": ("Broken size counts (S/M/L/XL availability) determine whether a drop in sales is demand-drop or missing M/L sizes.", "साइज़-वाइज बचा स्टॉक न देखने पर यह पता नहीं चलता कि बिक्री मांग कम होने से गिरी या M/L साइज़ खत्म होने से।"),
            "core_production_fulfillment": ("Size chart mismatch logs vs tailor alteration queue track fit reality.", "स्टोर ऑल्टरेशन और सटीक साइज़ गाइड डेटा रिटर्न घटाने की कुंजी है।"),
            "sales_channel_pricing": ("Paid ad spend per style vs EOSS liquidation discounts determine realized margin.", "स्टाइल-वाइज एड खर्च और सीज़न-अंत छूट अलग शीट में देखनी होगी।"),
            "billing_cash_aftersales": ("Specific size return reasons ('Too tight'/'Fabric cheap') separate design flaws from wardrobing.", "रिटर्न का सटीक कारण बताता है कि दिक्कत साइज में है या कपड़े में।"),
        },
    ),

    "electronics_durables": _bokg_make_vertical(
        vertical_id="electronics_durables",
        title_en="Electronics, Mobiles, Appliances & Consumer Durables",
        title_hi="इलेक्ट्रॉनिक्स, मोबाइल व होम अप्लायंस व्यवसाय",
        linked_playbooks=["retail_pos_inventory", "d2c_marketplace"],
        schema_signals=["imei", "serial_no", "warranty", "brand_support", "refurb", "doa", "battery", "electronics", "appliance", "installation", "model_no", "price_protection"],
        sourcing_en="High-ticket serialized units come from National Brand Distributors or OEMs on tight 5-12% gross margins with strict IMEI/serial scan tracking and zero-damage transit insurance.",
        sourcing_hi="महँगे मोबाइल व अप्लायंस नेशनल डिस्ट्रीब्यूटर या OEM से केवल 5-12% कम मार्जिन पर कड़े IMEI/सीरियल नंबर ट्रैकिंग और ट्रांजिट बीमा के साथ आते हैं।",
        stages=[
            _bokg_stage("sourcing_procurement", "Brand Allocation & Price-Drop Protection", "ब्रांड खरीद व प्राइस-ड्रॉप सुरक्षा", "Verify serial allocation, MOP compliance, and written brand price-drop protection credits.", "सीरियल नंबर आवंटन व कंपनी के रेट गिरने पर प्राइस-प्रोटेक्शन क्रेडिट सुनिश्चित करना।", ["dealer_price", "mop", "cogs", "brand", "model", "supplier"], ["Distributor forcing slow accessories/models in bundles", "Brand cutting MOP right after you stocked deep"], ["Slow price-drop credit claim settlements", "Dead accessories inventory"]),
            _bokg_stage("inbound_inventory_storage", "Serialized High-Value Vault & Aging", "सीरियल सुरक्षा व तेज़ एजिंग", "Every 90-day shelf hold risks instant tech obsolescence (new generation launch).", "90 दिन से ज़्यादा पुराना मॉडल रुकते ही नया वर्ज़न आने से कीमत सीधे गिर जाती है।", ["imei", "serial", "aging", "warehouse", "stock", "qty"], ["High-ticket cash stuck in previous-gen phones", "Box damage voiding new-sale price"], ["Obsolescence markdown wipeout (15-25%)", "Insurance/theft exposure"]),
            _bokg_stage("core_production_fulfillment", "Anti-Fraud Seal Inspection & Installation", "सील्ड बॉक्स जांच व होम इंस्टॉलेशन", "Open-box delivery video/OTP verification, brand technician installation, and zero transit breakage.", "ओपन-बॉक्स OTP डिलीवरी व समय पर ब्रांड इंस्टॉलेशन ताकि DOA विवाद न हो।", ["installation", "courier", "open_box", "damage", "doa", "service_center"], ["Transit LCD/panel breakage", "Wrong/empty-box customer fraud"], ["Delayed installation causing buyer cancellation", "Open-box customer rejection without fault"]),
            _bokg_stage("sales_channel_pricing", "No-Cost EMI, Bank Cashback & Accessory Attach", "EMI/बैंक ऑफ़र व एक्सेसरी क्रॉस-सेल", "Phone/TV margin is 6-10% (EMI subvention eats 2-4%); real store profit comes from accessories, extended warranties & attach.", "मेन डिवाइस पर सिर्फ़ 6-10% मार्जिन होता है (EMI खर्च काटने के बाद असली कमाई कवर, हेडफ़ोन और वारंटी प्लान से बनती है)।", ["emi", "cashback", "subvention", "accessory", "warranty_plan", "discount", "price", "sales"], ["Absorbing bank EMI subvention out of dealer margin", "Selling bare devices with 0% accessory/care attach"], ["Razor-thin/negative net after EMI + delivery", "Online flash-sale price undercutting MOP"]),
            _bokg_stage("billing_cash_aftersales", "DOA Replacement, Warranty & Claims", "DOA रिप्लेसमेंट व ब्रांड क्लेम", "Collect Dead-on-Arrival (DOA) brand swap notes quickly and audit false damage returns.", "खराब निकली यूनिट (DOA) पर कंपनी से तुरंत क्रेडिट नोट लेना व फेक रिटर्न रोकना।", ["doa", "warranty", "repair", "returned", "refund", "claim", "net_profit"], ["Open-box DOA units rejected by brand over missing seal/video", "Delayed distributor claim reimbursement"], ["Capital locked in refurb write-downs (25-40% haircut)", "Customer chargebacks on EMI disputes"]),
        ],
        cash_formula="Cash Cycle = Obsolescence-Sensitive_Inventory (20-45d) + Bank/EMI_Settlement (2-7d) - Brand_Credit (7-21d)",
        cash_trap_en="Electronics carry tiny 6-12% gross margins; just 3% DOA/refurb returns OR absorbing uncompensated EMI subvention + price drops turns profit negative fast.",
        cash_trap_hi="इलेक्ट्रॉनिक्स में मार्जिन बहुत कम (6-12%) होता है — ऐसे में 3% रिटर्न/टूट-फूट या EMI ब्याज जेब से देने पर पूरा मुनाफ़ा खत्म हो जाता है।",
        working_capital_days="18 - 50 days",
        unit_economics_formula="Net Unit Profit = Device_Margin (6-10%) + Accessory/Warranty_Attach - EMI_Subvention - DOA_Refurb_Haircut",
        benchmark_ranges={"device_gross_margin_pct": "6% - 12%", "accessory_attach_margin_pct": "35% - 60%", "refurb_haircut_pct": "20% - 35%"},
        hidden_operational_leaks=["Unclaimed brand price-protection & DOA credits sitting uncollected", "Merchant absorbing bank Zero-Cost EMI subvention without accessory upsell", "Previous-generation models aging past 60 days without gradual markdown"],
        human_behavior_mechanics=["Shoppers willingly add extended warranty + tempered glass/cover at point of excitement if bundled transparently.", "Delayed home installation (>48h) turns thrilled appliance buyers into angry returners."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["emi", "discount", "subvention", "price"], "action_pattern": "unprotected_device_discount", "upstream_ripple_en": "Dealer purchase cost and MOP rules stay rigid while EMI subvention + price cuts come directly out of dealer spread.", "downstream_ripple_en": "Discounted bare-device volume grows while net cash margin drops near zero unless paired with accessories/extended care.", "ripple_warning_hi": "बिना एक्सेसरी/वारंटी अटैच के डिवाइस पर अतिरिक्त छूट या EMI खर्च उठाने से बिक्री बढ़ने पर भी नकद मुनाफ़ा शून्य या नेगेटिव हो जाता है।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Brand sellout incentives, price-protection credits & IMEI buyback rebates live outside basic POS sales.", "ब्रांड से मिलने वाले प्राइस-प्रोटेक्शन व टारगेट इंसेंटिव अलग क्रेडिट नोट लेजर में होते हैं।"),
            "inbound_inventory_storage": ("Model launch dates & shelf-age alerts pinpoint imminent obsolescence markdown risk.", "मॉडल कितने दिन से शेल्फ पर पड़ा है यह न देखने से प्राइस-ड्रॉप रिस्क छिपा रहता है।"),
            "core_production_fulfillment": ("Installation SLA delays & open-box delivery logs drive DOA disputes.", "इंस्टॉलेशन देरी और ओपन-बॉक्स वीडियो प्रूफ रिजेक्शन विवाद तय करते हैं।"),
            "sales_channel_pricing": ("Bank EMI subvention split (Brand vs Dealer) drastically alters net deal margin.", "EMI ब्याज खर्च कंपनी दे रही है या दुकानदार — यह तय किए बिना मुनाफ़ा अधूरा है।"),
            "billing_cash_aftersales": ("Unsettled DOA service-center claims turn working capital into dead assets.", "सर्विस सेंटर पर अटके DOA दावे पूँजी अटकाते हैं।"),
        },
    ),

    "logistics_3pl_fleet": _bokg_make_vertical(
        vertical_id="logistics_3pl_fleet",
        title_en="Logistics, Trucking, 3PL Freight, Urban Mobility & Aviation Operations",
        title_hi="लॉजिस्टिक्स, ट्रांसपोर्ट, फ़्लीट, कैब व एयरलाइन ऑपरेशंस",
        linked_playbooks=["logistics_3pl_fleet"],
        schema_signals=["dep_delay", "arr_delay", "tailnum", "carrier", "flight", "airport", "dropoff_borough", "pickup_borough", "taxi", "distance", "deadhead", "truck", "fuel_cost", "toll_cost", "freight_revenue", "risk_classification"],
        sourcing_en="Fleet capacity is owned/leased trucks, owner-operator brokers, or aircraft rotations powered by daily diesel/ATF fuel, tolls, driver crews, and scheduled hub slots.",
        sourcing_hi="फ्लीट में खुद के या लीज/अटैच ट्रक, कैब व विमान शामिल हैं जिनका रोज़ाना संचालन डीजल/ईंधन, टोल, ड्राइवर भत्ता व हब स्लॉट पर चलता है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Fleet Leasing, Fuel Contracts & Hub Slots", "वाहन लीज, ईंधन व हब स्लॉट", "Secure fleet capacity, fuel card discounts, and carrier hub gate assignments.", "ट्रक/फ्लीट अनुबंध, डीजल कार्ड छूट व हब लोडिंग स्लॉट।", ["carrier", "fleet", "vehicle", "fuel", "lease", "origin", "hub", "airport"], ["Over-reliance on high-failure regional carriers", "Unhedged spot diesel/fuel spikes"], ["Subcontractor empty-mile deadhead surcharges", "Idle leased vehicle fixed EMI"]),
            _bokg_stage("inbound_inventory_storage", "Dock Staging, Load Consolidation & Turnaround", "डॉक लोडिंग व टर्नअराउंड तैयारी", "Consolidate partial loads cleanly and maintain maintenance readiness to prevent morning cascade.", "लोड पूरा भरकर ट्रक निकालना व समय पर मेंटेनेंस ताकि सुबह का शेड्यूल न बिगड़े।", ["load", "weight", "volume", "staging", "maintenance", "turnaround", "hour"], ["Late first-wave departure compounding all day", "Under-utilized partial truckloads"], ["Gate detention charges at shipper warehouse", "Fuel theft / pilferage"]),
            _bokg_stage("core_production_fulfillment", "Linehaul Routing, On-Time Dispatch & SLA", "रूटिंग, समय पर डिस्पैच व ट्रैकिंग", "Track dispatch wave timing (`hour >= 17`), congestion corridors, and cash vs digital fare friction.", "देर शाम के कंजेशन वेव व रूट के अनुसार समय पर डिस्पैच और डिजिटल पेमेंट।", ["dep_delay", "delay", "distance", "trip", "route", "zone", "dropoff_borough", "driver", "payment_type"], ["Evening cascading hub delay waves", "Brokered drivers refusing cashless routes / idling"], ["SLA delay penalties charged by B2B shippers", "Extra overtime/fuel burn in traffic jams"]),
            _bokg_stage("sales_channel_pricing", "Lane Pricing, Backhaul Matching & Surge", "लेन रेट, वापसी लोड (Backhaul) व सर्ज", "Price lanes with realistic return-load (backhaul) probability so trucks never return empty.", "जाते वक्त रेट में खाली वापसी (Deadhead) का जोखिम जोड़ना और वापसी लोड पक्का करना।", ["freight_revenue", "fare", "price", "lane", "contract", "rate", "surge"], ["Booking cheap one-way loads into deadhead return zones", "Fixed-price lanes ignoring weekend toll/fuel surges"], ["Deadhead empty return eating 100% of onward profit", "Cash fare leakage on unlogged local hops"]),
            _bokg_stage("billing_cash_aftersales", "POD Settlement, Claims & Detention Recovery", "POD बिलिंग, डैमेज क्लेम व कैश मिलान", "Reconcile signed PODs quickly, bill detention/waiting hours, and block cash leakage.", "डिलीवरी रसीद (POD) से बिलिंग, वेटिंग चार्ज वसूली व कैश चोरी पर रोक।", ["arr_delay", "pod", "claim", "penalty", "cash", "tip", "tolls", "net_margin"], ["Drivers/dispatchers losing PODs delaying invoice 45 days", "Uncollected waiting detention"], ["Cargo damage write-offs", "Cash collection pilferage"]),
        ],
        cash_formula="Cash Cycle = POD_Delay + Shipper_Payment (30-60d) vs Weekly_Fuel/Toll/Driver_Payout (0-7d)",
        cash_trap_en="Fuel, tolls, and driver cash leave weekly (Day 0-7) while shipper invoices pay in 45-60 days — delayed PODs or empty return backhauls starve cash instantly.",
        cash_trap_hi="डीजल, टोल और ड्राइवर का पैसा तुरंत नकद जाता है जबकि कंपनी से भाड़ा 45-60 दिन में मिलता है — खाली वापसी या POD में देरी से नकद पूँजी सूख जाती है।",
        working_capital_days="20 - 65 days",
        unit_economics_formula="Net Route Margin = Freight_Fare - Fuel_Cost - Tolls - Driver_Cost - Expected_Deadhead_Cost - Delay_Penalties",
        benchmark_ranges={"on_time_dispatch_pct": "82% - 94%", "empty_deadhead_pct": "< 15%", "net_route_margin_pct": "8% - 18%"},
        hidden_operational_leaks=["Evaluating forward lane profitability while ignoring empty deadhead return miles", "Treating post-event `arr_delay` as an upstream dispatch lever when only `dep_delay`/wave hour is controllable", "Evening wave (`hour >= 17`) absorbing unpadded turnaround cascade from morning hubs"],
        human_behavior_mechanics=["Drivers skip pre-trip maintenance near cutoff bonuses causing mid-route breakdowns later.", "Cash-heavy zones (`Queens` cash rides) create settlement lag and friction compared to prepaid/digital rails."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["delay", "dep_delay", "hour", "carrier", "turnaround"], "action_pattern": "morning_delay_cascade", "upstream_ripple_en": "Tightening hub turnaround padding without crew scheduling compresses maintenance inspections.", "downstream_ripple_en": "A 20-minute morning hub delay propagates across 3-4 subsequent evening legs (`hour >= 17`).", "ripple_warning_hi": "सुबह की सिर्फ़ 20 मिनट की देरी शाम तक पूरी चेन की 3-4 आगे की ट्रिप्स को लेट कर देती है।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Actual fuel/ATF per-trip cost & leased fleet EMI sit outside operational delay logs.", "डीजल/ईंधन खर्च व गाड़ी की EMI न होने से देरी का सही वित्तीय नुकसान नहीं दिखता।"),
            "inbound_inventory_storage": ("Dock gate wait minutes & empty deadhead return miles explain true fleet capacity waste.", "लोडिंग गेट पर इंतजार व खाली वापसी किलोमीटर असल क्षमता नुकसान दिखाते हैं।"),
            "core_production_fulfillment": ("Air-traffic / highway weather disruption flags distinguish carrier fault from external shock.", "मौसम या ट्रैफिक जाम का डेटा कूरियर/एयरलाइन की अपनी गलती को अलग करता है।"),
            "sales_channel_pricing": ("Shipper SLA penalty clauses quantify exact dollar cost per late hour.", "देरी पर लगने वाले कॉन्ट्रैक्ट जुर्माने की शर्तें फाइल में जोड़नी होंगी।"),
            "billing_cash_aftersales": ("Signed POD submission lag & driver cash-reconciliation variance track cash bleed.", "POD जमा होने में देरी और ड्राइवर कैश मिलान असली पेमेंट रुकावट दिखाता है।"),
        },
    ),

    "telecom_subscriptions": _bokg_make_vertical(
        vertical_id="telecom_subscriptions",
        title_en="Telecom, Fiber Broadband, OTT & Consumer Subscriptions",
        title_hi="टेलीकॉम, फाइबर ब्रॉडबैंड व कंज्यूमर सब्सक्रिप्शन",
        linked_playbooks=["telecom_subscriptions"],
        schema_signals=["internet_service", "internetservice", "monthly_charges", "monthlycharges", "tipo_contrato", "tipocontrato", "fiber_optic", "dsl", "paperless_billing", "electronic_check", "tech_support", "online_security", "contract", "tenure"],
        sourcing_en="Service runs over capital-intensive last-mile fiber/tower infrastructure, wholesale spectrum/bandwidth transit, and local installation technician contractors.",
        sourcing_hi="सेवा महँगे फाइबर/टावर नेटवर्क, बैंडविड्थ बैकबोन व लोकल इंस्टॉलेशन टीम/कॉन्ट्रैक्टर के ज़रिए ग्राहक के घर तक पहुँचती है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Network Backbone, Fiber Capex & Spectrum", "नेटवर्क बैकबोन व फाइबर क्षमता", "Deploy high-ARPU fiber density cleanly in serviceable towers & avoid overloaded cell nodes.", "मजबूत फाइबर/टावर क्षमता बिछाना ताकि पीक शाम के समय स्पीड न गिरे।", ["internet_service", "internetservice", "network", "fiber", "dsl", "tower"], ["Over-sold congested fiber nodes dropping evening speed", "Substandard third-party ONT routers"], ["Heavy network capex stranded in high-churn pockets", "Emergency truck-roll vendor fees"]),
            _bokg_stage("inbound_inventory_storage", "Router/ONT CPE Stock & Provisioning", "राउटर/CPE स्टॉक व लाइन एक्टिवेशन", "Pre-test routers, manage technician dispatch kit, and finish clean provisioning within 24 hours.", "राउटर की जांच और 24 घंटे में साफ इंस्टॉलेशन।", ["device", "router", "cpe", "activation", "onboarding", "partner"], ["Faulty router causing Week-1 dropouts", "Multi-day installation delay killing excitement"], ["CPE hardware unrecovered from Month-1 churners", "Repeat technician visit burn"]),
            _bokg_stage("core_production_fulfillment", "Months 1-6 Onboarding QoS & Support", "शुरुआती 6 माह की क्वालिटी व सपोर्ट", "Resolve speed drops, Wi-Fi dead-zones, and add-on security/tech-support during the critical first 180 days.", "पहले 6 महीने के अंदर वाई-फ़ाई व स्पीड समस्या सुलझाना व टेक सपोर्ट जोड़ना।", ["tenure", "tech_support", "online_security", "online_backup", "device_protection", "multiple_lines", "streaming"], ["Unresolved evening packet loss on flagship Fiber tiers", "Missing TechSupport/Security stickiness"], ["High early-tenure CAC lost before payback month 8-12", "Support call-center spike"]),
            _bokg_stage("sales_channel_pricing", "Contract Term Migration & Bundling", "मंथली से सालाना कॉन्ट्रैक्ट व बंडलिंग", "Convert volatile `Month-to-month` plans via loyalty perks, OTT bundles, and 1-Year/2-Year rate locks.", "महीने-दर-महीने वाले ग्राहकों को बंडल/डिस्काउंट के साथ 1-2 साल के कॉन्ट्रैक्ट पर लाना।", ["contract", "tipo_contrato", "monthly_charges", "total_charges", "plan", "tier", "bundle"], ["Mistakenly halting flagship high-ARPU `Fiber optic` sales because raw churn % looks higher", "Under-pricing Month-to-month with zero lock-in benefits"], ["Premature blanket discounts eroding loyal 2-year ARPU", "High-CAC price-hoppers churning right after promo ends"]),
            _bokg_stage("billing_cash_aftersales", "Auto-Pay Migration, Dunning & Recovery", "ऑटो-पे बिलिंग, वसूली व विन-बैक", "Eliminate manual `Electronic check` friction by shifting users onto Card/Bank Auto-Pay + gentle pre-due reminders.", "मैनुअल चेक/बिल भुगतान की झंझट खत्म करके ऑटो-पे अपनाना ताकि अनैच्छिक चर्न रुके।", ["payment_method", "paperless_billing", "electronic_check", "churn", "exited", "arpu"], ["Manual electronic-check bill shock & missed-date involuntary disconnect", "Zero dunning retry before line cut"], ["Written-off unpaid final month bills", "Lost 24-month LTV from preventable billing drops"]),
        ],
        cash_formula="Payback Horizon = Upfront_CAC_&_Router_Cost (Months 1-7) recovered slowly over Months 8-24 ARPU",
        cash_trap_en="If flagship `Fiber optic` Month-to-month customers churn in Months 1-6 due to router QoS or billing friction before paying back installation + CAC, every new signup loses money.",
        cash_trap_hi="अगर प्रीमियम `Fiber optic` ग्राहक पहले 6 महीने के अंदर ही खराब क्वालिटी या मंथली बिल की झंझट से छोड़ जाएँ, तो राउटर व कनेक्शन खर्च भी वसूल नहीं हो पाता।",
        working_capital_days="CAC Payback: 6 - 11 months",
        unit_economics_formula="Subscriber LTV = (Monthly_ARPU × Gross_Margin_% × Avg_Tenure_Months) - Installation_Router_CAC",
        benchmark_ranges={"monthly_churn_pct": "1.5% - 3.0%", "early_6mo_churn_hazard": "35% - 50% of churn", "fiber_arpu_premium": "1.6x - 2.4x DSL"},
        hidden_operational_leaks=["Naive analyst recommending 'stop Fiber Optic' instead of fixing QoS + Month-to-month lock-in", "`Electronic check` manual payers churning at 2-3x auto-pay peers", "Zero TechSupport / OnlineSecurity bundle attachment in Month 1"],
        human_behavior_mechanics=["New subscribers tolerate installation once, then judge reliability harshly in the first 60 days; 1 bad video-call evening triggers cancellation.", "Manual payers experience bill-shock every month they click 'Pay', whereas auto-pay removes monthly re-decision friction."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["fiber", "internetservice", "monthly_charges", "churn"], "action_pattern": "cut_high_arpu_flagship", "upstream_ripple_en": "Strands high-capacity fiber deployment investments and lowers utilization.", "downstream_ripple_en": "Pushing flagship users out collapses company ARPU and cash flow; fix Month-1 QoS & 1-Year migration instead.", "ripple_warning_hi": "चर्न देखकर हाई-ARPU फाइबर प्लान बंद करने से कंपनी की मुख्य कमाई टूट जाएगी — सर्विस क्वालिटी व एनुअल लॉक-इन सुधारें।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Installation + router hardware CAC per home dictates exact Month payback threshold.", "नया कनेक्शन व राउटर खर्च डेटा न होने से ब्रेक-ईवन महीना केवल अनुमान रहता है।"),
            "inbound_inventory_storage": ("Node congestion & packet-loss telemetry reveal whether churn is price or evening speed.", "शाम की इंटरनेट स्पीड व पैकेट-लॉस लॉग असल तकनीकी वजह दिखाते हैं।"),
            "core_production_fulfillment": ("First-90-day support tickets & technician revisit rates explain early-tenure departures.", "पहले 90 दिन की कस्टमर केयर शिकायतें चर्न का असली ट्रिगर होती हैं।"),
            "sales_channel_pricing": ("Competitor local fiber tariff drops explain price-driven exits.", "इलाके में कॉम्पिटिटर के सस्ते प्लान की जानकारी बाहर रहती है।"),
            "billing_cash_aftersales": ("Failed auto-pay vs voluntary cancel logs separate involuntary payment churn from dissatisfaction.", "ऑटो-पे फेल होना बनाम खुद सर्विस बंद करना अलग बिलिंग लॉग से पता चलता है।"),
        },
    ),

    "b2b_saas_devtools": _bokg_make_vertical(
        vertical_id="b2b_saas_devtools",
        title_en="B2B SaaS, Cloud Platforms & Developer APIs (B2D)",
        title_hi="B2B SaaS, क्लाउड प्लेटफ़ॉर्म व डेवलपर API बिज़नेस",
        linked_playbooks=["b2b_saas_devtools"],
        schema_signals=["saas", "arr", "mrr", "ndr", "seat", "seats", "active_users", "api_calls", "latency", "endpoint", "onboarding_days", "csm", "renewal", "subscription_tier", "plan_tier"],
        sourcing_en="Built via R&D engineering teams & powered upstream by cloud GPU/CPU compute, database clusters, and third-party APIs whose marginal egress/token costs scale with usage.",
        sourcing_hi="सॉफ़्टवेयर इंजीनियरिंग टीम द्वारा बनता है और क्लाउड सर्वर/GPU, डेटाबेस व थर्ड-पार्टी API लागत पर चलता है जो उपयोग के साथ घटती-बढ़ती है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Cloud Compute, GPUs & API Infrastructure", "क्लाउड सर्वर, GPU व API खर्च", "Manage cloud reserved instances, AI token routing, and egress bandwidth efficiency.", "क्लाउड बिल, AI टोकन रूटिंग व डेटा ट्रांसफर खर्च को काबू में रखना।", ["compute", "cloud_cost", "tokens", "latency", "uptime", "infra"], ["Heavy free-tier users burning GPU/AI cost", "Unmonitored API latency spikes (P99 > 2s)"], ["Zero-revenue sandbox/bot burn", "Unhedged on-demand cloud surge bills"]),
            _bokg_stage("inbound_inventory_storage", "Workspace Provisioning & Data Integrations", "अकाउंट सेटअप व डेटा कनेक्टर्स", "Accelerate Time-to-First-Value (TTFV < 14 days) with clean SSO, API keys & webhook setup.", "पहले 14 दिन में ग्राहक का डेटा व API जुड़वाकर पहला काम का नतीजा दिखाना।", ["onboarding", "ttfv", "integration", "api_key", "setup_days"], ["Accounts stalling in setup never reaching activation", "Complex enterprise security questionnaire delays"], ["High onboarding CSM hours wasted on non-activating trials", "Duplicate manual setup support"]),
            _bokg_stage("core_production_fulfillment", "Product Adoption, Seat Utilization & SLAs", "प्रोडक्ट इस्तेमाल, सीट एक्टिवेशन व स्पीड", "Monitor active seats vs paid seats, workflow stickiness, and P99 bug/error rates.", "खरीदी गई सीटों में से कितनी रोज़ इस्तेमाल हो रही हैं और सिस्टम कितना तेज व स्थिर है।", ["active_users", "seats", "usage", "feature", "error_rate", "tickets", "sla", "csm"], ["Shelfware (<30% paid seats active) 60 days pre-renewal", "Unresolved P1 enterprise bug"], ["Quiet sponsor exit leaving product unchampioned", "Support backlog driving renewal downgrade"]),
            _bokg_stage("sales_channel_pricing", "PLG Conversion, Tier Packaging & Expansion", "टियर पैकेजिंग, सीट विस्तार व प्राइसिंग", "Align usage/seat tiers so power users expand ARR automatically rather than churning over limits.", "सही प्लान स्ट्रक्चर जिससे ज़्यादा उपयोग करने वाली कंपनियाँ स्वतः अपग्रेड हों।", ["mrr", "arr", "acv", "plan_tier", "deal_size", "discount", "sales_channel", "account_tier"], ["Sales closing mismatched SMB/Enterprise deals via heavy Year-1 discounts", "Hard paywalls killing viral team adoption"], ["Year-2 renewal shock when heavy promo expires", "Channel commission burn on high-churn logos"]),
            _bokg_stage("billing_cash_aftersales", "Net Dollar Retention, Dunning & Renewal Saves", "रिन्यूअल, डनिंग व NDR विस्तार", "Automate card dunning retries, flag contraction early at Day -90, and quantify expansion offsets.", "कार्ड एक्सपायरी फेल पर ऑटो-रिट्राई व रिन्यूअल से 90 दिन पहले कमजोर खातों की बचावट।", ["churn", "renewal", "contraction", "ndr", "payment_failed", "invoice"], ["Card expiration mistaken for product unhappiness", "Reactive renewal calls only 3 days before expiry"], ["High CAC payback stretched past 18 months", "Multi-seat contraction sliding unnoticed"]),
        ],
        cash_formula="Cash Cycle = Annual_Upfront (-300d cash positive!) vs Monthly_CC (+30d) against upfront Sales CAC",
        cash_trap_en="Paying big sales commissions upfront on discounted Monthly deals that fail onboarding within 90 days creates severe cash burn and sub-100% Net Dollar Retention.",
        cash_trap_hi="शुरू में सेल्समैन को मोटा कमीशन देकर सस्ते मासिक ग्राहक जोड़ना, जो पहले 90 दिन में सही सेटअप न होने से छोड़ जाएँ, कंपनी का पूरा कैश जला देता है।",
        working_capital_days="-120 to +45 days (depends on Annual Prepay vs Monthly)",
        unit_economics_formula="LTV / CAC = (ARPA × Gross_Margin_% / Logo_Churn) / (Sales_Marketing_Cost); Target NDR >= 110%",
        benchmark_ranges={"gross_margin_pct": "70% - 85%", "ndr_pct": "105% - 125%", "annual_churn_pct": "5% - 14%"},
        hidden_operational_leaks=["Paid-seat shelfware (<30% active users) masked until annual renewal cancellation", "Involuntary expired-card dunning failures mixed into product churn metrics", "Sales reps discounting heavily to close poorly fitting accounts (creates Simpson's mix distortion)"],
        human_behavior_mechanics=["If a champion leaves the buyer company and only 1 person used the tool, renewal cancels instantly.", "Teams keep tools that embed into daily Slack/email/billing habits and drop passive dashboards within 45 days."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["usage", "onboarding", "seat", "discount", "churn"], "action_pattern": "blind_renewal_discount", "upstream_ripple_en": "Cloud cost & CSM load remain constant while net ACV compresses permanently.", "downstream_ripple_en": "Offering discounts to un-activated 'shelfware' accounts delays churn by 1 quarter without fixing adoption.", "ripple_warning_hi": "जो ग्राहक सॉफ्टवेयर इस्तेमाल ही नहीं कर रहा उसे रिन्यूअल डिस्काउंट देने से चर्न टलता नहीं — पहले एक्टिव सीट और ऑनबोर्डिंग ठीक करें।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Per-tenant cloud/AI compute cost exposes hidden unprofitable power-users.", "प्रति-ग्राहक क्लाउड/AI सर्वर खर्च न जुड़ने से घाटे वाले हेवी यूज़र नहीं दिखते।"),
            "inbound_inventory_storage": ("Day-14 onboarding completion rate predicts Year-1 renewal best.", "पहले 14 दिन में सेटअप पूरा हुआ या नहीं, यह सालाना रिन्यूअल का सबसे बड़ा संकेत है।"),
            "core_production_fulfillment": ("Weekly Active / Paid Seat ratio reveals silent shelfware accounts.", "सक्रिय बनाम खरीदी गई सीटों का अनुपात ही असली उपयोग बताता है।"),
            "sales_channel_pricing": ("Sales rep commission clawback & promo expiry waves cause renewal cliffs.", "शुरुआती भारी छूट खत्म होते ही रिन्यूअल टूटने का डेटा सेल्स शीट से जुड़ता है।"),
            "billing_cash_aftersales": ("Executive champion turnover on buyer LinkedIn sits outside internal telemetry.", "ग्राहक कंपनी में प्रमुख अधिकारी (Champion) बदलना इंटरनल शीट में नहीं दिखता।"),
        },
    ),

    "fintech_credit_lending": _bokg_make_vertical(
        vertical_id="fintech_credit_lending",
        title_en="Banking, Consumer Lending, Credit Cards & FinTech Risk",
        title_hi="बैंकिंग, लोन पोर्टफोलियो, क्रेडिट कार्ड व फ़िनटेक रिस्क",
        linked_playbooks=["fintech_credit_lending"],
        schema_signals=[
            "loan_amnt", "loan_amount", "loan_status", "gross_approval", "sba_guaranteed_approval",
            "initial_interest_rate", "revolver_status", "collateral_ind", "term_in_months",
            "sba_district_office", "processing_method", "first_disbursement_date",
            "paid_in_full_date", "disbursement_gross", "int_rate", "dti", "fico",
            "credit_score", "not_fully_paid", "chgoff", "charge_off", "chargeoff",
            "default", "exited", "creditcard", "balance", "num_of_products",
            "numofproducts", "estimated_salary", "estimatedsalary",
        ],
        sourcing_en="Capital comes from retail CASA deposits, term deposits, or wholesale NBFC debt facilities carrying a Cost of Funds (6-11% p.a.) + KYC/bureau underwriting cost.",
        sourcing_hi="लोन देने की पूँजी ग्राहकों की जमा (CASA/FD) या बैंकों/बॉन्ड्स से 6-11% सालाना ब्याज (Cost of Funds) व KYC खर्च पर जुटाई जाती है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Cost of Funds & Deposit Base Stability", "जमा पूँजी (CASA/FD) व फंडिंग लागत", "Lower deposit churn (high-balance savings flight) to keep cost of funds cheap & stable.", "कम ब्याज वाली ग्राहक जमा (CASA/FD) बचाए रखना ताकि लोन बांटने की फंडिंग सस्ती रहे।", ["balance", "balance_amt", "tenure", "geography", "isactivemember", "deposit"], ["Silent high-balance depositor attrition (`Germany`, 2+ products)", "Expensive short-term wholesale borrowing"], ["Rising NIM squeeze from deposit flight", "Dormant account servicing fees"]),
            _bokg_stage("inbound_inventory_storage", "Bureau Underwriting, KYC & Fraud Screening", "क्रेडिट स्कोर, KYC व फ्रॉड जांच", "Verify income, DTI (`loan_to_income`), identity, and multi-bureau delinquency before disbursal.", "लोन देने से पहले असली कमाई, कर्ज अनुपात (DTI) व क्रेडिट इतिहास की जांच।", ["credit_score", "fico", "dti", "loan_to_income", "income", "annual_inc", "emp_length", "purpose"], ["Unverified stated income / fake employment", "High DTI / sub-prime risky interest tiers"], ["Bureau & underwriting drop-off loss on safe leads", "Emulator/identity fraud rings slipping through"]),
            _bokg_stage("core_production_fulfillment", "Disbursal, Pricing Tier & Credit Limit Mgmt", "लोन वितरण, ब्याज दर व लिमिट प्रबंधन", "Price risk accurately without trapping borrowers in toxic >19% APR debt-spirals or under-pricing.", "सही ब्याज दर व क्रेडिट लिमिट तय करना ताकि किस्त चुकाने योग्य रहे।", ["loan_amount", "int_rate", "installment", "term", "limit", "grade", "sub_grade"], ["Predatory high APR triggers adverse selection & default", "Blanket rigid caps rejecting good mid-tier borrowers"], ["Lost performing NIM interest revenue", "Under-utilized approved limits costing capital reserve"]),
            _bokg_stage("sales_channel_pricing", "Origination Channels & Product Cross-Sell", "DSA/चैनल पार्टनर व क्रॉस-सेल", "Monitor DSA/broker channel default spikes and prevent forced multi-product cross-sell churn.", "किस DSA/चैनल से खराब लोन आ रहे हैं और ज़्यादा प्रोडक्ट थोपने से ग्राहक नाराजगी रोकना।", ["channel", "dsa", "poutcome", "campaign", "numofproducts", "hascrcard", "age"], ["Brokers coaching risky applicants past checks", "3-4 forced bank products driving customer `Exited`"], ["Upfront DSA commissions paid on early default loans", "Cross-sell goodwill backlash"]),
            _bokg_stage("billing_cash_aftersales", "EMI Collections, NPA Recovery & LGD Control", "EMI वसूली, NPA रिकवरी व राइट-ऑफ़", "Nudge 1-15 DPD early before accounts harden into 90+ DPD NPA & costly legal/LGD losses.", "1-15 दिन की शुरुआती चूक पर ही कॉल/रिमाइंडर करके खाते को 90+ दिन NPA बनने से बचाना।", ["default", "not_fully_paid", "charge_off", "exited", "fraud", "recovery", "dpd"], ["Zero early-DPD restructuring before job shock hits", "Treating customer personal salary as bank P&L loss"], ["Provisioning & capital adequacy freeze", "Expensive legal/collection agency recovery fees"]),
        ],
        cash_formula="Cash Velocity = Loan_Tenure (12-60m) vs Deposit/Funding_Maturity — Asset-Liability mismatch causes liquidity crunch",
        cash_trap_en="Tightening underwriting cutoffs bluntly eliminates more profitable performing interest than saved defaults, while raising APR too high accelerates adverse selection.",
        cash_trap_hi="सख्त कटऑफ़ लगाकर बहुत ज़्यादा ग्राहकों को मना करने से ब्याज की असली कमाई बंद हो जाती है, और बहुत ऊँचा ब्याज लगाने से सिर्फ़ मजबूर/डिफ़ॉल्टर ग्राहक ही आते हैं।",
        working_capital_days="NIM Spread vs 12-60 month Loan Amortization",
        unit_economics_formula="Net Portfolio Yield = Performing_Interest_Income - Cost_of_Funds - (PD × EAD × LGD) - Origination_Cost",
        benchmark_ranges={"gross_npa_pct": "1.5% - 5.5%", "fraud_rate_pct": "< 0.8%", "cost_to_income_pct": "35% - 52%"},
        hidden_operational_leaks=["Confusing borrower `EstimatedSalary` or `Income` with bank dollar loss instead of `Loan_Amount × LGD`", "Rejecting 50% performing loans cleanly to prevent 4% bad loans without net NIM math", "DSA brokers gaming verification rules cleanly on fringe cohorts"],
        human_behavior_mechanics=["Borrowers experiencing temporary cashflow stress communicate and restructure in Days 1-15 if approached empathetically, but go dark once harsh recovery calls begin at 60+ DPD.", "Long-tenure high-balance bank customers defect silently when cross-sold redundant fee-heavy accounts."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["cutoff", "int_rate", "dti", "loan", "default", "underwriting"], "action_pattern": "over_tighten_underwriting", "upstream_ripple_en": "Idle deposits still accrue savings interest cost while loan disbursement shrinks.", "downstream_ripple_en": "Blanket rejections push quality borrowers to nimble fintech rivals, lowering average credit quality of the remaining pool.", "ripple_warning_hi": "बिना नेट ब्याज नुकसान गिने सख्त लोन नियम लगाने से अच्छे ग्राहक दूसरे बैंकों के पास चले जाते हैं और जमा पूँजी पर ब्याज का बोझ बना रहता है।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Cost of Funds (%) & deposit flight rate determine net spread above raw default %.", "फंड जुटाने की ब्याज लागत न होने से शुद्ध मुनाफ़ा (NIM) पूरा नहीं निकलता।"),
            "inbound_inventory_storage": ("Post-sanction bureau refresh & bank-statement cashflow volatility reveal hidden stress.", "लोन के बाद का बैंक स्टेटमेंट व ब्यूरो अपडेट असली रिस्क दिखाता है।"),
            "core_production_fulfillment": ("Historical Loss Given Default (LGD %) & recovery salvage cut gross default loss by 25-60%.", "संपत्ति बेचकर कितनी रिकवरी (LGD%) हुई यह जाने बिना कुल लोन रकम को ही नुकसान नहीं मानना चाहिए।"),
            "sales_channel_pricing": ("DSA / agent commission clawback & approval-delay drop-offs track channel health.", "एजेंट कमीशन और अप्रूवल देरी से भागे अच्छे ग्राहकों का डेटा बाहर है।"),
            "billing_cash_aftersales": ("Days-Past-Due (1-30 vs 90+ DPD) roll-rate tracks recovery intervention timing.", "1-30 दिन बकाया (Early DPD) की चाल न होने से वसूली का सही समय छिपता है।"),
        },
    ),

    "insurance_actuarial": _bokg_make_vertical(
        vertical_id="insurance_actuarial",
        title_en="Health, Motor & P&C Insurance Underwriting and Claims",
        title_hi="हेल्थ, मोटर व सामान्य इंश्योरेंस अंडरराइटिंग",
        linked_playbooks=["insurance_actuarial"],
        schema_signals=["policy_id", "policy_tenure", "is_claim", "claim", "premium", "smoker", "bmi", "deductible", "ncb", "vehicle_age", "segment", "airbags", "sum_insured", "charges", "policy_number", "policy_annual_premium", "policy_deductable", "total_claim_amount", "injury_claim", "property_claim", "vehicle_claim", "fraud_reported", "bodily_injuries", "umbrella_limit", "collision_type", "incident_severity"],
        sourcing_en="Insurers collect upfront annual premiums and pool risk across diverse cohorts backed by reinsurance treaties, TPA hospital/garage networks, and regulatory solvency reserves.",
        sourcing_hi="बीमा कंपनी ग्राहकों से सालाना प्रीमियम पहले जमा करती है और री-इंश्योरेंस व नेटवर्क अस्पताल/गैरेज के ज़रिए बड़े क्लेम का जोखिम बाँटती है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Reinsurance Treaties & Hospital/Garage Networks", "री-इंश्योरेंस व कैशलेस नेटवर्क", "Negotiate hospital tariffs, garage part caps, and catastrophe reinsurance stop-losses.", "नेटवर्क अस्पतालों/गैरेज के फिक्स रेट और बड़े हादसों के लिए री-इंश्योरेंस तय करना।", ["network", "tpa", "hospital", "garage", "reinsurance"], ["Un-capped non-network hospital billing", "Spare-part over-invoicing at partner garages"], ["Medical inflation exceeding 12-14% annual pricing", "Broker kickbacks"]),
            _bokg_stage("inbound_inventory_storage", "Actuarial Risk Scoring & Pre-Policy Medical", "रिस्क स्कोरिंग व पॉलिसी पूर्व जांच", "Price accurately by smoking status, age/asset specs, telematics, and avoid adverse-selection blind spots.", "स्मोकिंग, पुरानी बीमारी, गाड़ी मॉडल व लोकेशन के अनुसार सही प्रीमियम तय करना।", ["smoker", "bmi", "age", "age_of_car", "segment", "fuel_type", "ncb", "is_esc", "airbags"], ["Zero pre-policy check on high-risk riders", "Over-reacting to random regional noise (omnibus p >= 0.05)"], ["Losing healthy low-claim lives to under-priced rivals", "Concentration in flood/accident zones"]),
            _bokg_stage("core_production_fulfillment", "Policy Issuance, Endorsements & Fraud Triage", "पॉलिसी जारी करना व फ्रॉड स्क्रीनिंग", "Smooth digital KYC, instant issuance, and clean Special Investigation Unit (SIU) triage.", "तेज़ डिजिटल पॉलिसी इश्यू व संदिग्ध क्लेम की स्मार्ट जांच।", ["policy", "tenure", "siu", "verification", "area_cluster", "region"], ["Slow manual cashless pre-authorization pushing patients away", "Pre-existing condition non-disclosure"], ["Escalating TPA legal arbitration costs", "Staged accident claim leakage"]),
            _bokg_stage("sales_channel_pricing", "Broker Commission Tiers & Renewal Pricing", "एजेंट कमीशन व रिन्यूअल प्राइसिंग", "Avoid paying flat high broker fees on low-retention groups and preserve NCB sticky renewals.", "खराब क्लेम वाले ब्रोकर्स पर कमीशन नियंत्रण और नो-क्लेम बोनस (NCB) से रिन्यूअल बचाना।", ["premium", "charges", "broker", "agent", "commission", "discount", "channel"], ["Blanket 20% renewal hikes chasing away healthy NCB holders", "Agent-churning policies for Year-1 commissions"], ["Acquisition cost wasted on 1-year switchers", "Adverse selection loop leaving only high-claim policyholders"]),
            _bokg_stage("billing_cash_aftersales", "Claims Settlement, Subrogation & Combined Ratio", "क्लेम सेटलमेंट, रिकवरी व कंबाइंड रेशियो", "Track Incurred Claims Ratio + Expense Ratio < 100%, settle honest claims fast, recover third-party subrogation.", "ईमानदार क्लेम तेज़ी से पास कर कंबाइंड रेशियो <100% रखना व फर्जी क्लेम रोकना।", ["is_claim", "claim", "claim_amount", "fraud", "settled", "combined_ratio"], ["Blanket claim delays driving regulatory Ombudsman fines", "Unclaimed third-party vehicle subrogation"], ["High legal defense reserves", "Public brand backlash from denied genuine claims"]),
        ],
        cash_formula="Float Positive: Collect Premium Day 0, pay Claims over 3-18 months (Reserve Investment Float)",
        cash_trap_en="Hiking premiums uniformly across all customers drives healthy no-claim policyholders out the door, leaving an even higher Claim-Ratio pool next year (Adverse Selection Death Spiral).",
        cash_trap_hi="सबका प्रीमियम एक साथ बढ़ाने से अच्छे (बिना क्लेम वाले) ग्राहक छोड़कर चले जाते हैं और कंपनी के पास सिर्फ़ ज़्यादा क्लेम करने वाले लोग बचते हैं।",
        working_capital_days="Float Negative (-120 to -240 days) before claim settlement",
        unit_economics_formula="Combined Ratio = (Incurred_Claims + TPA_Cost + Agent_Commission + Admin) / Earned_Premium",
        benchmark_ranges={"combined_ratio_pct": "88% - 102%", "motor_claim_freq_pct": "5% - 12%", "renewal_retention_pct": "75% - 88%"},
        hidden_operational_leaks=["Chasing noisy state/region differences when omnibus Chi-square p >= 0.05", "Raising premiums blindly on healthy cohorts instead of deductible/wellness incentives", "Missed third-party subrogation & network tariff audit leaks"],
        human_behavior_mechanics=["Policyholders judge an insurer solely during one stressful hospitalization/crash; fast transparent claim support builds decades of loyalty.", "Smokers/high-risk buyers accept wellness-linked premium rebates far better than punitive flat rejections."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["premium", "charges", "smoker", "region", "claim"], "action_pattern": "blanket_premium_hike", "upstream_ripple_en": "Broker lapses reduce renewal float capital.", "downstream_ripple_en": "Healthy low-claim policyholders switch to competitors first, worsening next year's loss ratio.", "ripple_warning_hi": "बिना रिस्क-आधारित अंतर किए सबका प्रीमियम बढ़ाने से बिना क्लेम वाले अच्छे ग्राहक भागते हैं और क्लेम रेशियो और बिगड़ता है।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Reinsurance stop-loss recovery & hospital/garage tariff agreements change net loss ratio.", "अस्पताल/गैरेज समझौते व री-इंश्योरेंस क्लेम अलग फाइनेंस शीट में रहते हैं।"),
            "inbound_inventory_storage": ("Prior claim history & pre-policy inspection photos aren't visible inside single-year snapshots.", "पिछले सालों का क्लेम इतिहास व इंस्पेक्शन फोटो अलग रिकॉर्ड में हैं।"),
            "core_production_fulfillment": ("Cashless approval turnaround minutes & SIU fraud audit outcomes track claim friction.", "कैशलेस मंजूरी का समय व फ्रॉड जांच रिपोर्ट शीट में जोड़नी होगी।"),
            "sales_channel_pricing": ("Agent commission splits & competitor tariff benchmarks sit outside policy claims CSVs.", "एजेंट कमीशन व प्रतियोगी प्रीमियम डेटा अलग रिकॉर्ड में होता है।"),
            "billing_cash_aftersales": ("IBNR (Incurred But Not Reported) claim reserves modify end-of-year profit.", "साल के अंत के पेंडिंग IBNR क्लेम रिज़र्व का हिसाब अलग रखा जाता है।"),
        },
    ),

    "hotel_airline_rev_mgmt": _bokg_make_vertical(
        vertical_id="hotel_airline_rev_mgmt",
        title_en="Hotels, Resorts, Serviced Stays & Hospitality Revenue Management",
        title_hi="होटल, रिज़ॉर्ट व हॉस्पिटैलिटी रेवेन्यू मैनेजमेंट",
        linked_playbooks=["hotel_airline_rev_mgmt"],
        schema_signals=["hotel", "adr", "lead_time", "is_canceled", "assigned_room_type", "reserved_room_type", "stays_in_weekend_nights", "stays_in_week_nights", "booking_changes", "deposit_type", "market_segment", "revpar", "meal", "customer_type"],
        sourcing_en="Perishable fixed room inventory (an unsold night expires at midnight!) relies on housekeeping teams, laundry/linen vendors, utility/HVAC plants, and OTA distribution partners.",
        sourcing_hi="होटल के कमरे एक्सपायर होने वाली संपत्ति हैं (आज खाली रहा कमरा कल दोबारा नहीं बिक सकता) — इसका संचालन हाउसकीपिंग, लॉन्ड्री, बिजली/AC और OTA एजेंट पार्टनर्स पर चलता है।",
        stages=[
            _bokg_stage("sourcing_procurement", "OTA Distribution, Contracting & Housekeeping Prep", "OTA साझेदारी, स्टाफ़ व हाउसकीपिंग", "Balance 15-22% OTA commissions against direct corporate bookings and contract laundry capacity.", "OTA के 15-22% कमीशन के सामने डायरेक्ट/कॉर्पोरेट बुकिंग बढ़ाना और लॉन्ड्री/स्टाफ़ क्षमता तैयार रखना।", ["market_segment", "distribution_channel", "agent", "company", "hotel"], ["High dependence on 1 OTA channel (`Online TA`)", "Housekeeping bottleneck delaying 2pm check-in"], ["Idle room utilities & fixed mortgage/lease", "Uncompensated room upgrades due to poor prep"]),
            _bokg_stage("inbound_inventory_storage", "Room Type Allocation & Dynamic Overbooking", "रूम कैटेगरी व स्मार्ट ओवरबुकिंग", "Manage `assigned_room_type` != `reserved_room_type` friction and calibrate overbooking buffers against historical cancel curves.", "सही रूम टाइप आवंटन व कैंसलेशन इतिहास के हिसाब से सटीक ओवरबुकिंग बफ़र रखना।", ["reserved_room_type", "assigned_room_type", "stays_in_weekend_nights", "stays_in_week_nights", "adults", "children", "meal"], ["Unsold rooms from naive 0% overbooking despite 35% OTA cancels", "Forced room downgrades driving angry reviews"], ["Walk-guest penalty at partner hotels during rare over-sell", "High housekeeping turnover costs"]),
            _bokg_stage("core_production_fulfillment", "Pre-Arrival Touch, Check-In & Stay Quality", "चेक-इन अनुभव व ठहरने की गुणवत्ता", "Send Day -30 / -7 reconfirmation prompts, check special requests, and deliver spotless welcome.", "आने से 7 दिन पहले कन्फर्मेशन, साफ कमरा और तेज़ चेक-इन।", ["booking_changes", "total_of_special_requests", "days_in_waiting_list", "previous_cancellations", "required_car_parking_spaces"], ["Waitlisted groups left hanging until last minute", "Room readiness failure causing guest walkout"], ["Front-desk queue dissatisfaction", "Complimentary F&B recovery comps"]),
            _bokg_stage("sales_channel_pricing", "ADR Yielding & Tiered Deposit Rules", "रूम किराया (ADR) व डिपॉज़िट नीति", "Apply refundable-to-credit deposits ONLY on high-risk `lead_time > 90d` bookings rather than blanket Non-Refundable bans.", "सब पर सख्त नॉन-रिफंडेबल नियम न थोपकर सिर्फ़ 90+ दिन पहले वाली OTA बुकिंग पर आंशिक डिपॉज़िट लेना।", ["adr", "lead_time", "deposit_type", "arrival_date_month", "arrival_date_year", "customer_type"], ["Making all OTA rooms Non-Refundable (kills search click-through by 30%!)", "Under-pricing peak weekend demand"], ["Empty unsold rooms from overly rigid deposit rules", "Heavy ADR leakage on last-minute distress dumping"]),
            _bokg_stage("billing_cash_aftersales", "Cancellation Recovery, Resold Nights & RevPAR", "कैंसलेशन नुकसान, री-सेल व असली RevPAR", "Distinguish Unadjusted GBV (`ADR × Nights`) from Net Lost Revenue after last-minute room resale & deposit retention.", "कुल बुकिंग रकम (GBV) को असल घाटा मानने से बचकर री-सेल हुए कमरों के बाद असली RevPAR गिनना।", ["is_canceled", "reservation_status", "net_revpar", "refund", "no_show"], ["Using post-event `reservation_status` as predictor", "Counting resold canceled rooms as 100% revenue loss"], ["No-show room nights blocked past check-in window", "OTA payout commission reconciliation errors"]),
        ],
        cash_formula="Perishable Inventory: Fixed room overhead runs 24/7; Direct bookings collect at arrival, OTAs settle 7-30 days post-checkout",
        cash_trap_en="Treating 100% of `ADR × Nights` on canceled bookings as net lost profit triggers panicky 100% Non-Refundable bans that tank OTA visibility and future occupancy.",
        cash_trap_hi="कैंसल बुकिंग की पूरी रकम (ADR × Nights) को पक्का घाटा मानकर सब पर Non-Refundable नियम लगाने से OTA पर रैंकिंग गिरती है और कमरे खाली रहने लगते हैं।",
        working_capital_days="Direct: 0-5d; OTA/Corporate: 15-45d",
        unit_economics_formula="Net RevPAR = Occupancy_% × ADR × (1 - Unresold_Cancel_Share) - OTA_Commission - Variable_Cleaning_Cost",
        benchmark_ranges={"city_hotel_cancel_pct": "28% - 44%", "resort_cancel_pct": "20% - 32%", "ota_commission_pct": "15% - 22%"},
        hidden_operational_leaks=["Reporting Unadjusted `ADR × Nights` as realized net profit loss ignoring room resale recovery", "Leaking post-event `reservation_status` in predictive rules", "Room-type mismatches creating silent dissatisfaction or free upgrades"],
        human_behavior_mechanics=["Vacation planners book 4-6 hotels months ahead when Free Cancellation exists, locking options then cancelling silently 15 days out.", "Strict Non-Refundable rules cut leisure booking conversion sharply unless paired with flexible date-credit."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["deposit", "non_refundable", "lead_time", "ota", "cancel"], "action_pattern": "blanket_non_refundable_mandate", "upstream_ripple_en": "Housekeeping & kitchen staffing become erratic due to sudden conversion collapse.", "downstream_ripple_en": "Blanket non-refundable locks tank OTA search conversion by 25-40% and kill top-of-funnel volume.", "ripple_warning_hi": "हर बुकिंग पर 100% नॉन-रिफंडेबल लगाने से OTA सर्च रैंकिंग व बुकिंग 25-40% गिर जाती है — केवल >90 दिन लीड-टाइम पर आंशिक टोकन लागू करें।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Direct booking engine cost vs OTA 18% commission rate changes channel profitability.", "डायरेक्ट वेबसाइट बनाम OTA कमीशन अंतर असली चैनल मार्जिन बदलता है।"),
            "inbound_inventory_storage": ("How many canceled rooms were resold before check-in is absent without PMS pickup curves.", "कैंसल होने के बाद कितने कमरे दोबारा बिके यह बिना PMS पिकअप डेटा के नहीं दिखता।"),
            "core_production_fulfillment": ("Check-in queue delay & housekeeping cleanliness scores drive TripAdvisor/Google rating.", "चेक-इन देरी व सफाई स्कोर गेस्ट रेटिंग तय करते हैं।"),
            "sales_channel_pricing": ("Local competitor daily rate parity controls whether direct price nudges convert.", "पास के कॉम्पिटिटर होटल का आज का किराया इस फ़ाइल में नहीं है।"),
            "billing_cash_aftersales": ("Retention fee clauses & cancellation policy grace cutoffs determine true salvaged cash.", "कैंसलेशन पॉलिसी के तहत ज़ब्त टोकन राशि असली नुकसान कम करती है।"),
        },
    ),

    "healthcare_clinical": _bokg_make_vertical(
        vertical_id="healthcare_clinical",
        title_en="Hospitals, Clinics, Diagnostic Labs & Patient Care Operations",
        title_hi="अस्पताल, क्लिनिक, डायग्नोस्टिक लैब व मरीज़ देखभाल",
        linked_playbooks=["healthcare_clinical"],
        schema_signals=[
            "ejection_fraction", "serum_creatinine", "creatinine_phosphokinase", "platelets",
            "anaemia", "diabetes", "high_blood_pressure", "glucose", "insulin", "pregnancies",
            "skin_thickness", "death_event", "patient_id", "patient_age", "patient_sex",
            "patient", "hospital", "readmission", "billing_amount", "admission_type",
            "medical_condition", "medication", "doctor", "physician", "blood_type",
            "date_of_admission", "discharge_date", "health_professional", "device_operator",
            "device_class", "implant_flag", "severe_patient_harm", "adverse_event_flag",
            "mdr_report_key", "clinical", "surgery", "symptom", "dosage", "icu",
            "diagnosis", "radius_mean", "texture_mean", "perimeter_mean",
            "concavity_mean", "concave_points_mean", "tumor", "malignant", "benign", "biopsy",
        ],
        sourcing_en="Clinical delivery relies on specialist doctors, nursing shifts, ICU beds/diagnostics, calibrated medical consumables, and sterile pharmacy/oxygen supply chains.",
        sourcing_hi="इलाज व्यवस्था डॉक्टरों, नर्सिंग शिफ़्ट, ICU बेड/लैब मशीनों, जीवन-रक्षक दवाओं व ऑक्सीजन/कंज्यूमेबल सप्लाई चेन पर निर्भर करती है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Clinical Staffing, Reagents & Blood/Pharma Supply", "डॉक्टर/नर्स शिफ़्ट व मेडिकल सप्लाई", "Maintain sterile reagent inventory, oxygen backups, and specialist on-call rosters.", "लैब रिएजेंट, दवाइयाँ, ऑक्सीजन व विशेषज्ञ डॉक्टरों की ड्यूटी उपलब्धता।", ["doctor", "specialist", "hospital", "supply", "reagent", "bed_capacity"], ["Weekend/night ICU specialist shortage", "Lab reagent expiry / shortage"], ["Emergency blood/drug procurement charges", "Locum doctor premium shifts"]),
            _bokg_stage("inbound_inventory_storage", "Triage Intake, Diagnostics & Biomarker Screens", "ट्रायज प्रवेश व बायोमार्कर जांच", "Capture vital biomarkers immediately (`ejection_fraction`, `creatinine`, `glucose`, BP) to stratify urgency.", "प्रवेश होते ही जरूरी लैब जांच करके गंभीर मरीज़ों को तुरंत अलग पहचानना।", ["age", "ejection_fraction", "serum_creatinine", "glucose", "insulin", "bmi", "blood_pressure", "test_results"], ["Late lab turnaround delaying emergency intervention", "Unflagged compound biomarker deterioration"], ["Defensive over-testing without protocol clarity", "Lost golden-hour critical stabilization"]),
            _bokg_stage("core_production_fulfillment", "Inpatient Ward, ICU Monitoring & Protocols", "वार्ड, ICU निगरानी व ट्रीटमेंट प्रोटोकॉल", "Enforce step-down alert red-lines, medication reconciliation, and sepsis/cardiac checklists.", "सही समय पर दवाई, ICU निगरानी व खतरे की सीमा पार करते ही अलर्ट प्रोटोकॉल।", ["admission_type", "medication", "length_of_stay", "followup", "time", "ward", "icu", "smoking"], ["Patient discharged too early causing 30-day readmission", "Alert fatigue ignoring critical EF <= 20% flags"], ["Preventable ICU complication costs", "Extended un-reimbursed bed occupancy"]),
            _bokg_stage("sales_channel_pricing", "TPA Insurance Packages & Diagnostic Capacity", "TPA पैकेज, बीमा व बेड उपयोग", "Ensure clinical care is NEVER gated or priced around patient age/gender — optimize non-urgent elective OT slots.", "मरीज़ की उम्र या आर्थिक स्थिति पर भेदभाव न करके सर्जरी/OT व बीमा कैशलेस प्रक्रिया सुगम रखना।", ["insurance_provider", "billing_amount", "package", "room_type", "opd"], ["TPA billing cap under-billing vs actual ICU complexity", "Elective surgery backlog reducing lab utilization"], ["Denied TPA pre-authorizations left unpaid", "Empty diagnostic MRI/CT overnight capacity"]),
            _bokg_stage("billing_cash_aftersales", "Mortality/Readmission Audit & Patient Follow-Up", "री-एडमिशन, रिकवरी व मरीज़ फॉलो-अप", "Audit 7-day post-discharge tele-followups, medication adherence, and never fabricate fake dollars on non-billing telemetry.", "डिस्चार्ज के 7 दिन बाद फॉलो-अप कॉल व गैर-वित्तीय मेडिकल फाइल में नकली डॉलर न जोड़ना।", ["death_event", "outcome", "readmitted", "mortality", "complication", "recovery"], ["Zero outpatient follow-up after heart-failure discharge", "Treating non-billing clinical severity as monetary profit"], ["Regulatory quality audit flags", "Preventable emergency readmissions"]),
        ],
        cash_formula="Cash Cycle = TPA_Insurance_Settlement (30-75d) + Self_Pay vs Monthly Doctor/Nurse Payroll & Consumables",
        cash_trap_en="Never frame healthcare triage around saving screening costs at the expense of missed mortality (`Sensitivity` first), and never invent fake currency on pure physiological clinical datasets.",
        cash_trap_hi="मेडिकल फैसलों में जांच का खर्च बचाने के चक्कर में गंभीर मरीज़ नहीं छूटने चाहिए (Sensitivity सबसे ऊपर है), और मेडिकल डेटा में कभी नकली पैसे का अनुमान न लगाएँ।",
        working_capital_days="Self-Pay: 0-5d; Insurance/Govt TPA: 45-90d",
        unit_economics_formula="Clinical Utility prioritizes Patient Safety & Early Sensitivity over pure Cost Reduction; Financial Balance = Realized_TPA_Yield - Direct_Care_Cost",
        benchmark_ranges={"readmission_30d_pct": "8% - 16%", "tpa_rejection_pct": "3% - 8%", "lab_tat_hours": "< 4 hours"},
        hidden_operational_leaks=["Applying profit/discount jargon onto clinical patient mortality tables", "Allowing post-event complications or billing amounts to bias upstream clinical triage", "Missing follow-up gap on high-risk post-discharge cardiac/diabetic cohorts"],
        human_behavior_mechanics=["Patients skip complex multi-pill discharge plans if instructions feel overwhelming — 48-hour nurse phone calls raise compliance sharply.", "Doctors reject noisy high-false-alarm alert systems; alerts must cross validated clinical red-lines."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["ejection_fraction", "creatinine", "glucose", "death_event", "outcome", "screen"], "action_pattern": "tighten_triage_without_capacity", "upstream_ripple_en": "Lab turnaround & specialist consult load jumps if screening gate expands abruptly.", "downstream_ripple_en": "High-sensitivity flags catch lethal cohorts early ONLY when step-down ICU/lab slots scale alongside.", "ripple_warning_hi": "अधिक मरीज़ों को शुरुआती स्क्रीनिंग में शामिल करने पर लैब और डॉक्टर स्लॉट भी बढ़ाने होंगे वरना गंभीर मामलों की रिपोर्ट आने में देरी होगी।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Nurse-to-bed ratios & ICU shift load explain outcome differences between wards.", "नर्स-मरीज़ अनुपात व ICU शिफ़्ट लोड क्लीनिकल शीट में अलग रहता है।"),
            "inbound_inventory_storage": ("Emergency arrival-to-lab turnaround minutes capture critical golden-hour delay.", "आपातकालीन मरीज़ आने से पहली रिपोर्ट मिलने का समय अत्यंत महत्वपूर्ण है।"),
            "core_production_fulfillment": ("In-hospital comorbidities & prior admissions aren't captured when only cross-sectional vitals exist.", "पिछली अस्पताल भर्ती व दवा इतिहास अलग EMR में होता है।"),
            "sales_channel_pricing": ("Real TPA disallowances sit outside pure clinical vitals files.", "बीमा क्लेम कटौती सिर्फ़ हॉस्पिटल बिलिंग डेटा में दिखती है।"),
            "billing_cash_aftersales": ("Post-discharge compliance & home care sit outside inpatient logs.", "छुट्टी के बाद घर पर दवाई खाने का पालन मरीज़ फ़ॉलो-अप में दिखता है।"),
        },
    ),

    "realestate_construction": _bokg_make_vertical(
        vertical_id="realestate_construction",
        title_en="Real Estate Valuation, Construction, PropTech & Leasing",
        title_hi="रियल एस्टेट, कंस्ट्रक्शन, प्रॉपर्टी वैल्यूएशन व लीज़िंग",
        linked_playbooks=["realestate_edtech"],
        schema_signals=["median_house_value", "median_income", "ocean_proximity", "housing_median_age", "total_rooms", "total_bedrooms", "households", "carpet_area", "sqft", "rera", "cement", "steel", "lease", "vacancy", "latitude", "longitude"],
        sourcing_en="Land acquisition, RERA/municipal approvals, steel/cement/MEP contractors, and homebuyer bank home-loan disbursements drive multi-year capital cycles.",
        sourcing_hi="ज़मीन खरीद, सरकारी/RERA मंजूरी, सीमेंट-सरिया/ठेकेदार व बैंक होम-लोन के चरणबद्ध भुगतान इस लंबे चक्र को चलाते हैं।",
        stages=[
            _bokg_stage("sourcing_procurement", "Land Sourcing, Approvals & Raw Materials", "ज़मीन, मंजूरी व सीमेंट-सरिया खरीद", "Lock steel/cement rate contracts and finish RERA approvals before sales launch.", "सीमेंट-सरिया के रेट कॉन्ट्रैक्ट व कानूनी मंजूरी लॉन्च से पहले पक्की करना।", ["land", "steel", "cement", "contractor", "vendor", "approval", "material_cost"], ["Steel/cement price escalation breaking fixed-rate flat sales", "Permit stagnation"], ["Unplanned bridge financing interest @ 14-18%", "Idling site labor penalties"]),
            _bokg_stage("inbound_inventory_storage", "Site Materials & Unsold Inventory Stock", "साइट मटेरियल व बिना बिके फ़्लैट", "Curb site material theft/waste and monitor distressed slow-moving corridors (`INLAND` vs Coastal).", "साइट पर सामग्री चोरी रोकना और धीमे बिकने वाले क्षेत्रों की इन्वेंट्री पर नज़र रखना।", ["inventory", "unsold", "ocean_proximity", "corridor", "zone", "stock", "rooms"], ["Material shrinkage at unguarded sites", "Overbuilding in low-income inland corridors with high distress risk"], ["Carrying interest cost per unsold quarter", "Rework waterproofing defects"]),
            _bokg_stage("core_production_fulfillment", "Construction Milestones, Quality & Handover", "निर्माण माइलस्टोन, क्वालिटी व पज़ेशन", "Deliver slab milestones on schedule to unlock buyer bank-loan tranches cleanly.", "समय पर स्लैब पूरे करना ताकि ग्राहकों के बैंक होम-लोन से अगली किस्त आए।", ["milestone", "delay", "contractor", "quality", "age", "bedrooms", "sqft"], ["Contractor handover slippage blocking milestone cash receipts", "Snag rework delaying possession certificate"], ["RERA delay compensation penalties to buyers", "Escalating site supervision overhead"]),
            _bokg_stage("sales_channel_pricing", "Micro-Market Pricing, Underwriting & Broker Splits", "लोकेशन प्राइसिंग, अंडरराइटिंग व ब्रोकर शुल्क", "Separate controllable valuation caps/haircuts from fixed map coordinates (`latitude`/`longitude`).", "अचल मैप कोऑर्डिनेट्स (`lat/lon`) को न छेड़कर सही क्षेत्र-आधारित वैल्यूएशन कैप व प्राइसिंग लगाना।", ["median_house_value", "median_income", "price", "sqft_rate", "broker", "channel", "valuation"], ["Using `latitude`/`longitude` coordinates directly as business actions", "Over-valuing distressed low-income tracts identically to prime bays"], ["2-4% broker payouts on speculative cancelable bookings", "Stuck inventory from unrealistic launch pricing"]),
            _bokg_stage("billing_cash_aftersales", "Home-Loan Collections, Vacancy & Defects", "बैंक किस्त वसूली, खाली किराया व मरम्मत", "Monitor milestone defaults, lease vacancy rates, and 5-year structural defect liabilities.", "ग्राहक किस्त चूक, रेंटल वैकेंसी व रखरखाव खर्च को नियंत्रित करना।", ["distressed", "default", "vacancy", "rent", "maintenance", "defect", "margin"], ["Buyer loan rejection at handover stage", "Tenant vacancy lag > 60 days"], ["Legal disputes delaying OC/society handover", "Distressed fire-sale discounts hurting project comps"]),
        ],
        cash_formula="Cash Cycle = Approvals + Build Milestones (18-36m) matched against Stage-linked Customer Tranches",
        cash_trap_en="Treating distressed inland or low-income corridors identically to prime coastal corridors inflates collateral appraisals and triggers sharp valuation write-downs.",
        cash_trap_hi="कमज़ोर आय वाले बाहरी/इनलैंड इलाकों की प्रॉपर्टी का मूल्यांकन प्राइम क्षेत्रों जैसा करने से लोन डिफ़ॉल्ट और कीमत में भारी गिरावट का खतरा रहता है।",
        working_capital_days="12 - 36 months project cycle",
        unit_economics_formula="Project IRR = Net_Realized_Sales - Land - Construction_Material - Broker_Cost - Interest_Carry - Distress_Haircut",
        benchmark_ranges={"brokerage_pct": "1.5% - 3.5%", "material_share_cost": "45% - 60%", "distress_appraisal_haircut": "12% - 25%"},
        hidden_operational_leaks=["Recommending impossible actions on immutable GPS `latitude`/`longitude` coordinates", "Ignoring local household income thresholds when under-writing property values", "Delayed milestone slotting freezing construction cash inflows"],
        human_behavior_mechanics=["Homebuyers pay milestone demands promptly when visible site photos prove progress, and stall/litigate when sites look paused.", "Speculative investors cancel quickly during slight market dips unless backed by meaningful booking equity."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["ocean_proximity", "median_income", "valuation", "inland", "latitude"], "action_pattern": "ignore_micro_corridor_risk", "upstream_ripple_en": "Land & construction costs outrun achievable corridor resale ceiling.", "downstream_ripple_en": "Over-appraising low-income inland tracts causes sudden LTV defaults and collateral loss.", "ripple_warning_hi": "लोकेशन व स्थानीय आय के स्तर को अनदेखा कर ऊँचा मूल्यांकन करने से लोन LTV गड़बड़ाता है और बिक्री फँसती है।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Steel/cement cost inflation & RERA penalty schedules live in developer ERP.", "सीमेंट-सरिया महंगाई व RERA देरी जुर्माना अलग प्रोजेक्ट शीट में रहते हैं।"),
            "inbound_inventory_storage": ("Floor-wise unsold unit velocity separates design mismatch from price resistance.", "मंज़िल-वार बिना बिके यूनिट्स दिखाते हैं कि कमी कीमत में है या लेआउट में।"),
            "core_production_fulfillment": ("Contractor schedule variance determines upcoming cash tranche timing.", "ठेकेदार की काम करने की रफ़्तार अगली बैंक किस्त तय करती है।"),
            "sales_channel_pricing": ("Bank loan rejection rates per project dictate true qualified demand.", "बैंक द्वारा लोन रिजेक्ट होने की दर असली मांग बताती है।"),
            "billing_cash_aftersales": ("HOA/society maintenance disputes & handover snag sheets sit outside valuation CSVs.", "हैंडओवर मरम्मत व सोसायटी विवाद अलग टिकट लॉग में होते हैं।"),
        },
    ),

    "edtech_coaching": _bokg_make_vertical(
        vertical_id="edtech_coaching",
        title_en="EdTech, Online Courses, Coaching Institutes & Cohort Learning",
        title_hi="एडटेक, ऑनलाइन कोर्स, कोचिंग व कोहोर्ट शिक्षा",
        linked_playbooks=["realestate_edtech", "b2b_saas_devtools"],
        schema_signals=["student", "course", "cohort", "dropout", "completion", "quiz", "mentor", "attendance", "refund_window", "scholarship", "tuition", "enrolled", "week_1", "exam"],
        sourcing_en="Delivered through curriculum R&D, live faculty/mentors, LMS video hosting, and inside-sales academic counselors.",
        sourcing_hi="कोर्स सामग्री, लाइव टीचर/मेंटर, वीडियो LMS प्लेटफ़ॉर्म व एडमिशन काउंसलर टीम के माध्यम से संचालित होता है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Faculty, Curriculum R&D & LMS Infra", "फ़ैकल्टी, कोर्स क्वालिटी व LMS", "Vet live instructor quality and align curriculum tightly with job/exam outcomes.", "अच्छे शिक्षक चुनना और कोर्स को सीधे परीक्षा या नौकरी के नतीजे से जोड़ना।", ["instructor", "faculty", "course", "curriculum", "subject"], ["Boring pre-recorded drops hurting completion", "Star faculty leaving mid-batch"], ["High upfront course production cost on flop courses", "Video CDN hosting burn"]),
            _bokg_stage("inbound_inventory_storage", "Counselling Integrity & Batch Sizing", "सही काउंसलिंग व बैच प्रवेश", "Avoid over-promising 'guaranteed jobs' to unprepared enrollees; run prerequisite aptitude checks.", "गलत वादे करके बिना तैयारी छात्रों को दाखिला देने से बचना व सही योग्यता जांच करना।", ["counselor", "lead_source", "scholarship", "aptitude", "background", "tier"], ["Mis-sold enrollees flooding Week-1 refund desk", "Oversized live cohorts losing personal touch"], ["Upfront counselor commission paid on Month-1 dropouts", "NBFC EMI chargeback defaults"]),
            _bokg_stage("core_production_fulfillment", "Week-1 Onboarding, Mentor Check-In & Doubts", "पहला हफ़्ता, मेंटर सहायता व डाउट क्लियरिंग", "Ensure every learner finishes Week-1 project + live mentor check-in (`attendance < 60%` early intervention).", "पहले 7-14 दिन में मेंटर द्वारा लाइव संपर्क और कम उपस्थिति पर तुरंत मदद देना।", ["attendance", "week_1", "mentor", "quiz", "assignment", "doubts", "sessions"], ["Students silently falling behind after Week 2 and quitting", "Slow >48h doubt resolution"], ["Mentor burnout during peak exam batches", "Low completion hurting organic referral flywheels"]),
            _bokg_stage("sales_channel_pricing", "Lead Gen CAC, Installment NBFCs & Scholarships", "एड खर्च (CAC), EMI प्लान व स्कॉलरशिप", "Measure CAC against net non-refunded fee after 14-day cooling-off refunds & NBFC subventions.", "14-दिन के रिफ़ंड और NBFC ब्याज खर्च घटाने के बाद ही असल एड लागत (CAC) का हिसाब लगाना।", ["tuition", "fee", "discount", "emi", "cac", "channel", "campaign", "price"], ["Inflated YouTube/Meta lead CAC on non-completers", "Zero-cost EMI subvention eating 12% of tuition"], ["Chargeback disputes on dissatisfied NBFC student loans", "Deep batch discounting devaluing flagship cohorts"]),
            _bokg_stage("billing_cash_aftersales", "Dropout Prevention, Refunds & Placement Referrals", "ड्रॉपआउट रोकथाम, रिफ़ंड व रेफ़रल", "Intervene proactively BEFORE refund window closes; healthy completion drives 35%+ organic word-of-mouth.", "रिफ़ंड विंडो बंद होने से पहले ही कमज़ोर छात्र की मदद करना — पास छात्र 35%+ मुफ़्त एडमिशन लाते हैं।", ["dropout", "completed", "refund", "placement", "rating", "churn"], ["Ignoring silence until legal refund complaint arrives", "Grading completion on signups instead of active Week-4 progress"], ["NBFC FLDG default liabilities", "Negative social media/Reddit trust erosion"]),
        ],
        cash_formula="Cash Cycle = High upfront Ad CAC + Counselor Sales Cost recovered ONLY when student clears 14-30d refund & EMI schedule",
        cash_trap_en="Pushy inside-sales quotas close unmotivated learners via EMI loans who demand refunds in Week 2, burning ad CAC + counselor bonus + NBFC subvention.",
        cash_trap_hi="ज़्यादा एडमिशन टारगेट के दबाव में बिना रूचि वाले छात्रों को EMI पर कोर्स बेचने से वे दूसरे हफ़्ते ही रिफ़ंड माँग लेते हैं और एड व काउंसलर खर्च दोनों डूब जाता है।",
        working_capital_days="Direct: 0-14d; NBFC EMI with FLDG risk: 15-180d",
        unit_economics_formula="Net Cohort Margin = Gross_Tuition × (1 - Refund_&_Default_%) - Ad_CAC - Counselor_Comm - Faculty_Mentor_Cost",
        benchmark_ranges={"week1_activation_target": ">= 85%", "cohort_completion_pct": "55% - 78%", "refund_rate_pct": "5% - 15%"},
        hidden_operational_leaks=["Rewarding admission counselors on gross booking instead of post-Day-30 retained fees", "Letting Week-1 onboarding drop-offs slide uncontacted until EMI bounces", "Ignoring organic referral drop when completion rates slip below 50%"],
        human_behavior_mechanics=["Adult/student learners hit self-doubt within 10 days of first hard assignment — a 10-minute mentor encouragement call doubles completion.", "Mis-sold 'overnight salary hike' expectations create instant refund anger at first difficulty."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["dropout", "refund", "discount", "counselor", "emi", "week_1"], "action_pattern": "lower_admission_bar_for_volume", "upstream_ripple_en": "Faculty & mentor bandwidth gets flooded by under-prepared learners needing basic handholding.", "downstream_ripple_en": "Refund spikes, NBFC default losses, and bad student reviews raise next-quarter Ad CAC by 30-50%.", "ripple_warning_hi": "बिना तैयारी वाले छात्रों को सिर्फ़ छूट या वादों पर भरने से मेंटर पर बोझ बढ़ता है, रिफ़ंड बढ़ते हैं और अगले बैच का विज्ञापन खर्च 30-50% महँगा हो जाता है।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Counselor-by-counselor refund attribution separates mis-selling reps cleanly.", "किस काउंसलर के लाए छात्र सबसे ज़्यादा रिफ़ंड मांग रहे हैं यह अलग CRM में दिखता है।"),
            "inbound_inventory_storage": ("Pre-course aptitude test scores predict genuine completion vs refund flight.", "दाखिले से पहले का टेस्ट स्कोर असल पढ़ाई क्षमता दिखाता है।"),
            "core_production_fulfillment": ("Video drop-off timestamps & doubt-ticket SLA track learning friction.", "वीडियो कहाँ बंद किया और डाउट का जवाब कितनी देर में मिला यह LMS लॉग में है।"),
            "sales_channel_pricing": ("NBFC loan FLDG clawbacks & EMI subvention reduce realized net tuition.", "EMI लोन डिफ़ॉल्ट (FLDG) की कटौती कुल फीस से घटती है।"),
            "billing_cash_aftersales": ("Student placement/exam pass audit protects future organic referral CAC.", "पास होने व नौकरी लगने के असली आँकड़े अगले एडमिशन की लागत घटाते हैं।"),
        },
    ),

    "hr_workforce_attrition": _bokg_make_vertical(
        vertical_id="hr_workforce_attrition",
        title_en="HR Workforce Retention, People Operations & Talent Planning",
        title_hi="HR कर्मचारी रिटेंशन, पेरोल व वर्कफ़ोर्स प्रबंधन",
        linked_playbooks=["hr_workforce_attrition"],
        schema_signals=[
            "attrition", "job_role", "jobrole", "years_at_company", "yearsatcompany",
            "over_time", "overtime", "monthly_income", "monthlyincome", "work_life_balance",
            "job_satisfaction", "environment_satisfaction", "years_since_last_promotion",
            "business_travel", "empid", "emp_id", "employee_name", "dateofhire",
            "date_of_hire", "dateoftermination", "date_of_termination", "termd",
            "perfscoreid", "deptid", "positionid", "managername", "recruitment_source",
            "absences", "emp_status", "engagement_survey",
        ],
        sourcing_en="Talent flows from campus hiring, job portals, recruiting agencies, and internal mobility—incurring 30-90 day backfill lead time plus training & onboarding ramp costs.",
        sourcing_hi="कर्मचारी कैंपस भर्ती, पोर्टल्स व रिक्रूटिंग एजेंसियों से 30-90 दिन की भर्ती व ट्रेनिंग लागत से जुड़ते हैं, जहाँ शुरुआत के 6 महीने सीखने में लगते हैं।",
        stages=[
            _bokg_stage("sourcing_procurement", "Recruiting Pipeline, Agency Fees & Role Fit", "भर्ती चैनल, एजेंसी शुल्क व रोल मिलान", "Set realistic job expectations & quota ramps (`Sales Representative` entry attrition traps).", "सही रोल-मैचिंग और शुरुआती रैंप-अप टारगेट तय करना ताकि नए लोग पहले साल न भागें।", ["job_role", "jobrole", "department", "education", "total_working_years", "num_companies_worked"], ["Agency hiring mismatched profiles that exit in 9 months", "Overly steep Year-1 sales quotas"], ["15-20% recruiter fee wasted on fast exits", "Unfilled territory revenue gap"]),
            _bokg_stage("inbound_inventory_storage", "Onboarding, Manager Match & Early Enablement", "ऑनबोर्डिंग, मैनेजर व शुरुआती ट्रेनिंग", "Pair Month 1-12 hires (`YearsAtCompany <= 1`) with structured mentorship and fair territory/shift allocation.", "पहले 12 महीने के कर्मचारियों को सही मेंटर व संतुलित वर्कलोड देना।", ["years_at_company", "years_in_current_role", "years_with_curr_manager", "training_times_last_year", "onboarding"], ["Sink-or-swim entry-band onboarding", "Bad first-line manager mismatch"], ["Lost 4-month unproductive training salary", "Knowledge walk-out"]),
            _bokg_stage("core_production_fulfillment", "Workload Balance, OverTime & Manager Health", "वर्कलोड संतुलन, ओवरटाइम व मैनेजर रवैया", "Detect sustained `OverTime = Yes` burnout before top performers quit silently.", "लगातार ओवरटाइम से थकान (Burnout) को इस्तीफ़े से पहले पहचानना।", ["over_time", "overtime", "business_travel", "work_life_balance", "environment_satisfaction", "job_satisfaction", "job_involvement"], ["Mandatory chronic OverTime crashing Sales & Support retention", "Stalled 4+ year promotion bottlenecks"], ["Hidden productivity crash ('quiet quitting') before exit", "Remaining team overload triggering domino resignations"]),
            _bokg_stage("sales_channel_pricing", "Comp Band Parity, Pay Hikes & Equity", "सैलरी बैंड, इंक्रीमेंट व इंसेंटिव ढाँचा", "Keep entry/mid bands aligned with market (`MonthlyIncome` vs external peers) without gender/age discrimination.", "बिना उम्र/लिंग भेदभाव के सैलरी व कमीशन को बाज़ार के अनुरूप रखना।", ["monthly_income", "monthly_rate", "percent_salary_hike", "stock_option_level", "distance_from_home"], ["Paying below-market salary to internal loyal staff while hiring newbies higher", "Uncapped commission cliff on Sales Reps"], ["Regrettable exit of top-quartile performers", "Costly counter-offer bidding wars"]),
            _bokg_stage("billing_cash_aftersales", "Turnover Cost Control & Stay-Interview Saves", "टर्नओवर लागत रोकथाम व स्टे-इंटरव्यू", "Price attrition conservatively at 0.5x-0.75x annual pay replacement cost (never 'stop hiring' core revenue roles!).", "इस्तीफ़े का खर्च 6-9 महीने की सैलरी के बराबर गिनें — मुख्य सेल्स रोल बंद करने की गलत सलाह कभी न दें।", ["attrition", "exited", "replacement_cost", "performance_rating", "retention"], ["Treating employee monthly pay as direct cash bleed without tenure context", "Banning hiring for revenue-generating Sales Representative roles"], ["Domino attrition across teammates", "Client churn when account rep exits"]),
        ],
        cash_formula="Cash Impact = 30-90d Vacancy_Lost_Output + Recruiter_Fee + 3-6m Ramp_Salary = ~6-9 months pay per avoidable exit",
        cash_trap_en="Saving short-term headcount budgets via chronic mandatory `OverTime` triggers cascading resignations whose replacement & lost-sales costs exceed payroll savings by 3x.",
        cash_trap_hi="छोटी सैलरी बचाने के लिए कम स्टाफ़ से लगातार ओवरटाइम करवाने पर अनुभवी कर्मचारी छोड़ देते हैं — जिनकी नई भर्ती व ट्रेनिंग का खर्च बचत से 3 गुना ज़्यादा पड़ता है।",
        working_capital_days="Replacement payback lag: 4 - 8 months per exit",
        unit_economics_formula="Net Retention Saving = Prevented_Avoidable_Exits × (0.60 × Annual_Income) - Overtime_Relief_Or_Comp_Fix",
        benchmark_ranges={"healthy_attrition_pct": "8% - 14%", "replacement_cost_mult": "0.50x - 0.75x annual pay", "overtime_attrition_lift": "2.0x - 3.5x baseline"},
        hidden_operational_leaks=["Naive analysts recommending 'stop hiring Sales Representatives' instead of fixing Sales quota/overtime burnout", "Measuring only exit rate instead of regrettable top-performer vs non-regrettable attrition", "Using MaritalStatus/Gender/Age as filtering rules instead of overtime & promotion fairness"],
        human_behavior_mechanics=["Employees leave bad workloads & stagnant roles months after mentally checking out; proactive stay-interviews when `OverTime` spikes work far better than last-day counter-offers.", "Heavy overtime without growth or pay adjustment triggers domino departures within small teams."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["sales", "overtime", "jobrole", "attrition", "hiring"], "action_pattern": "freeze_high_attrition_revenue_role", "upstream_ripple_en": "Pipeline prospecting and customer onboarding stall across the entire revenue engine.", "downstream_ripple_en": "Remaining reps absorb leftover workload (`OverTime`), multiplying team-wide resignations in Q2.", "ripple_warning_hi": "ज़्यादा एट्रिशन वाले सेल्स रोल की भर्ती रोक देने से बाकी स्टाफ़ पर ओवरटाइम दोगुना होगा और इस्तीफ़ों की बाढ़ आ जाएगी — वर्कलोड और इंसेंटिव ठीक करें।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Hiring source quality & manager interview scorecards show which channel brings fast quitters.", "किस भर्ती एजेंसी या सोर्स से आए लोग जल्दी छोड़ते हैं यह अलग ATS लॉग में है।"),
            "inbound_inventory_storage": ("90-day onboarding ramp attainment shows whether training fails new hires.", "पहले 90 दिन के प्रशिक्षण व टारगेट डेटा से शुरुआती छोड़ने का कारण पता चलता है।"),
            "core_production_fulfillment": ("Regrettable top-performer vs low-performer exit tags clarify which exits actually hurt.", "टॉप परफ़ॉर्मर का जाना और कमज़ोर का जाना एक जैसा नहीं है — प्रदर्शन टैग ज़रूरी हैं।"),
            "sales_channel_pricing": ("External market pay band percentiles sit outside internal HR spreadsheets.", "मार्केट में चल रही सैलरी का तुलनात्मक डेटा बाहर से जोड़ना होगा।"),
            "billing_cash_aftersales": ("Exit-interview verbatim themes capture specific manager/shift conflicts.", "एग्ज़िट इंटरव्यू के वास्तविक नोट्स छिपे हुए मैनेजर विवाद दिखाते हैं।"),
        },
    ),

    "agri_dairy_coldchain": _bokg_make_vertical(
        vertical_id="agri_dairy_coldchain",
        title_en="Agri-Business, Dairy Processing, Milk Quality & Cold-Chain",
        title_hi="डेयरी, कृषि, मिल्क क्वालिटी व कोल्ड-चेन ऑपरेशंस",
        linked_playbooks=["manufacturing_scada", "logistics_3pl_fleet"],
        schema_signals=[
            "milk", "dairy", "fat", "turbidity", "ph", "temprature", "temperature",
            "odor", "odour", "taste", "colour", "chiller", "cold_chain", "spoilage",
            "harvest", "crop", "mandi", "bmc", "lactometer", "sweetness", "crunchiness",
            "juiciness", "ripeness", "acidity", "brix", "fruit", "produce", "apple",
            "number_of_cows", "farm_size", "total_land_area", "shelf_life",
            "storage_condition", "production_date", "expiration_date",
        ],
        sourcing_en="Raw milk or perishable produce is collected twice daily from hundreds of village farmers / collection centers (BMC), pooled into insulated tankers, and chilled below 4°C before plant processing.",
        sourcing_hi="कच्चा दूध या ताज़ी उपज रोज़ सुबह-शाम छोटे किसानों और ग्राम संग्रह केंद्रों (BMC) से इकट्ठा होकर टैंकरों द्वारा 4°C से नीचे ठंडा रखते हुए प्लांट तक आती है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Village Collection (BMC) & Adulteration Check", "गाँव कलेक्शन सेंटर (BMC) व ताज़गी जांच", "Test pH, lactometer FAT/SNF, water adulteration, and odor cleanly at village gate before mixing into tankers.", "टैंकर में मिलाने से पहले ही कलेक्शन केंद्र पर pH, फैट, पानी और गंध की सटीक जांच।", ["fat", "snf", "odor", "odour", "taste", "colour", "farmer", "bmc", "collection"], ["1 sour/adulterated farmer can spoiling an entire 10,000L tanker", "Delayed morning milking delivery beyond 2 hours"], ["Unrecoverable rejection of mixed pooled tankers", "Over-paying FAT incentives on adulterated milk"]),
            _bokg_stage("inbound_inventory_storage", "Bulk Milk Chiller (<4°C) & Cold-Chain Transit", "चिलर ठंडक (<4°C) व कोल्ड-चेन परिवहन", "Keep chilling vats strictly below 4-6°C (`temprature` threshold) during power cuts & rural transit.", "बिजली कटौती व ट्रांसपोर्ट के दौरान दूध को 4-6°C से ऊपर गरम न होने देना।", ["temprature", "temperature", "chiller", "cold_chain", "tanker", "transit_hours", "storage"], ["Chiller temperature drifting above 45-50°C / ambient warm band causing rapid bacterial souring", "Diesel generator delay at rural BMC"], ["Bacterial spoilage destroying UHT/curd shelf life", "Generator fuel surge losses"]),
            _bokg_stage("core_production_fulfillment", "Pasteurization, pH, Turbidity & Grade Processing", "प्लांट प्रोसेसिंग, pH व टर्बिडिटी नियंत्रण", "Maintain safe pH (6.5-6.8), low turbidity, pasteurization hygiene, and batch grading.", "प्लांट में pH 6.5-6.8, साफ़ फ़िल्ट्रेशन (Turbidity) और पैकिंग स्वच्छता बनाए रखना।", ["ph", "turbidity", "pasteurization", "grade", "quality", "line", "shift", "bacteria"], ["High acidity (`pH < 6.5`) + high temperature triggering batch curdling", "Dirty filtration membranes spiking turbidity"], ["Emergency paneer downgrade at 40% lower margin", "Plant CIP wash downtime between sour lots"]),
            _bokg_stage("sales_channel_pricing", "Morning Crate Distribution & Retail Cold Shelf", "सुबह दूध वितरण व रिटेल फ्रिज शेल्फ", "Deliver morning pouches before 6:30am peak Kirana window with crate return accountability.", "सुबह 6:30 बजे तक किराना/बूथ पर ठंडा दूध पहुँचाना और कैरेट वापस गिनना।", ["route", "crate", "booth", "retailer", "price", "sales", "discount", "channel"], ["Late morning truck missing commuter milk peak", "Retailer turning off chest-cooler overnight to save power"], ["Stale return leakage from retail coolers", "Lost blue/plastic crates"]),
            _bokg_stage("billing_cash_aftersales", "Farmer Weekly Payouts, Spoilage & Returns", "किसान पेमेंट, खराबी व रिटर्न समायोजन", "Tie BMC testing bonus cleanly to low bacteria/temperature compliance and track morning pouch spoilage claims.", "साफ़ व ठंडा दूध लाने वाले केंद्रों को बोनस और खराब पैकेट रिप्लेसमेंट पर नियंत्रण।", ["spoilage", "returned", "grade", "payout", "waste", "net_profit", "margin"], ["Paying flat rates regardless of sour risk", "Customer sour-milk backlash hitting brand trust in 48 hours"], ["100% ETP waste disposal cost on dumped lots", "Distributor churn to rival co-op"]),
        ],
        cash_formula="Ultra-Fast Perishable Cycle: Collect Day 0 Morning -> Process Day 0 Night -> Sell Day 1 Morning; Farmer payouts every 7-10 days",
        cash_trap_en="If 1 unchilled village batch mixes into the plant silo or retail coolers go warm overnight, 100% of raw value + processing cost turns sour within 8 hours.",
        cash_trap_hi="अगर एक गरम या खट्टा बैच पूरे प्लांट टैंकर में मिल जाए, तो पूरा का पूरा लॉट 8 घंटे के भीतर फटकर 100% नुकसान दे जाता है।",
        working_capital_days="2 - 12 days (ultra-perishable)",
        unit_economics_formula="Dairy Margin = Realized_Pouch_&_ValueAdd_Sales - Raw_Milk_FAT_Cost - Chilling_Transport - Sour_Spoilage_Loss",
        benchmark_ranges={"raw_milk_margin_pct": "12% - 20%", "value_add_curd_ghee_pct": "28% - 42%", "coldchain_spoilage_pct": "< 1.2%"},
        hidden_operational_leaks=["Blending borderline warm/sour village cans into clean tankers instead of segregating at intake", "Ignoring interactive temperature × pH tipping point cliffs", "Retailers unplugging dairy visicoolers overnight creating phantom plant quality complaints"],
        human_behavior_mechanics=["Village farmers deliver cleaner milk within 7 days when quality deductions AND clean-milk bonuses are transparent at the digital BMC meter.", "Retail booth owners unplug chillers at night to save ₹50 electricity unless crate-spoilage credits are tied to logger checks."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["temperature", "temprature", "ph", "turbidity", "chiller", "sour"], "action_pattern": "strict_gate_rejection_without_bmc_cooling", "upstream_ripple_en": "Farmers whose sour milk is rejected at plant without village-level BMC cooling defect to competing dairies.", "downstream_ripple_en": "Allowing unchilled borderline cans into tankers ruins whole-silo value and causes morning retail shortages.", "ripple_warning_hi": "बिना गाँव स्तर पर चिलर ठीक किए केवल गेट पर दूध वापस करने से किसान दूसरे डेयरी से जुड़ जाते हैं, जबकि गरम दूध मिलाने से पूरा टैंकर फट जाता है।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Village BMC center ID & ambient milking-to-chiller transit time locate where souring starts.", "गाँव कलेक्शन सेंटर ID और दूध निकलने से चिलर तक का समय खराबी की असली जड़ बताता है।"),
            "inbound_inventory_storage": ("Tanker GPS temperature loggers separate transit warming from plant failure.", "टैंकर में लगा तापमान लॉगर बताता है कि दूध रास्ते में गरम हुआ या प्लांट में।"),
            "core_production_fulfillment": ("Pasteurization & CIP clean-in-place cycle timestamps verify line hygiene.", "पाश्चराइजेशन तापमान व मशीन सफाई (CIP) का समय प्लांट डेटा में मिलता है।"),
            "sales_channel_pricing": ("Pouch vs Paneer/Curd conversion ratios determine how much borderline milk was salvaged.", "फटे/सीमावर्ती दूध से पनीर बनाकर कितना नुकसान बचाया गया यह अलग शीट में होता है।"),
            "billing_cash_aftersales": ("Retailer cooler audit & morning crate returns confirm downstream spoilage origin.", "दुकानदार का फ्रिज बंद तो नहीं था — यह अलग कूलर ऑडिट में दिखता है।"),
        },
    ),

    "web_cro_crm_funnel": _bokg_make_vertical(
        vertical_id="web_cro_crm_funnel",
        title_en="Digital Web Conversion Funnels (CRO) & CRM Direct Marketing",
        title_hi="डिजिटल वेबसाइट फ़नल (CRO) व CRM डायरेक्ट मार्केटिंग",
        linked_playbooks=["web_cro_funnel", "crm_growth_marketing"],
        schema_signals=[
            "bounce_rates", "bouncerates", "exit_rates", "exitrates", "page_values",
            "pagevalues", "product_related", "visitor_type", "administrative_duration",
            "z_costcontact", "acceptedcmp", "mntwines", "numwebpurchases", "poutcome",
            "campaign", "pdays", "ad_position", "browsing_history", "click", "ad_click",
            "ctr", "cpc", "impression", "time_of_day", "device_type",
        ],
        sourcing_en="Traffic & leads enter from paid Meta/Google ads, organic SEO, and historical CRM contact lists—paying upfront CPC/contact cost before session checkout or callback conversion.",
        sourcing_hi="ग्राहक Paid Ads (Meta/Google), SEO या पुराने CRM डेटाबेस से आते हैं, जहाँ प्रति-क्लिक या कॉल संपर्क का खर्च बिक्री से पहले लगता है।",
        stages=[
            _bokg_stage("sourcing_procurement", "Paid Media CPC, Ad Creative & List Hygiene", "एड क्लिक लागत (CPC) व CRM लिस्ट सफाई", "Pause toxic bot/junk sources, normalize birth/income outliers (`Year_Birth < 1920`), and focus pre-click spend on high-converting months/channels.", "खराब ट्रैफिक/फर्जी CRM एंट्री हटाना और प्री-क्लिक बजट सिर्फ़ अच्छे महीनों/चैनलों पर लगाना।", ["traffic_type", "source", "utm", "month", "weekend", "year_birth", "income", "job"], ["Buying cheap broad traffic with high BounceRates", "Using personal customer `Income` as company revenue"], ["Wasted CPC ad spend on non-commercial queries", "Blasting 100% of dead CRM rows below C/R break-even"]),
            _bokg_stage("inbound_inventory_storage", "Landing Speed, Audience Intent & Propensity", "लैंडिंग पेज स्पीड व ग्राहक इरादा", "Match landing page relevance and enforce out-of-fold CRM propensity cutoff `p >= C/R` before paid calls.", "सही लैंडिंग पेज दिखाना और कॉलिंग तभी करना जब कन्वर्ज़न उम्मीद ब्रेक-ईवन से ज़्यादा हो।", ["visitor_type", "administrative", "informational", "bounce_rates", "recency", "previous", "pdays"], ["Slow mobile landing page causing immediate bounce", "Calling fatigued lists >2x/month"], ["Organic brand trust fatigue & opt-outs", "Zero-margin phone-center cost on sub-break-even leads"]),
            _bokg_stage("core_production_fulfillment", "In-Session Cart Activity & Exit Rescue", "लाइव वेबसाइट कार्ट व एग्ज़िट रेस्क्यू", "Keep Track A (Pre-Click Ads) separate from Track B (Live On-Site Triggers on `PageValues > 0 AND ExitRates` spike).", "प्री-क्लिक विज्ञापन को लाइव वेबसाइट पॉपअप से अलग रखें (`PageValues > 0` सेशन पहले से कार्ट में हैं)।", ["page_values", "exit_rates", "product_related", "product_related_duration", "special_day", "operating_systems", "browser"], ["Recommending 'manual outbound phone calls' on anonymous browser sessions!", "Using mid-session `PageValues` inside Facebook Ad targeting"], ["Cart abandonment without guest-checkout persistence", "Using leaked post-call `duration` for pre-call targeting"]),
            _bokg_stage("sales_channel_pricing", "Surgical Couponing vs Organic Cannibalization", "स्मार्ट कूपन बनाम मुफ़्त की छूट का नुकसान", "Never hand blanket 10% coupons to 100% of `PageValues > 0` shoppers (56% already convert organically!).", "सभी कार्ट विज़िटर्स को 10% कूपन न दें — ~56% बिना कूपन भी खरीद लेंगे; कूपन सिर्फ़ हिचकिचाने वालों को दें।", ["z_costcontact", "z_revenue", "coupon", "discount", "accepted_cmp1", "accepted_cmp5", "poutcome"], ["Subsidizing organic buyers with unneeded checkout coupons", "Sending repeat calls to opted-out VIPs"], ["55%+ promo margin cannibalized cleanly on sure buyers", "Unsubscribe spikes from coupon spam"]),
            _bokg_stage("billing_cash_aftersales", "Net Incrementality & Campaign Payback ROI", "शुद्ध इंक्रीमेंटल लाभ व कैम्पेन ROI", "Compute exact `Pilot_Net` & Break-Even Conversion `C/R` cleanly in `MU` when source currency symbol is missing.", "बिना मुद्रा चिह्न वाली शीट में सटीक `MU` और ब्रेक-ईवन कन्वर्ज़न (`C/R`) से असली लाभ जांचें।", ["revenue", "response", "y", "subscribed", "deposit", "conversion", "net_profit"], ["Claiming `$` dollars on currency-unverified `Z_CostContact`/`Z_Revenue`", "Evaluating campaign gross orders without incremental lift"], ["Misleading vanity conversion counts losing cash after C/R", "Double-attributing organic returning buyers"]),
        ],
        cash_formula="Cash Cycle = Immediate Ad Click/Call Cost (Day 0) vs Checkout Revenue or Delayed Lead Conversion",
        cash_trap_en="Giving blanket 10% discount popups to everyone with `PageValues > 0` gives away pure profit on the ~55% organic buyers who were already clicking Buy Now.",
        cash_trap_hi="`PageValues > 0` देखकर हर विज़िटर को कूपन देने से ~55% वे ग्राहक जो बिना छूट के भी खरीदने वाले थे, कंपनी का पक्का मुनाफ़ा काट लेते हैं।",
        working_capital_days="Immediate Ad Spend vs 1-30d Conversion",
        unit_economics_formula="Net Funnel Gain = (Incremental_Converts × Unit_Margin) - (Organic_Cannibalized × Coupon) - Contact_Cost",
        benchmark_ranges={"web_session_conv_pct": "2% - 16%", "organic_cart_buy_share": "50% - 62%", "crm_break_even_mult": "p >= C / R"},
        hidden_operational_leaks=["Recommending outbound calls on anonymous browser telemetry (`ANONYMOUS_WEB_SESSION`)", "Using post-call `duration` or mid-session `PageValues` as pre-contact predictors", "Treating currency-unverified `Z_Revenue`/`Z_CostContact` as verified USD"],
        human_behavior_mechanics=["Shoppers visiting 2+ times (`Returning_Visitor`) compare prices across tabs — persistent carts & stock scarcity convert better than immediate spam popups.", "Over-contacting past CRM responders creates opt-out fatigue quickly."],
        supply_chain_ripple_rules=[
            {"trigger_keywords": ["page_values", "exit_rates", "coupon", "discount", "campaign", "poutcome"], "action_pattern": "blanket_coupon_high_intent", "upstream_ripple_en": "Ad budgets appear profitable on attributed ROAS while true incremental net contribution drops.", "downstream_ripple_en": "Blanket coupons subsidize 50%+ organic buyers and train `Returning_Visitor` cohorts to wait for exit discounts.", "ripple_warning_hi": "हर हाई-इंटेंट विज़िटर को कूपन देने से ग्राहक बिना छूट के खरीदना बंद करके पॉपअप का इंतज़ार करने की आदत डाल लेते हैं।"},
        ],
        blind_spot_prompts={
            "sourcing_procurement": ("Channel-level Ad CPC & creative spend aren't stored in session clickstreams.", "चैनल-वार विज्ञापन खर्च (Ad Spend) अलग एड मैनेजर में रहता है।"),
            "inbound_inventory_storage": ("Landing page load latency & mobile UX screenshots drive silent BounceRate spikes.", "मोबाइल लैंडिंग पेज स्पीड व स्क्रीन डिज़ाइन बाउंस रेट तय करते हैं।"),
            "core_production_fulfillment": ("Holdout A/B uplift control group is needed to separate true incremental sales from organic buys.", "A/B होल्डआउट टेस्ट से ही पता चलता है कि कूपन से असल नई बिक्री कितनी हुई।"),
            "sales_channel_pricing": ("Per-order gross margin & fulfillment cost determine exact C/R break-even floor.", "प्रति-ऑर्डर शुद्ध मार्जिन बिना जोड़ें कन्वर्ज़न ROI अधूरा रहता है।"),
            "billing_cash_aftersales": ("Downstream order returns/chargebacks after session checkout adjust net conversion value.", "वेबसाइट पेमेंट के बाद होने वाले रिटर्न असली फ़नल कमाई कम करते हैं।"),
        },
    ),
}

# Add the remaining 7 verticals concisely via a clean factory to cover ALL 20 real-world sectors!
def _bokg_register_additional_verticals() -> None:
    specs = [
        (
            "marketplace_platform_2sided",
            "Two-Sided Marketplace & Gig Platform (Supply × Demand Liquidity)",
            "टू-साइडेड मार्केटप्लेस व गिग प्लेटफ़ॉर्म",
            ["d2c_marketplace", "logistics_3pl_fleet"],
            ["seller_id", "driver_id", "rider", "gig", "take_rate", "gmv", "liquidity", "supply_cancel", "match_rate", "marketplace"],
            "Balances independent sellers/drivers (Supply) against end buyers/riders (Demand); zero own inventory except platform take-rate, trust verification & subsidy pool.",
            "खरीदार और विक्रेता/पार्टनर के बीच प्लेटफ़ॉर्म टेक-रेट, क्वालिटी जांच और सही समय पर उपलब्धता (Liquidity) से चलता है।",
            "Two-sided subsidy cycles risk burning VC/cash when subsidized buyers flee once discounts stop",
            "सब्सिडी बंद होते ही दोनों तरफ़ के उपयोगकर्ता भाग सकते हैं यदि मूल सेवा व भरोसा मज़बूत न हो।",
            "Net Platform Margin = (GMV × Take_Rate) - Buyer_Discounts - Partner_Incentives - Fraud_Chargebacks",
            {"take_rate_pct": "12% - 25%", "supply_fill_rate_pct": "85% - 96%"},
            ["Buyer-side promos flooding zones where driver/seller supply is empty (causes instant cancellations)", "Fake self-dealing subsidy farming between colluding buyer/seller accounts"],
            ["If sellers face 3 late payouts or unfair penalties, top supply exits first, destroying buyer fill rates."],
            ["supply", "partner", "seller", "take_rate", "subsidy", "incentive"],
            "Cutting partner payouts abruptly drains top sellers first, collapsing buyer conversion across whole cities.",
            "पार्टनर कमीशन या इंसेंटिव अचानक काटने से अच्छे विक्रेता/ड्राइवर कम होते हैं और ग्राहक को माल न मिलने से कन्वर्ज़न गिरता है।",
        ),
        (
            "b2b_services_agency",
            "IT Consulting, Agencies & Professional Services Utilization",
            "IT सर्विसेज़, एजेंसी व प्रोफेशनल कंसल्टिंग",
            ["b2b_saas_devtools", "hr_workforce_attrition"],
            ["billable_hours", "utilization", "bench", "retainer", "project_id", "consultant", "scope_creep", "milestone_billing", "agency"],
            "Relies strictly on skilled human billable hours, contractor bench allocation, and scoped SOW retainer milestones.",
            "सीधे कुशल टीम के बिलिंग घंटे (Billable Hours), बेंच उपयोग और प्रोजेक्ट माइलस्टोन डिलीवरी पर आधारित है।",
            "Payroll goes out monthly while fixed-price scope creep & unbilled bench time wipe out net agency profit",
            "कर्मचारियों की सैलरी हर महीने जाती है जबकि बिना एक्स्ट्रा बिल वाले काम (Scope Creep) व खाली बेंच पूरा मुनाफ़ा खा जाते हैं।",
            "Net Engagement Margin = Realized_Retainer_&_Hours - Loaded_Talent_Cost - Bench_Carry - Unbilled_Overruns",
            {"billable_utilization_pct": "72% - 85%", "gross_delivery_margin": "35% - 55%"},
            ["Counting high-revenue fixed-fee accounts where unlogged overtime pushes true hourly margin below zero", "Long bench stalls between contract renewals"],
            ["Saying 'yes' to un-scoped client favors burns delivery teams out and delays paying milestones."],
            ["utilization", "bench", "retainer", "hours", "scope"],
            "Slashing delivery headcount mid-contract delays client milestones and forfeits final acceptance payments.",
            "डिलीवरी टीम कम करने से प्रोजेक्ट माइलस्टोन लटकते हैं और ग्राहक से अंतिम बिल का भुगतान रुक जाता है।",
        ),
        (
            "automotive_fleet_ev",
            "Automotive Dealerships, Service Workshops & EV/Fuel Efficiency",
            "ऑटोमोबाइल डीलरशिप, वर्कशॉप व ईंधन दक्षता",
            ["manufacturing_scada", "logistics_3pl_fleet"],
            [
                "mpg", "cylinders", "displacement", "horsepower", "model_year", "origin",
                "vin", "service_bay", "dealership", "spare_parts", "ev_range", "mileage",
                "maketxt", "modeltxt", "yeartxt", "drive_train", "fuel_type", "fuel_sys",
                "trans_type", "veh_speed", "tire_size", "tire_fail_type", "anti_brakes",
                "cruise_cont", "num_cyls", "crash", "compdesc", "odino", "cmplid",
                "vehicle_operator", "vehicles_towed", "miles", "mfr_name",
            ],
            "Combines OEM vehicle floor-plan financing (interest ticking daily on yard inventory!), workshop service bays, and high-margin OEM spare parts.",
            "गाड़ियों की शोरूम फंडिंग (यार्ड में खड़ी गाड़ी पर रोज़ ब्याज लगता है!), सर्विस बे और ज़्यादा मार्जिन वाले स्पेयर पार्ट्स से चलता है।",
            "Floor-plan dealer interest ticks every day a slow trim sits on lot while high-margin workshop service retains profit",
            "शोरूम में खड़ी धीमी गाड़ियों पर रोज़ बैंक ब्याज चलता है — असली मुनाफ़ा सर्विस वर्कशॉप और स्पेयर पार्ट्स बचाते हैं।",
            "Dealer Margin = Front_Vehicle_Margin + Finance/Insurance_Comm + Workshop_Labor_&_Parts - Floorplan_Interest",
            {"new_car_margin_pct": "4% - 9%", "service_parts_margin_pct": "32% - 50%"},
            ["Ignoring >60-day floorplan inventory carry cost on heavy high-cylinder slow movers", "Focusing solely on front car discounts instead of 3-year service retention"],
            ["Buyers return to the showroom for accessories/upgrades only when First-Service bay turnaround feels effortless."],
            ["mpg", "cylinders", "weight", "horsepower", "floorplan"],
            "Over-stocking low-efficiency/heavy trims locks dealer credit limits and spikes floorplan interest burn.",
            "कम माइलेज या धीमे बिकने वाले भारी मॉडल ज़्यादा स्टॉक करने से डीलर क्रेडिट लिमिट और ब्याज लागत बढ़ जाती है।",
        ),
        (
            "consumer_subscription_ott",
            "Consumer Media, Gaming, Music Streaming & Digital Content",
            "मीडिया, ओटीटी, म्यूज़िक स्ट्रीमिंग व डिजिटल कंटेंट",
            ["telecom_subscriptions", "web_cro_crm_funnel"],
            ["streams", "in_spotify_playlists", "in_apple_playlists", "bpm", "danceability", "valence", "energy", "acousticness", "views", "watch_time", "subscriber", "ott"],
            "Relies on catalog licensing royalties, creator/label revenue shares, CDN streaming bandwidth, and cross-platform playlist discovery.",
            "म्यूज़िक/वीडियो कंटेंट लाइसेंस, क्रिएटर रॉयल्टी शेयर, CDN बैंडविड्थ और प्लेलिस्ट डिस्कवरी एल्गोरिद्म पर आधारित है।",
            "Licensing guarantees must be paid upfront while passive casual users fail to renew or monetize ad impressions",
            "कंटेंट लाइसेंस/रॉयल्टी की कीमत पहले तय हो जाती है — यदि प्लेलिस्ट जुड़ाव व रिटेंशन कम रहा तो मुनाफ़ा घटता है।",
            "Net Content ROI = (Sub_ARPU + Ad_eCPM_Revenue) - Royalty_License_Share - CDN_Delivery - Creator_CAC",
            {"playlist_discovery_lift": "3x - 8x", "free_to_paid_conv": "4% - 12%"},
            ["Treating non-monetary popularity/stream counts as USD currency", "Over-crediting song BPM audio traits when platform playlist placement drives distribution"],
            ["Listeners cancel subscriptions within 48h of finishing 1 hit show unless algorithmic discovery hooks them onto a second habit."],
            ["streams", "playlists", "views", "retention"],
            "Over-paying for one-hit exclusives without catalog discovery trails creates immediate post-release churn spikes.",
            "सिर्फ़ एक हिट शो/गाने पर भारी पैसा लगाने से उसके खत्म होते ही ग्राहक तुरंत सब्सक्रिप्शन छोड़ देते हैं।",
        ),
        (
            "energy_utilities_solar",
            "Energy, Solar EPC, Utilities & Meter Operations",
            "ऊर्जा, सोलर EPC व यूटिलिटी मीटर संचालन",
            ["manufacturing_scada", "b2b_wholesale_udhaar"],
            ["kwh", "watt", "solar", "inverter", "grid", "transformer", "outage", "billing_cycle", "tariff", "power_factor", "subsidy", "epc"],
            "Flows from grid/solar generation & inverter hardware procurement through EPC site installation, net-metering approvals, and monthly utility billing/collection.",
            "सोलर पैनल/इन्व्हर्टर खरीद, साइट इंस्टॉलेशन (EPC), सरकारी नेट-मीटरिंग मंजूरी व मासिक बिजली बिल वसूली पर चलता है।",
            "Slow utility net-metering approvals stall final 20-30% EPC milestone payments while panel inventory sits billed",
            "नेट-मीटरिंग और सरकारी सब्सिडी मंजूरी में देरी से आखिरी 20-30% पेमेंट महीनों अटक जाती है।",
            "Net Energy / EPC Margin = Tariff_or_EPC_Contract - Hardware_BOQ - Line_Loss_AT&C - Collection_Default",
            {"epc_gross_margin_pct": "14% - 24%", "at_c_line_loss_pct": "< 12%"},
            ["Line theft/AT&C losses masquerading as demand dips", "Un-billed reactive power penalty (low power factor) on industrial meters"],
            ["Commercial buyers prioritize guaranteed monthly bill savings & uptime SLA over slight panel brand differences."],
            ["outage", "kwh", "tariff", "subsidy"],
            "Delaying preventive transformer/inverter servicing causes peak summer generation collapse when tariffs peak.",
            "गर्मियों के पीक से पहले ट्रांसफ़ॉर्मर व इन्व्हर्टर सर्विस न करने से सबसे ज़्यादा कमाई वाले महीनों में सप्लाई बंद होती है।",
        ),
        (
            "jewelry_gems_luxury",
            "Jewelry, Gems, Diamonds & High-Ticket Luxury Goods",
            "ज्वेलरी, हीरे-जेवरात व हाई-टिकट लक्ज़री व्यवसाय",
            ["retail_pos_inventory", "manufacturing_scada"],
            ["carat", "cut", "clarity", "color", "depth", "table", "hallmark", "making_charge", "gold_rate", "wastage", "certified", "gia"],
            "Bullion/rough stones flow through master karigar artisans (casting, polishing, GIA certification) with high metal lock-up costs and making-charge differentiation.",
            "कच्चा सोना/रफ़ हीरे कारीगरों की कटिंग-पॉलिशिंग, हॉलमार्किंग व सर्टिफिकेशन (GIA) से गुजरकर ऊँचे मेटल लॉक-अप और मेकिंग चार्ज के साथ बिकते हैं।",
            "Huge working capital sits locked in bullion/loose stones; suboptimal cutting dimensions downgrade grade & slash resale price",
            "महीन कारीगरी या कट गहराई (`depth`) जरा सी बिगड़ने पर पूरे महँगे हीरे/ज्वेलरी का ग्रेड गिरकर लाखों की वैल्यू कम हो जाती है।",
            "Net Luxury Margin = Making_Charges + Stone_Spread - Karigar_Wastage - Metal_Hedging_Cost - Vault_Insurance",
            {"cut_defect_scrap_pct": "5% - 14%", "karigar_gold_wastage_pct": "1.5% - 3.5%"},
            ["Using `x`, `y`, `z` physical millimeter stone dimensions as classification targets", "Skipping tolerance checks on `depth`/`table` geometry destroying Ideal cut certification"],
            ["High-ticket buyers pay premium making charges willingly when backed by independent GIA/BIS hallmark trust."],
            ["cut", "depth", "clarity", "carat", "wastage"],
            "Pushing karigar speed without strict `depth`/`table` gauges doubles Fair/Good grade re-cuts and carat loss.",
            "तेज़ उत्पादन के दबाव में कट की गहराई (`depth`/`table`) की जांच छूटने से महँगा पत्थर कम ग्रेड में चला जाता है।",
        ),
        (
            "food_fmcg_dist",
            "Packaged Food, Beverage & Cold-Storage FMCG Distribution",
            "पैकेज्ड फूड, बेवरेज व कोल्ड-स्टोरेज वितरण",
            ["b2b_wholesale_udhaar", "agri_dairy_coldchain"],
            ["fssai", "shelf_life", "best_before", "case_size", "distributor_margin", "claim_expiry", "cold_storage", "beverage", "fmcg"],
            "Factory batches route through C&F hubs to area super-stockists and beat-sales vans serving thousands of kirana outlets with strict shelf-life coding.",
            "फैक्ट्री से C&F डिपो → सुपर-स्टॉकिस्ट → बीट सेल्स वैन के ज़रिए हजारों किराना दुकानों तक तय शेल्फ-लाइफ के साथ माल जाता है।",
            "Over-pushing primary billing onto stockists fills their godowns with near-expiry stock that bounces back as credit claims later",
            "स्टॉकिस्ट पर प्राइमरी बिलिंग का दबाव डालकर माल ठूँसने से 3 महीने बाद वही माल एक्सपायर होकर क्लेम/वापसी बन जाता है।",
            "Net Brand Contribution = Secondary_Sales - Trade_Schemes - Van_Logistics - Expired_Damage_Claims",
            {"primary_vs_secondary_gap": "< 8%", "damage_expiry_claim_pct": "1.5% - 4.0%"},
            ["Celebrating fake Month-End 'Primary Stocking' while secondary off-take stays flat", "Van beat fuel burn on zero-order low-drop rural stops"],
            ["Beat salesmen prioritize cash-incentive SKUs unless expiry-return metrics deduct directly from monthly commission."],
            ["expiry", "scheme", "primary", "distributor"],
            "Month-end primary target dumping artificially spikes current revenue while creating guaranteed Q+1 expiry write-off waves.",
            "महीने के अंत में डिस्ट्रीब्यूटर को ज़बरदस्ती माल देने से आज की सेल दिखती है पर अगली तिमाही में एक्सपायरी क्लेम आता है।",
        ),
        (
            "general_enterprise_operations",
            "General Enterprise & Tabular Operations (Schema-Agnostic)",
            "सामान्य एंटरप्राइज व डेटा संचालन (ब्रेक-ईवन और होल्डआउट पायलट)",
            ["general_enterprise_operations"],
            [],
            "Cross-functional organizational workflow where policies are validated purely via empirical segment statistics, out-of-fold predictive accuracy, and controlled holdout pilots rather than hardcoded sector templates.",
            "यह एक सामान्य संगठनात्मक डेटासेट है — यहाँ किसी क्षेत्र के अनुमान थोपने के बजाय सिर्फ़ आंकड़ों की सांख्यिकी, होल्डआउट टेस्ट व छोटे पायलट से फैसले लिए जाते हैं।",
            "Forcing retail/inventory jargon onto census, survey, or general demographic cohorts causes false operational actions.",
            "गैर-रिटेल डेटा पर दुकान/इन्वेंट्री के नियम थोपने से गलत व्यावसायिक फैसले निकलते हैं।",
            "Net Decision Lift = Verified_Incremental_Outcome_Change - Pilot_Execution_Cost - Unintended_Demographic_Bias",
            {"calibration_ece_pct": "< 5.0%", "pilot_holdout_share_pct": "15% - 25%"},
            ["Over-interpreting demographic proxy columns instead of controllable operational policies", "Extrapolating correlational patterns to unseen segments without OOD checks"],
            ["Operational teams adopt policy changes smoothly only after a 14-day low-risk pilot proves measurable benefit."],
            ["pilot", "threshold", "segment", "policy"],
            "Full rollouts before A/B holdout verification risk unintended side-effects across unmeasured populations.",
            "बिना कंट्रोल्ड पायलट के एक साथ पूरा नियम बदलने से अनपेक्षित नुकसान हो सकता है।",
        ),
    ]

    for (
        vid, ten, thi, playbooks, sigs, src_en, src_hi,
        ct_en, ct_hi, uef, br, leaks, hum, r_kws, r_dn, r_hi
    ) in specs:
        r_pat = f"{vid}_operational_ripple"
        r_up = r_dn
        sigs_l = list(sigs)
        stages = [
            _bokg_stage("sourcing_procurement", "Upstream Sourcing & Supply Origin", "आपूर्ति व कच्चा माल स्रोत", src_en, src_hi, sigs_l[:3] + ["cogs", "vendor", "supplier"], ["Upstream bottleneck or quality variance", "Supplier lead-time drift"], ["Expedited spot procurement costs", "Defect write-offs"]),
            _bokg_stage("inbound_inventory_storage", "Inventory / Capacity Readiness", "इन्वेंट्री व क्षमता तैयारी", "Manage capacity utilization, shelf-life aging, and buffer balance.", "क्षमता उपयोग, एजिंग और स्टॉक बफ़र संतुलित रखना।", sigs_l[2:6] + ["inventory", "stock", "warehouse", "aging"], ["Capital locked in slow-aging capacity", "Under-utilized buffer during peak"], ["Carrying interest & shrinkage", "Idle capacity overhead"]),
            _bokg_stage("core_production_fulfillment", "Core Service / Production Execution", "मुख्य सेवा / उत्पादन निष्पादन", "Deliver SLA-compliant core output while enforcing tight operating red-lines.", "तय सीमा व क्वालिटी के भीतर मुख्य सेवा या माल तैयार करना।", sigs_l[4:9] + ["delay", "quality", "sla"], ["Peak-window overload degrading quality", "Sub-standard process drift"], ["Rework & penalty cost", "Emergency overtime"]),
            _bokg_stage("sales_channel_pricing", "Commercial Pricing, Channels & Demand", "बिक्री चैनल, मूल्य व मांग", "Optimize unit realization across acquisition channels without over-discounting.", "सही चैनल से सही दाम पर बिक्री करना और बेवजह छूट से बचना।", sigs_l[6:] + ["price", "discount", "channel", "sales"], ["Margin erosion from blanket discounts", "Weak channel acquisition payback"], ["Cannibalized organic margin", "Unprofitable acquisition burn"]),
            _bokg_stage("billing_cash_aftersales", "Cash Collection, Retention & Quality Audit", "पेमेंट वसूली, रिटेंशन व क्वालिटी जांच", "Enforce fast cash settlement, warranty/claim control, and repeat retention.", "तेज़ पेमेंट वसूली, क्लेम/रिटर्न रोकथाम और ग्राहक रिटेंशन।", ["profit", "margin", "churn", "returned", "claim", "net_profit"], ["Slow settlements locking working capital", "Preventable post-delivery churn"], ["Credit write-offs & SLA chargebacks", "Lost referral LTV"]),
        ]
        bp_map = {
            sid: (
                f"Columns for `{sid}` are missing from this upload — verify operational reality directly before large CapEx.",
                f"इस शीट में `{sid}` चरण के कॉलम नहीं हैं — बड़ा खर्च करने से पहले ज़मीनी जांच ज़रूरी है।",
            )
            for sid in CANONICAL_STAGE_IDS
        }
        BUSINESS_OPERATIONS_ENCYCLOPEDIA[vid] = _bokg_make_vertical(
            vertical_id=vid,
            title_en=ten,
            title_hi=thi,
            linked_playbooks=playbooks,
            schema_signals=sigs_l,
            sourcing_en=src_en,
            sourcing_hi=src_hi,
            stages=stages,
            cash_formula="Cash Cycle = Inventory/Capacity_Hold + Collection_DSO - Supplier_Credit",
            cash_trap_en=ct_en,
            cash_trap_hi=ct_hi,
            working_capital_days="15 - 75 days",
            unit_economics_formula=uef,
            benchmark_ranges=br,
            hidden_operational_leaks=leaks,
            human_behavior_mechanics=hum,
            supply_chain_ripple_rules=[
                {
                    "trigger_keywords": r_kws,
                    "action_pattern": r_pat,
                    "upstream_ripple_en": r_up,
                    "downstream_ripple_en": r_dn,
                    "ripple_warning_hi": r_hi,
                }
            ],
            blind_spot_prompts=bp_map,
        )


_bokg_register_additional_verticals()


# =============================================================================
# RUNTIME OPERATING-MODEL RESOLVER, VALUE-CHAIN MAPPER & RIPPLE EVALUATOR
# =============================================================================
# Behavioral Value-Content Fingerprints for Schema-Obfuscated / Hinglish Tables
_BOKG_VALUE_BEHAVIOR_SIGNALS: Dict[str, Tuple[str, ...]] = {
    "telecom_subscriptions": (
        "month_to_month", "one_year", "two_year", "fiber_optic", "dsl",
        "electronic_check", "mailed_check", "no_internet_service", "no_phone_service",
    ),
    "hr_workforce_attrition": (
        "travel_rarely", "travel_frequently", "non_travel", "research_development",
        "human_resources", "sales_executive", "laboratory_technician",
        "healthcare_representative", "manufacturing_director", "life_sciences",
        "voluntarily_terminated", "terminated_for_cause", "production_technician_i",
        "area_sales_manager",
    ),
    "retail_pos_inventory": (
        "standard_class", "second_class", "first_class", "office_supplies", "furniture",
    ),
    "healthcare_clinical": (
        "malignant", "benign", "hospital", "physician", "health_professional",
        "lay_user_patient", "malfunction", "inpatient", "outpatient", "emergency",
        "elective", "urgent",
    ),
    "fintech_credit_lending": (
        "chgoff", "pif", "sba_express_program", "preferred_lenders_program",
        "charged_off", "fully_paid",
    ),
    "automotive_fleet_ev": (
        "service_brakes", "air_bags", "power_train", "electrical_system",
        "suv", "sedan", "pickup",
    ),
    "agri_dairy_coldchain": (
        "paneer", "buttermilk", "curd", "ghee", "lassi", "yogurt",
        "tetra_pack", "polythene_packet", "ice_cream", "amul", "mother_dairy",
        "dodla_dairy",
    ),
}

# Generic cross-domain words allowed as supporting exact column hits ONLY, never solo sub-tokens.
_BOKG_AMBIGUOUS_SIGNALS: Set[str] = {
    "previous", "dealer", "revenue", "segment", "charges", "branch", "size", "fit",
    "season", "collection", "origin", "color", "colour", "cut", "depth", "table",
    "energy", "views", "yield", "balance", "tip", "smoker", "contract", "tenure",
    "latitude", "longitude", "attendance", "utilization", "temperature", "taste",
    "fat", "distance", "carrier", "campaign", "agency", "marketplace", "shelf",
    "meal", "default", "exited", "click", "store", "item", "sales", "salary",
    "brand", "source", "type", "status", "rating", "score", "price", "profit",
    "discount", "quantity", "product", "order", "customer", "miles",
}
_BOKG_STRONG_CLINICAL_VALS: Set[str] = {
    "malignant", "benign", "health_professional", "physician",
}


def sample_value_tokens(df: Optional[pd.DataFrame], max_rows: int = 200) -> Set[str]:
    """Samples normalized value phrases from low-cardinality categorical columns for schema-agnostic domain detection."""
    val_toks: Set[str] = set()
    if not isinstance(df, pd.DataFrame) or df.empty:
        return val_toks
    sub = df.head(max_rows)
    for col in sub.columns:
        ser = sub[col]
        if pd.api.types.is_numeric_dtype(ser) or pd.api.types.is_bool_dtype(ser):
            continue
        nunq = int(ser.nunique(dropna=True))
        if not (2 <= nunq <= 35):
            continue
        for raw_v in ser.dropna().unique():
            vn = _bokg_norm(str(raw_v))
            if len(vn) >= 3:
                val_toks.add(vn)
    return val_toks


def resolve_business_operating_model(
    df: Optional[pd.DataFrame] = None,
    playbook_id: Optional[str] = None,
    target_col: Optional[str] = None,
    cost_col: Optional[str] = None,
    business_category: Optional[str] = None,
) -> Dict[str, Any]:
    """Resolves the sharpest matching business vertical across all encyclopedic models using column + value semantics."""
    cols = list(df.columns) if isinstance(df, pd.DataFrame) else []
    extra = [x for x in (target_col, cost_col, business_category) if x]
    norm_cols, toks = _bokg_tokens(cols + extra)
    joined = " ".join(norm_cols)
    val_toks = sample_value_tokens(df)
    has_produce_or_clinical = any(
        k in toks or k in joined
        for k in ("sweetness", "crunchiness", "juiciness", "ripeness", "acidity", "brix", "diagnosis", "radius_mean", "concavity")
    )
    has_apparel_ctx = any(
        k in toks or k in joined
        for k in ("apparel", "garment", "fabric", "footwear", "shoe_size", "sleeve", "collar", "lookbook", "style_id")
    )

    pb_low = str(playbook_id or "").strip().lower()
    cat_low = str(business_category or "").strip().lower()

    best_id = "general_enterprise_operations"
    best_score = -1.0
    best_strong_hits = 0
    best_weak_hits = 0

    for vid, spec in BUSINESS_OPERATIONS_ENCYCLOPEDIA.items():
        if vid == "general_enterprise_operations":
            continue
        score = 0.0
        strong_hits = 0
        weak_hits = 0
        for sig in spec.get("schema_signals") or []:
            sn = _bokg_norm(sig)
            if not sn:
                continue
            # Disambiguate generic 'size'/'fit' from apparel when produce/clinical features exist without apparel terms
            if vid == "apparel_fashion_retail" and sn in ("size", "fit", "season") and has_produce_or_clinical and not has_apparel_ctx:
                continue
            if sn in norm_cols:
                if sn in _BOKG_AMBIGUOUS_SIGNALS:
                    score += 1.2
                    weak_hits += 1
                else:
                    score += 3.5
                    strong_hits += 1
            elif "_" in sn and sn in joined:
                score += 3.0
                strong_hits += 1
            elif sn in toks:
                if sn in _BOKG_AMBIGUOUS_SIGNALS or len(sn) < 3:
                    continue
                score += 2.5
                strong_hits += 1

        if vid == "retail_pos_inventory" and {"store", "item", "sales"} <= toks:
            score += 3.5
            strong_hits += 1

        # Behavioral cell-value match boosts domain accuracy even under 100% Hinglish/renamed columns
        v_sigs = _BOKG_VALUE_BEHAVIOR_SIGNALS.get(vid, ())
        if v_sigs and val_toks:
            matched_vals = [vs for vs in v_sigs if vs in val_toks]
            v_hits = len(matched_vals)
            score += min(9.6, v_hits * 2.4)
            if v_hits >= 2 or (vid == "healthcare_clinical" and any(v in _BOKG_STRONG_CLINICAL_VALS for v in matched_vals)):
                strong_hits += 1
            elif v_hits == 1:
                weak_hits += 1

        if pb_low and pb_low != "general_enterprise_operations" and pb_low in [p.lower() for p in (spec.get("linked_playbooks") or [])]:
            score += 2.0
            if vid == pb_low:
                strong_hits += 1
        if pb_low and pb_low != "general_enterprise_operations" and vid == pb_low:
            score += 2.5
            strong_hits += 1
        if cat_low and (cat_low == vid or cat_low in [p.lower() for p in (spec.get("linked_playbooks") or [])]):
            score += 2.0
            strong_hits += 1

        if score > best_score:
            best_score = score
            best_id = vid
            best_strong_hits = strong_hits
            best_weak_hits = weak_hits

    qualified = best_score >= 3.0 and (
        best_strong_hits >= 1
        or best_weak_hits >= 3
        or (best_weak_hits >= 2 and best_score >= 3.5)
    )
    if not qualified:
        best_id = "general_enterprise_operations"

    return dict(BUSINESS_OPERATIONS_ENCYCLOPEDIA.get(best_id, BUSINESS_OPERATIONS_ENCYCLOPEDIA["general_enterprise_operations"]))


def map_dataset_to_value_chain(
    df: Optional[pd.DataFrame],
    operating_model: Dict[str, Any],
    top_driver_col: Optional[str] = None,
) -> Dict[str, Any]:
    """Maps physical columns onto the 5 end-to-end value-chain stages to spot visibility & blind spots."""
    cols = [str(c) for c in (df.columns if isinstance(df, pd.DataFrame) else []) if not str(c).startswith("_")]
    stages = operating_model.get("value_chain_stages") or []
    bp_prompts = operating_model.get("blind_spot_prompts") or {}

    observed_stages: List[str] = []
    blind_spot_stages: List[str] = []
    column_stage_map: Dict[str, List[str]] = {}
    blind_spot_warnings_en: List[str] = []
    blind_spot_warnings_hi: List[str] = []
    active_bottleneck_stage: Optional[str] = None
    top_norm = _bokg_norm(top_driver_col or "")

    for st in stages:
        sid = str(st.get("stage_id") or "")
        tip_cols = [_bokg_norm(tc) for tc in (st.get("typical_columns") or []) if tc]
        matched: List[str] = []
        for c in cols:
            cn = _bokg_norm(c)
            c_toks = set(cn.split("_"))
            if any((tc == cn or tc in c_toks or (len(tc) >= 5 and tc in cn)) for tc in tip_cols):
                matched.append(c)
        column_stage_map[sid] = matched
        if matched:
            observed_stages.append(sid)
            if top_norm and any(_bokg_norm(mc) == top_norm for mc in matched):
                active_bottleneck_stage = sid
        else:
            blind_spot_stages.append(sid)
            w_pair = bp_prompts.get(sid)
            if isinstance(w_pair, (tuple, list)) and len(w_pair) >= 2:
                blind_spot_warnings_en.append(f"[{st.get('stage_name_en', sid)}] {w_pair[0]}")
                blind_spot_warnings_hi.append(f"[{st.get('stage_name_hi', sid)}] {w_pair[1]}")

    tot_st = max(len(stages), 1)
    cov_pct = round((len(observed_stages) / tot_st) * 100.0, 1)

    obs_names_en = [
        st["stage_name_en"] for st in stages if st["stage_id"] in observed_stages
    ]
    bs_names_en = [
        st["stage_name_en"] for st in stages if st["stage_id"] in blind_spot_stages
    ]
    obs_names_hi = [
        st["stage_name_hi"] for st in stages if st["stage_id"] in observed_stages
    ]
    bs_names_hi = [
        st["stage_name_hi"] for st in stages if st["stage_id"] in blind_spot_stages
    ]

    summary_en = (
        f"Operating Model: {operating_model.get('title_en')} ({cov_pct:.0f}% end-to-end value-chain visibility: "
        f"{len(observed_stages)}/{tot_st} stages observed [{', '.join(obs_names_en) or 'None'}]; "
        f"blind-spot stages outside sheet [{', '.join(bs_names_en) or 'None'}])."
    )
    summary_hi = (
        f"बिज़नेस मॉडल: {operating_model.get('title_hi')} (संपूर्ण सप्लाई-चेन दृश्यता {cov_pct:.0f}%: "
        f"{len(observed_stages)}/{tot_st} चरण शीट में मौजूद [{', '.join(obs_names_hi) or 'कोई नहीं'}]; "
        f"अदृश्य ब्लाइंड-स्पॉट चरण [{', '.join(bs_names_hi) or 'कोई नहीं'}])।"
    )

    return {
        "operating_model_id": operating_model.get("vertical_id"),
        "operating_model_title_en": operating_model.get("title_en"),
        "operating_model_title_hi": operating_model.get("title_hi"),
        "observed_stages": observed_stages,
        "blind_spot_stages": blind_spot_stages,
        "value_chain_coverage_pct": cov_pct,
        "column_stage_map": column_stage_map,
        "active_bottleneck_stage": active_bottleneck_stage,
        "blind_spot_warnings_en": blind_spot_warnings_en,
        "blind_spot_warnings_hi": blind_spot_warnings_hi,
        "value_chain_summary_en": summary_en,
        "value_chain_summary_hi": summary_hi,
    }


def evaluate_supply_chain_ripples(
    text_or_columns: Sequence[str],
    operating_model: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Matches relevant upstream/downstream supply-chain ripples for any decision or schema slice."""
    _, toks = _bokg_tokens(list(text_or_columns or []))
    joined = " ".join(_bokg_norm(x) for x in (text_or_columns or []))
    matched: List[Dict[str, Any]] = []
    for rule in (operating_model.get("supply_chain_ripple_rules") or []):
        kws = [_bokg_norm(k) for k in (rule.get("trigger_keywords") or []) if k]
        if any((k in toks or k in joined) for k in kws):
            matched.append(dict(rule))
    if not matched and operating_model.get("supply_chain_ripple_rules"):
        matched.append(dict(operating_model["supply_chain_ripple_rules"][0]))
    return matched


__all__ = [
    "CANONICAL_STAGE_IDS",
    "BUSINESS_OPERATIONS_ENCYCLOPEDIA",
    "resolve_business_operating_model",
    "map_dataset_to_value_chain",
    "evaluate_supply_chain_ripples",
]
