![Python Version from PEP 621 TOML](https://img.shields.io/badge/Python-3.15-blue)
[![Poetry](https://img.shields.io/endpoint?url=https://python-poetry.org/badge/v0.json)](https://python-poetry.org/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&logoColor=white)](https://github.com/pre-commit/pre-commit)
[![Django CI](https://github.com/HHS/simpler-grants-pdf-builder/actions/workflows/django_ci.yml/badge.svg)](https://github.com/HHS/simpler-grants-pdf-builder/actions/workflows/django_ci.yml)

# NOFO Builder

Operating Divisions across the U.S. Department of Health and Human Services (HHS) use NOFO Builder to turn approved Word documents into tagged PDFs ready for publication. The PDFs use a consistent layout based on the U.S. Web Design System to help applicants find and read the information they need.

NOFO Builder is part of SimplerNOFOs, an initiative of the [HHS Office of Grants](https://www.hhs.gov/about/agencies/asfr/grants/index.html). The Builder supports [Grants.gov modernization through Simpler.Grants.gov](https://simpler.grants.gov/) by making it easier for HHS Operating Divisions to prepare grant announcements and for applicants to find eligibility rules, deadlines, and application instructions. This work supports the Office of Grants’ goals of reducing the burden of applying for grants and expanding competition.

## What is a NOFO?

A notice of funding opportunity (NOFO) announces available grant funding. It tells potential applicants who can apply, what the funding supports, and how and when to apply.

## Prepare a NOFO for publication

HHS Operating Divisions draft competitive discretionary grant announcements using the HHS NOFO Master Template and follow their review and clearance process. Once the NOFO is approved for publication:

1. Upload the approved Word document (`.docx`) to NOFO Builder.
2. Review the imported document and make any needed formatting adjustments.
3. Preview the PDF and check its layout and accessibility.
4. Download the final PDF for publication.

For step-by-step instructions, see the [NOFO Builder editor guide](documentation/EDITOR_TASKS.md). For help writing and formatting an announcement, see the [SimplerNOFOs Style Guide](documentation/STYLE_GUIDE.md).

## Getting started with development

NOFO Builder is a Django application. You can run it locally with Poetry or Docker. See the [local development guide](documentation/LOCAL_DEVELOPMENT.md) for setup, environment variables, and instructions for creating a local admin account.

See the [contribution workflow](documentation/CONTRIBUTION_WORKFLOW.md) and the [deployment guide](DEPLOYMENT.md) for project workflows.

## Security

Report vulnerabilities through the [HHS responsible disclosure portal](https://hhs.responsibledisclosure.com).
See [Security and responsible disclosure](documentation/SECURITY.md) for reporting
instructions and the HHS research policy. Do not post vulnerability details in
public issues or pull requests.

## Related resources

- [Repository documentation](documentation/README.md)
- [Builder usage and quality metrics](documentation/BUILDER_METRICS.md)
- [Readability metrics](documentation/readability/READABILITY_METRICS.md)
- [User groups and permissions](documentation/GROUPS.md)
- [NOFO import rules](documentation/IMPORT_RULES.md)
