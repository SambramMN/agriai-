"""
AgriAI — PDF Report Generator
Generates professional branded PDF reports using ReportLab.
"""
import io
import os
import json
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, mm
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, Image
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT


# Colors
PRIMARY = HexColor('#4ade80')
BG_DARK = HexColor('#0f1923')
BG_CARD = HexColor('#1a2632')
TEXT_LIGHT = HexColor('#e0e0e0')
TEXT_MUTED = HexColor('#8899aa')
ACCENT_BLUE = HexColor('#60a5fa')
DANGER = HexColor('#f87171')
WARNING = HexColor('#fbbf24')


def generate_report(prediction_data):
    """
    Generate a PDF report for a prediction.
    prediction_data: dict from database row + parsed JSON fields
    Returns: BytesIO buffer with PDF content.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30
    )

    styles = getSampleStyleSheet()
    story = []

    # Custom styles
    title_style = ParagraphStyle(
        'AgriTitle',
        parent=styles['Title'],
        fontSize=24,
        textColor=HexColor('#1a5c2e'),
        spaceAfter=6,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )

    subtitle_style = ParagraphStyle(
        'AgriSubtitle',
        parent=styles['Normal'],
        fontSize=11,
        textColor=HexColor('#666666'),
        alignment=TA_CENTER,
        spaceAfter=20
    )

    heading_style = ParagraphStyle(
        'AgriHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=HexColor('#1a5c2e'),
        spaceBefore=16,
        spaceAfter=8,
        fontName='Helvetica-Bold'
    )

    body_style = ParagraphStyle(
        'AgriBody',
        parent=styles['Normal'],
        fontSize=10,
        textColor=HexColor('#333333'),
        spaceAfter=6,
        leading=14
    )

    # ── Header ──
    story.append(Paragraph("🌱 AgriAI Smart Intelligence Platform", title_style))
    story.append(Paragraph("Crop Prediction & Fertilizer Intelligence Report", subtitle_style))
    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
        subtitle_style
    ))
    story.append(HRFlowable(width="100%", thickness=2, color=HexColor('#4ade80')))
    story.append(Spacer(1, 12))

    # ── Prediction Summary ──
    story.append(Paragraph("📊 Prediction Summary", heading_style))

    crop = prediction_data.get('predicted_crop', 'N/A')
    confidence = prediction_data.get('confidence', 0)
    yield_level = prediction_data.get('yield_level', 'N/A')
    risk_level = prediction_data.get('risk_level', 'N/A')
    soil_score = prediction_data.get('soil_score', 0)

    summary_data = [
        ['Parameter', 'Value'],
        ['Predicted Crop', crop.title()],
        ['Confidence', f"{confidence}%"],
        ['Yield Potential', yield_level],
        ['Risk Level', risk_level],
        ['Soil Health Score', f"{soil_score}/100"],
    ]

    summary_table = Table(summary_data, colWidths=[200, 280])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1a5c2e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f0fdf4')),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#86efac')),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 12))

    # ── Top 3 Crops ──
    top3_raw = prediction_data.get('top3_crops', '[]')
    if isinstance(top3_raw, str):
        try:
            top3 = json.loads(top3_raw)
        except json.JSONDecodeError:
            top3 = []
    else:
        top3 = top3_raw

    if top3:
        story.append(Paragraph("🏆 Top 3 Crop Recommendations", heading_style))
        crop_data = [['Rank', 'Crop', 'Confidence']]
        for i, c in enumerate(top3):
            crop_data.append([f"#{i+1}", c.get('crop', 'N/A').title(), f"{c.get('confidence', 0)}%"])

        crop_table = Table(crop_data, colWidths=[60, 200, 220])
        crop_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1e40af')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('BACKGROUND', (0, 1), (-1, -1), HexColor('#eff6ff')),
            ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#93c5fd')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(crop_table)
        story.append(Spacer(1, 12))

    # ── Soil Input Parameters ──
    story.append(Paragraph("🧪 Soil & Environmental Parameters", heading_style))

    input_data = [
        ['Parameter', 'Value', 'Unit'],
        ['Nitrogen (N)', str(round(prediction_data.get('n', 0), 1)), 'mg/kg'],
        ['Phosphorus (P)', str(round(prediction_data.get('p', 0), 1)), 'mg/kg'],
        ['Potassium (K)', str(round(prediction_data.get('k', 0), 1)), 'mg/kg'],
        ['pH Level', str(round(prediction_data.get('ph', 0), 2)), ''],
        ['Temperature', str(round(prediction_data.get('temperature', 0), 1)), '°C'],
        ['Humidity', str(round(prediction_data.get('humidity', 0), 1)), '%'],
        ['Rainfall', str(round(prediction_data.get('rainfall', 0), 1)), 'mm'],
        ['Moisture', str(round(prediction_data.get('moisture', 0), 1)), '%'],
    ]

    input_table = Table(input_data, colWidths=[180, 160, 140])
    input_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#7c3aed')),
        ('TEXTCOLOR', (0, 0), (-1, 0), white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#faf5ff')),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#c4b5fd')),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(input_table)
    story.append(Spacer(1, 12))

    # ── Fertilizer Recommendations ──
    fert_raw = prediction_data.get('fertilizer_recommendation', '[]')
    if isinstance(fert_raw, str):
        try:
            fert_list = json.loads(fert_raw)
        except json.JSONDecodeError:
            fert_list = []
    else:
        fert_list = fert_raw

    if fert_list:
        story.append(Paragraph("🌿 Fertilizer Recommendations", heading_style))
        fert_data = [['Fertilizer', 'Type', 'Priority', 'Price']]
        for f in fert_list:
            fert_data.append([
                f.get('name', 'N/A'),
                f.get('type', 'N/A'),
                f.get('priority', 'N/A'),
                f.get('price', 'N/A')
            ])

        fert_table = Table(fert_data, colWidths=[160, 100, 100, 120])
        fert_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#065f46')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('BACKGROUND', (0, 1), (-1, -1), HexColor('#ecfdf5')),
            ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#6ee7b7')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(fert_table)
        story.append(Spacer(1, 12))

    # ── AI Explanation ──
    explanation = prediction_data.get('ai_explanation', '')
    if explanation:
        story.append(Paragraph("🤖 AI Analysis", heading_style))
        # Split by sentences for readability
        story.append(Paragraph(explanation, body_style))
        story.append(Spacer(1, 12))

    # ── Footer ──
    story.append(HRFlowable(width="100%", thickness=1, color=HexColor('#4ade80')))
    footer_style = ParagraphStyle(
        'Footer', parent=styles['Normal'],
        fontSize=8, textColor=HexColor('#999999'),
        alignment=TA_CENTER, spaceBefore=10
    )
    story.append(Paragraph(
        "AgriAI Smart Intelligence Platform | AI + IoT + Multi-ML | Confidential Report",
        footer_style
    ))
    story.append(Paragraph(
        f"Report ID: AGRI-{prediction_data.get('id', '000')}-{datetime.now().strftime('%Y%m%d')}",
        footer_style
    ))

    # Build PDF
    doc.build(story)
    buffer.seek(0)
    return buffer
