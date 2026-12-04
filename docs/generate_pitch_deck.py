"""
Generates the official SpectoV National Hackathon 2026 (02SNH-AI-02)
10-slide widescreen presentation deck for NeuroRoute.

Output: docs/NeuroRoute_SNH_AI_02_Pitch_Deck.pptx
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# ── Palette (Dark Corporate AI Control Plane) ─────────────────────────────────
BG_DARK     = RGBColor(10, 14, 26)      # #0A0E1A
CARD_BG     = RGBColor(17, 24, 39)      # #111827
CARD_BORDER = RGBColor(38, 49, 71)      # #263147
BRAND_BLUE  = RGBColor(79, 110, 247)    # #4F6EF7
EMERALD     = RGBColor(34, 197, 94)     # #22C55E
AMBER       = RGBColor(245, 158, 11)    # #F59E0B
ORANGE      = RGBColor(249, 115, 22)    # #F97316
RED         = RGBColor(239, 68, 68)     # #EF4444
SKY         = RGBColor(56, 189, 248)    # #38BDF8
TEXT_WHITE  = RGBColor(243, 244, 246)   # #F3F4F6
TEXT_MUTED  = RGBColor(156, 163, 175)   # #9CA3AF

FONT_MAIN = "Calibri"
FONT_MONO = "Consolas"


def new_deck() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def add_blank_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = BG_DARK
    return slide


def add_header(slide, kicker: str, title: str, slide_num: int):
    # Top accent line
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.06))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BRAND_BLUE
    bar.line.fill.background()

    # Kicker
    tb_k = slide.shapes.add_textbox(Inches(0.65), Inches(0.28), Inches(10.0), Inches(0.32))
    tf_k = tb_k.text_frame
    tf_k.margin_left = tf_k.margin_top = 0
    p_k = tf_k.paragraphs[0]
    p_k.text = kicker.upper()
    p_k.font.name = FONT_MONO
    p_k.font.size = Pt(11)
    p_k.font.bold = True
    p_k.font.color.rgb = BRAND_BLUE

    # Title
    tb_t = slide.shapes.add_textbox(Inches(0.65), Inches(0.56), Inches(11.6), Inches(0.55))
    tf_t = tb_t.text_frame
    tf_t.margin_left = tf_t.margin_top = 0
    p_t = tf_t.paragraphs[0]
    p_t.text = title
    p_t.font.name = FONT_MAIN
    p_t.font.size = Pt(28)
    p_t.font.bold = True
    p_t.font.color.rgb = TEXT_WHITE

    # Footer
    tb_f = slide.shapes.add_textbox(Inches(0.65), Inches(7.08), Inches(9.0), Inches(0.28))
    p_f = tb_f.text_frame.paragraphs[0]
    p_f.text = "NeuroRoute  |  02SNH-AI-02  |  SpectoV National Hackathon 2026"
    p_f.font.name = FONT_MONO
    p_f.font.size = Pt(10)
    p_f.font.color.rgb = TEXT_MUTED

    tb_n = slide.shapes.add_textbox(Inches(11.8), Inches(7.08), Inches(0.9), Inches(0.28))
    p_n = tb_n.text_frame.paragraphs[0]
    p_n.alignment = PP_ALIGN.RIGHT
    p_n.text = f"{slide_num} / 10"
    p_n.font.name = FONT_MONO
    p_n.font.size = Pt(10)
    p_n.font.color.rgb = TEXT_MUTED


def add_card(slide, left, top, width, height, border_color=CARD_BORDER, fill_color=CARD_BG):
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = fill_color
    card.line.color.rgb = border_color
    card.line.width = Pt(1.25)
    return card


def add_bullets(slide, left, top, width, height, title: str, items: list[str], accent=BRAND_BLUE, title_size=16, body_size=13):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = Inches(0.05)

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = FONT_MAIN
    p0.font.size = Pt(title_size)
    p0.font.bold = True
    p0.font.color.rgb = accent
    p0.space_after = Pt(8)

    for item in items:
        p = tf.add_paragraph()
        p.text = f"▸  {item}"
        p.font.name = FONT_MAIN
        p.font.size = Pt(body_size)
        p.font.color.rgb = TEXT_WHITE
        p.space_after = Pt(6)


def add_kpi_box(slide, left, top, width, height, label: str, value: str, sub: str, accent=EMERALD):
    add_card(slide, left, top, width, height, border_color=accent)
    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.14), Inches(width - 0.36), Inches(height - 0.25))
    tf = tb.text_frame
    tf.word_wrap = True

    p1 = tf.paragraphs[0]
    p1.text = label.upper()
    p1.font.name = FONT_MONO
    p1.font.size = Pt(10)
    p1.font.color.rgb = TEXT_MUTED

    p2 = tf.add_paragraph()
    p2.text = value
    p2.font.name = FONT_MONO
    p2.font.size = Pt(28)
    p2.font.bold = True
    p2.font.color.rgb = accent
    p2.space_before = Pt(2)
    p2.space_after = Pt(2)

    p3 = tf.add_paragraph()
    p3.text = sub
    p3.font.name = FONT_MAIN
    p3.font.size = Pt(11)
    p3.font.color.rgb = TEXT_MUTED


def build_deck(output_path: Path):
    prs = new_deck()

    # ── SLIDE 1: TITLE SLIDE ──────────────────────────────────────────────────
    s1 = add_blank_slide(prs)
    accent_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.18), Inches(7.5))
    accent_bar.fill.solid()
    accent_bar.fill.fore_color.rgb = BRAND_BLUE
    accent_bar.line.fill.background()

    # Badge
    badge = add_card(s1, 0.9, 1.35, 4.3, 0.44, border_color=BRAND_BLUE)
    tf_b = badge.text_frame
    p_b = tf_b.paragraphs[0]
    p_b.alignment = PP_ALIGN.CENTER
    p_b.text = "SPECTOV NATIONAL HACKATHON 2026 · 02SNH-AI-02"
    p_b.font.name = FONT_MONO
    p_b.font.size = Pt(10.5)
    p_b.font.bold = True
    p_b.font.color.rgb = SKY

    tb_title = s1.shapes.add_textbox(Inches(0.9), Inches(2.05), Inches(11.5), Inches(1.4))
    tf_title = tb_title.text_frame
    tf_title.word_wrap = True
    pt = tf_title.paragraphs[0]
    pt.text = "NeuroRoute"
    pt.font.name = FONT_MAIN
    pt.font.size = Pt(58)
    pt.font.bold = True
    pt.font.color.rgb = TEXT_WHITE

    ps = tf_title.add_paragraph()
    ps.text = "Self-Optimizing AI Inference Architecture & Enterprise Control Plane"
    ps.font.name = FONT_MAIN
    ps.font.size = Pt(24)
    ps.font.color.rgb = BRAND_BLUE
    ps.space_before = Pt(6)

    tb_tag = s1.shapes.add_textbox(Inches(0.9), Inches(3.85), Inches(10.8), Inches(0.9))
    tf_tag = tb_tag.text_frame
    tf_tag.word_wrap = True
    ptag = tf_tag.paragraphs[0]
    ptag.text = (
        "Dynamically scores every prompt's complexity and composes a budget-aware DAG of models, "
        "retrieval, tools, multimodal handlers, and verification—cutting cost by 83.1% and latency by 64.0%."
    )
    ptag.font.name = FONT_MAIN
    ptag.font.size = Pt(16)
    ptag.font.color.rgb = TEXT_MUTED

    # Bottom info cards
    add_kpi_box(s1, 0.9, 5.2, 3.6, 1.4, "Presenter", "Prince Kumar", "BNMIT · Track 1: Artificial Intelligence", SKY)
    add_kpi_box(s1, 4.8, 5.2, 3.6, 1.4, "Benchmark Savings", "83.1% Cost", "64.0% lower latency vs Fixed GPT-4o", EMERALD)
    add_kpi_box(s1, 8.7, 5.2, 3.7, 1.4, "Source Repository", "GitHub", "Prince-creator-developer/NeuroRoute", BRAND_BLUE)

    # ── SLIDE 2: PROBLEM STATEMENT ────────────────────────────────────────────
    s2 = add_blank_slide(prs)
    add_header(s2, "01 · Problem Statement", "Why Static AI Inference Pipelines Break at Scale", 2)

    add_card(s2, 0.65, 1.35, 12.0, 1.25, border_color=RED)
    tb_prob = s2.shapes.add_textbox(Inches(0.9), Inches(1.48), Inches(11.5), Inches(1.0))
    tf_prob = tb_prob.text_frame
    tf_prob.word_wrap = True
    pp = tf_prob.paragraphs[0]
    pp.text = "Static Pipeline Trap:   Input  →  Single Frontier Model (e.g., GPT-4o)  →  Output"
    pp.font.name = FONT_MONO
    pp.font.size = Pt(16)
    pp.font.bold = True
    pp.font.color.rgb = RED
    pp2 = tf_prob.add_paragraph()
    pp2.text = "Every query pays the same compute, latency, and dollar penalty regardless of difficulty or risk."
    pp2.font.name = FONT_MAIN
    pp2.font.size = Pt(14)
    pp2.font.color.rgb = TEXT_WHITE
    pp2.space_before = Pt(6)

    add_card(s2, 0.65, 2.85, 3.8, 3.85, border_color=AMBER)
    add_bullets(s2, 0.85, 3.05, 3.4, 3.5, "1. Over-Provisioning Simple Tasks", [
        "Trivial queries ('2 + 2', FAQs) consume expensive frontier models (~$0.0085/req).",
        "1,850 ms+ latency hurts real-time UX.",
        "Massive GPU & API budget waste at enterprise scale."
    ], accent=AMBER)

    add_card(s2, 4.75, 2.85, 3.8, 3.85, border_color=ORANGE)
    add_bullets(s2, 4.95, 3.05, 3.4, 3.5, "2. Under-Serving Complex Queries", [
        "Hard queries need fresh web data, deterministic math, or private RAG docs.",
        "Single-pass LLMs hallucinate calculations & current facts.",
        "No multimodal (image/audio) signal routing."
    ], accent=ORANGE)

    add_card(s2, 8.85, 2.85, 3.8, 3.85, border_color=RED)
    add_bullets(s2, 9.05, 3.05, 3.4, 3.5, "3. Zero Risk & Confidence Governance", [
        "High-stakes legal, HIPAA, and financial queries run without verification.",
        "No confidence check or automatic escalation when output is uncertain.",
        "No per-query budget caps or audit trail."
    ], accent=RED)

    # ── SLIDE 3: PROPOSED SOLUTION ────────────────────────────────────────────
    s3 = add_blank_slide(prs)
    add_header(s3, "02 · Proposed Solution", "NeuroRoute: Dynamic 6-Stage Inference Pipeline", 3)

    stages = [
        ("1. Input", "Text + optional Image / Audio + Budget & Policy", SKY),
        ("2. Complexity", "Semantic, Domain Risk, Ambiguity + Tool Signals", BRAND_BLUE),
        ("3. DAG Router", "Budget-aware NetworkX graph across 4 tiers", AMBER),
        ("4. Parallel Exec", "Concurrent tools via asyncio.gather + Gantt", EMERALD),
        ("5. Confidence", "Hedge ratio + length + verifier verdict audit", ORANGE),
        ("6. Escalate / Stop", "Auto-escalate if < 0.55; else early terminate", RED),
    ]
    x = 0.65
    for idx, (st_title, st_desc, col) in enumerate(stages):
        add_card(s3, x, 1.45, 1.85, 2.05, border_color=col)
        tb = s3.shapes.add_textbox(Inches(x + 0.1), Inches(1.6), Inches(1.65), Inches(1.75))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = st_title
        p1.font.name = FONT_MAIN
        p1.font.size = Pt(14)
        p1.font.bold = True
        p1.font.color.rgb = col
        p2 = tf.add_paragraph()
        p2.text = st_desc
        p2.font.name = FONT_MAIN
        p2.font.size = Pt(11.5)
        p2.font.color.rgb = TEXT_WHITE
        p2.space_before = Pt(8)
        if idx < len(stages) - 1:
            arr = s3.shapes.add_textbox(Inches(x + 1.85), Inches(2.2), Inches(0.18), Inches(0.4))
            pa = arr.text_frame.paragraphs[0]
            pa.text = "→"
            pa.font.size = Pt(16)
            pa.font.bold = True
            pa.font.color.rgb = TEXT_MUTED
        x += 2.03

    add_card(s3, 0.65, 3.85, 5.85, 2.9, border_color=BRAND_BLUE)
    add_bullets(s3, 0.85, 4.02, 5.45, 2.6, "Enterprise Policy Modes", [
        "Balanced SLA (default): Optimal cost-quality routing across all 4 tiers.",
        "Cost Saver (-0.08 offset): Maximizes small/local execution & trims optional search.",
        "High Assurance (+0.12 offset): Enforces independent Verifier on HARD & CRITICAL."
    ], accent=BRAND_BLUE)

    add_card(s3, 6.8, 3.85, 5.85, 2.9, border_color=EMERALD)
    add_bullets(s3, 7.0, 4.02, 5.45, 2.6, "Challenge Alignment (SNH-AI-02)", [
        "10 computational components (3+ LLM tiers, RAG, Search, Calc, Vision, Audio, Verifier).",
        "Real-time per-query cost, token, and latency tracking vs. Fixed GPT-4o.",
        "Automatic confidence escalation & early termination within budget caps."
    ], accent=EMERALD)

    # ── SLIDE 4: ARCHITECTURE & ROUTING TIERS ─────────────────────────────────
    s4 = add_blank_slide(prs)
    add_header(s4, "03 · Dynamic Routing Matrix", "Complexity Tiers, Thresholds & SLA Pipelines", 4)

    table_shape = s4.shapes.add_table(5, 5, Inches(0.65), Inches(1.4), Inches(12.0), Inches(3.25))
    tbl = table_shape.table
    col_widths = [Inches(1.55), Inches(1.55), Inches(4.5), Inches(2.2), Inches(2.2)]
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = w

    headers = ["Tier", "Score Range", "Dynamic DAG Pipeline", "Target Latency", "Est. Cost / Query"]
    rows = [
        ("EASY",     "< 0.28",      "Optional Calculator → Small LLM (Llama 3.2 1B / GPT-4o-mini)", "~150 – 180 ms",  "$0.0000 – $0.0002"),
        ("MODERATE", "0.28 – 0.52", "RAG / Calc / Search (Parallel) → Medium LLM (GPT-3.5-turbo)", "~650 – 950 ms",  "$0.0010"),
        ("HARD",     "0.52 – 0.74", "Web Search + Tools (Parallel) → Large LLM (GPT-4o)",          "~1,800 ms",      "$0.0055"),
        ("CRITICAL", ">= 0.74",     "RAG + Search → GPT-4o → Verifier → Aggregator",               "~2,370 ms",      "$0.0070"),
    ]
    tier_cols = {"EASY": EMERALD, "MODERATE": AMBER, "HARD": ORANGE, "CRITICAL": RED}

    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = BRAND_BLUE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = FONT_MONO
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = TEXT_WHITE

    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_MONO if c_idx in (0, 1, 3, 4) else FONT_MAIN
            p.font.size = Pt(11.5)
            p.font.bold = (c_idx == 0)
            p.font.color.rgb = tier_cols[val] if c_idx == 0 else TEXT_WHITE

    add_card(s4, 0.65, 4.95, 12.0, 1.8, border_color=CARD_BORDER)
    add_bullets(s4, 0.85, 5.1, 11.6, 1.55, "How ComplexityEstimator Scores Every Input (~1–25 ms pre-inference)", [
        "Semantic Complexity (45%): MiniLM-L6-v2 embedding norm (or lexical diversity fallback) + hard-task signal verbs.",
        "Domain Sensitivity (35%): High-stakes keyword risk detection (HIPAA, GDPR, legal, fraud, medical, financial).",
        "Ambiguity (20%) + Modality Boost: Short/pronoun-heavy prompts, image (+0.18), audio (+0.15) & dynamic tool flags."
    ], accent=SKY)

    # ── SLIDE 5: PARALLEL DAG & ESCALATION ────────────────────────────────────
    s5 = add_blank_slide(prs)
    add_header(s5, "04 · Execution & Verification", "Parallel DAG Generations, Budget Caps & Auto-Escalation", 5)

    add_card(s5, 0.65, 1.4, 5.8, 5.3, border_color=EMERALD)
    add_bullets(s5, 0.85, 1.6, 5.4, 4.9, "Parallel DAG Execution (NetworkX + asyncio)", [
        "Independent steps in Layer 0 (e.g. RAG + Web Search + Calculator + Vision) execute concurrently via nx.topological_generations().",
        "Eliminates sequential tool bottlenecks; cuts critical-path latency by up to 45% on multi-tool queries.",
        "Every step logs exact layer index, start_offset_ms, latency_ms, tokens, and USD cost for the live Gantt Waterfall UI.",
        "Deterministic math (AST safe evaluator) handles arithmetic, powers (^), and percentages (15% of 24000) with zero hallucination."
    ], accent=EMERALD)

    add_card(s5, 6.85, 1.4, 5.8, 5.3, border_color=AMBER)
    add_bullets(s5, 7.05, 1.6, 5.4, 4.9, "Confidence Scoring & Automatic Escalation", [
        "ConfidenceScorer evaluates hedge-word density, query-to-answer completeness, self-reported confidence, and verifier verdict.",
        "An explicit UNVERIFIED audit verdict caps confidence <= 0.45 and forces escalation.",
        "Escalation Loop: If confidence < 0.55 and remaining budget >= $0.001, NeuroRoute promotes EASY → MODERATE → HARD → CRITICAL.",
        "Budget Guardrail: Tight max_budget_usd automatically caps tier selection before execution, preventing cost overruns."
    ], accent=AMBER)

    # ── SLIDE 6: MULTIMODAL & SERVERLESS RESILIENCE ───────────────────────────
    s6 = add_blank_slide(prs)
    add_header(s6, "05 · Resilience & Deployment", "Multi-Provider Fallback & Vercel Serverless Architecture", 6)

    add_card(s6, 0.65, 1.4, 5.8, 2.55, border_color=SKY)
    add_bullets(s6, 0.85, 1.55, 5.4, 2.25, "Multimodal Routing (Vision & Audio)", [
        "Image attachments route through Vision LLM (GPT-4o-mini) in Layer 0 to extract visual facts.",
        "Audio clips route through Whisper-1 transcription with base64 validation and error isolation."
    ], accent=SKY)

    add_card(s6, 0.65, 4.15, 5.8, 2.55, border_color=BRAND_BLUE)
    add_bullets(s6, 0.85, 4.3, 5.4, 2.25, "4-Layer LLM Resilience Chain", [
        "1. Local Ollama (Llama 3.2 1B, $0 cost) verified via /api/tags.",
        "2. OpenAI API (GPT-4o-mini / GPT-3.5-turbo / GPT-4o).",
        "3. Google Gemini 2.0 Flash REST fallback on quota/rate-limit.",
        "4. Grounded local tool/RAG synthesis (never crashes with raw 429)."
    ], accent=BRAND_BLUE)

    add_card(s6, 6.85, 1.4, 5.8, 5.3, border_color=EMERALD)
    add_bullets(s6, 7.05, 1.6, 5.4, 4.9, "Vercel Multi-Service Cloud Architecture", [
        "Single-repo Vercel Services (vercel.json): Vite React SPA (/) + FastAPI Serverless Backend (/api/*).",
        "Reduced Python Lambda bundle from 5.7 GB to < 50 MB by decoupling heavy torch/FAISS extras into requirements-dev.txt.",
        "Pure-Python TF-IDF Cosine Retriever automatically replaces FAISS on read-only serverless filesystems with zero disk writes.",
        "Supports live corporate document indexing (/api/corpus) in memory on Vercel and on disk locally."
    ], accent=EMERALD)

    # ── SLIDE 7: BENCHMARK RESULTS (WITH NATIVE CHART) ────────────────────────
    s7 = add_blank_slide(prs)
    add_header(s7, "06 · Measured Performance", "Benchmark Results: NeuroRoute vs. Fixed GPT-4o Baseline", 7)

    # Left: Native Bar Chart from real /api/benchmark/simulate output
    add_card(s7, 0.65, 1.4, 7.55, 5.3, border_color=CARD_BORDER)
    chart_data = CategoryChartData()
    chart_data.categories = [
        "Q1 Easy Math",
        "Q2 Factual",
        "Q3 Simple",
        "Q4 RAG+Search",
        "Q5 % Calc",
        "Q6 Tech Compare",
        "Q7 GDPR",
        "Q8 HIPAA Critical",
    ]
    chart_data.add_series("NeuroRoute (ms)", (180, 150, 150, 950, 180, 150, 1200, 2370))
    chart_data.add_series("Fixed GPT-4o (ms)", (1850, 1850, 1850, 1850, 1850, 1850, 1850, 1850))

    chart_frame = s7.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.85), Inches(1.6), Inches(7.15), Inches(4.9), chart_data
    )
    chart = chart_frame.chart
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.TOP
    chart.legend.font.size = Pt(11)
    chart.legend.font.color.rgb = TEXT_WHITE
    chart.has_title = True
    chart.chart_title.text_frame.text = "Latency Comparison Across 8 Workloads (ms)"
    chart.chart_title.text_frame.paragraphs[0].font.size = Pt(13)
    chart.chart_title.text_frame.paragraphs[0].font.color.rgb = TEXT_WHITE

    plot = chart.plots[0]
    plot.series[0].format.fill.solid()
    plot.series[0].format.fill.fore_color.rgb = BRAND_BLUE
    plot.series[1].format.fill.solid()
    plot.series[1].format.fill.fore_color.rgb = RGBColor(75, 85, 99)

    cat_ax = chart.category_axis
    cat_ax.tick_labels.font.size = Pt(9)
    cat_ax.tick_labels.font.color.rgb = TEXT_MUTED
    val_ax = chart.value_axis
    val_ax.tick_labels.font.size = Pt(9)
    val_ax.tick_labels.font.color.rgb = TEXT_MUTED

    # Right: KPI Summary + Key Takeaways
    add_kpi_box(s7, 8.45, 1.4, 4.2, 1.55, "Cost Reduction", "83.1%", "Avg $0.0014 vs $0.0085 Fixed GPT-4o", EMERALD)
    add_kpi_box(s7, 8.45, 3.15, 4.2, 1.55, "Latency Reduction", "64.0%", "Avg 666 ms vs 1,850 ms Fixed GPT-4o", SKY)

    add_card(s7, 8.45, 4.9, 4.2, 1.8, border_color=AMBER)
    add_bullets(s7, 8.62, 5.02, 3.85, 1.6, "Why It Wins", [
        "Easy queries finish in 150–180 ms (10x faster).",
        "Critical compliance queries invest extra compute (2,370 ms) for RAG + Search + Verifier.",
    ], accent=AMBER, title_size=14, body_size=11.5)

    # ── SLIDE 8: ENTERPRISE CONTROL-PLANE PORTAL ──────────────────────────────
    s8 = add_blank_slide(prs)
    add_header(s8, "07 · Corporate Portal Experience", "4-View Interactive Control Plane & Extra Visualizers", 8)

    views = [
        ("1. Inference Studio", BRAND_BLUE, [
            "Policy selector (Balanced / Cost Saver / High Assurance).",
            "Budget slider + Auto-Escalate toggle + Image & Audio upload.",
            "Topological ReactFlow DAG Visualizer & Layer Waterfall (Gantt)."
        ]),
        ("2. ROI & Analytics", EMERALD, [
            "Cumulative Spend Area Chart (NeuroRoute vs Fixed GPT-4o).",
            "Routing Tier Mix Donut Chart & End-to-End Latency Trend.",
            "Interactive Monthly Enterprise ROI Estimator (50K–5M queries)."
        ]),
        ("3. Evaluator Benchmark", SKY, [
            "One-click 8-workload evaluation across all 3 policy modes.",
            "Side-by-side latency bar chart vs Fixed GPT-4o baseline.",
            "Per-query pipeline trace, tier badge, latency & cost table."
        ]),
        ("4. Governance & Corpus", AMBER, [
            "Live Routing Policy & SLA threshold matrix (/api/policy).",
            "Dynamic RAG Knowledge Base manager (/api/corpus).",
            "Tier-filtered Audit Log with Request IDs & CSV export."
        ]),
    ]
    coords = [(0.65, 1.4), (6.85, 1.4), (0.65, 4.15), (6.85, 4.15)]
    for (v_title, col, v_items), (lx, ty) in zip(views, coords):
        add_card(s8, lx, ty, 5.8, 2.5, border_color=col)
        add_bullets(s8, lx + 0.2, ty + 0.18, 5.4, 2.15, v_title, v_items, accent=col, title_size=16, body_size=12.5)

    # ── SLIDE 9: TECH STACK & VERIFICATION ────────────────────────────────────
    s9 = add_blank_slide(prs)
    add_header(s9, "08 · Engineering & Quality", "Verified Tech Stack & 10-Case Regression Suite", 9)

    add_card(s9, 0.65, 1.4, 5.8, 5.3, border_color=BRAND_BLUE)
    add_bullets(s9, 0.85, 1.6, 5.4, 4.9, "Production Technology Stack", [
        "API & Orchestration: Python 3.11, FastAPI, Uvicorn, Pydantic, NetworkX.",
        "LLM Ecosystem: OpenAI (GPT-4o, GPT-4o-mini, GPT-3.5, Whisper), Gemini 2.0 Flash, Ollama (Llama 3.2 1B).",
        "Retrieval & Tools: FAISS + Pure-Python TF-IDF Cosine RAG, DuckDuckGo Search, Safe AST Calculator.",
        "Frontend Portal: React 18, Vite, Tailwind CSS, ReactFlow, Recharts, TanStack React Query.",
        "Observability & Cloud: Prometheus Metrics (/api/metrics/prometheus) & Vercel Multi-Service."
    ], accent=BRAND_BLUE, body_size=12.5)

    add_card(s9, 6.85, 1.4, 5.8, 5.3, border_color=EMERALD)
    add_bullets(s9, 7.05, 1.6, 5.4, 4.9, "Evaluator Regression Verification (10/10 Passed)", [
        "10/10 Pytest cases passed in BOTH local ML mode and VERCEL=1 serverless mode (4.91s).",
        "Tested adversarial inputs: empty/whitespace rejection (422), division by zero, exponent DoS, invalid audio base64.",
        "Verified automatic escalation loop (EASY → MODERATE) & strict budget exhaustion stop.",
        "Verified parallel Layer-0 concurrency + UNVERIFIED audit forced escalation.",
        "Verified Vite production build (dist/ bundled cleanly)."
    ], accent=EMERALD, body_size=12.5)

    # ── SLIDE 10: BUSINESS IMPACT & CLOSING ───────────────────────────────────
    s10 = add_blank_slide(prs)
    add_header(s10, "09 · Impact & Roadmap", "Enterprise ROI & Future Evolution", 10)

    add_kpi_box(s10, 0.65, 1.45, 3.75, 1.65, "At 500K Queries / Mo", "$3,350 / mo", "Saved vs Fixed GPT-4o ($4,250 → $900)", EMERALD)
    add_kpi_box(s10, 4.78, 1.45, 3.75, 1.65, "Annual Enterprise ROI", "$40,200 / yr", "83.1% compute optimization on mixed traffic", SKY)
    add_kpi_box(s10, 8.92, 1.45, 3.75, 1.65, "Audit & Compliance", "100% Traced", "Request IDs, verifier verdicts & CSV export", AMBER)

    add_card(s10, 0.65, 3.4, 5.8, 3.25, border_color=BRAND_BLUE)
    add_bullets(s10, 0.85, 3.58, 5.4, 2.9, "Future Roadmap", [
        "Semantic Response Cache (Redis + Vector) for sub-20 ms repeat queries.",
        "Reinforcement-learned router weights trained on live user feedback.",
        "Multi-tenant RBAC, OpenTelemetry traces, and SOC2 webhook alerts."
    ], accent=BRAND_BLUE)

    add_card(s10, 6.85, 3.4, 5.8, 3.25, border_color=EMERALD)
    add_bullets(s10, 7.05, 3.58, 5.4, 2.9, "Thank You — Questions & Live Demo", [
        "Project: NeuroRoute (02SNH-AI-02)",
        "Author: Prince Kumar · BNMIT",
        "GitHub: https://github.com/Prince-creator-developer/NeuroRoute",
        "Live Portal: Inference Studio · ROI Analytics · Benchmark · Governance"
    ], accent=EMERALD)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    print(f"Saved presentation to {output_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    out = Path(__file__).parent / "NeuroRoute_SNH_AI_02_Pitch_Deck.pptx"
    build_deck(out)
