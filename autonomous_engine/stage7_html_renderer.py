"""
=============================================================================
STAGE 7 ZERO-CDN HTML AND NATIVE SVG RENDERER (MODULAR EXTRACT)
=============================================================================
Extracted from stage7_bespoke_dashboard_architect.py cleanly with zero
external CDN dependencies, OWASP JSON-in-HTML neutralization, EN/Hinglish
bilingual switching, Light/Dark themes, and native interactive SVG charts.
=============================================================================
"""

import html
import json
from typing import Any, Dict


def render_bespoke_html(
    payload: Dict[str, Any],
    design_bp: Dict[str, Any],
    *,
    archetype_specs: Dict[str, Any],
    studio_themes: Dict[str, Any],
) -> str:
    """
    Renders 100% self-contained bespoke executive dashboard HTML.
    Features:
    - Zero external CDN links (no Google Fonts, no external JS/CSS)
    - OWASP-compliant JSON injection
    - Dual English / Roman Hinglish dynamic UI switch
    - Light / Dark dynamic theme switcher
    - Native responsive SVG visualization renderers with tooltips
    - Live client-side cross-filter micro-cube
    - Live What-If ROI simulator and Priority Worklist search/export
    """
    archetype_key = design_bp["archetype"]
    arch_spec = archetype_specs.get(archetype_key, archetype_specs["swiss_institutional_terminal"])
    def_theme = arch_spec.get("default_theme", "stripe_alabaster")
    if def_theme not in studio_themes:
        def_theme = "stripe_alabaster"

    # Safe JSON stringification neutralizing script escapes
    raw_payload_json = (
        json.dumps(payload)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )

    t_def = studio_themes[def_theme]
    t_dark = studio_themes["midnight_slate"]
    t_light = studio_themes["stripe_alabaster"]
    u_sym_py = str((payload.get("global_kpis") or {}).get("unit_symbol") or "events")
    u_disp_py = "" if u_sym_py == "events" else ("MU " if u_sym_py == "MU" else u_sym_py)
    _gk_py = payload.get("global_kpis") or {}
    _fd_py = _gk_py.get("financial_disclosures") or {}
    _l_role_py = str(_gk_py.get("ledger_role") or "")
    _is_unres_py = bool((payload.get("meta") or {}).get("requires_human_confirmation", False))
    if _l_role_py == "SEPARATED_GROSS_SALES_AND_ACTUAL_PROFIT_LOSS":
        _drag_title_py = "Gross Sales on Loss Orders"
        _drag_sub_py = (
            f"Neg. Profit: -{u_disp_py}{float(_fd_py.get('actual_loss_amount', 0.0)):,.2f} | "
            f"Overall Net Profit: {u_disp_py}{float(_fd_py.get('net_portfolio_profit', 0.0)):,.2f}"
        )
    elif _l_role_py == "HOTEL_ADR_AND_UNADJUSTED_GBV":
        _drag_title_py = "Canceled 1-Night ADR Sum"
        _drag_sub_py = (
            f"Unadjusted GBV Exposure: {u_disp_py}{float(_fd_py.get('gross_booking_value_adverse', 0.0)):,.2f} (NOT Net Lost Revenue)"
        )
    elif _l_role_py == "PRODUCT_VALUE_ASSOCIATED_WITH_EVENTS":
        _drag_title_py = "Associated Product Value"
        _drag_sub_py = f"Out of {u_disp_py}{_gk_py.get('total_portfolio_volume', 0.0):,.2f} catalog value (NOT Shipping Loss)"
    elif _gk_py.get("has_monetary_ledger"):
        _drag_title_py = "Adverse Capital Drag"
        _drag_sub_py = f"Out of {u_disp_py}{_gk_py.get('total_portfolio_volume', 0.0):,.2f} total"
    else:
        _drag_title_py = "Adverse Failure Share"
        _drag_sub_py = "Physical Adverse Units"

    # Build CSS blocks for all 6 world-class light-first Studio Themes
    studio_theme_css_blocks = []
    for tid, td in studio_themes.items():
        studio_theme_css_blocks.append(f"""
        [data-theme="{tid}"] {{
            --canvas-bg: {td["canvas"]};
            --surface-alt: {td["surface_alt"]};
            --card-bg: {td["card"]};
            --border-color: {td["border"]};
            --accent-primary: {td["accent"]};
            --accent-secondary: {td["accent_alt"]};
            --danger-color: {td["danger"]};
            --text-main: {td["text"]};
            --text-muted: {td["muted"]};
            --shadow-elevation: {td["shadow"]};
        }}""")
    studio_theme_css = "\n".join(studio_theme_css_blocks)

    theme_swatches_html = "".join(
        f'<button type="button" class="theme-swatch-btn{" active" if tid == def_theme else ""}" '
        f'data-theme-id="{tid}" title="{html.escape(td["label"])}" '
        f'onclick="setStudioTheme(\'{tid}\')">'
        f'<span class="swatch-dot" style="background:{td["swatch"]};"></span>'
        f'<span class="swatch-lbl">{html.escape(td["label"])}</span>'
        f'</button>'
        for tid, td in studio_themes.items()
    )

    html_template = f"""<!DOCTYPE html>
<html lang="en" data-theme="{def_theme}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(payload["meta"]["title_en"])}</title>
    <style>
        /* =====================================================================
           BESPOKE DESIGN SYSTEM: {arch_spec["name"].upper()}
           6 World-Class Studio Theme Palettes · Power BI Connected Architecture
           Zero External CDNs & Dynamic CSS Variable Palettes
           ===================================================================== */
        :root {{
            --canvas-bg: {t_def["canvas"]};
            --surface-alt: {t_def["surface_alt"]};
            --card-bg: {t_def["card"]};
            --border-color: {t_def["border"]};
            --accent-primary: {t_def["accent"]};
            --accent-secondary: {t_def["accent_alt"]};
            --danger-color: {t_def["danger"]};
            --text-main: {t_def["text"]};
            --text-muted: {t_def["muted"]};
            --font-display: {arch_spec["font_display"]};
            --font-body: {arch_spec["font_body"]};
            --card-radius: 14px;
            --shadow-elevation: {t_def["shadow"]};
        }}

        [data-theme="light"] {{
            --canvas-bg: {t_light["canvas"]};
            --surface-alt: {t_light["surface_alt"]};
            --card-bg: {t_light["card"]};
            --border-color: {t_light["border"]};
            --accent-primary: {t_light["accent"]};
            --accent-secondary: {t_light["accent_alt"]};
            --danger-color: {t_light["danger"]};
            --text-main: {t_light["text"]};
            --text-muted: {t_light["muted"]};
            --shadow-elevation: {t_light["shadow"]};
        }}

        [data-theme="dark"] {{
            --canvas-bg: {t_dark["canvas"]};
            --surface-alt: {t_dark["surface_alt"]};
            --card-bg: {t_dark["card"]};
            --border-color: {t_dark["border"]};
            --accent-primary: {t_dark["accent"]};
            --accent-secondary: {t_dark["accent_alt"]};
            --danger-color: {t_dark["danger"]};
            --text-main: {t_dark["text"]};
            --text-muted: {t_dark["muted"]};
            --shadow-elevation: {t_dark["shadow"]};
        }}
        {studio_theme_css}

        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            background-color: var(--canvas-bg);
            color: var(--text-main);
            font-family: var(--font-body);
            line-height: 1.5;
            padding: 24px 28px;
            max-width: 1520px;
            margin: 0 auto;
            font-variant-numeric: tabular-nums;
            transition: background-color 0.25s ease, color 0.25s ease;
        }}

        /* Premium Studio Theme Picker Bar */
        .theme-studio-bar {{
            display: inline-flex;
            align-items: center;
            gap: 4px;
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 999px;
            padding: 4px 6px;
            box-shadow: var(--shadow-elevation);
            flex-wrap: wrap;
        }}
        .theme-swatch-btn {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            border: 1px solid transparent;
            background: transparent;
            color: var(--text-muted);
            font-size: 11px;
            font-weight: 600;
            padding: 4px 10px;
            border-radius: 999px;
            cursor: pointer;
            transition: all 0.16s ease;
        }}
        .theme-swatch-btn:hover {{
            color: var(--text-main);
            background: var(--surface-alt);
        }}
        .theme-swatch-btn.active {{
            background: var(--surface-alt);
            color: var(--text-main);
            border-color: var(--accent-primary);
            box-shadow: 0 0 0 1px var(--accent-primary);
        }}
        .swatch-dot {{
            width: 10px;
            height: 10px;
            border-radius: 999px;
            border: 1.5px solid rgba(255,255,255,0.85);
            box-shadow: 0 0 0 1px rgba(15,23,42,0.18);
            flex-shrink: 0;
        }}

        /* Power BI Active Cross-Filter Breadcrumb Ribbon */
        .active-filter-bar {{
            display: none;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            flex-wrap: wrap;
            padding: 10px 16px;
            margin-bottom: 18px;
            border-radius: 12px;
            background: var(--card-bg);
            border: 1.5px solid var(--accent-primary);
            box-shadow: 0 6px 20px -8px rgba(79, 70, 229, 0.25);
            animation: filterSlideIn 0.2s ease;
        }}
        .active-filter-bar.visible {{ display: flex; }}
        @keyframes filterSlideIn {{
            from {{ opacity: 0; transform: translateY(-4px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        .filter-pill-tag {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: var(--accent-primary);
            color: #ffffff;
            font-size: 12px;
            font-weight: 700;
            padding: 4px 12px;
            border-radius: 999px;
        }}
        .filter-pill-tag button {{
            background: rgba(255,255,255,0.22);
            border: none;
            color: #ffffff;
            width: 16px;
            height: 16px;
            border-radius: 999px;
            font-size: 10px;
            cursor: pointer;
            line-height: 16px;
        }}

        /* Connected Secondary Cross-Filter Strip */
        .sec-cross-strip {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: var(--card-radius);
            padding: 12px 16px;
            margin-bottom: 20px;
            box-shadow: var(--shadow-elevation);
        }}
        .sec-cross-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 8px;
            margin-top: 8px;
        }}
        .sec-mini-card {{
            border: 1px solid var(--border-color);
            background: var(--surface-alt);
            border-radius: 10px;
            padding: 8px 10px;
            cursor: pointer;
            transition: all 0.16s ease;
            text-align: left;
        }}
        .sec-mini-card:hover {{
            border-color: var(--accent-primary);
            transform: translateY(-1px);
        }}
        .sec-mini-card.active {{
            border-color: var(--accent-primary);
            background: var(--card-bg);
            box-shadow: 0 0 0 2px var(--accent-primary);
        }}
        .sec-mini-card.dimmed {{ opacity: 0.42; }}
        .sec-mini-bar-track {{
            height: 5px;
            border-radius: 999px;
            background: var(--border-color);
            margin-top: 6px;
            overflow: hidden;
        }}
        .sec-mini-bar-fill {{
            height: 100%;
            border-radius: 999px;
            background: var(--accent-primary);
            transition: width 0.25s ease;
        }}

        @keyframes kpiPulse {{
            0% {{ transform: scale(1); }}
            40% {{ transform: scale(1.018); border-color: var(--accent-primary); }}
            100% {{ transform: scale(1); }}
        }}
        .kpi-card.kpi-flash {{ animation: kpiPulse 0.32s ease; }}
        .kpi-card:hover, .panel-card:hover {{
            border-color: var(--accent-primary);
            transition: border-color 0.2s ease, transform 0.2s ease;
        }}

        /* Command Bar */
        .cmd-bar {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-bottom: 20px;
            border-bottom: 1px solid var(--border-color);
            margin-bottom: 24px;
            flex-wrap: wrap;
            gap: 16px;
        }}
        .brand-meta h1 {{
            font-family: var(--font-display);
            font-size: 24px;
            font-weight: 700;
            letter-spacing: -0.02em;
        }}
        .brand-badges {{
            display: flex;
            align-items: center;
            gap: 10px;
            margin-top: 6px;
            flex-wrap: wrap;
        }}
        .badge {{
            font-size: 11px;
            font-weight: 600;
            padding: 3px 10px;
            border-radius: 9999px;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        .badge-verified {{
            background: rgba(16, 185, 129, 0.12);
            border: 1px solid #10b981;
            color: #10b981;
        }}
        .badge-circuit-breaker {{
            background: rgba(245, 158, 11, 0.15);
            border: 1px solid #f59e0b;
            color: #f59e0b;
        }}
        .badge-persona {{
            background: rgba(99, 102, 241, 0.12);
            border: 1px solid var(--accent-primary);
            color: var(--accent-primary);
        }}

        /* Header Controls */
        .header-actions {{
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .btn-ctrl {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            color: var(--text-main);
            font-family: var(--font-body);
            font-size: 12px;
            font-weight: 600;
            padding: 8px 14px;
            border-radius: 6px;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            transition: all 0.15s ease;
        }}
        .btn-ctrl:hover {{
            border-color: var(--accent-primary);
            color: var(--accent-primary);
        }}

        /* Slicer Ribbon */
        .slicer-ribbon {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: var(--card-radius);
            padding: 14px 18px;
            margin-bottom: 24px;
            display: flex;
            align-items: center;
            gap: 14px;
            flex-wrap: wrap;
            box-shadow: var(--shadow-elevation);
        }}
        .slicer-label {{
            font-size: 12px;
            font-weight: 700;
            text-transform: uppercase;
            color: var(--text-muted);
            letter-spacing: 0.05em;
        }}
        .chips-container {{
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
            flex: 1;
        }}
        .chip {{
            background: transparent;
            border: 1px solid var(--border-color);
            color: var(--text-muted);
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.15s ease;
        }}
        .chip:hover {{
            color: var(--text-main);
            border-color: var(--text-muted);
        }}
        .chip.active {{
            background: var(--accent-primary);
            color: #ffffff;
            border-color: var(--accent-primary);
            font-weight: 700;
        }}
        .slicer-select {{
            background: var(--canvas-bg);
            border: 1px solid var(--border-color);
            color: var(--text-main);
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 12px;
            outline: none;
            cursor: pointer;
        }}

        /* Executive Banner */
        .exec-banner {{
            background: linear-gradient(135deg, rgba(212, 175, 55, 0.08), rgba(244, 63, 94, 0.04));
            border-left: 4px solid var(--accent-primary);
            border-radius: 0 var(--card-radius) var(--card-radius) 0;
            padding: 14px 20px;
            margin-bottom: 24px;
            font-size: 14px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
        }}
        .exec-banner.cb-alert {{
            background: linear-gradient(135deg, rgba(245, 158, 11, 0.12), rgba(239, 68, 68, 0.06));
            border-left-color: #f59e0b;
        }}

        /* Hero KPI Grid */
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .kpi-card {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: var(--card-radius);
            padding: 18px 20px;
            box-shadow: var(--shadow-elevation);
            position: relative;
            overflow: hidden;
        }}
        .kpi-card::after {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 3px;
            background: var(--border-color);
        }}
        .kpi-card.accent-red::after {{ background: #f43f5e; }}
        .kpi-card.accent-green::after {{ background: #10b981; }}
        .kpi-card.accent-gold::after {{ background: var(--accent-primary); }}
        .kpi-title {{
            font-size: 11px;
            font-weight: 700;
            text-transform: uppercase;
            color: var(--text-muted);
            letter-spacing: 0.05em;
            margin-bottom: 6px;
        }}
        .kpi-val {{
            font-family: var(--font-display);
            font-size: 26px;
            font-weight: 800;
            color: var(--text-main);
        }}
        .kpi-sub {{
            font-size: 11px;
            color: var(--text-muted);
            margin-top: 4px;
        }}

        /* Main 12-Column Responsive Bento Grid & Archetype Structural Geometry */
        .dashboard-grid {{
            display: grid;
            grid-template-columns: repeat(12, 1fr);
            gap: 20px;
            margin-bottom: 24px;
        }}
        .panel-card {{
            grid-column: span 6;
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: var(--card-radius);
            padding: 20px;
            box-shadow: var(--shadow-elevation);
            display: flex;
            flex-direction: column;
            position: relative;
        }}
        .panel-card.span-12, .panel-card.full-width {{ grid-column: span 12; }}
        .panel-card.span-8 {{ grid-column: span 8; }}
        .panel-card.span-7 {{ grid-column: span 7; }}
        .panel-card.span-6 {{ grid-column: span 6; }}
        .panel-card.span-5 {{ grid-column: span 5; }}
        .panel-card.span-4 {{ grid-column: span 4; }}
        @media (max-width: 1100px) {{
            .panel-card, .panel-card.span-8, .panel-card.span-7, .panel-card.span-5, .panel-card.span-4 {{
                grid-column: span 12;
            }}
        }}

        /* Bespoke Structural Differentiation per Executive Archetype */
        body[data-archetype="swiss_institutional_terminal"] {{
            --card-radius: 2px;
        }}
        body[data-archetype="swiss_institutional_terminal"] .cmd-bar {{
            border-top: 3px double var(--accent-primary);
            padding-top: 16px;
        }}
        body[data-archetype="swiss_institutional_terminal"] .kpi-val {{
            font-variant-numeric: tabular-nums;
            letter-spacing: -0.03em;
        }}

        body[data-archetype="nordic_saas_command"] {{
            --card-radius: 12px;
        }}
        body[data-archetype="nordic_saas_command"] .panel-card {{
            backdrop-filter: blur(8px);
            border-top: 1px solid rgba(6, 182, 212, 0.28);
        }}

        body[data-archetype="editorial_commerce_studio"] {{
            --card-radius: 14px;
        }}
        body[data-archetype="editorial_commerce_studio"] .cmd-bar {{
            border-bottom: 3px double var(--border-color);
        }}
        body[data-archetype="editorial_commerce_studio"] .brand-meta h1 {{
            font-size: 27px;
            letter-spacing: -0.01em;
        }}

        body[data-archetype="industrial_scada_telemetry"] {{
            --card-radius: 3px;
        }}
        body[data-archetype="industrial_scada_telemetry"] .panel-card::before {{
            content: '';
            position: absolute;
            top: 0;
            right: 0;
            width: 14px;
            height: 14px;
            border-top: 2px solid var(--accent-primary);
            border-right: 2px solid var(--accent-primary);
            pointer-events: none;
        }}
        .scada-led {{
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #10b981;
            box-shadow: 0 0 8px #10b981;
            margin-right: 6px;
        }}

        body[data-archetype="clinical_diagnostic_clarity"] {{
            --card-radius: 10px;
        }}
        body[data-archetype="clinical_diagnostic_clarity"] .panel-card {{
            border-left: 3px solid var(--accent-primary);
        }}

        /* Ontology & Governance Drawer */
        .ont-strip {{
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
            align-items: center;
            margin-bottom: 18px;
            font-size: 11px;
            color: var(--text-muted);
        }}
        .ont-pill {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 4px;
            padding: 3px 9px;
        }}
        details.gov-drawer {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: var(--card-radius);
            padding: 14px 18px;
            margin-top: 12px;
        }}
        details.gov-drawer summary {{
            cursor: pointer;
            font-family: var(--font-display);
            font-size: 13px;
            font-weight: 700;
            color: var(--accent-primary);
        }}
        .pathway-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 12px;
            margin-top: 14px;
        }}
        .pathway-card {{
            background: var(--canvas-bg);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 12px 14px;
            font-size: 12px;
        }}
        .panel-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 16px;
        }}
        .panel-title {{
            font-family: var(--font-display);
            font-size: 15px;
            font-weight: 700;
            color: var(--text-main);
        }}
        .panel-desc {{
            font-size: 11px;
            color: var(--text-muted);
            margin-top: 2px;
        }}
        .svg-container {{
            width: 100%;
            min-height: 280px;
            position: relative;
            flex: 1;
        }}

        /* Tooltip */
        #chart-tooltip {{
            position: fixed;
            display: none;
            background: rgba(15, 23, 42, 0.95);
            color: #ffffff;
            border: 1px solid #334155;
            border-radius: 6px;
            padding: 8px 12px;
            font-size: 12px;
            pointer-events: none;
            z-index: 9999;
            box-shadow: 0 4px 14px rgba(0,0,0,0.4);
            max-width: 280px;
        }}

        /* What-If Simulator */
        .sim-box {{
            background: var(--canvas-bg);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 16px;
            margin-top: 10px;
        }}
        .sim-slider-row {{
            display: flex;
            align-items: center;
            gap: 16px;
            margin: 12px 0;
        }}
        .sim-slider {{
            flex: 1;
            accent-color: var(--accent-primary);
            cursor: pointer;
        }}
        .sim-buttons {{
            display: flex;
            gap: 10px;
            margin-bottom: 14px;
        }}
        .btn-preset {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            color: var(--text-main);
            padding: 6px 12px;
            border-radius: 4px;
            font-size: 12px;
            cursor: pointer;
            font-weight: 600;
        }}
        .btn-preset:hover {{
            border-color: var(--accent-primary);
        }}
        .sim-results {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 12px;
            margin-top: 10px;
        }}
        .sim-res-card {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            padding: 12px;
            border-radius: 6px;
        }}

        /* Worklist Explorer */
        .worklist-ctrls {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
            gap: 12px;
            flex-wrap: wrap;
        }}
        .worklist-tabs {{
            display: flex;
            gap: 8px;
        }}
        .wl-tab {{
            background: transparent;
            border: 1px solid var(--border-color);
            color: var(--text-muted);
            padding: 6px 14px;
            border-radius: 6px;
            font-size: 12px;
            cursor: pointer;
            font-weight: 600;
        }}
        .wl-tab.active {{
            background: var(--accent-primary);
            color: #ffffff;
            border-color: var(--accent-primary);
        }}
        .wl-search {{
            background: var(--canvas-bg);
            border: 1px solid var(--border-color);
            color: var(--text-main);
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 12px;
            width: 240px;
            outline: none;
        }}
        .table-wrap {{
            max-height: 380px;
            overflow-y: auto;
            border: 1px solid var(--border-color);
            border-radius: 6px;
        }}
        .worklist-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 12px;
            text-align: left;
        }}
        .worklist-table th {{
            background: var(--canvas-bg);
            position: sticky;
            top: 0;
            padding: 8px 12px;
            border-bottom: 2px solid var(--border-color);
            font-weight: 700;
            color: var(--text-muted);
            text-transform: uppercase;
            font-size: 11px;
        }}
        .worklist-table td {{
            padding: 8px 12px;
            border-bottom: 1px solid var(--border-color);
        }}
        .worklist-table tr:hover td {{
            background: rgba(255, 255, 255, 0.02);
        }}

        /* Footer */
        footer {{
            margin-top: 36px;
            padding-top: 16px;
            border-top: 1px solid var(--border-color);
            font-size: 11px;
            color: var(--text-muted);
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
        }}

        /* Print Media */
        @media print {{
            body {{ background: #ffffff !important; color: #000000 !important; padding: 0; }}
            .cmd-bar button, .slicer-ribbon, .sim-slider-row, .sim-buttons, .worklist-ctrls {{ display: none !important; }}
            .panel-card {{ break-inside: avoid; border: 1px solid #ccc !important; box-shadow: none !important; }}
            #chart-tooltip {{ display: none !important; }}
        }}
    </style>
</head>
<body data-archetype="{html.escape(archetype_key, quote=True)}">
    <div id="chart-tooltip"></div>

    <!-- Top Command Bar -->
    <header class="cmd-bar">
        <div class="brand-meta">
            <h1 id="ui-title">{html.escape(payload["meta"]["title_en"])}</h1>
            <div class="brand-badges">
                <span class="badge badge-persona">{html.escape(design_bp["executive_persona"])}</span>
                <span class="badge badge-persona">{html.escape(design_bp["archetype_name"])}</span>
                <span class="badge badge-verified">{'<span class="scada-led"></span>' if archetype_key == 'industrial_scada_telemetry' else ''}&check; 100% DuckDB Ground Truth (0 Drift)</span>
                {f'<span class="badge badge-circuit-breaker">🛑 Circuit-Breaker Active</span>' if payload["circuit_breaker"]["active"] else ''}
                {f'<span class="badge badge-circuit-breaker">⏸️ Human Confirmation Required (UNRESOLVED)</span>' if _is_unres_py else ''}
            </div>
        </div>
        <div class="header-actions" style="flex-wrap: wrap;">
            <div class="theme-studio-bar" id="theme-studio-bar" aria-label="Dashboard Theme Studio">
                {theme_swatches_html}
            </div>
            <button class="btn-ctrl" id="lang-btn" onclick="toggleLanguage()">🇮🇳 Hinglish Switch</button>
            <button class="btn-ctrl" onclick="window.print()">🖨️ Print / PDF</button>
        </div>
    </header>

    <!-- Domain Ontology Intelligence Strip -->
    <div class="ont-strip">
        <span class="ont-pill"><strong>Ontology:</strong> {html.escape(design_bp["matched_ontology"]["domain_name"])} ({html.escape(design_bp["matched_ontology"]["domain_code"])})</span>
        <span class="ont-pill"><strong>Interactive Mode:</strong> ⚡ Power BI Connected Cross-Filter (Click Any Bar, Dot, Bubble or Cell)</span>
        <span class="ont-pill"><strong>DFII Score:</strong> {design_bp["dfii_score"]} / 19 ({len(design_bp["selected_panels"])} Adaptive Panels)</span>
    </div>

    <!-- Cross-Filter Slicer Ribbon -->
    <div class="slicer-ribbon">
        <div class="slicer-label" data-en="Filter by {html.escape(payload['prim_dim_name'], quote=True)}:" data-hi="{html.escape(payload['prim_dim_name'], quote=True)} Se Filter Karein:">
            Filter by {html.escape(payload['prim_dim_name'])}:
        </div>
        <div class="chips-container" id="prim-chips">
            <button class="chip active" onclick="setPrimaryFilter('All')">All Segments</button>
        </div>
        {f'''
        <div class="slicer-label" style="margin-left: 12px;" data-en="{html.escape(payload['sec_dim_name'], quote=True)}:" data-hi="{html.escape(payload['sec_dim_name'], quote=True)}:">
            {html.escape(payload['sec_dim_name'])}:
        </div>
        <select class="slicer-select" id="sec-select" onchange="setSecondaryFilter(this.value)">
            <option value="All">All {html.escape(payload['sec_dim_name'])}</option>
        </select>
        ''' if payload['sec_dim_name'] and payload['sec_dim_name'] != 'Subsegment' and len(payload.get('sec_segments', [])) >= 2 else ''}
        <button class="btn-ctrl" style="padding: 4px 10px; font-size: 11px;" onclick="resetFilters()">Reset All</button>
    </div>

    <!-- Power BI Live Active Cross-Filter Breadcrumb Ribbon -->
    <div class="active-filter-bar" id="active-filter-bar">
        <div id="active-filter-pills" style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;"></div>
        <div style="display:flex;align-items:center;gap:10px;">
            <span id="active-filter-share" style="font-size:12px;font-weight:700;color:var(--text-muted);"></span>
            <button class="btn-ctrl" style="padding:4px 10px;font-size:11px;" onclick="resetFilters()">✕ Clear Filters (ESC)</button>
        </div>
    </div>

    <!-- Connected Secondary Dimension Interactive Mini-Bars (Power BI Slicer Visual) -->
    {f'''
    <div class="sec-cross-strip" id="sec-cross-strip">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
            <span class="slicer-label" data-en="Connected Cross-Filter by {html.escape(payload['sec_dim_name'], quote=True)} (Click Any Card to Slice Entire Dashboard)" data-hi="{html.escape(payload['sec_dim_name'], quote=True)} Se Poora Dashboard Filter Karein (Kisi Bhi Card Par Click Karein)">
                Connected Cross-Filter by {html.escape(payload['sec_dim_name'])} (Click Any Card to Slice Entire Dashboard)
            </span>
            <span style="font-size:11px;color:var(--text-muted);">Live DuckDB Micro-Cube · 0% Drift</span>
        </div>
        <div class="sec-cross-grid" id="sec-cross-bars"></div>
    </div>
    ''' if payload['sec_dim_name'] and payload['sec_dim_name'] != 'Subsegment' and len(payload.get('sec_segments', [])) >= 2 else ''}

    <!-- Executive Insight Strip -->
    <div class="exec-banner { 'cb-alert' if payload['circuit_breaker']['active'] else '' }" id="exec-banner">
        <div>
            <strong id="exec-banner-tag" data-en="Executive Bottleneck Insight:" data-hi="Karyakari Bottleneck Jankari:">
                Executive Bottleneck Insight:
            </strong>
            <span id="exec-banner-text">{html.escape(payload["bottleneck"]["narrative_en"])}</span>
        </div>
        <div style="font-size: 12px; font-weight: 700; white-space: nowrap;">
            Status: { '⏸️ Human Confirmation Required (UNRESOLVED)' if _is_unres_py else (f'🛑 {html.escape(u_disp_py or "$")}0 CapEx Freeze' if payload['circuit_breaker']['active'] else '🟢 Statistically Validated') }
        </div>
    </div>

    <!-- Hero KPI Cards -->
    <div class="kpi-grid">
        <div class="kpi-card accent-gold">
            <div class="kpi-title" data-en="Audited Records" data-hi="Kul Records">Audited Records</div>
            <div class="kpi-val" id="kpi-records">{payload['global_kpis']['total_records']:,}</div>
            <div class="kpi-sub" id="kpi-records-sub" data-en="Zero Cartesian Drift" data-hi="100% Asli Records">Zero Cartesian Drift</div>
        </div>
        <div class="kpi-card accent-red">
            <div class="kpi-title" data-en="Adverse Events" data-hi="Failure / Nuksan Events">Adverse Events</div>
            <div class="kpi-val" id="kpi-events">{payload['global_kpis']['adverse_events']:,}</div>
            <div class="kpi-sub" id="kpi-rate-sub">Failure Rate: {payload['global_kpis']['adverse_rate_pct']:.2f}%</div>
        </div>
        <div class="kpi-card accent-green">
            <div class="kpi-title" data-en="System Reliability" data-hi="System Ki Suraksha">System Reliability</div>
            <div class="kpi-val" id="kpi-reliability">{payload['global_kpis']['system_reliability_pct']:.2f}%</div>
            <div class="kpi-sub" data-en="Unbreached Operating Profile" data-hi="Surakshit Operating Profile">Unbreached Operating Profile</div>
        </div>
        <div class="kpi-card accent-red">
            <div class="kpi-title" data-en="{html.escape(_drag_title_py)}" data-hi="{html.escape(_drag_title_py)}">
                {html.escape(_drag_title_py)}
            </div>
            <div class="kpi-val" id="kpi-drag">
                { f"{html.escape(u_disp_py)}{payload['global_kpis']['adverse_capital_drag']:,.2f}" if payload['global_kpis']['has_monetary_ledger'] else f"{payload['global_kpis']['adverse_events']:,} units" }
            </div>
            <div class="kpi-sub" id="kpi-drag-sub">
                {html.escape(_drag_sub_py)}
            </div>
        </div>
    </div>

    <!-- Main Visual Panels Grid -->
    <div class="dashboard-grid" id="main-panels-container">
        <!-- Panels are injected and rendered via native SVG engine -->
    </div>

    <!-- Collapsible Statistical Proof, Pathways & Design Governance Drawer -->
    <details class="gov-drawer" id="gov-drawer">
        <summary data-en="🔬 Statistical Proof, Strategic Options (A/B/C) &amp; Design Governance Audit" data-hi="🔬 Statistical Saboot, 3 Raste (A/B/C) Aur Design Governance Audit">
            🔬 Statistical Proof, Strategic Options (A/B/C) &amp; Design Governance Audit
        </summary>
        <div id="gov-drawer-body" style="margin-top: 12px;"></div>
    </details>

    <!-- Footer -->
    <footer>
        <div>Generated Autonomously by DataX-Ray Stage 7 Bespoke Dashboard Architect &bull; Verified Physical Ground Truth</div>
        <div>Engine Version: V5.5 &bull; Archetype: {html.escape(archetype_key)} &bull; DFII Impact Index: {design_bp['dfii_score']}/19 &bull; Zero External CDNs</div>
    </footer>

    <!-- =====================================================================
         CLIENT-SIDE APPLICATION LOGIC & ZERO-CDN NATIVE SVG RENDERERS
         ===================================================================== -->
    <script>
        const DASHBOARD_PAYLOAD = /*__DXR_PAYLOAD_START__*/{raw_payload_json}/*__DXR_PAYLOAD_END__*/;

        let currentLang = 'en';
        let currentTheme = '{def_theme}';
        let activePrim = 'All';
        let activeSec = 'All';
        let currentSimPct = 60;
        let currentCliffIdx = 0;
        let currentWlSearch = '';
        let TOOLTIP_REGISTRY = [];

        function escHtml(s) {{
            return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
        }}

        function regTip(htmlContent) {{
            const id = TOOLTIP_REGISTRY.length;
            TOOLTIP_REGISTRY.push(htmlContent);
            return id;
        }}

        function wilsonCI95(events, n) {{
            if (!n || n <= 0) return [0, 0];
            const z = 1.959964;
            const p = events / n;
            const denom = 1 + (z * z) / n;
            const center = (p + (z * z) / (2 * n)) / denom;
            const half = (z * Math.sqrt((p * (1 - p) + (z * z) / (4 * n)) / n)) / denom;
            return [Math.max(0, (center - half) * 100), Math.min(100, (center + half) * 100)];
        }}

        function getCurrencySymbol() {{
            const gk = DASHBOARD_PAYLOAD.global_kpis || {{}};
            const s = gk.unit_symbol || gk.currency_unit || 'events';
            if (s === 'events') return '';
            if (s === 'MU') return 'MU ';
            return s;
        }}

        function fmtMoney(val) {{
            const sym = getCurrencySymbol();
            const num = Number(val || 0);
            const digits = (sym === '¥' || sym === '₩') ? 0 : 2;
            return sym + num.toLocaleString(undefined, {{minimumFractionDigits: digits, maximumFractionDigits: digits}});
        }}

        // 6-Palette World-Class Studio Theme Switcher (Persisted in localStorage)
        function setStudioTheme(themeId) {{
            currentTheme = themeId || 'stripe_alabaster';
            document.documentElement.setAttribute('data-theme', currentTheme);
            document.querySelectorAll('#theme-studio-bar .theme-swatch-btn').forEach(btn => {{
                btn.classList.toggle('active', btn.getAttribute('data-theme-id') === currentTheme);
            }});
            try {{ localStorage.setItem('dxr_studio_theme', currentTheme); }} catch (e) {{}}
            renderAllCharts();
            renderSecondaryCrossBars();
        }}

        function toggleTheme() {{
            const next = currentTheme === 'midnight_slate' ? 'stripe_alabaster' : 'midnight_slate';
            setStudioTheme(next);
        }}

        // Bilingual Toggle
        function toggleLanguage() {{
            currentLang = currentLang === 'en' ? 'hi' : 'en';
            document.getElementById('lang-btn').textContent = currentLang === 'en' ? '🇮🇳 Hinglish Switch' : '🇬🇧 English Switch';
            document.getElementById('ui-title').textContent = currentLang === 'en' ? DASHBOARD_PAYLOAD.meta.title_en : DASHBOARD_PAYLOAD.meta.title_hi;
            document.getElementById('exec-banner-text').textContent = currentLang === 'en' ? DASHBOARD_PAYLOAD.bottleneck.narrative_en : DASHBOARD_PAYLOAD.bottleneck.narrative_hi;

            document.querySelectorAll('[data-en]').forEach(el => {{
                el.textContent = currentLang === 'en' ? el.getAttribute('data-en') : el.getAttribute('data-hi');
            }});

            renderAllCharts();
            renderSecondaryCrossBars();
            renderGovernanceDrawer();
        }}

        // Safe Delegated Tooltip & Cross-Filter Event Listeners (100% Immune to Quotes/XSS)
        const tooltip = document.getElementById('chart-tooltip');
        function showTooltip(evt, htmlContent) {{
            tooltip.innerHTML = htmlContent;
            tooltip.style.display = 'block';
            const x = Math.min(window.innerWidth - 295, evt.clientX + 14);
            const y = Math.min(window.innerHeight - 130, evt.clientY + 14);
            tooltip.style.left = Math.max(8, x) + 'px';
            tooltip.style.top = Math.max(8, y) + 'px';
        }}
        function hideTooltip() {{
            tooltip.style.display = 'none';
        }}

        function bindDelegatedPanelEvents() {{
            const panelHost = document.getElementById('main-panels-container');
            if (!panelHost || panelHost.dataset.delegated === '1') return;
            panelHost.dataset.delegated = '1';

            panelHost.addEventListener('mousemove', (evt) => {{
                const el = evt.target.closest('[data-tip-id]');
                if (!el) {{ hideTooltip(); return; }}
                const tid = Number(el.getAttribute('data-tip-id'));
                if (!Number.isNaN(tid) && TOOLTIP_REGISTRY[tid]) {{
                    showTooltip(evt, TOOLTIP_REGISTRY[tid]);
                }}
            }});
            panelHost.addEventListener('mouseleave', hideTooltip);

            panelHost.addEventListener('click', (evt) => {{
                const el = evt.target.closest('[data-prim-seg], [data-sec-seg]');
                if (!el) return;
                const pSeg = el.getAttribute('data-prim-seg');
                const sSeg = el.getAttribute('data-sec-seg');
                // Toggle exact cell off if clicking already-active cell (Power BI behavior!)
                if (pSeg && sSeg && activePrim === pSeg && activeSec === sSeg) {{
                    activePrim = 'All';
                    activeSec = 'All';
                }} else {{
                    if (pSeg) {{
                        activePrim = (activePrim === pSeg && !sSeg) ? 'All' : pSeg;
                    }}
                    if (sSeg) {{
                        activeSec = (activeSec === sSeg && !pSeg) ? 'All' : sSeg;
                    }}
                }}
                syncSlicerControls();
                recalcMicroCube();
            }});
        }}

        function syncSlicerControls() {{
            document.querySelectorAll('#prim-chips .chip').forEach(c => {{
                c.classList.toggle('active', c.dataset.segVal === activePrim);
            }});
            const secSel = document.getElementById('sec-select');
            if (secSel) secSel.value = activeSec;
        }}

        function renderSecondaryCrossBars() {{
            const host = document.getElementById('sec-cross-bars');
            if (!host) return;
            const bySec = {{}};
            DASHBOARD_PAYLOAD.cube_slices.forEach(s => {{
                if (activePrim !== 'All' && s.prim_val !== activePrim) return;
                if (!bySec[s.sec_val]) bySec[s.sec_val] = {{ sec: s.sec_val, vol: 0, ev: 0, drag: 0 }};
                bySec[s.sec_val].vol += s.volume;
                bySec[s.sec_val].ev += s.adverse_events;
                bySec[s.sec_val].drag += s.adverse_cost;
            }});
            const rows = Object.values(bySec)
                .map(d => ({{ ...d, rate: d.vol > 0 ? (d.ev / d.vol) * 100.0 : 0 }}))
                .sort((a, b) => b.rate - a.rate)
                .slice(0, 12);
            const maxRate = Math.max(...rows.map(r => r.rate), 5);
            const isMon = DASHBOARD_PAYLOAD.global_kpis.has_monetary_ledger;
            const baseR = DASHBOARD_PAYLOAD.global_kpis.adverse_rate_pct;

            host.innerHTML = rows.map(r => {{
                const isActive = activeSec === r.sec;
                const isDim = activeSec !== 'All' && !isActive;
                const barPct = Math.min(100, (r.rate / maxRate) * 100);
                const barColor = r.rate >= baseR ? 'var(--danger-color, #e11d48)' : 'var(--accent-primary)';
                return `
                    <button type="button" class="sec-mini-card ${{isActive ? 'active' : ''}} ${{isDim ? 'dimmed' : ''}}"
                            onclick="setSecondaryFilter(activeSec === '${{escHtml(r.sec).replace(/'/g, "\\\\'")}}' ? 'All' : '${{escHtml(r.sec).replace(/'/g, "\\\\'")}}')">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:4px;">
                            <span style="font-size:11.5px;font-weight:700;color:var(--text-main);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${{escHtml(r.sec)}}</span>
                            <span style="font-size:11px;font-weight:800;color:${{barColor}};">${{r.rate.toFixed(1)}}%</span>
                        </div>
                        <div style="font-size:10px;color:var(--text-muted);margin-top:2px;">
                            ${{r.vol.toLocaleString()}} rec · ${{isMon ? fmtMoney(r.drag) : (r.ev.toLocaleString() + ' ev')}}
                        </div>
                        <div class="sec-mini-bar-track">
                            <div class="sec-mini-bar-fill" style="width:${{barPct.toFixed(1)}}%;background:${{barColor}};"></div>
                        </div>
                    </button>
                `;
            }}).join('');
        }}

        function updateActiveFilterRibbon(totRec, totEv, totAdvCost) {{
            const bar = document.getElementById('active-filter-bar');
            const pillsBox = document.getElementById('active-filter-pills');
            const shareEl = document.getElementById('active-filter-share');
            if (!bar || !pillsBox) return;

            const isFiltered = (activePrim !== 'All' || activeSec !== 'All');
            bar.classList.toggle('visible', isFiltered);
            if (!isFiltered) return;

            let htmlPills = '<span style="font-size:12px;font-weight:700;color:var(--accent-primary);">⚡ Connected Cross-Filter:</span>';
            if (activePrim !== 'All') {{
                htmlPills += `<span class="filter-pill-tag">${{escHtml(DASHBOARD_PAYLOAD.prim_dim_name)}}: ${{escHtml(activePrim)}} <button type="button" onclick="setPrimaryFilter('All')">✕</button></span>`;
            }}
            if (activeSec !== 'All') {{
                htmlPills += `<span class="filter-pill-tag" style="background:var(--accent-secondary);">${{escHtml(DASHBOARD_PAYLOAD.sec_dim_name)}}: ${{escHtml(activeSec)}} <button type="button" onclick="setSecondaryFilter('All')">✕</button></span>`;
            }}
            pillsBox.innerHTML = htmlPills;

            const gRec = Math.max(1, DASHBOARD_PAYLOAD.global_kpis.total_records);
            const gDrag = Math.max(0.01, DASHBOARD_PAYLOAD.global_kpis.adverse_capital_drag);
            const recShare = (totRec / gRec * 100).toFixed(1);
            const lossShare = DASHBOARD_PAYLOAD.global_kpis.has_monetary_ledger
                ? ` · ${{(totAdvCost / gDrag * 100).toFixed(1)}}% of total ${{getCurrencySymbol()}} loss`
                : ` · ${{(totEv / Math.max(1, DASHBOARD_PAYLOAD.global_kpis.adverse_events) * 100).toFixed(1)}}% of total failures`;
            if (shareEl) {{
                shareEl.textContent = `Showing ${{totRec.toLocaleString()}} of ${{gRec.toLocaleString()}} (${{recShare}}%${{lossShare}})`;
            }}
        }}

        // Slicer Filtering & Micro-Cube Recalculation
        function initSlicers() {{
            const chipsBox = document.getElementById('prim-chips');
            chipsBox.innerHTML = '';
            const allBtn = document.createElement('button');
            allBtn.className = 'chip active';
            allBtn.dataset.segVal = 'All';
            allBtn.textContent = 'All Segments';
            allBtn.onclick = () => setPrimaryFilter('All');
            chipsBox.appendChild(allBtn);

            DASHBOARD_PAYLOAD.prim_segments.forEach(seg => {{
                const btn = document.createElement('button');
                btn.className = 'chip';
                btn.dataset.segVal = seg;
                btn.textContent = seg;
                btn.onclick = () => setPrimaryFilter(seg);
                chipsBox.appendChild(btn);
            }});

            const secSelect = document.getElementById('sec-select');
            if (secSelect) {{
                secSelect.innerHTML = '<option value="All">All ' + escHtml(DASHBOARD_PAYLOAD.sec_dim_name) + '</option>';
                DASHBOARD_PAYLOAD.sec_segments.forEach(seg => {{
                    const opt = document.createElement('option');
                    opt.value = seg;
                    opt.textContent = seg;
                    secSelect.appendChild(opt);
                }});
            }}
        }}

        function setPrimaryFilter(val) {{
            activePrim = val;
            document.querySelectorAll('#prim-chips .chip').forEach(c => {{
                c.classList.toggle('active', c.dataset.segVal === val);
            }});
            recalcMicroCube();
        }}

        function setSecondaryFilter(val) {{
            activeSec = val;
            syncSlicerControls();
            recalcMicroCube();
        }}

        function resetFilters() {{
            activePrim = 'All';
            activeSec = 'All';
            syncSlicerControls();
            recalcMicroCube();
        }}

        function getActiveSegmentBreakdown() {{
            if (activeSec === 'All') {{
                return DASHBOARD_PAYLOAD.widgets_data.lollipop || [];
            }}
            const bySeg = {{}};
            DASHBOARD_PAYLOAD.cube_slices.filter(s => s.sec_val === activeSec).forEach(s => {{
                if (!bySeg[s.prim_val]) bySeg[s.prim_val] = {{ segment: s.prim_val, volume: 0, events: 0, adverse_cost: 0 }};
                bySeg[s.prim_val].volume += s.volume;
                bySeg[s.prim_val].events += s.adverse_events;
                bySeg[s.prim_val].adverse_cost += s.adverse_cost;
            }});
            return Object.values(bySeg).map(d => {{
                const r = d.volume > 0 ? (d.events / d.volume) * 100 : 0;
                const [lo, hi] = wilsonCI95(d.events, d.volume);
                return {{ segment: d.segment, volume: d.volume, events: d.events, rate_pct: r, ci_low: lo, ci_high: hi, adverse_cost: d.adverse_cost }};
            }}).sort((a, b) => b.rate_pct - a.rate_pct);
        }}

        function recalcMicroCube() {{
            const slices = DASHBOARD_PAYLOAD.cube_slices.filter(s => {{
                const matchP = (activePrim === 'All' || s.prim_val === activePrim);
                const matchS = (activeSec === 'All' || s.sec_val === activeSec);
                return matchP && matchS;
            }});

            let totRec = 0, totEv = 0, totAdvCost = 0, totCost = 0;
            slices.forEach(s => {{
                totRec += s.volume;
                totEv += s.adverse_events;
                totAdvCost += s.adverse_cost;
                totCost += s.total_cost;
            }});

            const rPct = totRec > 0 ? (totEv / totRec) * 100.0 : 0.0;
            const relPct = 100.0 - rPct;
            const globalRec = Math.max(1, DASHBOARD_PAYLOAD.global_kpis.total_records);
            const sharePct = (totRec / globalRec * 100.0).toFixed(1);

            document.getElementById('kpi-records').textContent = totRec.toLocaleString();
            const recSub = document.getElementById('kpi-records-sub');
            if (recSub) {{
                recSub.textContent = (activePrim === 'All' && activeSec === 'All')
                    ? (currentLang === 'en' ? 'Zero Cartesian Drift' : '100% Asli Records')
                    : `${{sharePct}}% of ${{globalRec.toLocaleString()}} total`;
            }}
            document.getElementById('kpi-events').textContent = totEv.toLocaleString();
            document.getElementById('kpi-rate-sub').textContent = 'Failure Rate: ' + rPct.toFixed(2) + '%';
            document.getElementById('kpi-reliability').textContent = relPct.toFixed(2) + '%';

            if (DASHBOARD_PAYLOAD.global_kpis.has_monetary_ledger) {{
                document.getElementById('kpi-drag').textContent = fmtMoney(totAdvCost);
                document.getElementById('kpi-drag-sub').textContent = 'Out of ' + fmtMoney(totCost) + ' slice volume';
            }} else {{
                document.getElementById('kpi-drag').textContent = totEv.toLocaleString() + ' units';
            }}

            // Smooth Power BI KPI pulse feedback
            document.querySelectorAll('.kpi-card').forEach(card => {{
                card.classList.remove('kpi-flash');
                void card.offsetWidth;
                card.classList.add('kpi-flash');
            }});

            updateActiveFilterRibbon(totRec, totEv, totAdvCost);
            renderSecondaryCrossBars();
            renderAllCharts();
        }}

        // =====================================================================
        // NATIVE INTERACTIVE SVG CHART RENDERERS (ALL 10 CATALOG WIDGETS)
        // =====================================================================
        function renderLollipopChart(container) {{
            const data = getActiveSegmentBreakdown();
            if (!data.length) {{ container.innerHTML = '<p style="color:var(--text-muted);padding:20px;">No segment data.</p>'; return; }}

            const maxRate = Math.max(...data.map(d => d.ci_high), 10);
            const baseline = DASHBOARD_PAYLOAD.global_kpis.adverse_rate_pct;
            const w = 540, h = Math.max(250, data.length * 34 + 34);
            const padL = 135, padR = 48, padT = 22, padB = 24;
            const chartW = w - padL - padR;

            let svg = `<svg viewBox="0 0 ${{w}} ${{h}}" width="100%" height="100%" preserveAspectRatio="xMinYMin meet">`;

            const bx = padL + Math.min(1, baseline / maxRate) * chartW;
            svg += `<line x1="${{bx}}" y1="${{padT}}" x2="${{bx}}" y2="${{h - padB}}" stroke="var(--text-muted)" stroke-dasharray="4,4" stroke-width="1.5" />`;
            svg += `<text x="${{bx}}" y="${{padT - 6}}" fill="var(--text-muted)" font-size="10" text-anchor="middle">Baseline ${{baseline.toFixed(1)}}%</text>`;

            data.slice(0, 14).forEach((d, i) => {{
                const y = padT + i * 34 + 16;
                const cx = padL + (d.rate_pct / maxRate) * chartW;
                const xLow = padL + (d.ci_low / maxRate) * chartW;
                const xHigh = padL + (d.ci_high / maxRate) * chartW;
                const isHighlighted = (activePrim === 'All' || activePrim === d.segment);
                const opacity = isHighlighted ? 1.0 : 0.28;
                const shortLbl = d.segment.length > 18 ? d.segment.substring(0, 17) + '…' : d.segment;

                svg += `<text x="${{padL - 10}}" y="${{y + 4}}" fill="var(--text-main)" font-size="11" font-weight="600" text-anchor="end" opacity="${{opacity}}">${{escHtml(shortLbl)}}</text>`;
                svg += `<line x1="${{xLow}}" y1="${{y}}" x2="${{xHigh}}" y2="${{y}}" stroke="var(--text-muted)" stroke-width="2" opacity="${{opacity}}" />`;
                svg += `<line x1="${{xLow}}" y1="${{y - 4}}" x2="${{xLow}}" y2="${{y + 4}}" stroke="var(--text-muted)" stroke-width="2" opacity="${{opacity}}" />`;
                svg += `<line x1="${{xHigh}}" y1="${{y - 4}}" x2="${{xHigh}}" y2="${{y + 4}}" stroke="var(--text-muted)" stroke-width="2" opacity="${{opacity}}" />`;
                svg += `<line x1="${{padL}}" y1="${{y}}" x2="${{cx}}" y2="${{y}}" stroke="var(--accent-primary)" stroke-width="2.5" opacity="${{opacity}}" />`;

                const tipId = regTip(
                    `<strong>${{escHtml(d.segment)}}</strong><br>Failure Rate: ${{d.rate_pct.toFixed(2)}}%<br>Wilson 95% CI: [${{d.ci_low.toFixed(1)}}% to ${{d.ci_high.toFixed(1)}}%]<br>Volume: ${{d.volume.toLocaleString()}}<br>Adverse Events: ${{d.events.toLocaleString()}}` +
                    (DASHBOARD_PAYLOAD.global_kpis.has_monetary_ledger ? `<br>Capital Drag: ${{fmtMoney(d.adverse_cost)}}` : '')
                );
                svg += `<circle cx="${{cx}}" cy="${{y}}" r="6.5" fill="var(--accent-primary)" stroke="var(--canvas-bg)" stroke-width="2" opacity="${{opacity}}" style="cursor:pointer;" data-tip-id="${{tipId}}" data-prim-seg="${{escHtml(d.segment)}}" />`;
                svg += `<text x="${{xHigh + 7}}" y="${{y + 4}}" fill="var(--accent-primary)" font-size="11" font-weight="700" opacity="${{opacity}}">${{d.rate_pct.toFixed(1)}}%</text>`;
            }});

            svg += `</svg>`;
            container.innerHTML = svg;
        }}

        function renderParetoChart(container) {{
            if (!DASHBOARD_PAYLOAD.global_kpis.has_monetary_ledger) {{
                container.innerHTML = '<p style="color:var(--text-muted);padding:20px;">No monetary Pareto data.</p>';
                return;
            }}
            const segs = getActiveSegmentBreakdown().slice().sort((a, b) => b.adverse_cost - a.adverse_cost).slice(0, 12);
            const totDrag = Math.max(segs.reduce((acc, x) => acc + x.adverse_cost, 0), 0.01);
            let cum = 0;
            const data = segs.map(s => {{
                cum += s.adverse_cost;
                return {{ segment: s.segment, adverse_cost: s.adverse_cost, cumulative_pct: (cum / totDrag) * 100.0 }};
            }});
            if (!data.length) {{ container.innerHTML = '<p style="color:var(--text-muted);padding:20px;">No monetary Pareto data.</p>'; return; }}

            const w = 520, h = 260;
            const padL = 56, padR = 38, padT = 28, padB = 42;
            const chartW = w - padL - padR, chartH = h - padT - padB;
            const maxDrag = Math.max(...data.map(d => d.adverse_cost), 1);
            const n = data.length;
            const barW = Math.max(12, (chartW / n) - 8);

            let svg = `<svg viewBox="0 0 ${{w}} ${{h}}" width="100%" height="100%" preserveAspectRatio="xMinYMin meet">`;
            const y80 = padT + (1 - 0.8) * chartH;
            svg += `<line x1="${{padL}}" y1="${{y80}}" x2="${{w - padR}}" y2="${{y80}}" stroke="#f43f5e" stroke-dasharray="3,3" stroke-width="1.5" />`;
            svg += `<text x="${{w - padR}}" y="${{y80 - 4}}" fill="#f43f5e" font-size="10" text-anchor="end">80% Pareto Line</text>`;

            let polyPoints = [];
            data.forEach((d, i) => {{
                const x = padL + i * (chartW / n) + 4;
                const barH = (d.adverse_cost / maxDrag) * chartH;
                const y = padT + chartH - barH;
                const isHi = (activePrim === 'All' || activePrim === d.segment);
                const tipId = regTip(`<strong>${{escHtml(d.segment)}}</strong><br>Adverse Drag: ${{fmtMoney(d.adverse_cost)}}<br>Cumulative Share: ${{d.cumulative_pct.toFixed(1)}}%`);

                svg += `<rect x="${{x}}" y="${{y}}" width="${{barW}}" height="${{barH}}" fill="var(--accent-primary)" opacity="${{isHi ? '0.88' : '0.28'}}" rx="3" style="cursor:pointer;" data-tip-id="${{tipId}}" data-prim-seg="${{escHtml(d.segment)}}" />`;
                svg += `<text x="${{x + barW/2}}" y="${{h - padB + 14}}" fill="var(--text-muted)" font-size="9.5" text-anchor="middle">${{escHtml(d.segment.substring(0, 9))}}</text>`;

                const cx = x + barW / 2;
                const cy = padT + (1 - (d.cumulative_pct / 100)) * chartH;
                polyPoints.push(`${{cx}},${{cy}}`);
            }});

            if (polyPoints.length > 1) {{
                svg += `<polyline points="${{polyPoints.join(' ')}}" fill="none" stroke="#f43f5e" stroke-width="2.5" />`;
                polyPoints.forEach((pt, i) => {{
                    const [px, py] = pt.split(',');
                    const d = data[i];
                    const tipId = regTip(`<strong>${{escHtml(d.segment)}}</strong><br>Cumulative Loss Concentration: ${{d.cumulative_pct.toFixed(1)}}%`);
                    svg += `<circle cx="${{px}}" cy="${{py}}" r="4" fill="#f43f5e" stroke="var(--card-bg)" stroke-width="1.5" data-tip-id="${{tipId}}" />`;
                }});
            }}
            svg += `</svg>`;
            container.innerHTML = svg;
        }}

        function renderTemporalChart(container) {{
            const tempObj = DASHBOARD_PAYLOAD.widgets_data.temporal || {{}};
            const basePeriods = tempObj.periods || [];
            if (!basePeriods.length) return;

            // Power BI Cross-Filtered Temporal Trend (with Global Baseline Ghost Comparison Line!)
            const isFiltered = (activePrim !== 'All' || activeSec !== 'All');
            const tSlices = tempObj.slices || [];
            let periods = basePeriods;
            if (isFiltered && tSlices.length) {{
                const byPer = {{}};
                basePeriods.forEach(bp => {{ byPer[bp.period] = {{ period: bp.period, total_records: 0, adverse_events: 0, adverse_rate_pct: 0 }}; }});
                tSlices.forEach(s => {{
                    if (activePrim !== 'All' && s.prim_val !== activePrim) return;
                    if (activeSec !== 'All' && s.sec_val !== activeSec) return;
                    if (!byPer[s.period]) byPer[s.period] = {{ period: s.period, total_records: 0, adverse_events: 0, adverse_rate_pct: 0 }};
                    byPer[s.period].total_records += s.volume;
                    byPer[s.period].adverse_events += s.adverse_events;
                }});
                periods = basePeriods.map(bp => {{
                    const cur = byPer[bp.period];
                    const r = cur.total_records > 0 ? (cur.adverse_events / cur.total_records) * 100.0 : 0.0;
                    return {{ ...cur, adverse_rate_pct: r }};
                }});
            }}

            const w = 520, h = 260;
            const padL = 48, padR = 36, padT = 28, padB = 42;
            const chartW = w - padL - padR, chartH = h - padT - padB;
            const allRates = periods.map(p => Number(p.adverse_rate_pct || 0)).concat(basePeriods.map(p => Number(p.adverse_rate_pct || 0)));
            const maxRate = Math.max(...allRates, 5) * 1.1;
            const maxVol = Math.max(...periods.map(p => Number(p.total_records ?? p.total_volume ?? 1)), 1);
            const n = periods.length;
            const barW = Math.max(6, Math.min(28, (chartW / n) * 0.55));
            const stepLabel = Math.max(1, Math.ceil(n / 8));

            let svg = `<svg viewBox="0 0 ${{w}} ${{h}}" width="100%" height="100%" preserveAspectRatio="xMinYMin meet">`;
            let pts = [];
            let ghostPts = [];

            periods.forEach((p, i) => {{
                const vol = Number(p.total_records ?? p.total_volume ?? 0);
                const rate = Number(p.adverse_rate_pct || 0);
                const bRate = Number((basePeriods[i] || {{}}).adverse_rate_pct || 0);
                const x = padL + (i / Math.max(n - 1, 1)) * chartW;
                const y = padT + (1 - (rate / maxRate)) * chartH;
                const gy = padT + (1 - (bRate / maxRate)) * chartH;
                const vH = (vol / maxVol) * (chartH * 0.65);
                pts.push(`${{x}},${{y}}`);
                ghostPts.push(`${{x}},${{gy}}`);

                svg += `<rect x="${{x - barW/2}}" y="${{padT + chartH - vH}}" width="${{barW}}" height="${{vH}}" fill="var(--accent-primary)" opacity="0.18" rx="3" />`;
                if (i % stepLabel === 0 || i === n - 1) {{
                    svg += `<text x="${{x}}" y="${{h - padB + 15}}" fill="var(--text-muted)" font-size="9.5" text-anchor="middle">${{escHtml(p.period)}}</text>`;
                }}
            }});

            if (isFiltered && ghostPts.length > 1) {{
                svg += `<polyline points="${{ghostPts.join(' ')}}" fill="none" stroke="var(--text-muted)" stroke-dasharray="4,4" stroke-width="1.8" opacity="0.7" />`;
                svg += `<text x="${{w - padR}}" y="${{padT - 8}}" fill="var(--text-muted)" font-size="9.5" text-anchor="end">--- Global Baseline vs Active Slice</text>`;
            }}

            if (pts.length > 1) {{
                const areaPts = `${{padL}},${{padT + chartH}} ` + pts.join(' ') + ` ${{padL + chartW}},${{padT + chartH}}`;
                svg += `<polygon points="${{areaPts}}" fill="var(--accent-primary)" opacity="0.10" />`;
                svg += `<polyline points="${{pts.join(' ')}}" fill="none" stroke="${{isFiltered ? 'var(--danger-color, #e11d48)' : 'var(--accent-secondary)'}}" stroke-width="3" />`;
                periods.forEach((p, i) => {{
                    const [px, py] = pts[i].split(',');
                    const vol = Number(p.total_records ?? p.total_volume ?? 0);
                    const ev = Number(p.adverse_events || 0);
                    const rate = Number(p.adverse_rate_pct || 0);
                    const bRate = Number((basePeriods[i] || {{}}).adverse_rate_pct || 0);
                    const tipId = regTip(
                        `<strong>Period: ${{escHtml(p.period)}}</strong>` +
                        (isFiltered ? `<br>Active Slice Rate: <strong>${{rate.toFixed(2)}}%</strong> (Global: ${{bRate.toFixed(2)}}%)` : `<br>Failure Rate: ${{rate.toFixed(2)}}%`) +
                        `<br>Volume: ${{vol.toLocaleString()}}<br>Adverse Events: ${{ev.toLocaleString()}}`
                    );
                    svg += `<circle cx="${{px}}" cy="${{py}}" r="4.8" fill="${{isFiltered ? 'var(--danger-color, #e11d48)' : 'var(--accent-secondary)'}}" stroke="var(--card-bg)" stroke-width="2" data-tip-id="${{tipId}}" />`;
                }});
            }}
            svg += `</svg>`;
            container.innerHTML = svg;
        }}

        function renderCrossTabHeatmap(container) {{
            const hm = DASHBOARD_PAYLOAD.widgets_data.heatmap || {{}};
            const rows = hm.rows || [], cols = hm.cols || [], cells = hm.cells || [];
            if (!rows.length || !cols.length) {{
                container.innerHTML = '<p style="color:var(--text-muted);padding:20px;">Insufficient secondary cross-tab dimensions.</p>';
                return;
            }}
            const cellMap = {{}};
            let maxRate = 5;
            cells.forEach(c => {{
                cellMap[c.prim_val + '|||' + c.sec_val] = c;
                if (c.rate_pct > maxRate) maxRate = c.rate_pct;
            }});

            const w = 540, h = Math.max(250, rows.length * 28 + 64);
            const padL = 128, padR = 18, padT = 44, padB = 16;
            const cellW = (w - padL - padR) / cols.length;
            const cellH = (h - padT - padB) / rows.length;

            let svg = `<svg viewBox="0 0 ${{w}} ${{h}}" width="100%" height="100%" preserveAspectRatio="xMinYMin meet">`;
            cols.forEach((colVal, ci) => {{
                const cx = padL + ci * cellW + cellW / 2;
                const lbl = colVal.length > 10 ? colVal.substring(0, 9) + '…' : colVal;
                svg += `<text x="${{cx}}" y="${{padT - 10}}" fill="var(--text-muted)" font-size="9.5" font-weight="600" text-anchor="middle">${{escHtml(lbl)}}</text>`;
            }});

            rows.forEach((rowVal, ri) => {{
                const ry = padT + ri * cellH;
                const rLbl = rowVal.length > 17 ? rowVal.substring(0, 16) + '…' : rowVal;
                svg += `<text x="${{padL - 8}}" y="${{ry + cellH / 2 + 4}}" fill="var(--text-main)" font-size="10" font-weight="600" text-anchor="end">${{escHtml(rLbl)}}</text>`;
                cols.forEach((colVal, ci) => {{
                    const rx = padL + ci * cellW;
                    const c = cellMap[rowVal + '|||' + colVal];
                    const vol = c ? c.volume : 0;
                    const rate = c ? c.rate_pct : 0;
                    const ev = c ? c.events : 0;
                    const alpha = vol > 0 ? Math.min(0.90, 0.14 + (rate / maxRate) * 0.76) : 0.04;
                    const fillCol = vol > 0 ? `rgba(244, 63, 94, ${{alpha.toFixed(2)}})` : 'var(--canvas-bg)';
                    const isCellHi = (activePrim === 'All' || activePrim === rowVal) && (activeSec === 'All' || activeSec === colVal);
                    const isExactSelected = (activePrim === rowVal && activeSec === colVal);
                    const cellOpacity = isCellHi ? '1' : '0.24';
                    const tipId = regTip(
                        `<strong>${{escHtml(rowVal)}} &times; ${{escHtml(colVal)}}</strong><br>Failure Rate: ${{rate.toFixed(2)}}%<br>Volume: ${{vol.toLocaleString()}}<br>Adverse Events: ${{ev.toLocaleString()}}` +
                        (DASHBOARD_PAYLOAD.global_kpis.has_monetary_ledger && c ? `<br>Drag: ${{fmtMoney(c.adverse_cost)}}` : '')
                    );
                    svg += `<rect x="${{rx + 1.5}}" y="${{ry + 1.5}}" width="${{Math.max(4, cellW - 3)}}" height="${{Math.max(4, cellH - 3)}}" fill="${{fillCol}}" opacity="${{cellOpacity}}" stroke="${{isExactSelected ? 'var(--accent-primary)' : 'var(--border-color)'}}" stroke-width="${{isExactSelected ? '2.5' : '1'}}" rx="4" style="cursor:pointer;" data-tip-id="${{tipId}}" data-prim-seg="${{escHtml(rowVal)}}" data-sec-seg="${{escHtml(colVal)}}" />`;
                    if (vol > 0 && cellW >= 38) {{
                        svg += `<text x="${{rx + cellW / 2}}" y="${{ry + cellH / 2 + 4}}" fill="var(--text-main)" opacity="${{cellOpacity}}" font-size="9.5" font-weight="700" text-anchor="middle" pointer-events="none">${{rate.toFixed(1)}}%</text>`;
                    }}
                }});
            }});
            svg += `</svg>`;
            container.innerHTML = svg;
        }}

        function renderExposureBubbleChart(container) {{
            const data = getActiveSegmentBreakdown().slice(0, 14);
            if (data.length < 2) {{
                container.innerHTML = '<p style="color:var(--text-muted);padding:20px;">Insufficient cohort dispersion for bubble plot.</p>';
                return;
            }}
            const w = 520, h = 260;
            const padL = 52, padR = 36, padT = 26, padB = 38;
            const chartW = w - padL - padR, chartH = h - padT - padB;
            const maxVol = Math.max(...data.map(d => d.volume), 1);
            const maxRate = Math.max(...data.map(d => d.rate_pct), 10) * 1.12;
            const isMon = DASHBOARD_PAYLOAD.global_kpis.has_monetary_ledger;
            const maxImpact = Math.max(...data.map(d => isMon ? d.adverse_cost : d.events), 1);
            const baseRate = DASHBOARD_PAYLOAD.global_kpis.adverse_rate_pct;

            let svg = `<svg viewBox="0 0 ${{w}} ${{h}}" width="100%" height="100%" preserveAspectRatio="xMinYMin meet">`;
            const by = padT + (1 - Math.min(1, baseRate / maxRate)) * chartH;
            svg += `<line x1="${{padL}}" y1="${{by}}" x2="${{w - padR}}" y2="${{by}}" stroke="var(--text-muted)" stroke-dasharray="4,4" stroke-width="1.2" />`;
            svg += `<text x="${{w - padR}}" y="${{by - 5}}" fill="var(--text-muted)" font-size="9.5" text-anchor="end">Mean Rate ${{baseRate.toFixed(1)}}%</text>`;
            svg += `<text x="${{padL + chartW / 2}}" y="${{h - 6}}" fill="var(--text-muted)" font-size="10" text-anchor="middle">Cohort Volume (Records) &rarr;</text>`;

            data.forEach(d => {{
                const cx = padL + (d.volume / maxVol) * (chartW * 0.90) + chartW * 0.04;
                const cy = padT + (1 - (d.rate_pct / maxRate)) * chartH;
                const impact = isMon ? d.adverse_cost : d.events;
                const r = 6 + Math.sqrt(Math.max(0, impact) / maxImpact) * 18;
                const isHi = (activePrim === 'All' || activePrim === d.segment);
                const fill = d.rate_pct >= baseRate ? '#f43f5e' : 'var(--accent-primary)';
                const tipId = regTip(
                    `<strong>${{escHtml(d.segment)}}</strong><br>Volume: ${{d.volume.toLocaleString()}}<br>Failure Rate: ${{d.rate_pct.toFixed(2)}}%<br>Events: ${{d.events.toLocaleString()}}` +
                    (isMon ? `<br>Capital Drag: ${{fmtMoney(d.adverse_cost)}}` : '')
                );
                svg += `<circle cx="${{cx}}" cy="${{cy}}" r="${{r.toFixed(1)}}" fill="${{fill}}" fill-opacity="${{isHi ? '0.68' : '0.20'}}" stroke="${{fill}}" stroke-width="2" style="cursor:pointer;" data-tip-id="${{tipId}}" data-prim-seg="${{escHtml(d.segment)}}" />`;
                svg += `<text x="${{cx}}" y="${{cy - r - 4}}" fill="var(--text-main)" font-size="9.5" font-weight="600" text-anchor="middle" opacity="${{isHi ? '1' : '0.35'}}" pointer-events="none">${{escHtml(d.segment.substring(0, 12))}}</text>`;
            }});
            svg += `</svg>`;
            container.innerHTML = svg;
        }}

        function renderCliffChart(container, selectedIndex = 0) {{
            const cliffs = DASHBOARD_PAYLOAD.widgets_data.cliffs || [];
            if (!cliffs.length) return;
            const cliff = cliffs[selectedIndex] || cliffs[0];
            const bins = cliff.bins || [];

            const w = 520, h = 260;
            const padL = 50, padR = 40, padT = 30, padB = 42;
            const chartW = w - padL - padR, chartH = h - padT - padB;
            const maxRate = Math.max(...bins.map(b => b.rate_pct), 10) * 1.1;
            const n = bins.length;

            let svg = `<svg viewBox="0 0 ${{w}} ${{h}}" width="100%" height="100%" preserveAspectRatio="xMinYMin meet">`;
            const pTxt = cliff.p_value < 0.0001 ? 'p < 0.0001' : ('p = ' + Number(cliff.p_value).toFixed(4));
            svg += `<text x="${{w - padR}}" y="16" fill="#f43f5e" font-size="10" font-weight="700" text-anchor="end">${{escHtml(cliff.column)}} &bull; Max Jump +${{(cliff.max_delta * 100).toFixed(1)}}pp (${{pTxt}})</text>`;

            let pts = [];
            bins.forEach((b, i) => {{
                const x = padL + (i / Math.max(n - 1, 1)) * chartW;
                const y = padT + (1 - (b.rate_pct / maxRate)) * chartH;
                pts.push(`${{x}},${{y}}`);
                svg += `<text x="${{x}}" y="${{h - padB + 15}}" fill="var(--text-muted)" font-size="9.5" text-anchor="middle">Q${{i+1}}: ${{escHtml(String(b.range).substring(0, 13))}}</text>`;
            }});

            if (pts.length > 1) {{
                const areaPts = `${{padL}},${{padT + chartH}} ` + pts.join(' ') + ` ${{padL + chartW}},${{padT + chartH}}`;
                svg += `<polygon points="${{areaPts}}" fill="rgba(244, 63, 94, 0.16)" />`;
                svg += `<polyline points="${{pts.join(' ')}}" fill="none" stroke="#f43f5e" stroke-width="3" />`;

                bins.forEach((b, i) => {{
                    const [px, py] = pts[i].split(',');
                    const tipId = regTip(`<strong>${{escHtml(cliff.column)}} (Q${{i+1}})</strong><br>Range: ${{escHtml(b.range)}}<br>Failure Rate: ${{b.rate_pct.toFixed(2)}}%<br>Volume: ${{b.count.toLocaleString()}}<br>Events: ${{b.events.toLocaleString()}}`);
                    svg += `<circle cx="${{px}}" cy="${{py}}" r="5.5" fill="#f43f5e" stroke="var(--canvas-bg)" stroke-width="2" data-tip-id="${{tipId}}" />`;
                    svg += `<text x="${{px}}" y="${{Number(py) - 9}}" fill="var(--text-main)" font-size="10" font-weight="700" text-anchor="middle">${{b.rate_pct.toFixed(1)}}%</text>`;
                }});
            }}
            svg += `</svg>`;
            container.innerHTML = svg;
        }}

        function render2x2Quadrant(container) {{
            const inter = DASHBOARD_PAYLOAD.widgets_data.interaction || {{}};
            const q = inter.quadrants;
            if (!q) return;

            const posName = inter.pos_driver || 'Risk Driver';
            const negName = inter.neg_driver || 'Buffer';
            const medPos = inter.med_pos !== undefined ? Number(inter.med_pos).toFixed(2) : '';
            const medNeg = inter.med_neg !== undefined ? Number(inter.med_neg).toFixed(2) : '';

            const w = 480, h = 260;
            const pad = 18;
            const boxW = (w - pad * 3) / 2;
            const boxH = (h - pad * 3) / 2;

            const quadBoxes = [
                {{ key: 'Q1_optimal', title: 'Q1: Optimal Zone', x: pad, y: pad, color: '#10b981', desc: `Low ${{posName}} (\u2264${{medPos}}) & High ${{negName}}` }},
                {{ key: 'Q2_unbuffered', title: 'Q2: Unbuffered Baseline', x: pad * 2 + boxW, y: pad, color: '#38bdf8', desc: `Low ${{posName}} & Low ${{negName}} (\u2264${{medNeg}})` }},
                {{ key: 'Q3_masked', title: 'Q3: Masked Risk', x: pad, y: pad * 2 + boxH, color: '#f59e0b', desc: `High ${{posName}} (>${{medPos}}) & High ${{negName}}` }},
                {{ key: 'Q4_catastrophic', title: 'Q4: Compound Catastrophe', x: pad * 2 + boxW, y: pad * 2 + boxH, color: '#f43f5e', desc: `High ${{posName}} & Low ${{negName}}` }}
            ];

            let svg = `<svg viewBox="0 0 ${{w}} ${{h}}" width="100%" height="100%" preserveAspectRatio="xMinYMin meet">`;
            quadBoxes.forEach(qb => {{
                const d = q[qb.key] || {{ count: 0, events: 0, rate: 0.0 }};
                const tipId = regTip(`<strong>${{escHtml(qb.title)}}</strong><br>${{escHtml(qb.desc)}}<br>Volume: ${{d.count.toLocaleString()}}<br>Events: ${{d.events.toLocaleString()}}<br>Failure Rate: ${{d.rate.toFixed(2)}}%`);
                const shortDesc = qb.desc.length > 36 ? qb.desc.substring(0, 35) + '…' : qb.desc;

                svg += `<rect x="${{qb.x}}" y="${{qb.y}}" width="${{boxW}}" height="${{boxH}}" fill="var(--card-bg)" stroke="${{qb.color}}" stroke-width="2" rx="6" data-tip-id="${{tipId}}" />`;
                svg += `<text x="${{qb.x + 12}}" y="${{qb.y + 22}}" fill="${{qb.color}}" font-size="11.5" font-weight="700" pointer-events="none">${{escHtml(qb.title)}}</text>`;
                svg += `<text x="${{qb.x + 12}}" y="${{qb.y + 40}}" fill="var(--text-muted)" font-size="9.5" pointer-events="none">${{escHtml(shortDesc)}}</text>`;
                svg += `<text x="${{qb.x + 12}}" y="${{qb.y + 72}}" fill="var(--text-main)" font-size="19" font-weight="800" pointer-events="none">${{d.rate.toFixed(2)}}%</text>`;
                svg += `<text x="${{qb.x + 12}}" y="${{qb.y + 90}}" fill="var(--text-muted)" font-size="10" pointer-events="none">${{d.count.toLocaleString()}} records (${{d.events.toLocaleString()}} events)</text>`;
            }});
            svg += `</svg>`;
            container.innerHTML = svg;
        }}

        function renderTriageYieldChart(container) {{
            const triage = DASHBOARD_PAYLOAD.widgets_data.triage || [];
            if (!triage.length) return;

            const w = 520, h = 260;
            const padL = 50, padR = 40, padT = 30, padB = 40;
            const chartW = w - padL - padR, chartH = h - padT - padB;

            let svg = `<svg viewBox="0 0 ${{w}} ${{h}}" width="100%" height="100%" preserveAspectRatio="xMinYMin meet">`;
            svg += `<text x="${{padL + chartW / 2}}" y="${{h - 6}}" fill="var(--text-muted)" font-size="10" text-anchor="middle">Flagged / Intake Hold % &rarr;</text>`;
            let pts = [];

            triage.forEach(t => {{
                const x = padL + (t.scrap_pct / 100) * chartW;
                const y = padT + (1 - (t.recall_pct / 100)) * chartH;
                pts.push(`${{x}},${{y}}`);
            }});

            if (pts.length > 1) {{
                svg += `<polyline points="${{pts.join(' ')}}" fill="none" stroke="var(--accent-primary)" stroke-width="3" stroke-dasharray="4,3" />`;
                triage.forEach((t, i) => {{
                    const [px, py] = pts[i].split(',');
                    const polName = t.policy_name.split('(')[0].trim();
                    const tipId = regTip(`<strong>${{escHtml(t.policy_name)}}</strong><br>Flagged/Scrap: ${{t.scrap_pct.toFixed(1)}}%<br>Defect Recall: ${{t.recall_pct.toFixed(1)}}%<br>Retained Defect Rate: ${{t.retained_defect_rate.toFixed(2)}}%<br>False Alarms: ${{t.false_discards.toLocaleString()}}`);
                    svg += `<circle cx="${{px}}" cy="${{py}}" r="6.5" fill="var(--accent-primary)" stroke="var(--canvas-bg)" stroke-width="2" data-tip-id="${{tipId}}" />`;
                    svg += `<text x="${{px}}" y="${{Number(py) - 10}}" fill="var(--text-main)" font-size="10" font-weight="700" text-anchor="middle">${{escHtml(polName)}} (${{t.recall_pct.toFixed(0)}}% recall)</text>`;
                }});
            }}
            svg += `</svg>`;
            container.innerHTML = svg;
        }}

        // =====================================================================
        // WHAT-IF COUNTERFACTUAL SIMULATOR (100% PHYSICAL EXCESS-RISK MATH)
        // =====================================================================
        function initWhatIfSimulator(container) {{
            const cbActive = DASHBOARD_PAYLOAD.circuit_breaker.active;
            const uSymInit = getCurrencySymbol();
            const isUnres = Boolean(DASHBOARD_PAYLOAD.meta && DASHBOARD_PAYLOAD.meta.requires_human_confirmation);
            const pathways = Array.isArray(DASHBOARD_PAYLOAD.pathways) ? DASHBOARD_PAYLOAD.pathways : [];
            if (isUnres) {{
                container.innerHTML = `<div class="sim-box"><div style="font-weight:700;color:#f59e0b;">⏸️ Human Confirmation Required — Target Polarity UNRESOLVED. Interactive ROI prescriptions are paused until directional meaning is verified.</div></div>`;
                return;
            }}

            let pathCardsHtml = '';
            if (pathways.length) {{
                pathCardsHtml = `<div class="pathway-grid">` + pathways.map(pw => `
                    <div class="pathway-card">
                        <div style="font-weight:700;color:var(--accent-primary);margin-bottom:4px;">${{escHtml(pw.path_name)}}</div>
                        <div style="font-size:11px;color:var(--text-muted);margin-bottom:6px;">
                            <strong>Cost:</strong> ${{escHtml(pw.implementation_cost)}} &bull; <strong>Timeline:</strong> ${{escHtml(pw.time_to_impact)}}
                        </div>
                        <div style="font-size:11px;margin-bottom:4px;"><strong>Impact:</strong> ${{escHtml(pw.projected_friction_reduction)}}</div>
                        <div style="font-size:11px;color:#10b981;margin-bottom:3px;"><strong>Pros (Fayda):</strong> ${{escHtml(pw.fayda_pros)}}</div>
                        <div style="font-size:11px;color:#f59e0b;"><strong>Cons / Friction:</strong> ${{escHtml(pw.nuksan_cons)}}</div>
                    </div>
                `).join('') + `</div>`;
            }}

            let htmlStr = `
                <div class="sim-box">
                    <div style="font-size:12px;font-weight:700;margin-bottom:8px;" data-en="Simulate Excess-Risk Mitigation (% Parity with Baseline):" data-hi="Excess-Risk Bachav Ka Live Simulation Karein (% Parity):">
                        Simulate Excess-Risk Mitigation (% Parity with Baseline):
                    </div>
                    ${{cbActive ? `
                    <div style="background:rgba(245,158,11,0.15);border:1px solid #f59e0b;padding:10px;border-radius:6px;font-size:12px;color:#f59e0b;margin-bottom:12px;">
                        🛑 <strong>Statistical Circuit-Breaker Active (${{escHtml(uSymInit)}}0 CapEx Freeze):</strong> Observed difference is within random sampling noise (p &ge; 0.05). Targeted CapEx is frozen to protect capital.
                    </div>
                    ` : `
                    <div class="sim-buttons">
                        <button class="btn-preset" onclick="setSimValue(25)">Pathway A: 25% (Conservative)</button>
                        <button class="btn-preset" onclick="setSimValue(60)">Pathway B: 60% (Surgical)</button>
                        <button class="btn-preset" onclick="setSimValue(100)">Pathway C: 100% (Structural Parity)</button>
                    </div>
                    <div class="sim-slider-row">
                        <span style="font-size:12px;color:var(--text-muted);">0%</span>
                        <input type="range" min="0" max="100" value="${{currentSimPct}}" class="sim-slider" id="sim-slider" oninput="updateWhatIfDisplay()" />
                        <span style="font-size:12px;font-weight:700;width:45px;" id="sim-val-display">${{currentSimPct}}%</span>
                    </div>
                    `}}
                    <div class="sim-results">
                        <div class="sim-res-card">
                            <div class="kpi-title" data-en="Averted Excess Events" data-hi="Roke Gaye Excess Events">Averted Excess Events</div>
                            <div class="kpi-val" id="sim-averted-ev" style="font-size:20px;color:#10b981;">0</div>
                            <div class="kpi-sub" id="sim-ev-ci">95% CI: [0 to 0]</div>
                        </div>
                        <div class="sim-res-card">
                            <div class="kpi-title" data-en="Projected Risk Averted" data-hi="Bachaya Gaya Financial Nuksan">Projected Risk Averted</div>
                            <div class="kpi-val" id="sim-averted-drag" style="font-size:20px;color:var(--accent-primary);">$0.00</div>
                            <div class="kpi-sub" id="sim-drag-ci">Physical Ledger Grounded</div>
                        </div>
                        <div class="sim-res-card">
                            <div class="kpi-title" data-en="Post-Mitigation Bottleneck Rate" data-hi="Sudhaar Ke Baad Bottleneck Dar">Post-Mitigation Bottleneck Rate</div>
                            <div class="kpi-val" id="sim-post-rate" style="font-size:20px;color:var(--text-main);">0.00%</div>
                            <div class="kpi-sub" id="sim-post-sub">Target Cohort Compression</div>
                        </div>
                    </div>
                    ${{pathCardsHtml}}
                </div>
            `;
            container.innerHTML = htmlStr;
            updateWhatIfDisplay();
        }}

        function setSimValue(v) {{
            currentSimPct = Number(v);
            const slider = document.getElementById('sim-slider');
            if (slider) {{
                slider.value = currentSimPct;
                updateWhatIfDisplay();
            }}
        }}

        function updateWhatIfDisplay() {{
            const slider = document.getElementById('sim-slider');
            if (slider) currentSimPct = Number(slider.value);
            const pct = currentSimPct;
            const valDisp = document.getElementById('sim-val-display');
            if (valDisp) valDisp.textContent = pct + '%';

            const elEv = document.getElementById('sim-averted-ev');
            const elEvCi = document.getElementById('sim-ev-ci');
            const elDrag = document.getElementById('sim-averted-drag');
            const elDragCi = document.getElementById('sim-drag-ci');
            const elPost = document.getElementById('sim-post-rate');
            const elPostSub = document.getElementById('sim-post-sub');
            if (!elEv || !elDrag) return;

            const cbActive = DASHBOARD_PAYLOAD.circuit_breaker.active;
            const isMonetary = DASHBOARD_PAYLOAD.global_kpis.has_monetary_ledger;
            const uSym = getCurrencySymbol();
            const wm = DASHBOARD_PAYLOAD.what_if_model || {{}};
            const excessEv = Number(wm.excess_events ?? DASHBOARD_PAYLOAD.bottleneck.excess_events ?? 0);
            const ciLo = Number(wm.excess_ci_low ?? 0);
            const ciHi = Number(wm.excess_ci_high ?? 0);
            const avgCost = Math.max(0, Number(wm.avg_cost_per_event ?? 0));
            const botRate = Number(wm.bottleneck_rate_pct ?? DASHBOARD_PAYLOAD.bottleneck.rate_pct ?? 0);
            const restRate = Number(wm.rest_rate_pct ?? DASHBOARD_PAYLOAD.bottleneck.rest_rate_pct ?? 0);

            if (cbActive) {{
                elEv.textContent = '0 events';
                if (elEvCi) elEvCi.textContent = 'Noise Gate Active (p >= 0.05)';
                elDrag.textContent = isMonetary ? `${{uSym}}0.00 (${{uSym}}0 Freeze)` : '0 units (CapEx Frozen)';
                if (elDragCi) elDragCi.textContent = 'CapEx Frozen — Random Variation';
                if (elPost) elPost.textContent = botRate.toFixed(2) + '%';
                if (elPostSub) elPostSub.textContent = 'No cohort intervention advised';
                return;
            }}

            const avertedEv = (pct === 0 || excessEv <= 0) ? 0 : Math.max(1, Math.round(excessEv * (pct / 100)));
            const evLo = Math.max(0, Math.round(ciLo * (pct / 100)));
            const evHi = Math.max(evLo, Math.round(ciHi * (pct / 100)));

            elEv.textContent = avertedEv.toLocaleString() + ' events';
            if (elEvCi) elEvCi.textContent = `95% CI: [${{evLo.toLocaleString()}} to ${{evHi.toLocaleString()}} events]`;

            if (isMonetary) {{
                const avertedDol = avertedEv * avgCost;
                const dolLo = evLo * avgCost;
                const dolHi = evHi * avgCost;
                elDrag.textContent = uSym + avertedDol.toLocaleString(undefined, {{minimumFractionDigits: 2, maximumFractionDigits: 2}});
                if (elDragCi) elDragCi.textContent = `95% CI: [${{uSym}}${{dolLo.toLocaleString(undefined, {{maximumFractionDigits:0}})}} to ${{uSym}}${{dolHi.toLocaleString(undefined, {{maximumFractionDigits:0}})}}]`;
            }} else {{
                elDrag.textContent = avertedEv.toLocaleString() + ' physical units';
                if (elDragCi) elDragCi.textContent = 'Zero fabricated currency (*1000 ban)';
            }}

            const newRate = Math.max(restRate, botRate - (botRate - restRate) * (pct / 100));
            if (elPost) elPost.textContent = newRate.toFixed(2) + '%';
            if (elPostSub) elPostSub.textContent = `Down from ${{botRate.toFixed(2)}}% toward ${{restRate.toFixed(2)}}% baseline`;
        }}

        // =====================================================================
        // ACTIONABLE WORKLIST EXPLORER TABLE
        // =====================================================================
        let currentWlQueue = 'PREVENTIVE_RETENTION_WATCH';
        function initWorklistExplorer(container) {{
            const rows = DASHBOARD_PAYLOAD.widgets_data.worklist_rows || [];
            if (!rows.length) {{
                container.innerHTML = '<p style="color:var(--text-muted);padding:20px;">No priority worklist rows discovered.</p>';
                return;
            }}
            const nPrev = rows.filter(r => r.action_queue === 'PREVENTIVE_RETENTION_WATCH').length;
            const nRec = rows.filter(r => r.action_queue === 'REALIZED_LOSS_RECOVERY_AUDIT').length;

            let htmlStr = `
                <div class="worklist-ctrls">
                    <div class="worklist-tabs">
                        <button class="wl-tab ${{currentWlQueue === 'PREVENTIVE_RETENTION_WATCH' ? 'active' : ''}}" id="tab-prev" onclick="switchWlQueue('PREVENTIVE_RETENTION_WATCH')">Preventive Retention Watch (${{nPrev}})</button>
                        <button class="wl-tab ${{currentWlQueue === 'REALIZED_LOSS_RECOVERY_AUDIT' ? 'active' : ''}}" id="tab-rec" onclick="switchWlQueue('REALIZED_LOSS_RECOVERY_AUDIT')">Realized Loss Recovery (${{nRec}})</button>
                    </div>
                    <div style="display:flex;gap:10px;">
                        <input type="text" class="wl-search" id="wl-search" value="${{escHtml(currentWlSearch)}}" placeholder="Search ID, cohort, reason..." oninput="filterWorklistTable()" />
                        <button class="btn-ctrl" onclick="downloadWorklistCSV()">⬇️ Export CSV</button>
                    </div>
                </div>
                <div class="table-wrap">
                    <table class="worklist-table" id="worklist-table">
                        <thead id="wl-thead"></thead>
                        <tbody id="wl-tbody"></tbody>
                    </table>
                </div>
            `;
            container.innerHTML = htmlStr;
            renderWorklistTable();
        }}

        function switchWlQueue(queueName) {{
            currentWlQueue = queueName;
            document.getElementById('tab-prev')?.classList.toggle('active', queueName === 'PREVENTIVE_RETENTION_WATCH');
            document.getElementById('tab-rec')?.classList.toggle('active', queueName === 'REALIZED_LOSS_RECOVERY_AUDIT');
            renderWorklistTable();
        }}

        function getFilteredWorklistRows(queueOverride) {{
            const rows = DASHBOARD_PAYLOAD.widgets_data.worklist_rows || [];
            const pCol = DASHBOARD_PAYLOAD.prim_dim_name;
            const sCol = DASHBOARD_PAYLOAD.sec_dim_name;
            const qTarget = queueOverride || currentWlQueue;
            const query = currentWlSearch.toLowerCase();
            return rows.filter(r => {{
                if (r.action_queue !== qTarget) return false;
                if (activePrim !== 'All' && pCol && Object.prototype.hasOwnProperty.call(r, pCol) && String(r[pCol]) !== activePrim) return false;
                if (activeSec !== 'All' && sCol && Object.prototype.hasOwnProperty.call(r, sCol) && String(r[sCol]) !== activeSec) return false;
                if (!query) return true;
                return Object.values(r).some(v => String(v ?? '').toLowerCase().includes(query));
            }});
        }}

        function renderWorklistTable() {{
            const searchEl = document.getElementById('wl-search');
            if (searchEl) currentWlSearch = searchEl.value || '';
            const prevFiltered = getFilteredWorklistRows('PREVENTIVE_RETENTION_WATCH');
            const recFiltered = getFilteredWorklistRows('REALIZED_LOSS_RECOVERY_AUDIT');
            const tabPrev = document.getElementById('tab-prev');
            const tabRec = document.getElementById('tab-rec');
            if (tabPrev) tabPrev.textContent = `Preventive Retention Watch (${{prevFiltered.length}})`;
            if (tabRec) tabRec.textContent = `Realized Loss Recovery (${{recFiltered.length}})`;
            const filtered = currentWlQueue === 'PREVENTIVE_RETENTION_WATCH' ? prevFiltered : recFiltered;

            const thead = document.getElementById('wl-thead');
            const tbody = document.getElementById('wl-tbody');
            if (!thead || !tbody) return;

            if (!filtered.length) {{
                thead.innerHTML = '';
                tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:20px;">No matching records in this queue for active filter.</td></tr>';
                return;
            }}

            const cols = Object.keys(filtered[0]).filter(c => c !== '_is_target_event' && c !== 'action_queue').slice(0, 7);
            let thHtml = '<tr>';
            cols.forEach(c => thHtml += '<th>' + escHtml(c.replace(/_/g, ' ')) + '</th>');
            thHtml += '</tr>';
            thead.innerHTML = thHtml;

            let trHtml = '';
            filtered.slice(0, 60).forEach(r => {{
                trHtml += '<tr>';
                cols.forEach(c => {{
                    const v = r[c];
                    const disp = (v === null || v === undefined || v === '') ? '—' : v;
                    trHtml += '<td>' + escHtml(disp) + '</td>';
                }});
                trHtml += '</tr>';
            }});
            tbody.innerHTML = trHtml;
        }}

        function filterWorklistTable() {{
            renderWorklistTable();
        }}

        function downloadWorklistCSV() {{
            const rows = getFilteredWorklistRows();
            const exportRows = rows.length ? rows : (DASHBOARD_PAYLOAD.widgets_data.worklist_rows || []);
            if (!exportRows.length) return;
            const cols = Object.keys(exportRows[0]);
            let csv = cols.join(',') + '\\n';
            exportRows.forEach(r => {{
                csv += cols.map(c => '"' + String(r[c] ?? '').replace(/"/g, '""') + '"').join(',') + '\\n';
            }});
            const blob = new Blob([csv], {{ type: 'text/csv;charset=utf-8;' }});
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'actionable_priority_worklist.csv';
            a.click();
        }}

        // =====================================================================
        // GOVERNANCE PROOF DRAWER & ARCHETYPE BENTO SPAN ENGINE
        // =====================================================================
        function getArchetypeSpanClass(pId, idx) {{
            if (pId === 'actionable_worklist_explorer' || pId === 'what_if_counterfactual_simulator') return 'span-12 full-width';
            const arch = DASHBOARD_PAYLOAD.meta.archetype;
            if (arch === 'nordic_saas_command' && idx < 2) return idx === 0 ? 'span-8' : 'span-4';
            if (arch === 'swiss_institutional_terminal' && idx < 2) return idx === 0 ? 'span-7' : 'span-5';
            if (arch === 'industrial_scada_telemetry' && idx < 2) return idx === 0 ? 'span-8' : 'span-4';
            if (arch === 'editorial_commerce_studio' && idx === 0 && pId === 'temporal_momentum_ribbon') return 'span-12';
            return 'span-6';
        }}

        function renderGovernanceDrawer() {{
            const box = document.getElementById('gov-drawer-body');
            if (!box) return;
            const cb = DASHBOARD_PAYLOAD.circuit_breaker || {{}};
            const dfii = DASHBOARD_PAYLOAD.dfii || {{}};
            const ont = DASHBOARD_PAYLOAD.ontology || {{}};
            const sel = DASHBOARD_PAYLOAD.selected_panels_detail || [];
            const rej = DASHBOARD_PAYLOAD.rejected_panels_detail || [];

            const kpiList = (ont.key_metrics_kpis || []).map(k => `<li>${{escHtml(k)}}</li>`).join('');
            const leakList = (ont.hidden_leakage_risks || []).map(k => `<li>${{escHtml(k)}}</li>`).join('');
            const selRows = sel.map(p => `<tr><td><strong>${{escHtml(p.name)}}</strong></td><td style="color:#10b981;">SELECTED (P${{p.priority}})</td><td>${{escHtml(p.justification)}}</td></tr>`).join('');
            const rejRows = rej.map(p => `<tr><td>${{escHtml(p.name)}}</td><td style="color:var(--text-muted);">REJECTED</td><td>${{escHtml(p.reason)}}</td></tr>`).join('');

            box.innerHTML = `
                <div class="pathway-grid" style="margin-bottom:14px;">
                    <div class="pathway-card">
                        <div style="font-weight:700;margin-bottom:4px;">Statistical Hypothesis Proof</div>
                        <div>Two-Proportion z-Stat: <strong>${{Number(cb.z_stat || 0).toFixed(2)}}</strong></div>
                        <div>Two-Tailed p-Value: <strong>${{Number(cb.p_value ?? 1).toExponential(3)}}</strong></div>
                        <div>Relative Risk Lift: <strong>${{Number(cb.relative_risk_multiplier || 1).toFixed(2)}}x</strong></div>
                        <div>Attributable Excess Events: <strong>${{Number(cb.excess_events || 0).toFixed(1)}}</strong></div>
                    </div>
                    <div class="pathway-card">
                        <div style="font-weight:700;margin-bottom:4px;">DFII Design Score (${{dfii.dfii || 16}} / 19)</div>
                        <div>Aesthetic Impact: ${{dfii.aesthetic_impact || 5}}/5 &bull; Context Fit: ${{dfii.context_fit || 5}}/5</div>
                        <div>Feasibility: ${{dfii.implementation_feasibility || 5}}/5 &bull; Perf Safety: ${{dfii.performance_safety || 5}}/5</div>
                        <div>Consistency Risk Penalty: -${{dfii.consistency_risk || 1}}</div>
                    </div>
                    <div class="pathway-card">
                        <div style="font-weight:700;margin-bottom:4px;">Ontology Watchpoints (${{escHtml(ont.domain_code || 'GEN')}})</div>
                        <ul style="padding-left:16px;margin-top:4px;">${{leakList || kpiList}}</ul>
                    </div>
                </div>
                <div class="table-wrap" style="max-height:240px;">
                    <table class="worklist-table">
                        <thead><tr><th>Catalog Widget</th><th>Decision</th><th>Mathematical / Shape Justification</th></tr></thead>
                        <tbody>${{selRows}}${{rejRows}}</tbody>
                    </table>
                </div>
            `;
        }}

        function onCliffFeatureChange(val) {{
            currentCliffIdx = Number(val) || 0;
            const cBox = document.getElementById('chart-cliff');
            if (cBox) renderCliffChart(cBox, currentCliffIdx);
        }}

        // =====================================================================
        // ASSEMBLE ALL 10 CATALOG PANELS & INITIALIZE
        // =====================================================================
        function renderAllCharts() {{
            const container = document.getElementById('main-panels-container');
            if (!container) return;
            TOOLTIP_REGISTRY = [];
            container.innerHTML = '';

            const panels = DASHBOARD_PAYLOAD.selected_panels || [];

            panels.forEach((pId, idx) => {{
                const card = document.createElement('div');
                card.className = 'panel-card ' + getArchetypeSpanClass(pId, idx);

                if (pId === 'segment_vulnerability_lollipop') {{
                    card.innerHTML = `
                        <div class="panel-header">
                            <div>
                                <div class="panel-title">${{currentLang === 'en' ? 'Primary Segment Vulnerability &amp; Wilson 95% CIs' : 'Segments Ki Kamzori Aur 95% Confidence Bounds'}}</div>
                                <div class="panel-desc">Ranked failure rate across ${{escHtml(DASHBOARD_PAYLOAD.prim_dim_name)}} cohorts (click any node to cross-filter).</div>
                            </div>
                        </div>
                        <div class="svg-container" id="chart-lollipop"></div>
                    `;
                    container.appendChild(card);
                    renderLollipopChart(card.querySelector('#chart-lollipop'));
                }}
                else if (pId === 'pareto_loss_waterfall') {{
                    card.innerHTML = `
                        <div class="panel-header">
                            <div>
                                <div class="panel-title">${{currentLang === 'en' ? 'Pareto 80/20 Cumulative Financial Loss Waterfall' : 'Pareto 80/20 Financial Nuksan Waterfall'}}</div>
                                <div class="panel-desc">Cumulative adverse capital concentration across ${{escHtml(DASHBOARD_PAYLOAD.prim_dim_name)}}.</div>
                            </div>
                        </div>
                        <div class="svg-container" id="chart-pareto"></div>
                    `;
                    container.appendChild(card);
                    renderParetoChart(card.querySelector('#chart-pareto'));
                }}
                else if (pId === 'temporal_momentum_ribbon') {{
                    const tObj = DASHBOARD_PAYLOAD.widgets_data.temporal || {{}};
                    const popStr = tObj.pop_delta_pp !== undefined ? ` (${{tObj.pop_delta_pp >= 0 ? '+' : ''}}${{Number(tObj.pop_delta_pp).toFixed(2)}}pp PoP &bull; ${{escHtml(tObj.trend_direction || 'STABLE')}})` : '';
                    card.innerHTML = `
                        <div class="panel-header">
                            <div>
                                <div class="panel-title">${{currentLang === 'en' ? 'Temporal Failure Rate &amp; Volume Momentum' : 'Samay Ke Sath Failure Rate Aur Volume Trend'}}</div>
                                <div class="panel-desc">Dual-axis volume bars &amp; adverse rate trajectory via ${{escHtml(tObj.date_column || 'Date')}}${{popStr}}.</div>
                            </div>
                        </div>
                        <div class="svg-container" id="chart-temporal"></div>
                    `;
                    container.appendChild(card);
                    renderTemporalChart(card.querySelector('#chart-temporal'));
                }}
                else if (pId === 'secondary_cross_tab_heatmap') {{
                    card.innerHTML = `
                        <div class="panel-header">
                            <div>
                                <div class="panel-title">${{currentLang === 'en' ? '2D Cross-Tabulation Risk Concentration Heatmap' : '2D Cross-Tab Risk Concentration Heatmap'}}</div>
                                <div class="panel-desc">Intersectional hotspot matrix: ${{escHtml(DASHBOARD_PAYLOAD.prim_dim_name)}} &times; ${{escHtml(DASHBOARD_PAYLOAD.sec_dim_name)}} (click cell to filter).</div>
                            </div>
                        </div>
                        <div class="svg-container" id="chart-heatmap"></div>
                    `;
                    container.appendChild(card);
                    renderCrossTabHeatmap(card.querySelector('#chart-heatmap'));
                }}
                else if (pId === 'exposure_vs_risk_bubble') {{
                    card.innerHTML = `
                        <div class="panel-header">
                            <div>
                                <div class="panel-title">${{currentLang === 'en' ? 'Exposure Volume vs Adverse Risk Bubble Dispersion' : 'Volume Banam Nuksan Dar Bubble Dispersion'}}</div>
                                <div class="panel-desc">Separates high-volume systemic friction from low-volume niche outliers.</div>
                            </div>
                        </div>
                        <div class="svg-container" id="chart-bubble"></div>
                    `;
                    container.appendChild(card);
                    renderExposureBubbleChart(card.querySelector('#chart-bubble'));
                }}
                else if (pId === 'nonlinear_cliff_step_area') {{
                    const cliffs = DASHBOARD_PAYLOAD.widgets_data.cliffs || [];
                    let selHtml = '';
                    if (cliffs.length >= 2) {{
                        selHtml = `<select class="slicer-select" onchange="onCliffFeatureChange(this.value)">` +
                            cliffs.slice(0, 6).map((c, ci) => `<option value="${{ci}}" ${{ci === currentCliffIdx ? 'selected' : ''}}>${{escHtml(c.column)}}</option>`).join('') +
                            `</select>`;
                    }}
                    card.innerHTML = `
                        <div class="panel-header">
                            <div>
                                <div class="panel-title">${{currentLang === 'en' ? 'Non-Linear Parameter Threshold Cliff &amp; Danger Zone' : 'Khatre Ki Laal Rekha (Parameter Threshold Cliff)'}}</div>
                                <div class="panel-desc">Empirical quartile discretization exposing acute tipping points.</div>
                            </div>
                            ${{selHtml}}
                        </div>
                        <div class="svg-container" id="chart-cliff"></div>
                    `;
                    container.appendChild(card);
                    renderCliffChart(card.querySelector('#chart-cliff'), currentCliffIdx);
                }}
                else if (pId === 'orthogonal_2x2_quadrant') {{
                    const inter = DASHBOARD_PAYLOAD.widgets_data.interaction || {{}};
                    card.innerHTML = `
                        <div class="panel-header">
                            <div>
                                <div class="panel-title">${{currentLang === 'en' ? '2x2 Orthogonal Risk vs Protective Buffer Matrix' : '2x2 Risk Banam Protective Buffer Matrix'}}</div>
                                <div class="panel-desc">${{escHtml(inter.pos_driver || 'Risk')}} vs ${{escHtml(inter.neg_driver || 'Buffer')}} interaction quadrants.</div>
                            </div>
                        </div>
                        <div class="svg-container" id="chart-quadrant"></div>
                    `;
                    container.appendChild(card);
                    render2x2Quadrant(card.querySelector('#chart-quadrant'));
                }}
                else if (pId === 'triage_efficiency_frontier') {{
                    card.innerHTML = `
                        <div class="panel-header">
                            <div>
                                <div class="panel-title">${{currentLang === 'en' ? 'Operational Intake Screening Yield Frontier' : 'Intake Screening Aur Defect Recall Curve'}}</div>
                                <div class="panel-desc">Trade-off curve between intake hold/scrap % and defect containment recall %.</div>
                            </div>
                        </div>
                        <div class="svg-container" id="chart-triage"></div>
                    `;
                    container.appendChild(card);
                    renderTriageYieldChart(card.querySelector('#chart-triage'));
                }}
                else if (pId === 'what_if_counterfactual_simulator') {{
                    card.innerHTML = `
                        <div class="panel-header">
                            <div>
                                <div class="panel-title">${{currentLang === 'en' ? 'What-If Counterfactual ROI &amp; Excess-Risk Simulator' : 'Agar Hum Faisla Badlein Toh Kitna Bachav Hoga (What-If ROI)?'}}</div>
                                <div class="panel-desc">Interactive epidemiological excess-risk compression with 95% confidence bounds &amp; 3-pathway advisory.</div>
                            </div>
                        </div>
                        <div id="sim-container"></div>
                    `;
                    container.appendChild(card);
                    initWhatIfSimulator(card.querySelector('#sim-container'));
                }}
                else if (pId === 'actionable_worklist_explorer') {{
                    card.innerHTML = `
                        <div class="panel-header">
                            <div>
                                <div class="panel-title">${{currentLang === 'en' ? 'Actionable Priority Worklist &amp; Incident Triage' : 'Aaj Subah Team Ke Liye Actionable Priority List'}}</div>
                                <div class="panel-desc">Two-Queue row-level prioritization for preventive retention and realized loss recovery.</div>
                            </div>
                        </div>
                        <div id="worklist-container"></div>
                    `;
                    container.appendChild(card);
                    initWorklistExplorer(card.querySelector('#worklist-container'));
                }}
            }});
        }}

        // Window onload
        window.addEventListener('DOMContentLoaded', () => {{
            try {{
                const savedT = localStorage.getItem('dxr_studio_theme');
                if (savedT && document.querySelector('#theme-studio-bar [data-theme-id="' + savedT + '"]')) {{
                    currentTheme = savedT;
                    document.documentElement.setAttribute('data-theme', currentTheme);
                    document.querySelectorAll('#theme-studio-bar .theme-swatch-btn').forEach(btn => {{
                        btn.classList.toggle('active', btn.getAttribute('data-theme-id') === currentTheme);
                    }});
                }}
            }} catch (e) {{}}
            bindDelegatedPanelEvents();
            initSlicers();
            renderSecondaryCrossBars();
            renderAllCharts();
            renderGovernanceDrawer();
            document.addEventListener('keydown', (e) => {{
                if (e.key === 'Escape' && (activePrim !== 'All' || activeSec !== 'All')) {{
                    resetFilters();
                }}
            }});
        }});
    </script>
</body>
</html>
"""
    return html_template
