"""
pdfService.py — Generate an AML/KYC Screening Report PDF.
Requires: reportlab  (pip install reportlab  /  conda install reportlab)
"""
from io import BytesIO
from datetime import datetime

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable,
    )
    from reportlab.lib.enums import TA_LEFT, TA_CENTER
    _HAS_REPORTLAB = True
except ImportError:
    _HAS_REPORTLAB = False


_SCOPE_LABELS = {
    'negative_news':          'Negative news & crime',
    'sanctions_or_pep':       'Sanctions & PEP status',
    'business_ownership':     'Corporate ownership & associations',
    'legal_issues':           'Litigation & financial distress',
    'lifestyle_social_media': 'Lifestyle & digital footprint',
    'identity_consistency':   'Identity consistency',
}

_RESULT_COLORS = {
    'FLAG':              colors.HexColor('#dc2626'),
    'CLEAR':             colors.HexColor('#059669'),
    'INSUFFICIENT_DATA': colors.HexColor('#9ca3af'),
}


def generate_pdf(report: dict) -> bytes:
    """
    Build a PDF from an OSINT report dict and return raw bytes.
    Raises RuntimeError if reportlab is not installed.
    """
    if not _HAS_REPORTLAB:
        raise RuntimeError(
            'reportlab is not installed. Run: pip install reportlab'
        )

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=20 * mm, leftMargin=20 * mm,
        topMargin=20 * mm,   bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle('h1', parent=styles['Heading1'],
                        fontSize=20, spaceAfter=4, textColor=colors.HexColor('#111827'))
    sub = ParagraphStyle('sub', parent=styles['Normal'],
                         fontSize=9, textColor=colors.HexColor('#6b7280'))
    h2 = ParagraphStyle('h2', parent=styles['Heading2'],
                        fontSize=12, spaceBefore=12, spaceAfter=4,
                        textColor=colors.HexColor('#1f2937'))
    body = ParagraphStyle('body', parent=styles['Normal'],
                          fontSize=9, leading=14, spaceAfter=3)
    bullet = ParagraphStyle('bullet', parent=body, leftIndent=12,
                            bulletIndent=0, bulletText='•')

    name    = report.get('name', 'Unknown')
    country = report.get('country', '')
    score   = report.get('risk_score', 0)
    level   = report.get('risk_level', 'LOW')
    conf    = report.get('confidence', 'LOW')
    now     = datetime.now().strftime('%Y-%m-%d %H:%M')

    story = []

    # ── Header ────────────────────────────────────────────────────────────────
    story.append(Paragraph('AML / KYC Screening Report', h1))
    story.append(Paragraph(
        f'Subject: {name} | Location: {country}', sub))
    story.append(Spacer(1, 4 * mm))

    # ── Score box ─────────────────────────────────────────────────────────────
    score_color = {
        'CRITICAL': '#dc2626', 'HIGH': '#f97316',
        'MEDIUM':   '#f59e0b', 'LOW':  '#22c55e',
    }.get(level, '#6b7280')

    score_data = [[
        Paragraph(f'<font size="28" color="white"><b>{score}</b></font>', body),
        Paragraph(
            f'<b>Risk level: {level}</b><br/>Confidence: {conf}',
            ParagraphStyle('sb', parent=body, fontSize=10)),
    ]]
    score_tbl = Table(score_data, colWidths=[30 * mm, None])
    score_tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), colors.HexColor(score_color)),
        ('BACKGROUND', (1, 0), (1, 0), colors.HexColor('#f9fafb')),
        ('VALIGN',     (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN',      (0, 0), (0, 0),   'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING',   (0, 0), (-1, -1), 8),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
    ]))
    story.append(score_tbl)
    story.append(Spacer(1, 6 * mm))

    # ── Summary ───────────────────────────────────────────────────────────────
    story.append(Paragraph('Summary', h2))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
    story.append(Paragraph(report.get('summary', ''), body))
    story.append(Spacer(1, 4 * mm))

    # ── Scope of checks ───────────────────────────────────────────────────────
    story.append(Paragraph('Scope of checks', h2))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))

    scope = report.get('scope', {})
    scope_rows = [
        [Paragraph('<b>Category</b>', body), Paragraph('<b>Result</b>', body)]
    ]
    for key, label in _SCOPE_LABELS.items():
        result = scope.get(key, 'INSUFFICIENT_DATA')
        color  = _RESULT_COLORS.get(result, colors.HexColor('#9ca3af'))
        scope_rows.append([
            Paragraph(label, body),
            Paragraph(f'<font color="{color.hexval() if hasattr(color,"hexval") else "#9ca3af"}">'
                      f'<b>{result.replace("_", " ")}</b></font>', body),
        ])

    scope_tbl = Table(scope_rows, colWidths=[100 * mm, None])
    scope_tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f3f4f6')),
        ('GRID',       (0, 0), (-1, -1), 0.3, colors.HexColor('#e5e7eb')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING',   (0, 0), (-1, -1), 6),
    ]))
    story.append(scope_tbl)
    story.append(Spacer(1, 4 * mm))

    # ── Findings ──────────────────────────────────────────────────────────────
    story.append(Paragraph('Findings', h2))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))

    findings = report.get('findings', {})
    for key, label in _SCOPE_LABELS.items():
        items = findings.get(key, [])
        if not items:
            continue
        story.append(Paragraph(f'<b>{label}</b>', body))
        for item in items:
            story.append(Paragraph(item, bullet))
        story.append(Spacer(1, 3 * mm))

    # ── Suspicious signals ────────────────────────────────────────────────────
    signals = report.get('suspicious_signals', [])
    if signals:
        story.append(Paragraph('What is suspicious', h2))
        story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
        for s in signals:
            story.append(Paragraph(s, bullet))
        story.append(Spacer(1, 4 * mm))

    # ── Sources ───────────────────────────────────────────────────────────────
    sources = report.get('sources', [])
    if sources:
        story.append(Paragraph('Relevant sources', h2))
        story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
        src_rows = [[Paragraph('<b>#</b>', body),
                     Paragraph('<b>Link</b>', body),
                     Paragraph('<b>Reason</b>', body)]]
        for s in sources:
            src_rows.append([
                Paragraph(str(s.get('index', '')), body),
                Paragraph(f'<link href="{s["url"]}">{s["url"][:60]}…</link>'
                          if len(s.get('url', '')) > 60 else s.get('url', ''), body),
                Paragraph(s.get('relevance', ''), body),
            ])
        src_tbl = Table(src_rows, colWidths=[10 * mm, 80 * mm, None])
        src_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f3f4f6')),
            ('GRID',       (0, 0), (-1, -1), 0.3, colors.HexColor('#e5e7eb')),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LEFTPADDING',   (0, 0), (-1, -1), 5),
            ('FONTSIZE',   (0, 0), (-1, -1), 8),
        ]))
        story.append(src_tbl)
        story.append(Spacer(1, 4 * mm))

    # ── Risk assessment ───────────────────────────────────────────────────────
    story.append(Paragraph('Risk assessment', h2))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
    story.append(Paragraph(f'risk_score: {score}', body))
    story.append(Paragraph(f'risk_level: {level.lower()}', body))
    story.append(Paragraph(f'confidence: {conf.lower()}', body))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(
        f'<b>Recommended next step (for analyst)</b><br/>'
        f'{report.get("recommended_action", "")}', body))
    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph(
        '<font size="7" color="#9ca3af">'
        'This is an automated OSINT screening signal intended to support a human analyst\'s decision. '
        'It is not a final block/allow determination.</font>', body))

    # ── Footer with timestamp ─────────────────────────────────────────────────
    def _footer(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica', 7)
        canvas.setFillColor(colors.HexColor('#9ca3af'))
        canvas.drawString(20 * mm, 12 * mm, f'Generated {now}')
        canvas.drawRightString(A4[0] - 20 * mm, 12 * mm,
                               f'Page {doc.page}')
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()
