
from io import BytesIO
from xml.sax.saxutils import escape

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether,
    Flowable,
)


# --------------------------------------------------
# REPORT THEME
# --------------------------------------------------

NAVY = colors.HexColor("#172554")
BLUE = colors.HexColor("#2563EB")
LIGHT_BLUE = colors.HexColor("#EFF6FF")
LIGHT_GREY = colors.HexColor("#F1F5F9")
DARK_GREY = colors.HexColor("#334155")
GREEN = colors.HexColor("#15803D")
RED = colors.HexColor("#B91C1C")
WHITE = colors.white


def _create_styles():
    """Create consistent PDF typography styles."""

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=31,
        textColor=NAVY,
        alignment=TA_CENTER,
        spaceAfter=12,
    ))

    styles.add(ParagraphStyle(
        name="ReportSubtitle",
        parent=styles["Normal"],
        fontSize=11,
        leading=16,
        textColor=DARK_GREY,
        alignment=TA_CENTER,
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=NAVY,
        spaceBefore=8,
        spaceAfter=6,
    ))

    styles.add(ParagraphStyle(
        name="BodyTextCustom",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        textColor=DARK_GREY,
        spaceAfter=6,
    ))

    styles.add(ParagraphStyle(
        name="SmallTextCustom",
        parent=styles["BodyText"],
        fontSize=7.5,
        leading=10,
        textColor=DARK_GREY,
    ))

    styles.add(ParagraphStyle(
        name="KpiValue",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=NAVY,
        alignment=TA_CENTER,
    ))

    styles.add(ParagraphStyle(
        name="KpiLabel",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=DARK_GREY,
        alignment=TA_CENTER,
    ))

    styles.add(ParagraphStyle(
        name="NarrativeHeading",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=BLUE,
        spaceBefore=8,
        spaceAfter=4,
    ))

    return styles


# --------------------------------------------------
# GENERAL PDF HELPERS
# --------------------------------------------------

def _paragraph(text, style):
    """Create a safely escaped PDF paragraph."""

    return Paragraph(
        escape(str(text)).replace("\n", "<br/>"),
        style,
    )


def _format_currency(value):
    return f"${float(value):,.2f}"


def _format_number(value):
    return f"{float(value):,.0f}"


def _build_table(data, widths, styles, header=True):
    """Build a consistently styled report table."""

    table = Table(
        data,
        colWidths=widths,
        repeatRows=1 if header else 0,
        hAlign="LEFT",
    )

    commands = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
    ]

    if header:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ])

        if len(data) > 1:
            commands.append(
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_GREY])
            )

    table.setStyle(TableStyle(commands))

    return table


# --------------------------------------------------
# VECTOR CHARTS
# --------------------------------------------------

class RevenueBarChart(Flowable):
    """Draw a monthly revenue bar chart using ReportLab."""

    def __init__(self, monthly_data, width=165 * mm, height=88 * mm):
        super().__init__()

        self.monthly_data = monthly_data.copy()
        self.width = width
        self.height = height

    def draw(self):
        canvas = self.canv

        data = self.monthly_data.sort_values("sales_month").copy()

        if data.empty:
            return

        values = data["revenue"].astype(float).tolist()

        labels = [
            pd.Timestamp(value).strftime("%b %y")
            for value in data["sales_month"]
        ]

        maximum = max(values) if values else 1

        if maximum <= 0:
            return

        chart_bottom = 29
        chart_top = self.height - 12
        chart_height = chart_top - chart_bottom

        left = 18
        right = self.width - 8
        chart_width = right - left

        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(DARK_GREY)

        canvas.drawString(0, self.height - 7, "Revenue ($)")

        bar_gap = 2.5
        bar_width = max(
            3,
            (chart_width - bar_gap * len(values)) / len(values),
        )

        for index, value in enumerate(values):
            bar_height = (value / maximum) * chart_height

            x = left + index * (bar_width + bar_gap)

            canvas.setFillColor(BLUE)

            canvas.rect(
                x,
                chart_bottom,
                bar_width,
                bar_height,
                fill=1,
                stroke=0,
            )

            canvas.saveState()
            canvas.translate(
                x + bar_width / 2,
                chart_bottom - 5,
            )
            canvas.rotate(55)

            canvas.setFillColor(DARK_GREY)
            canvas.setFont("Helvetica", 5.5)
            canvas.drawRightString(0, 0, labels[index])

            canvas.restoreState()

        canvas.setStrokeColor(colors.HexColor("#CBD5E1"))
        canvas.line(
            left,
            chart_bottom,
            right,
            chart_bottom,
        )


class InventoryBarChart(Flowable):
    """Draw inventory distribution as a horizontal bar chart."""

    def __init__(self, inventory_summary, width=165 * mm, height=65 * mm):
        super().__init__()

        self.inventory_summary = inventory_summary.copy()
        self.width = width
        self.height = height

    def draw(self):
        canvas = self.canv

        data = self.inventory_summary

        if data.empty:
            return

        maximum = max(
            data["product_store_combinations"].astype(float)
        )

        if maximum <= 0:
            return

        left = 65
        right = self.width - 25
        bar_width = right - left

        row_height = 14
        top = self.height - 12

        status_colors = {
            "Out of Stock": RED,
            "Critical Stock": colors.HexColor("#EA580C"),
            "Low Stock": colors.HexColor("#D97706"),
            "Healthy Stock": GREEN,
        }

        for index, row in enumerate(data.itertuples()):
            y = top - index * row_height

            status = str(row.stock_status)
            count = int(row.product_store_combinations)

            canvas.setFont("Helvetica", 7.5)
            canvas.setFillColor(DARK_GREY)

            canvas.drawRightString(
                left - 6,
                y - 7,
                status,
            )

            canvas.setFillColor(LIGHT_GREY)

            canvas.rect(
                left,
                y - 9,
                bar_width,
                9,
                fill=1,
                stroke=0,
            )

            canvas.setFillColor(
                status_colors.get(status, BLUE)
            )

            canvas.rect(
                left,
                y - 9,
                bar_width * count / maximum,
                9,
                fill=1,
                stroke=0,
            )

            canvas.setFillColor(DARK_GREY)

            canvas.drawString(
                right + 5,
                y - 7,
                str(count),
            )


# --------------------------------------------------
# AI NARRATIVE RENDERER
# --------------------------------------------------

def _add_narrative(story, narrative, styles):
    """
    Render the first seven AI narrative sections.

    Section 8, Prioritized Business Recommendations, is excluded
    because the dedicated structured recommendations section
    already displays the authoritative recommendations.
    """

    if not narrative:
        story.append(
            _paragraph(
                "AI narrative was not available for this report.",
                styles["BodyTextCustom"],
            )
        )
        return

    skip_recommendations = False

    for line in narrative.splitlines():
        line = line.strip()

        if not line:
            continue

        # Normalize Markdown bold markers for heading detection.
        normalized_line = line.strip("*").strip()

        # Detect the eighth narrative section.
        if (
            normalized_line.startswith("8.")
            and "Prioritized Business Recommendations" in normalized_line
        ):
            skip_recommendations = True

        # Ignore section 8 and everything after it.
        if skip_recommendations:
            continue

        if line.startswith("#"):
            heading = line.lstrip("#").strip()

            story.append(
                _paragraph(
                    heading,
                    styles["NarrativeHeading"],
                )
            )

        elif line.startswith(("- ", "* ", "• ")):
            bullet = line[2:].strip()

            story.append(
                Paragraph(
                    "&#8226; " + escape(bullet),
                    styles["BodyTextCustom"],
                )
            )

        else:
            story.append(
                _paragraph(
                    line,
                    styles["BodyTextCustom"],
                )
            )


# --------------------------------------------------
# BUSINESS RECOMMENDATIONS RENDERER
# --------------------------------------------------

def _add_business_recommendations(story, recommendations, styles):
    """Render consolidated, prioritised business recommendations."""

    story.append(
        _paragraph(
            "Business Recommendations & Decision Support",
            styles["SectionHeading"],
        )
    )

    if not recommendations:
        story.append(
            _paragraph(
                "No actionable recommendations were generated "
                "from the available business intelligence findings.",
                styles["BodyTextCustom"],
            )
        )
        return

    for recommendation in recommendations:

        priority = recommendation.get("priority", "Low")

        content = [
            _paragraph(
                recommendation.get(
                    "title",
                    "Business Recommendation",
                ),
                styles["NarrativeHeading"],
            ),
            _paragraph(
                f"Priority: {priority} | "
                f"Category: {recommendation.get('category', 'General')}",
                styles["SmallTextCustom"],
            ),
            _paragraph(
                f"Observation: "
                f"{recommendation.get('observation', 'Not available')}",
                styles["BodyTextCustom"],
            ),
            _paragraph(
                f"Business Impact: "
                f"{recommendation.get('business_impact', 'Not available')}",
                styles["BodyTextCustom"],
            ),
            _paragraph(
                f"Recommended Action: "
                f"{recommendation.get('recommendation', 'Not available')}",
                styles["BodyTextCustom"],
            ),
        ]

        evidence = recommendation.get("evidence", {})

        if evidence:
            content.append(
                _paragraph(
                    "Supporting Evidence:",
                    styles["SmallTextCustom"],
                )
            )

            if "primary_evidence" in evidence:

                primary = evidence["primary_evidence"]

                if "change_percentage" in primary:

                    content.append(
                        _paragraph(
                            f"Revenue change: "
                            f"{primary['change_percentage']:+.2f}%",
                            styles["BodyTextCustom"],
                        )
                    )

                    content.append(
                        _paragraph(
                            f"Previous period revenue: "
                            f"{_format_currency(primary['previous_revenue'])}",
                            styles["BodyTextCustom"],
                        )
                    )

                    content.append(
                        _paragraph(
                            f"Recent period revenue: "
                            f"{_format_currency(primary['recent_revenue'])}",
                            styles["BodyTextCustom"],
                        )
                    )

                elif "observations" in primary:

                    content.append(
                        _paragraph(
                            f"Unusual observations: "
                            f"{primary.get('anomaly_count', 0)}",
                            styles["BodyTextCustom"],
                        )
                    )

                for supporting in evidence.get(
                    "supporting_evidence", []
                ):
                    supporting_data = supporting.get("evidence", {})

                    content.append(
                        _paragraph(
                            f"{supporting.get('title', 'Supporting finding')}: "
                            f"{supporting_data.get('anomaly_count', 0)} "
                            "unusual observation(s).",
                            styles["BodyTextCustom"],
                        )
                    )

            elif "change_percentage" in evidence:

                content.append(
                    _paragraph(
                        f"Revenue change: "
                        f"{evidence['change_percentage']:+.2f}%",
                        styles["BodyTextCustom"],
                    )
                )

            elif "growth_percentage" in evidence:

                content.append(
                    _paragraph(
                        f"Year-over-year growth: "
                        f"{evidence['growth_percentage']:+.2f}%",
                        styles["BodyTextCustom"],
                    )
                )

            else:

                content.append(
                    _paragraph(
                        "Supporting evidence is available in the "
                        "consolidated recommendation data.",
                        styles["BodyTextCustom"],
                    )
                )

        action_steps = recommendation.get("action_steps", [])

        if action_steps:

            content.append(
                _paragraph(
                    "Action Steps:",
                    styles["SmallTextCustom"],
                )
            )

            for index, step in enumerate(action_steps, start=1):

                content.append(
                    _paragraph(
                        f"{index}. {step}",
                        styles["BodyTextCustom"],
                    )
                )

        story.append(
            KeepTogether(content)
        )

        story.append(Spacer(1, 4 * mm))


# --------------------------------------------------
# REPORT FOOTER
# --------------------------------------------------

def _add_page_footer(canvas, document):
    """Add page numbering and platform branding."""

    canvas.saveState()

    width, _ = A4

    canvas.setStrokeColor(
        colors.HexColor("#CBD5E1")
    )

    canvas.line(
        18 * mm,
        15 * mm,
        width - 18 * mm,
        15 * mm,
    )

    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(DARK_GREY)

    canvas.drawString(
        18 * mm,
        10 * mm,
        "Generated by BizPulse AI",
    )

    canvas.drawRightString(
        width - 18 * mm,
        10 * mm,
        f"Page {document.page}",
    )

    canvas.restoreState()


# --------------------------------------------------
# PDF REPORT GENERATOR
# --------------------------------------------------

def generate_pdf_report(report_data, ai_narrative=None):
    """
    Generate a downloadable business performance PDF.

    Returns:
        bytes: PDF document stored in memory.
    """

    styles = _create_styles()

    metadata = report_data["metadata"]
    kpis = report_data["kpis"]
    performance = report_data["performance"]
    inventory = report_data["inventory"]

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm,
        title="BizPulse AI Business Performance Report",
        author="BizPulse AI",
    )

    story = []

    # --------------------------------------------------
    # COVER / REPORT HEADER
    # --------------------------------------------------

    story.append(Spacer(1, 30 * mm))

    story.append(
        _paragraph(
            "BizPulse AI",
            styles["ReportTitle"],
        )
    )

    story.append(
        _paragraph(
            metadata["report_title"],
            styles["ReportSubtitle"],
        )
    )

    story.append(Spacer(1, 12 * mm))

    story.append(
        _paragraph(
            f"Reporting Period: "
            f"{metadata['reporting_period']['start']} "
            f"to {metadata['reporting_period']['end']}",
            styles["ReportSubtitle"],
        )
    )

    story.append(
        _paragraph(
            f"Generated: {metadata['generated_at']}",
            styles["ReportSubtitle"],
        )
    )

    story.append(Spacer(1, 25 * mm))

    story.append(
        _paragraph(
            "Business intelligence, performance analysis "
            "and evidence-based recommendations.",
            styles["ReportSubtitle"],
        )
    )

    story.append(PageBreak())

    # --------------------------------------------------
    # EXECUTIVE KPI SUMMARY
    # --------------------------------------------------

    story.append(
        _paragraph(
            "Business Performance Overview",
            styles["SectionHeading"],
        )
    )

    kpi_items = [
        ("Total Revenue", _format_currency(kpis["total_revenue"])),
        ("Gross Profit", _format_currency(kpis["gross_profit"])),
        ("Gross Margin", f'{kpis["gross_profit_margin"]:.2f}%'),
        ("Transactions", _format_number(kpis["total_transactions"])),
        ("Units Sold", _format_number(kpis["total_units_sold"])),
        (
            "Average Selling Price",
            _format_currency(kpis["average_selling_price"]),
        ),
    ]

    kpi_rows = []

    for index in range(0, len(kpi_items), 3):

        row = []

        for label, value in kpi_items[index:index + 3]:

            cell = [
                _paragraph(value, styles["KpiValue"]),
                Spacer(1, 2),
                _paragraph(label, styles["KpiLabel"]),
            ]

            row.append(cell)

        kpi_rows.append(row)

    kpi_table = Table(
        kpi_rows,
        colWidths=[55 * mm, 55 * mm, 55 * mm],
        rowHeights=[24 * mm, 24 * mm],
    )

    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BLUE),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#BFDBFE")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, WHITE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))

    story.append(kpi_table)

    story.append(Spacer(1, 6 * mm))

    story.append(
        _paragraph(
            f"Cost of Goods Sold: "
            f"{_format_currency(kpis['total_cogs'])}",
            styles["BodyTextCustom"],
        )
    )

    # --------------------------------------------------
    # PRODUCT PERFORMANCE
    # --------------------------------------------------

    story.append(
        _paragraph(
            "Product Performance",
            styles["SectionHeading"],
        )
    )

    products = performance["top_products"]

    product_rows = [[
        "Product",
        "Units Sold",
        "Revenue ($)",
        "Gross Profit ($)",
    ]]

    for row in products.head(10).itertuples():

        product_rows.append([
            str(row.Product_Name),
            _format_number(row.units_sold),
            _format_currency(row.revenue),
            _format_currency(row.gross_profit),
        ])

    story.append(
        _build_table(
            product_rows,
            [50 * mm, 30 * mm, 40 * mm, 40 * mm],
            styles,
        )
    )

    # --------------------------------------------------
    # CATEGORY PERFORMANCE
    # --------------------------------------------------

    story.append(
        _paragraph(
            "Category Performance",
            styles["SectionHeading"],
        )
    )

    categories = performance["categories"]

    category_rows = [[
        "Category",
        "Units Sold",
        "Revenue ($)",
        "Gross Profit ($)",
    ]]

    for row in categories.itertuples():

        category_rows.append([
            str(row.Product_Category),
            _format_number(row.units_sold),
            _format_currency(row.revenue),
            _format_currency(row.gross_profit),
        ])

    story.append(
        _build_table(
            category_rows,
            [50 * mm, 30 * mm, 40 * mm, 40 * mm],
            styles,
        )
    )

    # --------------------------------------------------
    # STORE PERFORMANCE
    # --------------------------------------------------

    stores = performance["stores"].head(10)

    store_rows = [[
        "Store",
        "City",
        "Revenue ($)",
        "Gross Profit ($)",
    ]]

    for row in stores.itertuples():

        store_rows.append([
            str(row.Store_Name),
            str(row.Store_City),
            _format_currency(row.revenue),
            _format_currency(row.gross_profit),
        ])

    story.append(
        KeepTogether([
            _paragraph(
                "Store Performance — Top 10",
                styles["SectionHeading"],
            ),
            _build_table(
                store_rows,
                [58 * mm, 32 * mm, 35 * mm, 35 * mm],
                styles,
            ),
        ])
    )

    # --------------------------------------------------
    # REVENUE TREND
    # --------------------------------------------------

    story.append(
        _paragraph(
            "Monthly Revenue Trend",
            styles["SectionHeading"],
        )
    )

    story.append(
        RevenueBarChart(
            performance["monthly"]
        )
    )

    story.append(Spacer(1, 8 * mm))

    trends = report_data["intelligence"]["revenue_trends"]

    if trends.get("status") == "success":

        comparison = trends.get(
            "recent_period_comparison",
            {},
        )

        if comparison:

            story.append(
                _paragraph(
                    "Recent Period Comparison",
                    styles["NarrativeHeading"],
                )
            )

            story.append(
                _paragraph(
                    f"Previous period revenue: "
                    f"{_format_currency(comparison['previous_revenue'])}",
                    styles["BodyTextCustom"],
                )
            )

            story.append(
                _paragraph(
                    f"Recent period revenue: "
                    f"{_format_currency(comparison['recent_revenue'])}",
                    styles["BodyTextCustom"],
                )
            )

            story.append(
                _paragraph(
                    f"Change: "
                    f"{comparison['change_percentage']:+.2f}%",
                    styles["BodyTextCustom"],
                )
            )

        yoy_data = trends.get("year_over_year", [])

        if yoy_data:

            yoy = yoy_data[0]

            story.append(
                _paragraph(
                    "Year-over-Year Comparison",
                    styles["NarrativeHeading"],
                )
            )

            story.append(
                _paragraph(
                    f"{yoy['previous_year']} to "
                    f"{yoy['current_year']}: "
                    f"{yoy['growth_percentage']:+.2f}% revenue growth "
                    f"across {yoy['months_compared']} comparable months.",
                    styles["BodyTextCustom"],
                )
            )

    # --------------------------------------------------
    # INVENTORY HEALTH
    # --------------------------------------------------

    story.append(
        KeepTogether([
            _paragraph(
                "Inventory Health",
                styles["SectionHeading"],
            ),
            InventoryBarChart(
                inventory["summary"]
            ),
            Spacer(1, 5 * mm),
            _build_table(
                [
                    [
                        "Stock Status",
                        "Product-Store Combinations",
                    ]
                ] + [
                    [
                        str(row.stock_status),
                        _format_number(row.product_store_combinations),
                    ]
                    for row in inventory["summary"].itertuples()
                ],
                [85 * mm, 85 * mm],
                styles,
            ),
        ])
    )

    # --------------------------------------------------
    # BUSINESS INSIGHTS
    # --------------------------------------------------

    story.append(
        _paragraph(
            "Business Insights",
            styles["SectionHeading"],
        )
    )

    for insight in report_data["insights"]:

        story.append(
            KeepTogether([
                _paragraph(
                    insight["title"],
                    styles["NarrativeHeading"],
                ),
                _paragraph(
                    f"Category: {insight['category']} | "
                    f"Priority: {insight['priority']}",
                    styles["SmallTextCustom"],
                ),
                _paragraph(
                    insight["observation"],
                    styles["BodyTextCustom"],
                ),
                _paragraph(
                    f"Recommendation: {insight['recommendation']}",
                    styles["BodyTextCustom"],
                ),
            ])
        )

    # --------------------------------------------------
    # CONSOLIDATED BUSINESS RECOMMENDATIONS
    # --------------------------------------------------

    _add_business_recommendations(
        story,
        report_data.get("recommendations", []),
        styles,
    )

    # --------------------------------------------------
    # AI-GENERATED REPORT NARRATIVE
    # --------------------------------------------------

    story.append(
        _paragraph(
            "AI Business Analyst Report",
            styles["SectionHeading"],
        )
    )

    _add_narrative(
        story,
        ai_narrative,
        styles,
    )

    # --------------------------------------------------
    # METHODOLOGY AND LIMITATIONS
    # --------------------------------------------------

    story.append(
        _paragraph(
            "Methodology and Data Limitations",
            styles["SectionHeading"],
        )
    )

    for label, description in report_data["methodology"].items():

        story.append(
            _paragraph(
                f"{label.replace('_', ' ').title()}: {description}",
                styles["BodyTextCustom"],
            )
        )

    story.append(
        _paragraph(
            "This report is based on the available dataset. "
            "It does not contain customer-level, payment, discount "
            "or returns information. Business recommendations should "
            "be evaluated in operational context.",
            styles["BodyTextCustom"],
        )
    )

    # --------------------------------------------------
    # BUILD PDF
    # --------------------------------------------------

    document.build(
        story,
        onFirstPage=_add_page_footer,
        onLaterPages=_add_page_footer,
    )

    buffer.seek(0)

    return buffer.getvalue()
