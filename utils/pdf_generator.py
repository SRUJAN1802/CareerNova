import io
import os
import re
import unicodedata

from pathlib import Path
from datetime import datetime
from xml.sax.saxutils import escape

import reportlab

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


# ==========================================
# PDF CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[1]

REGULAR_FONT = "PrepNPlaceRegular"

BOLD_FONT = "PrepNPlaceBold"

PRIMARY_COLOR = colors.HexColor("#1E3A5F")

TEXT_COLOR = colors.HexColor("#1F2937")

SECONDARY_COLOR = colors.HexColor("#64748B")


# ==========================================
# REGISTER FONTS
# ==========================================

def register_fonts():

    registered = pdfmetrics.getRegisteredFontNames()

    if (
        REGULAR_FONT in registered
        and BOLD_FONT in registered
    ):

        return

    windows_fonts = (
        Path(os.getenv("WINDIR", r"C:\Windows"))
        / "Fonts"
    )

    reportlab_fonts = (
        Path(reportlab.__file__).resolve().parent
        / "fonts"
    )

    candidates = []

    custom_regular = os.getenv(
        "PREPNPLACE_PDF_FONT"
    )

    custom_bold = os.getenv(
        "PREPNPLACE_PDF_BOLD_FONT"
    )

    if custom_regular:

        candidates.append((
            Path(custom_regular),
            Path(custom_bold or custom_regular)
        ))

    candidates.extend([

        (
            BASE_DIR / "fonts" / "NotoSans-Regular.ttf",
            BASE_DIR / "fonts" / "NotoSans-Bold.ttf"
        ),

        (
            BASE_DIR / "fonts" / "DejaVuSans.ttf",
            BASE_DIR / "fonts" / "DejaVuSans-Bold.ttf"
        ),

        (
            windows_fonts / "arial.ttf",
            windows_fonts / "arialbd.ttf"
        ),

        (
            Path(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            ),
            Path(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            )
        ),

        (
            reportlab_fonts / "Vera.ttf",
            reportlab_fonts / "VeraBd.ttf"
        )
    ])

    for regular_path, bold_path in candidates:

        if not regular_path.is_file():

            continue

        if not bold_path.is_file():

            bold_path = regular_path

        try:

            pdfmetrics.registerFont(
                TTFont(
                    REGULAR_FONT,
                    str(regular_path)
                )
            )

            pdfmetrics.registerFont(
                TTFont(
                    BOLD_FONT,
                    str(bold_path)
                )
            )

            return

        except Exception:

            continue

    raise RuntimeError(
        "No suitable TrueType font was found. "
        "Add a supported font to the project fonts directory."
    )


# ==========================================
# CLEAN TEXT
# ==========================================

def clean_text(value):

    if value is None:

        return ""

    text = str(value)

    text = text.replace(
        "\r\n", "\n"
    ).replace(
        "\r", "\n"
    ).replace(
        "\t", "    "
    )

    return "".join(
        character
        for character in text
        if character in "\n\t"
        or unicodedata.category(character) != "Cc"
    )


# ==========================================
# HANDLE UNSUPPORTED FONT CHARACTERS
# ==========================================

def supported_text(
    value,
    font_name=REGULAR_FONT,
    strict=False
):

    text = clean_text(value)

    font = pdfmetrics.getFont(font_name)

    glyphs = getattr(
        font.face,
        "charToGlyph",
        None
    )

    if glyphs is None:

        return text

    unsupported = {
        character
        for character in text
        if not character.isspace()
        and unicodedata.category(character) != "Cf"
        and not glyphs.get(ord(character))
    }

    if not unsupported:

        return text

    if strict:

        codepoints = ", ".join(
            f"U+{ord(character):04X}"
            for character in sorted(unsupported)[:10]
        )

        raise ValueError(
            "The selected PDF font cannot render "
            f"these characters: {codepoints}. "
            "Use a font that supports your resume's language."
        )

    # For reports, visibly identify unsupported
    # characters instead of silently removing them.

    return "".join(
        f"[U+{ord(character):04X}]"
        if character in unsupported
        else character

        for character in text
    )


# ==========================================
# PARAGRAPH CREATION
# ==========================================

def create_paragraph(
    value,
    style,
    strict=False
):

    text = supported_text(
        value,
        font_name=style.fontName,
        strict=strict
    )

    # Escape user or AI content before passing it
    # to ReportLab's paragraph parser.

    text = escape(text)

    text = text.replace(
        "\n", "<br/>"
    )

    return Paragraph(
        text or " ",
        style
    )


# ==========================================
# PDF STYLES
# ==========================================

def get_pdf_styles():

    register_fonts()

    return {

        "title": ParagraphStyle(

            name="DocumentTitle",

            fontName=BOLD_FONT,

            fontSize=22,

            leading=28,

            textColor=PRIMARY_COLOR,

            spaceAfter=12,

            keepWithNext=True
        ),

        "subtitle": ParagraphStyle(

            name="DocumentSubtitle",

            fontName=REGULAR_FONT,

            fontSize=10,

            leading=14,

            textColor=SECONDARY_COLOR,

            spaceAfter=10
        ),

        "heading": ParagraphStyle(

            name="SectionHeading",

            fontName=BOLD_FONT,

            fontSize=15,

            leading=19,

            textColor=PRIMARY_COLOR,

            spaceBefore=15,

            spaceAfter=8,

            keepWithNext=True
        ),

        "subheading": ParagraphStyle(

            name="SubsectionHeading",

            fontName=BOLD_FONT,

            fontSize=11,

            leading=15,

            textColor=TEXT_COLOR,

            spaceBefore=8,

            spaceAfter=4,

            keepWithNext=True
        ),

        "body": ParagraphStyle(

            name="BodyText",

            fontName=REGULAR_FONT,

            fontSize=10,

            leading=15,

            textColor=TEXT_COLOR,

            spaceAfter=6,

            splitLongWords=True
        ),

        "bullet": ParagraphStyle(

            name="BulletText",

            fontName=REGULAR_FONT,

            fontSize=10,

            leading=14,

            leftIndent=12,

            textColor=TEXT_COLOR,

            spaceAfter=4
        ),

        "resume_name": ParagraphStyle(

            name="ResumeName",

            fontName=BOLD_FONT,

            fontSize=19,

            leading=24,

            textColor=colors.black,

            spaceAfter=6,

            keepWithNext=True
        ),

        "resume_heading": ParagraphStyle(

            name="ResumeHeading",

            fontName=BOLD_FONT,

            fontSize=12,

            leading=16,

            textColor=colors.black,

            spaceBefore=10,

            spaceAfter=5,

            keepWithNext=True
        ),

        "resume_body": ParagraphStyle(

            name="ResumeBody",

            fontName=REGULAR_FONT,

            fontSize=10.5,

            leading=14,

            textColor=colors.black,

            spaceAfter=3,

            splitLongWords=True
        ),

        "resume_bullet": ParagraphStyle(

            name="ResumeBullet",

            fontName=REGULAR_FONT,

            fontSize=10.5,

            leading=14,

            leftIndent=10,

            textColor=colors.black,

            spaceAfter=3
        )
    }


# ==========================================
# IDENTIFY RESUME HEADINGS DYNAMICALLY
# ==========================================

def classify_resume_line(line):

    line = line.strip()

    if not line:

        return "space", ""

    # Markdown headings.

    heading_match = re.match(
        r"^#{1,6}\s+(.+)$",
        line
    )

    if heading_match:

        return "heading", heading_match.group(1)

    # Bold-only Markdown headings.

    if (
        line.startswith("**")
        and line.endswith("**")
        and len(line) <= 85
    ):

        return "heading", line[2:-2].strip()

    # Existing list markers.

    bullet_match = re.match(
        r"^(?:[-*•▪◦]\s+)(.+)$",
        line
    )

    if bullet_match:

        return "bullet", "- " + bullet_match.group(1)

    # Short uppercase headings.

    letters = [
        character
        for character in line
        if character.isalpha()
    ]

    if (
        2 <= len(letters)
        and len(line) <= 65
        and line.isupper()
    ):

        return "heading", line

    # Short lines ending with a colon.

    if (
        len(line) <= 65
        and line.endswith(":")
    ):

        return "heading", line

    return "body", line


# ==========================================
# GENERATE SINGLE-COLUMN RESUME PDF
# ==========================================

def build_resume_pdf(resume_text):

    if not isinstance(resume_text, str):

        raise ValueError(
            "Resume content must be text."
        )

    if not resume_text.strip():

        raise ValueError(
            "Resume content cannot be empty."
        )

    styles = get_pdf_styles()

    buffer = io.BytesIO()

    document = SimpleDocTemplate(

        buffer,

        pagesize=A4,

        rightMargin=42,

        leftMargin=42,

        topMargin=36,

        bottomMargin=36,

        title="Resume",

        author=""
    )

    story = []

    first_content_line = True

    for raw_line in clean_text(
        resume_text
    ).splitlines():

        line_type, content = classify_resume_line(
            raw_line
        )

        if line_type == "space":

            story.append(Spacer(1, 5))

            continue

        if first_content_line:

            style = styles["resume_name"]

            first_content_line = False

        elif line_type == "heading":

            style = styles["resume_heading"]

        elif line_type == "bullet":

            style = styles["resume_bullet"]

        else:

            style = styles["resume_body"]

        story.append(
            create_paragraph(
                content,
                style,
                strict=True
            )
        )

    document.build(story)

    pdf_bytes = buffer.getvalue()

    buffer.close()

    return pdf_bytes


# ==========================================
# REPORT LABEL FORMATTING
# ==========================================

def format_label(key):

    return str(key).replace(
        "_", " "
    ).strip().title()


def format_value(value):

    if isinstance(value, bool):

        return "Yes" if value else "No"

    if value is None:

        return "Not available"

    if isinstance(value, float):

        return f"{value:.2f}".rstrip(
            "0"
        ).rstrip(".")

    return str(value)


# ==========================================
# INTERNAL METADATA FIELDS
# ==========================================

def is_internal_field(key):

    return (

        key in {

            "id",
            "resume_id",
            "context_hash",
            "source_hash",
            "roadmap_id",
            "session_id",
            "task_id",
            "topic_id"
        }

        or str(key).endswith("_json")

        or str(key).endswith("_hash")
    )


# ==========================================
# REPORT BUILDER
# ==========================================

class ReportBuilder:

    def __init__(
        self,
        title,
        subtitle=""
    ):

        self.styles = get_pdf_styles()

        self.story = []

        self.title = title

        self.subtitle = subtitle

        self.story.append(
            create_paragraph(
                title,
                self.styles["title"]
            )
        )

        if subtitle:

            self.story.append(
                create_paragraph(
                    subtitle,
                    self.styles["subtitle"]
                )
            )

        generated_at = datetime.now().astimezone().strftime(
            "%d %B %Y, %I:%M %p %Z"
        )

        self.story.append(
            create_paragraph(
                f"Generated: {generated_at}",
                self.styles["subtitle"]
            )
        )

        self.story.append(
            create_paragraph(
                "Report generated from saved PrepNPlace data. "
                "Resume quality and job compatibility are "
                "custom evaluation measures, not employer ATS scores. "
                "Study completion does not establish skill mastery.",
                self.styles["body"]
            )
        )

    def add_heading(self, text):

        self.story.append(
            create_paragraph(
                text,
                self.styles["heading"]
            )
        )

    def add_subheading(self, text):

        self.story.append(
            create_paragraph(
                text,
                self.styles["subheading"]
            )
        )

    def add_text(self, text):

        self.story.append(
            create_paragraph(
                text,
                self.styles["body"]
            )
        )

    def add_bullet(self, text):

        self.story.append(
            create_paragraph(
                "- " + format_value(text),
                self.styles["bullet"]
            )
        )

    def add_data(
        self,
        data,
        depth=0
    ):

        if depth > 20:

            self.add_text(
                "Additional deeply nested data omitted. "
                "Refer to the JSON report."
            )

            return

        if isinstance(data, dict):

            for key, value in data.items():

                if is_internal_field(key):

                    continue

                label = format_label(key)

                if isinstance(value, dict):

                    if value:

                        self.add_subheading(label)

                        self.add_data(
                            value,
                            depth + 1
                        )

                elif isinstance(value, list):

                    if value:

                        self.add_subheading(label)

                        self.add_data(
                            value,
                            depth + 1
                        )

                elif value is not None and value != "":

                    self.add_text(
                        f"{label}: {format_value(value)}"
                    )

        elif isinstance(data, list):

            for index, item in enumerate(
                data,
                start=1
            ):

                if isinstance(item, dict):

                    title_key = None

                    for key in [
                        "topic",
                        "section_name",
                        "job_role",
                        "project_title",
                        "title",
                        "name",
                        "requirement"
                    ]:

                        candidate = item.get(key)

                        if (
                            isinstance(candidate, str)
                            and candidate.strip()
                            and len(candidate) <= 150
                        ):

                            title_key = key

                            break

                    if title_key:

                        self.add_subheading(
                            item[title_key]
                        )

                        remaining = {
                            key: value
                            for key, value in item.items()
                            if key != title_key
                        }

                    else:

                        self.add_subheading(
                            f"Item {index}"
                        )

                        remaining = item

                    self.add_data(
                        remaining,
                        depth + 1
                    )

                elif isinstance(item, list):

                    self.add_data(
                        item,
                        depth + 1
                    )

                else:

                    self.add_bullet(item)

        else:

            self.add_text(
                format_value(data)
            )

    def add_section(
        self,
        heading,
        data
    ):

        if data is None:

            return

        if isinstance(
            data, (list, dict, str)
        ) and not data:

            return

        self.add_heading(heading)

        self.add_data(data)

        self.story.append(
            Spacer(1, 5)
        )

    def footer(
        self,
        canvas,
        document
    ):

        canvas.saveState()

        page_width, _ = A4

        canvas.setStrokeColor(
            colors.HexColor("#CBD5E1")
        )

        canvas.line(
            42,
            38,
            page_width - 42,
            38
        )

        canvas.setFont(
            REGULAR_FONT,
            8
        )

        canvas.setFillColor(
            SECONDARY_COLOR
        )

        canvas.drawString(
            42,
            24,
            "PrepNPlace | Placement Preparation"
        )

        canvas.drawRightString(
            page_width - 42,
            24,
            f"Page {document.page}"
        )

        canvas.restoreState()

    def build(self):

        buffer = io.BytesIO()

        document = SimpleDocTemplate(

            buffer,

            pagesize=A4,

            rightMargin=42,

            leftMargin=42,

            topMargin=45,

            bottomMargin=55,

            title=supported_text(
                self.title
            ),

            author="PrepNPlace"
        )

        document.build(
            self.story,
            onFirstPage=self.footer,
            onLaterPages=self.footer
        )

        pdf_bytes = buffer.getvalue()

        buffer.close()

        return pdf_bytes


# ==========================================
# GENERATE STRUCTURED REPORT PDF
# ==========================================

def build_report_pdf(
    title,
    sections,
    subtitle=""
):

    report = ReportBuilder(
        title=title,
        subtitle=subtitle
    )

    for heading, data in sections:

        report.add_section(
            heading,
            data
        )

    return report.build()