"""
EduSynth AI - Simple & High-Impact Project Presentation Generator
Creates a 12-slide clean, visually engaging, and EASY-TO-EXPLAIN presentation.
Focuses on clarity, punchy bullet points, intuitive diagrams, and zero clutter.
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

# ==========================================
# MODERN COLOR PALETTE (Clean Dark Slate & Vibrant Accents)
# ==========================================
BG_COLOR = RGBColor(11, 17, 32)        # #0B1120 Deep Navy Slate
CARD_BG = RGBColor(26, 36, 53)         # #1A2435 Clean Card Slate
CARD_BORDER = RGBColor(45, 59, 82)     # #2D3B52 Subtle border
CARD_HOVER = RGBColor(18, 25, 40)

TEXT_WHITE = RGBColor(255, 255, 255)
TEXT_LIGHT = RGBColor(226, 232, 240)   # Slate 200
TEXT_MUTED = RGBColor(148, 163, 184)   # Slate 400

CYAN = RGBColor(56, 189, 248)          # #38BDF8 Primary Sky Blue
EMERALD = RGBColor(52, 211, 153)       # #34D399 Success Green
AMBER = RGBColor(251, 191, 36)         # #FBBF24 Warning / Energy
INDIGO = RGBColor(129, 140, 248)       # #818CF8 Tech Purple/Blue
ROSE = RGBColor(251, 113, 133)         # #FB7185 Danger / Problem

FONT_HEADING = "Segoe UI"
FONT_BODY = "Segoe UI"

def set_slide_background(slide):
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = BG_COLOR

def add_header(slide, tag_text, title_text, subtitle_text, slide_num=None):
    """Clean, readable slide header with ample breathing room."""
    # Top subtle colored accent line
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(0.4), Inches(11.733), Inches(0.04))
    line.fill.solid()
    line.fill.fore_color.rgb = CYAN
    line.line.fill.background()

    # Tag Badge
    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.55), Inches(3.2), Inches(0.32))
    badge.fill.solid()
    badge.fill.fore_color.rgb = RGBColor(12, 74, 110)
    badge.line.color.rgb = CYAN
    badge.line.width = Pt(1)
    tf = badge.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Pt(8)
    tf.margin_right = Pt(8)
    p = tf.paragraphs[0]
    p.text = tag_text.upper()
    p.font.name = FONT_HEADING
    p.font.size = Pt(10)
    p.font.bold = True
    p.font.color.rgb = CYAN

    # Title & Subtitle Box
    title_box = slide.shapes.add_textbox(Inches(0.75), Inches(0.9), Inches(11.0), Inches(0.9))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    tf_t.margin_top = Pt(0)
    tf_t.margin_left = Pt(4)

    p_title = tf_t.paragraphs[0]
    p_title.text = title_text
    p_title.font.name = FONT_HEADING
    p_title.font.size = Pt(24)
    p_title.font.bold = True
    p_title.font.color.rgb = TEXT_WHITE

    p_sub = tf_t.add_paragraph()
    p_sub.text = subtitle_text
    p_sub.font.name = FONT_BODY
    p_sub.font.size = Pt(13)
    p_sub.font.color.rgb = TEXT_MUTED
    p_sub.space_before = Pt(3)

    # Footer
    if slide_num:
        footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(7.05), Inches(11.733), Inches(0.35))
        tf_f = footer_box.text_frame
        tf_f.margin_top = Pt(0)
        p_f = tf_f.paragraphs[0]
        p_f.text = f"EduSynth AI • B.Tech Project Presentation                                                                                                    Slide {slide_num} of 12"
        p_f.font.name = FONT_BODY
        p_f.font.size = Pt(9.5)
        p_f.font.color.rgb = TEXT_MUTED

def add_simple_card(slide, left, top, width, height, icon, title, bullets, accent_color=CYAN):
    """A visually clean, easy-to-read card with large readable text."""
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = CARD_BG
    card.line.color.rgb = CARD_BORDER
    card.line.width = Pt(1.2)

    # Top accent highlight bar
    bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, Inches(0.06))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent_color
    bar.line.fill.background()

    tf = card.text_frame
    tf.word_wrap = True
    tf.margin_top = Pt(14)
    tf.margin_left = Pt(16)
    tf.margin_right = Pt(16)
    tf.margin_bottom = Pt(12)

    # Title with icon
    p_t = tf.paragraphs[0]
    p_t.text = f"{icon}  {title}"
    p_t.font.name = FONT_HEADING
    p_t.font.size = Pt(15)
    p_t.font.bold = True
    p_t.font.color.rgb = accent_color
    p_t.space_after = Pt(8)

    # Bullets (simple 1-line or 2-line points)
    for b_title, b_desc in bullets:
        p = tf.add_paragraph()
        p.space_before = Pt(5)
        p.font.name = FONT_BODY
        p.font.size = Pt(11)

        r_dot = p.add_run()
        r_dot.text = "• "
        r_dot.font.bold = True
        r_dot.font.color.rgb = accent_color

        if b_title:
            r_bold = p.add_run()
            r_bold.text = f"{b_title}: "
            r_bold.font.bold = True
            r_bold.font.color.rgb = TEXT_WHITE

        r_text = p.add_run()
        r_text.text = b_desc
        r_text.font.color.rgb = TEXT_LIGHT

def add_kpi_stat(slide, left, top, width, height, big_num, label, desc="", color=CYAN):
    """Large readable KPI statistic box."""
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = CARD_BG
    card.line.color.rgb = color
    card.line.width = Pt(1.5)

    tf = card.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Pt(10)
    tf.margin_right = Pt(10)

    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.text = big_num
    p1.font.name = FONT_HEADING
    p1.font.size = Pt(28)
    p1.font.bold = True
    p1.font.color.rgb = color

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.text = label
    p2.font.name = FONT_HEADING
    p2.font.size = Pt(12)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_WHITE
    p2.space_before = Pt(2)

    if desc:
        p3 = tf.add_paragraph()
        p3.alignment = PP_ALIGN.CENTER
        p3.text = desc
        p3.font.name = FONT_BODY
        p3.font.size = Pt(9.5)
        p3.font.color.rgb = TEXT_MUTED
        p3.space_before = Pt(2)

# ==========================================
# 12 SIMPLIFIED SLIDE DEFINITIONS
# ==========================================

def slide_1(prs):
    """Slide 1: Title (Hero) - Clear, professional, proud."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)

    # Top border line
    top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(0.6), Inches(11.733), Inches(0.06))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = CYAN
    top_bar.line.fill.background()

    # Institute Tag
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.85), Inches(7.6), Inches(0.38))
    tag.fill.solid()
    tag.fill.fore_color.rgb = RGBColor(15, 23, 42)
    tag.line.color.rgb = CARD_BORDER
    tf_tag = tag.text_frame
    tf_tag.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf_tag.margin_left = Pt(12)
    p = tf_tag.paragraphs[0]
    p.text = "RAJIV GANDHI UNIVERSITY OF KNOWLEDGE TECHNOLOGIES (RGUKT) • RK VALLEY"
    p.font.name = FONT_HEADING
    p.font.size = Pt(10)
    p.font.bold = True
    p.font.color.rgb = CYAN

    # Main Project Title Box
    title_box = slide.shapes.add_textbox(Inches(0.75), Inches(1.4), Inches(11.8), Inches(1.8))
    tf = title_box.text_frame
    tf.word_wrap = True

    p1 = tf.paragraphs[0]
    p1.text = "EDUSYNTH AI"
    p1.font.name = FONT_HEADING
    p1.font.size = Pt(46)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_WHITE

    p2 = tf.add_paragraph()
    p2.text = "Transform Any PDF into an Interactive E-Learning Course with AI"
    p2.font.name = FONT_HEADING
    p2.font.size = Pt(21)
    p2.font.bold = True
    p2.font.color.rgb = CYAN
    p2.space_before = Pt(4)

    p3 = tf.add_paragraph()
    p3.text = "A Major Project submitted in partial fulfillment of the degree of B.Tech in Computer Science & Engineering (AY 2026 to 2027)"
    p3.font.name = FONT_BODY
    p3.font.size = Pt(12)
    p3.font.color.rgb = TEXT_MUTED
    p3.space_before = Pt(6)

    # 4 Quick Value Pills
    pills = [
        ("📄 Read Any PDF", CYAN),
        ("🤖 AI Course Blueprint", EMERALD),
        ("💬 Grounded AI Tutor", INDIGO),
        ("⏱️ Study Habits & Quizzes", AMBER)
    ]
    pill_w = Inches(2.78)
    for i, (txt, col) in enumerate(pills):
        px = Inches(0.8 + i * 2.98)
        pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px, Inches(3.45), pill_w, Inches(0.45))
        pill.fill.solid()
        pill.fill.fore_color.rgb = CARD_BG
        pill.line.color.rgb = col
        pill.line.width = Pt(1)
        tf_p = pill.text_frame
        tf_p.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf_p.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = txt
        p.font.name = FONT_HEADING
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = col

    # Team & Guide Cards
    card_l = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(4.2), Inches(5.7), Inches(2.5))
    card_l.fill.solid()
    card_l.fill.fore_color.rgb = CARD_BG
    card_l.line.color.rgb = CARD_BORDER
    tf_l = card_l.text_frame
    tf_l.margin_left = Pt(16)
    tf_l.margin_top = Pt(14)

    p = tf_l.paragraphs[0]
    p.text = "PRESENTED BY (STUDENTS)"
    p.font.name = FONT_HEADING
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = CYAN

    p_s1 = tf_l.add_paragraph()
    p_s1.text = "• GIRIPOGU MAHESH (ID: R210915)"
    p_s1.font.name = FONT_BODY
    p_s1.font.size = Pt(12)
    p_s1.font.bold = True
    p_s1.font.color.rgb = TEXT_WHITE
    p_s1.space_before = Pt(6)

    p_s2 = tf_l.add_paragraph()
    p_s2.text = "• MANGALI NANDA VARDHAN (ID: R211088)"
    p_s2.font.name = FONT_BODY
    p_s2.font.size = Pt(12)
    p_s2.font.bold = True
    p_s2.font.color.rgb = TEXT_WHITE
    p_s2.space_before = Pt(4)

    p_dept = tf_l.add_paragraph()
    p_dept.text = "Department of Computer Science and Engineering, RGUKT RK Valley"
    p_dept.font.name = FONT_BODY
    p_dept.font.size = Pt(10)
    p_dept.font.color.rgb = TEXT_MUTED
    p_dept.space_before = Pt(8)

    # Guide Card
    card_r = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), Inches(4.2), Inches(5.7), Inches(2.5))
    card_r.fill.solid()
    card_r.fill.fore_color.rgb = CARD_BG
    card_r.line.color.rgb = CARD_BORDER
    tf_r = card_r.text_frame
    tf_r.margin_left = Pt(16)
    tf_r.margin_top = Pt(14)

    p = tf_r.paragraphs[0]
    p.text = "UNDER THE GUIDANCE OF"
    p.font.name = FONT_HEADING
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = EMERALD

    p_g = tf_r.add_paragraph()
    p_g.text = "• MR. B. LINGAMURTHY, MSIT"
    p_g.font.name = FONT_BODY
    p_g.font.size = Pt(12)
    p_g.font.bold = True
    p_g.font.color.rgb = TEXT_WHITE
    p_g.space_before = Pt(6)

    p_pos = tf_r.add_paragraph()
    p_pos.text = "Assistant Professor, Department of CSE"
    p_pos.font.name = FONT_BODY
    p_pos.font.size = Pt(10.5)
    p_pos.font.color.rgb = TEXT_LIGHT
    p_pos.space_before = Pt(2)

    p_hod = tf_r.add_paragraph()
    p_hod.text = "Head of Department: Dr. P. Ravi Kumar, Ph.D.  •  AY: 2026 to 2027"
    p_hod.font.name = FONT_BODY
    p_hod.font.size = Pt(10.5)
    p_hod.font.color.rgb = TEXT_MUTED
    p_hod.space_before = Pt(4)

def slide_2(prs):
    """Slide 2: The Problem - 4 simple, relatable problems."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "The Problem", "Why Studying from PDFs is Hard & Inefficient",
               "Static PDF files were designed for printing 30 years ago, not for interactive digital learning.", 2)

    card_w = Inches(5.7)
    card_h = Inches(2.25)

    problems = [
        (Inches(0.8), Inches(1.95), "📖", "Dense & Passive Reading", ROSE, [
            ("No Structure", "100-page textbooks have no bite-sized lessons or difficulty levels."),
            ("Heavy Fatigue", "Students spend hours manually highlighting and summarizing notes.")
        ]),
        (Inches(6.8), Inches(1.95), "📷", "Scanned & Unreadable Pages", AMBER, [
            ("Locked Text", "Scanned pages, notes, and lecture slides cannot be copied or searched."),
            ("Normal Parsers Fail", "Traditional software returns blank text on image-based PDFs.")
        ]),
        (Inches(0.8), Inches(4.35), "❓", "No Built-In Self-Assessment", INDIGO, [
            ("No Active Testing", "Students finish reading a chapter but have no quizzes to test their recall."),
            ("Delayed Feedback", "Learners don't know which concepts they actually understood.")
        ]),
        (Inches(6.8), Inches(4.35), "🔀", "Fragmented Study Tools", CYAN, [
            ("Too Many Apps", "Switching across PDF readers, flashcard tools, chat apps, and timers."),
            ("Zero Consistency", "No tracking of how much time you actually studied or daily streaks.")
        ])
    ]

    for x, y, icon, title, col, bullets in problems:
        add_simple_card(slide, x, y, card_w, card_h, icon, title, bullets, col)

    # Bottom summary tag
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.7), Inches(11.7), Inches(0.32))
    tag.fill.solid()
    tag.fill.fore_color.rgb = RGBColor(6, 78, 59)
    tag.line.color.rgb = EMERALD
    tf = tag.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "🎯 Core Need: A single smart tool that automatically turns any PDF into a complete, interactive e-learning course."
    p.font.name = FONT_HEADING
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = TEXT_WHITE

def slide_3(prs):
    """Slide 3: Our Solution - What is EduSynth AI?"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "The Solution", "Introducing EduSynth AI",
               "An intelligent web platform that turns raw PDFs into structured interactive courses in seconds.", 3)

    card_w = Inches(3.68)
    card_h = Inches(4.5)

    pillars = [
        (Inches(0.8), "⚡", "1. Instant Course Creation", CYAN, [
            ("Upload Any PDF", "Simply drag & drop any book, research paper, or lecture notes."),
            ("Bite-Sized Lessons", "AI breaks dense text into 3 to 8 organized modules and short lessons."),
            ("Fast Generation", "Ready in just 15 to 30 seconds with complete summaries & takeaways.")
        ]),
        (Inches(4.8), "🧠", "2. Grounded AI Tutor", EMERALD, [
            ("Ask Any Doubt", "Chat with a virtual tutor anytime while reading your lesson."),
            ("Strictly Grounded", "Answers using ONLY facts from your uploaded book (no hallucinations)."),
            ("Easy Explanations", "Explains difficult terms using simple real-world analogies.")
        ]),
        (Inches(8.8), "📊", "3. Quizzes & Habit Tracking", AMBER, [
            ("Self-Test Quizzes", "Automatic Multiple-Choice, True/False, and Short-Answer quizzes."),
            ("Instant Explanations", "Explains why every answer is correct or incorrect."),
            ("Digital Wellbeing", "Automatically tracks study time and maintains daily study streaks.")
        ])
    ]

    for x, icon, title, col, bullets in pillars:
        add_simple_card(slide, x, Inches(1.95), card_w, card_h, icon, title, bullets, col)

    # Bottom ribbon
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.6), Inches(11.733), Inches(0.42))
    tag.fill.solid()
    tag.fill.fore_color.rgb = RGBColor(15, 23, 42)
    tag.line.color.rgb = CYAN
    tf = tag.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "💡 Result: Students save hours of manual note-taking and engage in active learning with immediate feedback."
    p.font.name = FONT_HEADING
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = CYAN

def slide_4(prs):
    """Slide 4: How It Works - 4 Simple Steps."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Workflow", "How It Works: 4 Simple Steps",
               "A seamless end-to-end user journey from raw document upload to interactive mastery.", 4)

    steps = [
        ("Step 1", "Upload PDF", "Drag and drop any textbook, notes, or paper. Shows a clean 3-step progress bar.", CYAN),
        ("Step 2", "Smart Extraction", "Extracts digital text cleanly. If pages are scanned, OCR automatically reads the images.", INDIGO),
        ("Step 3", "AI Course Synthesis", "AI structures content into modules, objectives, bite-sized lessons, and quizzes.", EMERALD),
        ("Step 4", "Learn & Test", "Read in a 3-pane viewer, take interactive quizzes, chat with AI, and track study time.", AMBER)
    ]

    card_w = Inches(2.78)
    card_h = Inches(4.5)

    for i, (stg, title, desc, col) in enumerate(steps):
        x = Inches(0.8 + i * 2.98)
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.95), card_w, card_h)
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = col
        card.line.width = Pt(1.5)

        # Step header box
        tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x + Inches(0.2), Inches(2.15), Inches(2.38), Inches(0.45))
        tag.fill.solid()
        tag.fill.fore_color.rgb = col
        tf_t = tag.text_frame
        tf_t.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_t = tf_t.paragraphs[0]
        p_t.alignment = PP_ALIGN.CENTER
        p_t.text = stg.upper()
        p_t.font.name = FONT_HEADING
        p_t.font.size = Pt(12)
        p_t.font.bold = True
        p_t.font.color.rgb = RGBColor(11, 17, 32)

        # Content
        tf = card.text_frame
        tf.word_wrap = True
        tf.margin_top = Pt(55)
        tf.margin_left = Pt(14)
        tf.margin_right = Pt(14)

        p = tf.paragraphs[0]
        p.text = title
        p.font.name = FONT_HEADING
        p.font.size = Pt(15)
        p.font.bold = True
        p.font.color.rgb = TEXT_WHITE
        p.space_after = Pt(12)

        p_d = tf.add_paragraph()
        p_d.text = desc
        p_d.font.name = FONT_BODY
        p_d.font.size = Pt(11.5)
        p_d.font.color.rgb = TEXT_LIGHT

    # Bottom info tag
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.6), Inches(11.733), Inches(0.4))
    tag.fill.solid()
    tag.fill.fore_color.rgb = RGBColor(15, 23, 42)
    tag.line.color.rgb = CARD_BORDER
    tf = tag.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "⚡ Asynchronous Processing: Students enter the course immediately while deeper search indexing completes in the background."
    p.font.name = FONT_BODY
    p.font.size = Pt(10)
    p.font.color.rgb = CYAN

def slide_5(prs):
    """Slide 5: System Architecture - 4 clear blocks."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "System Architecture", "High-Level Architecture (4 Core Components)",
               "A modern full-stack web application with a clean separation of responsibilities.", 5)

    blocks = [
        ("1. Frontend (User Interface)", "React 19 + TypeScript + Vite", CYAN, [
            ("Interactive Learning Hub", "Dashboard showing courses, study streak, and search bar."),
            ("Three-Pane Viewer", "Sidebar for chapters, center for lesson reading, right for AI Tutor."),
            ("Responsive Design", "Clean dark theme with adjustable text size (75%–135%).")
        ]),
        ("2. Backend (API Server)", "Python + FastAPI", INDIGO, [
            ("Fast REST Gateway", "Handles file upload, course generation, and chat endpoints."),
            ("Document Processing", "Coordinates PDF text extraction, OCR, and AI prompts."),
            ("Background Tasks", "Runs heavy vector math in the background without freezing the UI.")
        ]),
        ("3. AI Intelligence Layer", "Groq Cloud (Fast LPU Inference)", EMERALD, [
            ("Course Structuring", "Converts raw book text into organized modules and lessons."),
            ("Quiz Generator", "Creates multiple-choice, true/false, and short-answer questions."),
            ("Conversational Tutor", "Answers student doubts in natural conversational English.")
        ]),
        ("4. Database & Vector Store", "Supabase (PostgreSQL + pgvector)", AMBER, [
            ("Relational Data", "Safely stores courses, lessons, progress, and quiz scores."),
            ("Vector Search", "Stores text embeddings to find exact textbook passages instantly."),
            ("Cascading Deletes", "Deleting a course automatically cleans up all associated records.")
        ])
    ]

    card_w = Inches(5.7)
    card_h = Inches(2.25)
    coords = [
        (Inches(0.8), Inches(1.95)),
        (Inches(6.8), Inches(1.95)),
        (Inches(0.8), Inches(4.35)),
        (Inches(6.8), Inches(4.35))
    ]

    for (title, tech, col, bullets), (x, y) in zip(blocks, coords):
        tf = add_simple_card(slide, x, y, card_w, card_h, "⚙️", f"{title} ({tech})", bullets, col)

def slide_6(prs):
    """Slide 6: Smart PDF Processing & OCR."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Smart Ingestion", "Smart PDF Processing & OCR Engine",
               "Reliably extracts text from standard digital textbooks and scanned image pages.", 6)

    col_w = Inches(3.68)
    col_h = Inches(4.5)

    cards = [
        (Inches(0.8), "⚡", "1. Fast Digital Extraction", CYAN, [
            ("PyMuPDF Engine", "Extracts readable text at lightning speed with page layout fidelity."),
            ("Table of Contents", "Automatically reads document bookmarks & chapter outlines."),
            ("Chapter Ordering", "Feeds the original book structure into the AI for realistic course flow.")
        ]),
        (Inches(4.8), "🔍", "2. Automatic OCR Fallback", AMBER, [
            ("Scanned Page Detection", "Automatically detects when a page has little or no selectable text (<30 chars)."),
            ("RapidOCR ONNX", "Converts page images to clean text using local machine learning OCR."),
            ("100% Free & Local", "Runs on standard computer CPU without expensive cloud OCR subscriptions.")
        ]),
        (Inches(8.8), "🔒", "3. Smart Chunking & Privacy", EMERALD, [
            ("500-Character Chunks", "Splits long text into overlapping windows so no sentences get cut off."),
            ("Zero Disk Storage", "PDFs are processed directly in computer memory and never saved to disk."),
            ("Total Privacy", "Protects copyrighted books and private student study notes.")
        ])
    ]

    for x, icon, title, col, bullets in cards:
        add_simple_card(slide, x, Inches(1.95), col_w, col_h, icon, title, bullets, col)

    # Bottom pill
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.6), Inches(11.733), Inches(0.4))
    tag.fill.solid()
    tag.fill.fore_color.rgb = RGBColor(15, 23, 42)
    tag.line.color.rgb = CYAN
    tf = tag.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "🎯 Key Takeaway: Works on both clean modern PDFs and old scanned documents without manual preprocessing."
    p.font.name = FONT_HEADING
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = CYAN

def slide_7(prs):
    """Slide 7: AI Course Generator - How lessons and modules are built."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "AI Course Synthesis", "AI Course Generator: From Raw Text to Syllabus",
               "How generative AI builds structured, high-quality lessons without making errors.", 7)

    col_w = Inches(3.68)
    col_h = Inches(4.5)

    cards = [
        (Inches(0.8), "📐", "1. Course Blueprint Schema", CYAN, [
            ("Strict Data Model", "Uses Pydantic validation to guarantee every course has title, modules, and lessons."),
            ("Course Metadata", "Assigns estimated study time, difficulty level, and prerequisites."),
            ("3 to 8 Modules", "Creates progressive chapters with clear, measurable learning objectives.")
        ]),
        (Inches(4.8), "📚", "2. Rich Lesson Structure", EMERALD, [
            ("Core Explanation", "Clear, concise teaching text written in simple educational language."),
            ("Real-World Examples", "Relates abstract concepts to practical, understandable everyday scenarios."),
            ("Key Takeaways", "Bullet summaries at the end of every lesson for quick revision before exams.")
        ]),
        (Inches(8.8), "🔄", "3. Long Book Summarizer", AMBER, [
            ("Map-Reduce Strategy", "Handles 50+ page textbooks by summarizing 3-4 pages at a time."),
            ("No Token Crashes", "Avoids AI context limit errors on lengthy academic books."),
            ("Multi-Model Safety", "Switches between AI models automatically if one is busy or slow.")
        ])
    ]

    for x, icon, title, col, bullets in cards:
        add_simple_card(slide, x, Inches(1.95), col_w, col_h, icon, title, bullets, col)

    # Bottom pill
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.6), Inches(11.733), Inches(0.4))
    tag.fill.solid()
    tag.fill.fore_color.rgb = RGBColor(15, 23, 42)
    tag.line.color.rgb = CARD_BORDER
    tf = tag.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "💡 On-Demand Deep Study: Clicking a lesson expands concise summaries into comprehensive study guides on demand."
    p.font.name = FONT_BODY
    p.font.size = Pt(10)
    p.font.color.rgb = EMERALD

def slide_8(prs):
    """Slide 8: RAG AI Tutor - Asking questions with zero hallucination."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Grounded AI Tutor", "RAG-Grounded AI Tutor: Instant Doubts Resolution",
               "A 24/7 virtual study companion that answers questions strictly based on the uploaded document.", 8)

    half_w = Inches(5.7)
    half_h = Inches(4.5)

    # Left: What is RAG?
    tf_l = add_simple_card(slide, Inches(0.8), Inches(1.95), half_w, half_h, "🔍", "How RAG Works (Retrieval-Augmented Generation)", [
        ("No Hallucinations", "Generic AI models make up facts. Our tutor only answers using your book's actual text."),
        ("Semantic Vector Search", "Converts text passages into mathematical vectors using local FastEmbed on CPU."),
        ("Top-5 Excerpt Retrieval", "When you ask a question, it finds the 5 most relevant paragraphs from the PDF."),
        ("Zero Extra Cost", "Embeddings run locally on computer CPU — $0 recurring API bills.")
    ], CYAN)

    # Right: Tutor Experience
    tf_r = add_simple_card(slide, Inches(6.8), Inches(1.95), half_w, half_h, "💬", "Interactive Student Chat Experience", [
        ("Syllabus Aware", "Knows which chapter and lesson you are currently studying."),
        ("Chat Memory", "Remembers the last 10 messages so you can ask natural follow-up questions."),
        ("Quick Starter Chips", "One-click buttons like 'Summarize Key Terms', 'Quiz Me', or 'Explain with Analogy'."),
        ("Clean Markdown", "Renders code snippets, bullet points, and formulas cleanly.")
    ], EMERALD)

    # Bottom pill
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.6), Inches(11.733), Inches(0.4))
    tag.fill.solid()
    tag.fill.fore_color.rgb = RGBColor(15, 23, 42)
    tag.line.color.rgb = EMERALD
    tf = tag.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "🎯 Result: Students get trusted, book-accurate answers in seconds without searching Google or getting confused."
    p.font.name = FONT_HEADING
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = EMERALD

def slide_9(prs):
    """Slide 9: Interactive Quizzes & Assessment."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Self-Assessment", "Interactive Quizzes: Active Recall & Mastery",
               "Testing understanding immediately after every module to reinforce memory and exam readiness.", 9)

    col_w = Inches(3.68)
    col_h = Inches(4.5)

    cards = [
        (Inches(0.8), "📝", "1. Multi-Type Questions", CYAN, [
            ("Multiple Choice (MCQ)", "Classic 4-option questions testing conceptual clarity."),
            ("True or False", "Quick tests on critical definitions and common misconceptions."),
            ("Short Answer", "Type your own response; graded intelligently with forgiving phrasing.")
        ]),
        (Inches(4.8), "⚡", "2. Instant Explanation Feedback", EMERALD, [
            ("Immediate Rationale", "Shows green or red highlighting the moment you submit an answer."),
            ("Why It's Correct", "Explains the exact reasoning behind the right answer immediately."),
            ("Learn from Mistakes", "Students don't just see a score; they learn why they were wrong.")
        ]),
        (Inches(8.8), "📈", "3. Attempt History & Review", AMBER, [
            ("Historical Scores", "Saves all your attempts with percentage mastery tiers (e.g. 80%+ Outstanding)."),
            ("Full Review Modal", "Click any past quiz on the dashboard to review all questions and answers."),
            ("Identify Weak Spots", "Helps students know exactly which chapters need revision.")
        ])
    ]

    for x, icon, title, col, bullets in cards:
        add_simple_card(slide, x, Inches(1.95), col_w, col_h, icon, title, bullets, col)

    # Bottom pill
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.6), Inches(11.733), Inches(0.4))
    tag.fill.solid()
    tag.fill.fore_color.rgb = RGBColor(15, 23, 42)
    tag.line.color.rgb = CARD_BORDER
    tf = tag.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "💡 Proven Learning Science: Active recall through module quizzes increases long-term retention by up to 50%."
    p.font.name = FONT_BODY
    p.font.size = Pt(10)
    p.font.color.rgb = CYAN

def slide_10(prs):
    """Slide 10: Digital Wellbeing & Progress Tracking."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Digital Wellbeing", "Student Progress & Study Habit Analytics",
               "Building long-term study consistency through automatic time tracking and streak motivation.", 10)

    half_w = Inches(5.7)
    half_h = Inches(4.5)

    add_simple_card(slide, Inches(0.8), Inches(1.95), half_w, half_h, "⏱️", "Automatic Study Time Tracker", [
        ("30-Second Heartbeat", "Pings the server every 30 seconds while you are actively reading a lesson."),
        ("No Manual Clocks", "Students never have to start or stop a timer — time is tracked automatically."),
        ("7-Day Visual Bar Chart", "Interactive popup showing exactly how many minutes you studied each day."),
        ("Private Analytics", "Keeps time private on the student dashboard for personal motivation.")
    ], CYAN)

    add_simple_card(slide, Inches(6.8), Inches(1.95), half_w, half_h, "🔥", "Learning Streaks & Global Search", [
        ("Daily Study Streak", "Tracks consecutive days studied (e.g. '🔥 5 Day Streak!') to build daily habits."),
        ("Module Progress Bars", "Dynamic percentage bars update as you check off completed lessons."),
        ("Global Full-Text Search", "Search for any word across all your courses with highlighted sentence snippets."),
        ("1-Click Lesson Jump", "Clicking any search result opens that exact lesson instantly.")
    ], AMBER)

    # Bottom pill
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.6), Inches(11.733), Inches(0.4))
    tag.fill.solid()
    tag.fill.fore_color.rgb = RGBColor(15, 23, 42)
    tag.line.color.rgb = AMBER
    tf = tag.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "🎯 Wellbeing Goal: Encourages steady 30–45 minute daily study routines rather than stressful last-minute cramming."
    p.font.name = FONT_HEADING
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = AMBER

def slide_11(prs):
    """Slide 11: Results, Performance & Comparison."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Results & Validation", "Project Results & Performance Benchmarks",
               "Empirical verification across real academic documents and comparison against existing solutions.", 11)

    # 4 Big Stat Numbers
    stat_w = Inches(2.78)
    stat_h = Inches(1.4)
    kpis = [
        ("15–30 s", "Course Creation Time", "Complete multi-chapter course", CYAN),
        ("17 Courses", "Verified in Database", "Tested with real textbooks", EMERALD),
        ("100% Free", "Local OCR & Embeddings", "Runs on standard CPU", AMBER),
        ("9 Tables", "Clean Relational Schema", "Zero orphaned records", INDIGO)
    ]
    for i, (num, lbl, sub, col) in enumerate(kpis):
        x = Inches(0.8 + i * 2.98)
        add_kpi_stat(slide, x, Inches(1.95), stat_w, stat_h, num, lbl, sub, col)

    # Simple Comparison Cards (Instead of a complex table)
    card_w = Inches(3.68)
    card_h = Inches(2.9)

    add_simple_card(slide, Inches(0.8), Inches(3.6), card_w, card_h, "📄", "Traditional PDF Readers", [
        ("Static Display", "Only displays raw pages with no summaries."),
        ("No Quizzes", "Zero self-testing or practice questions."),
        ("No AI Tutor", "Students must search external sites for doubts.")
    ], ROSE)

    add_simple_card(slide, Inches(4.8), Inches(3.6), card_w, card_h, "🤖", "Generic AI Chatbots", [
        ("Unstructured Q&A", "Answers isolated questions; no organized course."),
        ("Hallucination Risk", "May invent facts outside the syllabus."),
        ("No Habit Tracking", "No streaks, no study timers, no progress bars.")
    ], AMBER)

    add_simple_card(slide, Inches(8.8), Inches(3.6), card_w, card_h, "✨", "EduSynth AI (Our Platform)", [
        ("Automated Course", "Full modules, lessons, summaries & quizzes."),
        ("Strict Grounding", "Answers locked to the uploaded textbook."),
        ("Integrated Analytics", "Progress bars, 30s heartbeats & 7-day chart.")
    ], EMERALD)

def slide_12(prs):
    """Slide 12: Conclusion & Future Scope."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_background(slide)
    add_header(slide, "Conclusion", "Conclusion & Future Scope",
               "Bridging the gap between static academic PDFs and interactive self-paced learning.", 12)

    half_w = Inches(5.7)
    half_h = Inches(3.65)

    add_simple_card(slide, Inches(0.8), Inches(1.95), half_w, half_h, "🎯", "What We Have Accomplished", [
        ("Working Full-Stack Platform", "Successfully built a complete system connecting PDF parsing, AI synthesis, and a modern web UI."),
        ("Zero-Cost Architecture", "Local OCR and local embeddings mean anyone can run this without expensive cloud AI bills."),
        ("Active Learning Impact", "Replaces passive textbook scrolling with active reading, instant quizzes, and habit tracking."),
        ("Reliable Engineering", "Handled large PDFs safely using Map-Reduce and defensive data validation.")
    ], EMERALD)

    add_simple_card(slide, Inches(6.8), Inches(1.95), half_w, half_h, "🚀", "Future Scope & Enhancements", [
        ("Mobile Application", "Develop React Native iOS/Android app for studying on the go."),
        ("Spaced Repetition Flashcards", "Automatically generate daily Anki-style review cards from lesson takeaways."),
        ("Diagram & Math Parsing", "Integrate vision models to render LaTeX formulas and scientific diagrams."),
        ("Export to Moodle / Canvas", "Allow teachers to export generated courses into university LMS platforms.")
    ], CYAN)

    # Thank you closing card
    banner = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.8), Inches(11.733), Inches(1.1))
    banner.fill.solid()
    banner.fill.fore_color.rgb = CARD_BG
    banner.line.color.rgb = CYAN
    banner.line.width = Pt(1.5)

    tf_b = banner.text_frame
    tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf_b.margin_left = Pt(16)

    p1 = tf_b.paragraphs[0]
    p1.text = "THANK YOU! QUESTIONS & DISCUSSION"
    p1.font.name = FONT_HEADING
    p1.font.size = Pt(15)
    p1.font.bold = True
    p1.font.color.rgb = CYAN

    p2 = tf_b.add_paragraph()
    p2.text = "Presenters: Giripogu Mahesh (R210915) & Mangali Nanda Vardhan (R211088)  •  Guide: Mr. B. Lingamurthy, MSIT"
    p2.font.name = FONT_BODY
    p2.font.size = Pt(11)
    p2.font.color.rgb = TEXT_WHITE
    p2.space_before = Pt(3)

    p3 = tf_b.add_paragraph()
    p3.text = "Department of Computer Science and Engineering  •  RGUKT RK Valley  •  AY 2026 to 2027"
    p3.font.name = FONT_BODY
    p3.font.size = Pt(9.5)
    p3.font.color.rgb = TEXT_MUTED

def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    print("Generating Simplified Slide Deck...")
    slide_1(prs)
    slide_2(prs)
    slide_3(prs)
    slide_4(prs)
    slide_5(prs)
    slide_6(prs)
    slide_7(prs)
    slide_8(prs)
    slide_9(prs)
    slide_10(prs)
    slide_11(prs)
    slide_12(prs)

    output = "EduSynth_AI_Presentation.pptx"
    prs.save(output)
    print(f"SUCCESS: Simplified 12-slide presentation saved to {output}")

if __name__ == "__main__":
    main()
