"""Full-structure FY27-style fixture, invented text only, no program data."""

import sys
from pathlib import Path

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches
from generate_design_pilot_fixtures import document, introduction, metadata, save, table

out = Path(sys.argv[1])
structure_review = "--structure-review" in sys.argv[2:]
title = "Synthetic FY27 Community Learning Pilot"
doc = document(title)
introduction(doc)
if "--ready-for-review" in sys.argv[2:]:
    # The tagline is extracted during import. Give Basic information its own
    # applicant-facing text so it is not an empty h3 before Eligibility.
    next(p for p in doc.paragraphs if p.text == "Tagline").insert_paragraph_before(
        "This invented opportunity supports public learning workshops."
    )


def sub(title, *paragraphs):
    doc.add_heading(title, 2)
    for paragraph in paragraphs:
        doc.add_paragraph(paragraph)


def step(title):
    doc.add_heading(title, 1)


def bookmark(paragraph, name):
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), "51")
    start.set(qn("w:name"), name)
    paragraph._p.insert(1, start)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), "51")
    paragraph._p.append(end)


def link(paragraph, name, text):
    h = OxmlElement("w:hyperlink")
    h.set(qn("w:anchor"), name)
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    style = OxmlElement("w:rStyle")
    style.set(qn("w:val"), "Hyperlink")
    props.append(style)
    run.append(props)
    content = OxmlElement("w:t")
    content.text = text
    run.append(content)
    h.append(run)
    paragraph._p.append(h)


sub(
    "Eligibility",
    "Public libraries and local public agencies can apply. For this invented example, they must name a project lead and identify a partner site.",
)
sub(
    "Program description",
    "The fictional program offers support for planning public learning workshops. Awardees will develop a workshop series and document what helped residents participate.",
)
sub(
    "Funding details",
    "The example budget supports up to three awards of $125,000 each. The sample performance period is one year.",
)
table(
    doc,
    ["Cost", "Example use", "Records to keep", "Review focus"],
    [
        [
            "Staff time",
            "Plan and deliver workshops",
            "Work schedule and payroll records",
            "Time is tied to project tasks",
        ],
        [
            "Materials",
            "Print participant workbooks",
            "Purchase records",
            "Estimate matches planned attendance",
        ],
        [
            "Access",
            "Arrange accessible formats",
            "Service agreement and invoice",
            "Proposal explains the need",
        ],
    ],
    [1.15, 2.0, 1.7, 2.05],
)
step("Step 2: Get Ready to Apply")
sub(
    "Registration and timing",
    "Confirm that your agency can submit an application before you start writing. Ask your applicant organization to identify its authorized representative.",
)
doc.add_paragraph("Confirm your registration.", "List Bullet")
doc.add_paragraph("Collect staff availability and partner commitments.", "List Bullet")
doc.add_paragraph("Allow time for an independent review of the files.", "List Bullet")
step("Step 3: Prepare Your Application")
sub(
    "Project narrative",
    "Describe how you will identify the workshop topics, reach participants, and measure attendance. Tell us who will lead each activity and how your partner site will contribute.",
)
if structure_review:
    doc.add_heading("Partner responsibilities", 2)
    doc.add_paragraph("Identify both workshop partners:", "List Bullet")
    # Different visual levels, even when the underlying level is the same.
    doc.add_paragraph("The library.", "List Bullet 2")
    partner = doc.add_paragraph("The community center.", "List Bullet")
    partner.paragraph_format.left_indent = Inches(0.5)
    partner.paragraph_format.first_line_indent = Inches(-0.25)
    doc.add_paragraph("Name a project lead.", "List Bullet")
    doc.add_paragraph("Give the lead’s contact details:")
    for detail in ("Their name.", "Their email address."):
        # Indentation alone does not establish a native list.
        doc.add_paragraph(detail).paragraph_format.left_indent = Inches(0.5)
    doc.add_paragraph("Include one signed statement from each partner")
    doc.add_paragraph("(for example, a letter of support).")
    doc.add_paragraph("Table: Workshop outcomes")
    outcomes = table(
        doc,
        ["Activity", "Expected result"],
        [
            ["Orient volunteers", "More volunteers"],
            ["Activity", "Expected result"],
            ["", "complete training."],
            ["Run workshops", "More residents attend."],
        ],
        [3.0, 3.9],
    )
    outcomes.cell(4, 0).add_paragraph("Offer mentoring")
    outcomes.cell(4, 1).add_paragraph("More residents return.")
    outcomes.cell(4, 1).add_paragraph("More residents join")
    outcomes.cell(4, 1).add_paragraph("the waiting list.")
    outcomes.cell(4, 1).add_paragraph("More residents finish the series.")
    doc.add_paragraph("We will review the results")
    doc.add_paragraph("after the final workshop.")
    doc.add_heading("Follow-up", 3).paragraph_format.page_break_before = True
    doc.add_paragraph("Tell us how you will follow up.")

sub(
    "Budget narrative",
    "Connect each cost to the project work plan. For recurring expenses, explain the quantity and time period. Label proposed contributions separately from the requested amount.",
)
if structure_review:
    doc.add_heading("Budget checklist", 3)
doc.add_paragraph("Describe the work plan.", "List Number")
doc.add_paragraph("Explain how you estimated each cost.", "List Number")
doc.add_paragraph("Check that the two narratives agree.", "List Number")
step("Step 4: Learn About Review and Award")
sub(
    "Application review",
    "The fictional review team checks eligibility before it scores the work plan. It considers whether the project can start on time and reach the intended audience.",
)
sub(
    "Selection",
    "In this practice example, a funding decision follows the internal review. A recommendation is not permission to start work.",
)
step("Step 5: Submit Your Application")
sub(
    "Application checklist",
    "Use the table to confirm which files are required. Keep the labels on your files consistent with the checklist.",
)
table(
    doc,
    ["Required file", "What it covers", "Format", "Sample limit"],
    [
        [
            "Project narrative",
            "Work plan, staffing, and participation goals",
            "PDF",
            "12 pages",
        ],
        ["Budget narrative", "Costs, assumptions, and quantities", "PDF", "5 pages"],
        [
            "Partner statement",
            "Site availability and responsibilities",
            "PDF",
            "2 pages",
        ],
        ["Milestone schedule", "Start date, workshops, and closeout", "PDF", "1 page"],
        [
            "Participant access plan",
            "Format, language, and access arrangements",
            "PDF",
            "3 pages",
        ],
    ],
    [1.45, 3.2, 0.75, 1.5],
)
link(doc.add_paragraph(), "sample_schedule", "See the sample milestone schedule.")
sub(
    "Submission timing",
    "Submit the complete set of files before the fictional November 30 deadline. Keep the submission receipt with the project records.",
)
step("Step 6: Learn What Happens After Award")
sub(
    "Reporting",
    "The fictional award asks for a quarterly activity summary. Record the number of workshops and use participant feedback to explain any changes to the work plan.",
)
sub(
    "Closeout",
    "Submit a final summary and reconcile the project costs. Save the supporting records with the project file.",
)
step("Contacts and Support")
sub(
    "Questions about this example",
    "This is an invented exercise, not a funding opportunity. There is no contact for applications or a live submission route.",
)
step("Appendix A: Sample milestone schedule")
heading = doc.add_heading("Milestone schedule", 2)
bookmark(heading, "sample_schedule")
doc.add_paragraph("Month 1: Confirm sites and assign workshop owners.")
doc.add_paragraph("Months 2 to 8: Deliver workshops and log participant feedback.")
doc.add_paragraph("Months 9 to 12: Review results and close out the project.")
metadata(doc, "SYNTHETIC-FY27-FULL-01")
for p in doc.paragraphs:
    if p.text.startswith("Opportunity name:"):
        p.runs[0].text = "Opportunity name: " + title
doc.add_paragraph("Assistance listing: 93.123")
save(doc, out)
