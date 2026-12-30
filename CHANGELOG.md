# Changelog

All notable changes to this project will be documented in this file.

The format is based on Keep a Changelog, and this project adheres to Semantic
Versioning since version 1.0.0.

## [3.75.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.75.0...nofos-v3.75.1) (2026-12-30)


### Bug Fixes

* accept matching GrantSolutions covers and contents on FY27 Word import ([#1602](https://github.com/HHS/simpler-grants-pdf-builder/issues/1602)) ([2be73e8](https://github.com/HHS/simpler-grants-pdf-builder/commit/2be73e84d40957105bc811febca7cff6eb6faf2a))
* expose Step 1 contact questions as headings in HTML and tagged PDFs ([#1608](https://github.com/HHS/simpler-grants-pdf-builder/issues/1608)) ([352c65d](https://github.com/HHS/simpler-grants-pdf-builder/commit/352c65dc1f32a27e15a246db3429fbcb8e0f0315))
* preserve referenced Word bookmarks in otherwise empty paragraphs ([#1599](https://github.com/HHS/simpler-grants-pdf-builder/issues/1599)) ([d39fed8](https://github.com/HHS/simpler-grants-pdf-builder/commit/d39fed89b89f87d3ba23fe09393196d99b5f44fa))


### Documentation

* explain clearance policy checks and reference maintenance ([#1585](https://github.com/HHS/simpler-grants-pdf-builder/issues/1585)) ([7fa9044](https://github.com/HHS/simpler-grants-pdf-builder/commit/7fa90445038e0b73e1b18fba6c4197c41887e9bd))

## [3.75.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.74.0...nofos-v3.75.0) (2026-12-29)


### Features

* add Select all to the subsection editor and preview ([#1588](https://github.com/HHS/simpler-grants-pdf-builder/issues/1588)) ([0a0d6c4](https://github.com/HHS/simpler-grants-pdf-builder/commit/0a0d6c488b10536907cc6c7cc508343e3d928f62))
* check Word readiness and expand formatting repairs in design-nofo ([#1579](https://github.com/HHS/simpler-grants-pdf-builder/issues/1579)) ([f7489b1](https://github.com/HHS/simpler-grants-pdf-builder/commit/f7489b142f9b12c086de748324f3801deb981f1c))
* default the NOFO list to All groups for Bloom users ([#1560](https://github.com/HHS/simpler-grants-pdf-builder/issues/1560)) ([d30c9a3](https://github.com/HHS/simpler-grants-pdf-builder/commit/d30c9a3113dd558acd550c5aad8e0a929e77808d))
* let design-nofo return a verified Word copy with matching settings ([#1574](https://github.com/HHS/simpler-grants-pdf-builder/issues/1574)) ([60ed7c9](https://github.com/HHS/simpler-grants-pdf-builder/commit/60ed7c9e8e985f94d1d2df111ea210f60912f1db))
* show Last edited on the team page ([#1590](https://github.com/HHS/simpler-grants-pdf-builder/issues/1590)) ([cb5b34f](https://github.com/HHS/simpler-grants-pdf-builder/commit/cb5b34fd6b1982d85a3bb7ced5a294c1ae750f8f))
* show team member activity and link to delete confirmation from user details ([#1604](https://github.com/HHS/simpler-grants-pdf-builder/issues/1604)) ([8d97c1e](https://github.com/HHS/simpler-grants-pdf-builder/commit/8d97c1e20cbfb98c9c884afef2d9f880bc616bb1))


### Bug Fixes

* accept a trailing colon on the Tagline heading during Word import ([#1598](https://github.com/HHS/simpler-grants-pdf-builder/issues/1598)) ([b6441d1](https://github.com/HHS/simpler-grants-pdf-builder/commit/b6441d181d689f58d796900cedc97be0fa96b8b6))
* adopt hhs-nofo-metrics 0.8.2 for the PDF reader update ([#1581](https://github.com/HHS/simpler-grants-pdf-builder/issues/1581)) ([00c3347](https://github.com/HHS/simpler-grants-pdf-builder/commit/00c33474290fd7278baf06db5009d7eadc3a3503))
* backport the CPython HTTP response fix to NOFO Builder ([#1563](https://github.com/HHS/simpler-grants-pdf-builder/issues/1563)) ([d8dd12f](https://github.com/HHS/simpler-grants-pdf-builder/commit/d8dd12facac2935023c3239d5d7d111999d35ea6))
* distinguish help and Adobe Reader callouts in HRSA White ([#1606](https://github.com/HHS/simpler-grants-pdf-builder/issues/1606)) ([2d6b130](https://github.com/HHS/simpler-grants-pdf-builder/commit/2d6b1302480555e6d1a201e885f8ab8e275a7047))
* identify removed users in NOFO history ([#1562](https://github.com/HHS/simpler-grants-pdf-builder/issues/1562)) ([669126c](https://github.com/HHS/simpler-grants-pdf-builder/commit/669126cff7dc801d68d58790ec47e5f829fdb654))
* keep subsections under their original parent when section titles repeat ([#1583](https://github.com/HHS/simpler-grants-pdf-builder/issues/1583)) ([249be0b](https://github.com/HHS/simpler-grants-pdf-builder/commit/249be0bc78b89229bf7c02c37b66412845d673c8))
* load subsection admin section choices on demand ([#1566](https://github.com/HHS/simpler-grants-pdf-builder/issues/1566)) ([a02ab83](https://github.com/HHS/simpler-grants-pdf-builder/commit/a02ab83ba3c55c70c03445760a5321fa718a8842))
* preserve outgoing web links below imported headings ([#1593](https://github.com/HHS/simpler-grants-pdf-builder/issues/1593)) ([48c84ad](https://github.com/HHS/simpler-grants-pdf-builder/commit/48c84ad43d7f1763a3f0343fa33409f9d1edf83a))
* remove the subsection Select all toolbar button ([#1591](https://github.com/HHS/simpler-grants-pdf-builder/issues/1591)) ([9bec6d6](https://github.com/HHS/simpler-grants-pdf-builder/commit/9bec6d680c5847af87ebf4e682d93723999eeafd))
* show 11:59 p.m. Eastern Time on the eRA Before you begin page ([#1558](https://github.com/HHS/simpler-grants-pdf-builder/issues/1558)) ([dc0e07f](https://github.com/HHS/simpler-grants-pdf-builder/commit/dc0e07f2525bab69dbaf75a9ddb0da3b3f883323))
* use the opportunity number as the short name on design import ([#1575](https://github.com/HHS/simpler-grants-pdf-builder/issues/1575)) ([b53d7b9](https://github.com/HHS/simpler-grants-pdf-builder/commit/b53d7b965f20450e6faa77b0eb7be2e5f5229471))
* verify policy headings, prose and links before clearance omission ([#1580](https://github.com/HHS/simpler-grants-pdf-builder/issues/1580)) ([7c1b56a](https://github.com/HHS/simpler-grants-pdf-builder/commit/7c1b56a7aa74068e5d552d7e0299750ee3f701df))


### Documentation

* clarify the AI-assisted NOFO design workflow ([#1570](https://github.com/HHS/simpler-grants-pdf-builder/issues/1570)) ([dd76aaa](https://github.com/HHS/simpler-grants-pdf-builder/commit/dd76aaa0aea2376c61435c415e3c8ecae1a03d5d))
* describe the proposed manual workflow for new and revised NOFOs ([#1577](https://github.com/HHS/simpler-grants-pdf-builder/issues/1577)) ([a4be0c0](https://github.com/HHS/simpler-grants-pdf-builder/commit/a4be0c0bb27eef3670922c0f90b811741246d609))
* explain how to review and verify NOFO layout changes ([#1572](https://github.com/HHS/simpler-grants-pdf-builder/issues/1572)) ([97a91f5](https://github.com/HHS/simpler-grants-pdf-builder/commit/97a91f5288df73b355cc263f117ebd940dea2878))
* guide NOFO design repairs and defer final pagination until after edits ([#1576](https://github.com/HHS/simpler-grants-pdf-builder/issues/1576)) ([d646da6](https://github.com/HHS/simpler-grants-pdf-builder/commit/d646da6fccb46dea188e7f096518cc1da270fa64))
* guide the design-nofo skill through an applicant-focused review ([#1573](https://github.com/HHS/simpler-grants-pdf-builder/issues/1573)) ([d7f3a03](https://github.com/HHS/simpler-grants-pdf-builder/commit/d7f3a03e66f6dd784df9740cc396662ab4e4429d))
* strengthen visual review guidance in NOFO Design Standards ([#1571](https://github.com/HHS/simpler-grants-pdf-builder/issues/1571)) ([a165922](https://github.com/HHS/simpler-grants-pdf-builder/commit/a16592200312b0c3b89c6001fb6623055fc4356e))


### Miscellaneous Chores

* bump sqlparse from 0.6.0 to 0.6.1 ([#1578](https://github.com/HHS/simpler-grants-pdf-builder/issues/1578)) ([fd4a124](https://github.com/HHS/simpler-grants-pdf-builder/commit/fd4a1245f04c7c9e3ff3db3590b92b8fd5faa430))
* update Mammoth, boto3, botocore and Black ([#1565](https://github.com/HHS/simpler-grants-pdf-builder/issues/1565)) ([ed73e69](https://github.com/HHS/simpler-grants-pdf-builder/commit/ed73e69447f68f958a67f92da62993ad30b0c4ce))

## [3.74.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.73.0...nofos-v3.74.0) (2026-12-16)


### Features

* check NOFO design pagination with optional offline Prince proofs ([#1553](https://github.com/HHS/simpler-grants-pdf-builder/issues/1553)) ([0573ec2](https://github.com/HHS/simpler-grants-pdf-builder/commit/0573ec20c73044eda70f6e1957beaa7695de837f))
* let editors delete an empty Endnotes section in Draft NOFOs ([#1555](https://github.com/HHS/simpler-grants-pdf-builder/issues/1555)) ([fd5791a](https://github.com/HHS/simpler-grants-pdf-builder/commit/fd5791a7b5c51a84fc55c1693ada6aaf6245e2e1))


### Bug Fixes

* accept Word files up to 15 MiB for local NOFO design ([#1548](https://github.com/HHS/simpler-grants-pdf-builder/issues/1548)) ([c0f7fad](https://github.com/HHS/simpler-grants-pdf-builder/commit/c0f7fadb8b41964e5e4a6bbb5692d6e06601b3ea))
* keep recurring details with numbered items on NOFO import ([#1550](https://github.com/HHS/simpler-grants-pdf-builder/issues/1550)) ([1f74975](https://github.com/HHS/simpler-grants-pdf-builder/commit/1f749753428569daf60a8d36c2d792d66703097f))
* recognize SAMHSA covers and surface structure issues during NOFO design ([#1556](https://github.com/HHS/simpler-grants-pdf-builder/issues/1556)) ([e661cbf](https://github.com/HHS/simpler-grants-pdf-builder/commit/e661cbf452321ba5fe596c4cc85c4762d69da74e))
* restore HRSA before you begin language ([#1557](https://github.com/HHS/simpler-grants-pdf-builder/issues/1557)) ([0924573](https://github.com/HHS/simpler-grants-pdf-builder/commit/0924573eabcf3976125dc16428343f6689e7d15f))
* surface all design proposal controls without steering agents toward table widths ([#1549](https://github.com/HHS/simpler-grants-pdf-builder/issues/1549)) ([139bc3f](https://github.com/HHS/simpler-grants-pdf-builder/commit/139bc3faed05e1e1725d41951dee45e8b5eb9bfc))


### Documentation

* organize [#1375](https://github.com/HHS/simpler-grants-pdf-builder/issues/1375) evidence and record the November 19 replay exclusion ([#1551](https://github.com/HHS/simpler-grants-pdf-builder/issues/1551)) ([fc2c831](https://github.com/HHS/simpler-grants-pdf-builder/commit/fc2c831b63d402bab71b97f50870e7f77bd19bbc))

## [3.73.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.72.0...nofos-v3.73.0) (2026-12-15)


### Features

* import Word and design settings in one Builder step ([#1520](https://github.com/HHS/simpler-grants-pdf-builder/issues/1520)) ([e960751](https://github.com/HHS/simpler-grants-pdf-builder/commit/e960751fd943526875ecc2b661ef5d72ea338336))
* replay design settings on a fresh Word import ([#1517](https://github.com/HHS/simpler-grants-pdf-builder/issues/1517)) ([85f52d9](https://github.com/HHS/simpler-grants-pdf-builder/commit/85f52d980dbb3e0a51ef77208e7ffa8429aad372))
* review one suggested internal link repair in the imported draft ([#1521](https://github.com/HHS/simpler-grants-pdf-builder/issues/1521)) ([0d1b34d](https://github.com/HHS/simpler-grants-pdf-builder/commit/0d1b34db771a0247c546fd85e55b75fa0c7ddaf9))
* show H2 beside section headings on the NOFO edit page ([#1543](https://github.com/HHS/simpler-grants-pdf-builder/issues/1543)) ([bbabac5](https://github.com/HHS/simpler-grants-pdf-builder/commit/bbabac5b231347cadd498be134b89878f1708290))
* show targets on readability trend charts ([#1541](https://github.com/HHS/simpler-grants-pdf-builder/issues/1541)) ([b90c7c3](https://github.com/HHS/simpler-grants-pdf-builder/commit/b90c7c3bbf77caf636e54e0d5fb03a49620904ac))


### Bug Fixes

* align appendix action menu styling ([#1534](https://github.com/HHS/simpler-grants-pdf-builder/issues/1534)) ([4cdc1aa](https://github.com/HHS/simpler-grants-pdf-builder/commit/4cdc1aae989e37c744bbd7635a97e59121f43a64))
* align values and descriptions in readability portfolio cards ([#1542](https://github.com/HHS/simpler-grants-pdf-builder/issues/1542)) ([184a71a](https://github.com/HHS/simpler-grants-pdf-builder/commit/184a71a8016c5585fb0b0168b36198567f861362))
* restore spacing above the first H3 after PDF body content ([#1537](https://github.com/HHS/simpler-grants-pdf-builder/issues/1537)) ([056a641](https://github.com/HHS/simpler-grants-pdf-builder/commit/056a641ffcd73a23934f3b4b998e9deab475a78f))
* use ordinary Word import rules for design candidates ([#1516](https://github.com/HHS/simpler-grants-pdf-builder/issues/1516)) ([93f9c2f](https://github.com/HHS/simpler-grants-pdf-builder/commit/93f9c2fbbad96df0c649d824c03ec680f632d98d))


### Documentation

* illustrate a NOFO Builder rich-text editor ([#1535](https://github.com/HHS/simpler-grants-pdf-builder/issues/1535)) ([45b3fb1](https://github.com/HHS/simpler-grants-pdf-builder/commit/45b3fb14345d71f873fbe82f6dfed3ecab55c5b1))


### Miscellaneous Chores

* bump the python-minor-and-patch group with 2 updates ([#1539](https://github.com/HHS/simpler-grants-pdf-builder/issues/1539)) ([04a92c1](https://github.com/HHS/simpler-grants-pdf-builder/commit/04a92c11b25951dfe79d0c4c6f69cf793a037a9b))


### Code Refactoring

* separate NOFO upload preparation from saving ([#1500](https://github.com/HHS/simpler-grants-pdf-builder/issues/1500)) ([801bd94](https://github.com/HHS/simpler-grants-pdf-builder/commit/801bd94f987971e602a5c114b29498fd5d1c1bbe))

## [3.72.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.71.0...nofos-v3.72.0) (2026-12-13)


### Features

* add compact Step 1 callout option ([#1528](https://github.com/HHS/simpler-grants-pdf-builder/issues/1528)) ([723edf3](https://github.com/HHS/simpler-grants-pdf-builder/commit/723edf373ea2f043f3c7cd24005261477f14b0f3))


### Bug Fixes

* widen the Domain column on mobile in Check links ([#1530](https://github.com/HHS/simpler-grants-pdf-builder/issues/1530)) ([71e4041](https://github.com/HHS/simpler-grants-pdf-builder/commit/71e4041fda49d19cc041438d78447e5d783380e3))


### Documentation

* align public FAQ guidance ([9e1b1c2](https://github.com/HHS/simpler-grants-pdf-builder/commit/9e1b1c23b7d4f22894f67b88190f12692c802a54))
* explain NOFO Builder Markdown content model ([#1533](https://github.com/HHS/simpler-grants-pdf-builder/issues/1533)) ([0dce78d](https://github.com/HHS/simpler-grants-pdf-builder/commit/0dce78ddd516f04839db276202087e4377e02aee))


### Miscellaneous Chores

* bump django from 6.1.3 to 6.1.4 ([3df6dc6](https://github.com/HHS/simpler-grants-pdf-builder/commit/3df6dc616de03827c29495bd59ab45dea4f4096f))

## [3.71.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.70.0...nofos-v3.71.0) (2026-12-11)


### Features

* accept Word files without a synthetic-only prompt in local design ([#1489](https://github.com/HHS/simpler-grants-pdf-builder/issues/1489)) ([ac892e8](https://github.com/HHS/simpler-grants-pdf-builder/commit/ac892e8cb47c45a63dfcdf2f77b906f836a8dd4b))
* add related opportunity numbers to cover pages ([#1526](https://github.com/HHS/simpler-grants-pdf-builder/issues/1526)) ([2550305](https://github.com/HHS/simpler-grants-pdf-builder/commit/2550305a544d7363310d769acb4a7d14ba3764ed))
* add saved readability reporting ([#1492](https://github.com/HHS/simpler-grants-pdf-builder/issues/1492)) ([52c421f](https://github.com/HHS/simpler-grants-pdf-builder/commit/52c421fc20815bf913d178daad895df1635c5ee4))
* edit individual URLs from the external link checker ([#1523](https://github.com/HHS/simpler-grants-pdf-builder/issues/1523)) ([33c9fd0](https://github.com/HHS/simpler-grants-pdf-builder/commit/33c9fd08c85d3f5fe796285c79f7449d7618e933))
* preserve scoped layout styles through design handoff ([#1491](https://github.com/HHS/simpler-grants-pdf-builder/issues/1491)) ([b927c56](https://github.com/HHS/simpler-grants-pdf-builder/commit/b927c5642a191ce70f838dd8d6ed030a40ca7b3a))
* receive signed NOFO design handoffs in configured Builder ([#1480](https://github.com/HHS/simpler-grants-pdf-builder/issues/1480)) ([cc92e10](https://github.com/HHS/simpler-grants-pdf-builder/commit/cc92e10c9c03bc3c36add33b3eb4e4a0eac5ef45))
* return a Builder design file alongside the local preview ([#1499](https://github.com/HHS/simpler-grants-pdf-builder/issues/1499)) ([c8e5da5](https://github.com/HHS/simpler-grants-pdf-builder/commit/c8e5da52fb2e2cbc754b8abb3236bf170e958842))
* scope reports to assigned OpDiv ([#1490](https://github.com/HHS/simpler-grants-pdf-builder/issues/1490)) ([efe13da](https://github.com/HHS/simpler-grants-pdf-builder/commit/efe13da26773cadb3c8c7dd9a99b6d7f99a4c325))
* start a local NOFO design directly from Word ([#1495](https://github.com/HHS/simpler-grants-pdf-builder/issues/1495)) ([8ef98c5](https://github.com/HHS/simpler-grants-pdf-builder/commit/8ef98c5b595a395b2ddf2492d6bb3f28a2072f9f))


### Bug Fixes

* align readability summary cards ([#1496](https://github.com/HHS/simpler-grants-pdf-builder/issues/1496)) ([fa9f8fe](https://github.com/HHS/simpler-grants-pdf-builder/commit/fa9f8fec599c1d58bb7716334d94e5d48b55e963))
* allow page breaks between consecutive notes ([#1519](https://github.com/HHS/simpler-grants-pdf-builder/issues/1519)) ([4567abe](https://github.com/HHS/simpler-grants-pdf-builder/commit/4567abeeb7f117124498285335009c20b691b106))
* catch ordinary design export blockers before applying changes ([#1506](https://github.com/HHS/simpler-grants-pdf-builder/issues/1506)) ([712d536](https://github.com/HHS/simpler-grants-pdf-builder/commit/712d53686cf7e87d3d75acaa1b09540e1ccff9b4))
* correct punctuation in HRSA before you begin page ([#1524](https://github.com/HHS/simpler-grants-pdf-builder/issues/1524)) ([6af851f](https://github.com/HHS/simpler-grants-pdf-builder/commit/6af851f7a3fd5b9452c53fbeb7a03dabdeab8b60))
* import parenthesized standalone note callouts ([#1515](https://github.com/HHS/simpler-grants-pdf-builder/issues/1515)) ([f3ee38d](https://github.com/HHS/simpler-grants-pdf-builder/commit/f3ee38d265a425e49e072134ba3f8e6e8daa5197))
* keep eRA BYB callout on one portrait page ([#1513](https://github.com/HHS/simpler-grants-pdf-builder/issues/1513)) ([64865b0](https://github.com/HHS/simpler-grants-pdf-builder/commit/64865b04a0fa8e134cfb7966fe8f54aaefc637c0))
* pin Builder image to Python 3.14.11 ([#1494](https://github.com/HHS/simpler-grants-pdf-builder/issues/1494)) ([a3cd6ca](https://github.com/HHS/simpler-grants-pdf-builder/commit/a3cd6ca08ae5480bd3857868d2a392d1dfe99c59))
* remove error rate overview card ([#1498](https://github.com/HHS/simpler-grants-pdf-builder/issues/1498)) ([0b6d254](https://github.com/HHS/simpler-grants-pdf-builder/commit/0b6d2544b1a8eb2484308740075232405ccabcd1))
* remove outdated HRSA BYB clause ([#1508](https://github.com/HHS/simpler-grants-pdf-builder/issues/1508)) ([a0fb22a](https://github.com/HHS/simpler-grants-pdf-builder/commit/a0fb22afdfc98504f5191e2ca5e0f25f89126b6f))
* restrict Word download reports to Bloom ([#1497](https://github.com/HHS/simpler-grants-pdf-builder/issues/1497)) ([169480e](https://github.com/HHS/simpler-grants-pdf-builder/commit/169480eeca0b74481b8c466c8817190821b46eb7))
* stop design handoff launcher in Docker ([#1512](https://github.com/HHS/simpler-grants-pdf-builder/issues/1512)) ([06b24f4](https://github.com/HHS/simpler-grants-pdf-builder/commit/06b24f45bdc359d8ab9f164596905b3e11303c45))
* tighten callout body heading spacing ([#1502](https://github.com/HHS/simpler-grants-pdf-builder/issues/1502)) ([e0c62d7](https://github.com/HHS/simpler-grants-pdf-builder/commit/e0c62d768eef2654989e90cb00c1119c45453a6c))


### Documentation

* add pull request body preflight ([#1511](https://github.com/HHS/simpler-grants-pdf-builder/issues/1511)) ([3014271](https://github.com/HHS/simpler-grants-pdf-builder/commit/3014271c7cf8df2a95be41b806049347c0054310))
* correct error rate card evidence ([#1503](https://github.com/HHS/simpler-grants-pdf-builder/issues/1503)) ([bcbacd1](https://github.com/HHS/simpler-grants-pdf-builder/commit/bcbacd1c37d077f468faf94f7e936ee43f0ed355))


### Miscellaneous Chores

* bump the python-minor-and-patch group with 2 updates ([#1475](https://github.com/HHS/simpler-grants-pdf-builder/issues/1475)) ([e66ab07](https://github.com/HHS/simpler-grants-pdf-builder/commit/e66ab074a848bdd508d76a0e0d97f86b73d89aea))
* remove obsolete TODO file ([#1510](https://github.com/HHS/simpler-grants-pdf-builder/issues/1510)) ([c77a02f](https://github.com/HHS/simpler-grants-pdf-builder/commit/c77a02fa403b142e0bcc79ac82f02e294c2ffb3c))


### Tests

* verify the FY27 agent design handoff end to end ([#1487](https://github.com/HHS/simpler-grants-pdf-builder/issues/1487)) ([37e19e0](https://github.com/HHS/simpler-grants-pdf-builder/commit/37e19e018bce3cb694466a76fe2184bded6804ba))

## [3.70.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.69.0...nofos-v3.70.0) (2026-12-08)


### Features

* preserve a bundled cover image in local design handoffs ([#1477](https://github.com/HHS/simpler-grants-pdf-builder/issues/1477)) ([b06fce0](https://github.com/HHS/simpler-grants-pdf-builder/commit/b06fce0f50d0dd73f4010088f1a1aeee99205be8))
* preview and apply local NOFO design proposals ([#1474](https://github.com/HHS/simpler-grants-pdf-builder/issues/1474)) ([e8fa461](https://github.com/HHS/simpler-grants-pdf-builder/commit/e8fa461d3c08651af212ab43032daf385efd39d4))
* preview and review a scoped table border on local candidates ([#1478](https://github.com/HHS/simpler-grants-pdf-builder/issues/1478)) ([2634253](https://github.com/HHS/simpler-grants-pdf-builder/commit/2634253b8786ee6b5cd28836e6a5790df6a32a2c))


### Bug Fixes

* avoid locks during active-time dry runs ([#1476](https://github.com/HHS/simpler-grants-pdf-builder/issues/1476)) ([2f58830](https://github.com/HHS/simpler-grants-pdf-builder/commit/2f58830796632c89b33f6c971d8fcb4153ce7c3e))
* clarify recorded editing time context ([#1482](https://github.com/HHS/simpler-grants-pdf-builder/issues/1482)) ([fa7d918](https://github.com/HHS/simpler-grants-pdf-builder/commit/fa7d9187f63a6cb2ad8db61ff6db3a8a48a960bb))
* distinguish FDA help callouts ([#1479](https://github.com/HHS/simpler-grants-pdf-builder/issues/1479)) ([ec0df47](https://github.com/HHS/simpler-grants-pdf-builder/commit/ec0df47c78085fdc78aed35be7ec276cd3b57af3))
* exclude Bloomworks and staging downloads from the first-download end point ([#1483](https://github.com/HHS/simpler-grants-pdf-builder/issues/1483)) ([23b09df](https://github.com/HHS/simpler-grants-pdf-builder/commit/23b09dfd793a0ff15c06b23d8c0eeea3ef65d28a))
* preserve section styles when toggling full-width tables ([#1473](https://github.com/HHS/simpler-grants-pdf-builder/issues/1473)) ([31f0cb1](https://github.com/HHS/simpler-grants-pdf-builder/commit/31f0cb118e1e2ea3a8930c40efc0efea4740aa24))


### Documentation

* record literal bullet pilot evidence ([#1472](https://github.com/HHS/simpler-grants-pdf-builder/issues/1472)) ([f462e53](https://github.com/HHS/simpler-grants-pdf-builder/commit/f462e53771e28be748f34a632fdfe0f54ecdd74d))

## [3.69.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.68.0...nofos-v3.69.0) (2026-12-06)


### Features

* add human-confirmed NOFO design JSON handoff ([#1459](https://github.com/HHS/simpler-grants-pdf-builder/issues/1459)) ([d8367ec](https://github.com/HHS/simpler-grants-pdf-builder/commit/d8367ec182896d495c2ec0c4f4ecaccf79b5dcca))
* complete the synthetic local design handoff and discard workflow ([#1463](https://github.com/HHS/simpler-grants-pdf-builder/issues/1463)) ([0e35e0b](https://github.com/HHS/simpler-grants-pdf-builder/commit/0e35e0bf3ad97bc4ce804baeb058d5accf7ee3ed))
* hand off the current synthetic FY27 design ([#1461](https://github.com/HHS/simpler-grants-pdf-builder/issues/1461)) ([ba35431](https://github.com/HHS/simpler-grants-pdf-builder/commit/ba35431b08a55ad2cf0b6b8f4736d29040b60bcb))
* record explicit local NOFO design acceptance ([#1462](https://github.com/HHS/simpler-grants-pdf-builder/issues/1462)) ([eb248ea](https://github.com/HHS/simpler-grants-pdf-builder/commit/eb248eacdced1143d6c98e1465c7095655f1ce20))


### Bug Fixes

* align print buttons across Builder metrics reports ([#1467](https://github.com/HHS/simpler-grants-pdf-builder/issues/1467)) ([af382da](https://github.com/HHS/simpler-grants-pdf-builder/commit/af382da35f55f0fbf2689018fe2eaa09155ceff4))
* apply standard page breaks in the local design pilot ([#1460](https://github.com/HHS/simpler-grants-pdf-builder/issues/1460)) ([c8c1936](https://github.com/HHS/simpler-grants-pdf-builder/commit/c8c19367be27bba53834dabf0b08e88f1c95b6f6))
* centre the site menu Close button, separate the Account label and stop stale stylesheets ([#1456](https://github.com/HHS/simpler-grants-pdf-builder/issues/1456)) ([6e03234](https://github.com/HHS/simpler-grants-pdf-builder/commit/6e03234cb2f0b9ced7cc0e3c5e0833d66af9e5c2))
* scope metrics backfills to the reporting window ([9367e52](https://github.com/HHS/simpler-grants-pdf-builder/commit/9367e52b5ce12c14976a36c57e0b781fc6039af6))
* standardize sign-in copy and header cues ([#1458](https://github.com/HHS/simpler-grants-pdf-builder/issues/1458)) ([830ae2e](https://github.com/HHS/simpler-grants-pdf-builder/commit/830ae2ee906ee1ca5c890d2f2e91e350ac0ece4d))
* update filelock security dependency ([#1469](https://github.com/HHS/simpler-grants-pdf-builder/issues/1469)) ([4d89280](https://github.com/HHS/simpler-grants-pdf-builder/commit/4d89280d979354bd47cadd9949a4089d56e6f62b))


### Documentation

* explain NOFO Builder’s role in Grants.gov modernization ([#1466](https://github.com/HHS/simpler-grants-pdf-builder/issues/1466)) ([2593e81](https://github.com/HHS/simpler-grants-pdf-builder/commit/2593e81ec20b31f8b6262c3a147fd2e182c8e5a2))
* refresh the NOFO Builder README ([#1465](https://github.com/HHS/simpler-grants-pdf-builder/issues/1465)) ([46fc73c](https://github.com/HHS/simpler-grants-pdf-builder/commit/46fc73c6d36eb8bd318aa415d188ec0240eb967a))

## [3.68.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.67.0...nofos-v3.68.0) (2026-12-03)


### Features

* add a site menu to the header and link the Readability Checker ([#1454](https://github.com/HHS/simpler-grants-pdf-builder/issues/1454)) ([7b41431](https://github.com/HHS/simpler-grants-pdf-builder/commit/7b414315593e72c9a3b352920347f9fa2e5c708b))

## [3.67.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.66.0...nofos-v3.67.0) (2026-12-02)


### Features

* add recorded editing time from import to first PDF download ([#1450](https://github.com/HHS/simpler-grants-pdf-builder/issues/1450)) ([105e9cf](https://github.com/HHS/simpler-grants-pdf-builder/commit/105e9cff6bb53ee8fdf08af736bd5849c45e0355))
* save applicant notes as note callouts ([#1437](https://github.com/HHS/simpler-grants-pdf-builder/issues/1437)) ([#1438](https://github.com/HHS/simpler-grants-pdf-builder/issues/1438)) ([1f7c527](https://github.com/HHS/simpler-grants-pdf-builder/commit/1f7c527073f07be4139f5760d6a530008c669311))


### Bug Fixes

* distinguish ONC questions callouts ([#1444](https://github.com/HHS/simpler-grants-pdf-builder/issues/1444)) ([542a68a](https://github.com/HHS/simpler-grants-pdf-builder/commit/542a68a5ab902fe7e162f26e1c92ba989989cb3e))
* measure time to first PDF from import to the first Download PDF ([#1449](https://github.com/HHS/simpler-grants-pdf-builder/issues/1449)) ([4c95da7](https://github.com/HHS/simpler-grants-pdf-builder/commit/4c95da7546e5466e650fca9fc647a1decb25cd79))
* scope Windows tarfile finding out of Linux Builder scans ([#1445](https://github.com/HHS/simpler-grants-pdf-builder/issues/1445)) ([043d4f3](https://github.com/HHS/simpler-grants-pdf-builder/commit/043d4f3877bf001b4a69440140a122fa534700dc))
* upgrade zstd and shadow packages in the Builder image ([#1435](https://github.com/HHS/simpler-grants-pdf-builder/issues/1435)) ([344046a](https://github.com/HHS/simpler-grants-pdf-builder/commit/344046a3dc141afe7247975958bbb706eda36625))


### Documentation

* spike active staff time from import to first PDF download ([#1446](https://github.com/HHS/simpler-grants-pdf-builder/issues/1446)) ([#1447](https://github.com/HHS/simpler-grants-pdf-builder/issues/1447)) ([5392f89](https://github.com/HHS/simpler-grants-pdf-builder/commit/5392f894034ba2b72abad3f98c7bc6cacdc5d3ea))


### Miscellaneous Chores

* bump the python-minor-and-patch group with 2 updates ([#1441](https://github.com/HHS/simpler-grants-pdf-builder/issues/1441)) ([3b1fdf3](https://github.com/HHS/simpler-grants-pdf-builder/commit/3b1fdf381b712616385852cc5f9252b895c67a83))

## [3.66.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.65.0...nofos-v3.66.0) (2026-11-25)


### Features

* add Word downloads metrics page ([#1434](https://github.com/HHS/simpler-grants-pdf-builder/issues/1434)) ([041a200](https://github.com/HHS/simpler-grants-pdf-builder/commit/041a2004187583bb31d8f3a72f1d40d96746cdfb))
* record Word download attempts for usage metrics ([#1433](https://github.com/HHS/simpler-grants-pdf-builder/issues/1433)) ([09d7ebd](https://github.com/HHS/simpler-grants-pdf-builder/commit/09d7ebdc2af33805610b7c1c5a0496ebe06469ec))


### Bug Fixes

* clear readability checker usage records on deploy ([#1429](https://github.com/HHS/simpler-grants-pdf-builder/issues/1429)) ([901f4d5](https://github.com/HHS/simpler-grants-pdf-builder/commit/901f4d5514db012e020383eb280b9fda2ac19b84))

## [3.65.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.64.0...nofos-v3.65.0) (2026-11-24)


### Features

* add command to clear readability checker usage records ([#1428](https://github.com/HHS/simpler-grants-pdf-builder/issues/1428)) ([7e163d4](https://github.com/HHS/simpler-grants-pdf-builder/commit/7e163d49313893bf1edcaca85fe82cf86ab5f95f))
* add OASH group and draft portrait theme ([#1423](https://github.com/HHS/simpler-grants-pdf-builder/issues/1423)) ([3f98abc](https://github.com/HHS/simpler-grants-pdf-builder/commit/3f98abc967f50e7f18c6664f8f7e046716ae7508))


### Bug Fixes

* preserve FY27 introductions through Word bookmark cleanup ([#1424](https://github.com/HHS/simpler-grants-pdf-builder/issues/1424)) ([16cd333](https://github.com/HHS/simpler-grants-pdf-builder/commit/16cd33321b217946720b76dfba32af63b841927b))
* preserve FY27 Key facts label spacing ([9d856f9](https://github.com/HHS/simpler-grants-pdf-builder/commit/9d856f978ad97f6b503b4946cd43884a60e55e90))


### Documentation

* diagram the readability Word export flow ([#1420](https://github.com/HHS/simpler-grants-pdf-builder/issues/1420)) ([4d35ecc](https://github.com/HHS/simpler-grants-pdf-builder/commit/4d35ecc5da374322b4e0450eb2f3902ac3c0bd9d))


### Miscellaneous Chores

* **main:** release nofos 3.64.0 ([#1418](https://github.com/HHS/simpler-grants-pdf-builder/issues/1418)) ([48c3d5b](https://github.com/HHS/simpler-grants-pdf-builder/commit/48c3d5b347efdb5cf08eb580416d64a99be4a89e))

## [3.64.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.63.3...nofos-v3.64.0) (2026-11-21)


### Features

* add Word downloads for readability metrics ([#1413](https://github.com/HHS/simpler-grants-pdf-builder/issues/1413)) ([cf0613f](https://github.com/HHS/simpler-grants-pdf-builder/commit/cf0613f58a7395f4533c3dfceeea11032af0a6b8))
* link to the Readability Checker from NOFO import ([#1416](https://github.com/HHS/simpler-grants-pdf-builder/issues/1416)) ([651f84f](https://github.com/HHS/simpler-grants-pdf-builder/commit/651f84fb094a14a81ace877a28cc605e75563349))


### Bug Fixes

* align Builder word count target with FY27 guidance ([#1410](https://github.com/HHS/simpler-grants-pdf-builder/issues/1410)) ([d8aaa65](https://github.com/HHS/simpler-grants-pdf-builder/commit/d8aaa657a4e8581aa4a5a7da4e21051cdfd7755e))
* use upstream links in the PR checklist ([#1414](https://github.com/HHS/simpler-grants-pdf-builder/issues/1414)) ([f1ca9ee](https://github.com/HHS/simpler-grants-pdf-builder/commit/f1ca9ee3bda05f49f99c44990dccbea8bce9a9fc))


### Documentation

* add GrabzIt Word export runbook ([#1415](https://github.com/HHS/simpler-grants-pdf-builder/issues/1415)) ([e3d3450](https://github.com/HHS/simpler-grants-pdf-builder/commit/e3d345044cd38b8955aab56e4988fb15dce15194))


### Continuous Integration

* track Word export hostname and validation helpers ([#1417](https://github.com/HHS/simpler-grants-pdf-builder/issues/1417)) ([8009685](https://github.com/HHS/simpler-grants-pdf-builder/commit/80096857ed1a2402e3700cdb130788af21adca04))

## [3.63.3](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.63.2...nofos-v3.63.3) (2026-11-19)


### Bug Fixes

* import Basic information callout titles as headings ([#1406](https://github.com/HHS/simpler-grants-pdf-builder/issues/1406)) ([8a785fe](https://github.com/HHS/simpler-grants-pdf-builder/commit/8a785fe5bddc385318880f0cb9aa8cfe38d37ed2))
* jump to subsections from email link warnings ([#1409](https://github.com/HHS/simpler-grants-pdf-builder/issues/1409)) ([88e542e](https://github.com/HHS/simpler-grants-pdf-builder/commit/88e542e4ef5cb9030d8a6052a7a7a217cf5551b2))

## [3.63.2](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.63.1...nofos-v3.63.2) (2026-11-18)


### Bug Fixes

* align ONC body callout with published palette ([#1403](https://github.com/HHS/simpler-grants-pdf-builder/issues/1403)) ([ff70a31](https://github.com/HHS/simpler-grants-pdf-builder/commit/ff70a31f4f55b435847f252bdf8f57e1962b165e))
* restore FDA step navigation and table styling ([#1402](https://github.com/HHS/simpler-grants-pdf-builder/issues/1402)) ([38518b7](https://github.com/HHS/simpler-grants-pdf-builder/commit/38518b7b11a6c70fe534e3785cc3650be79b6d9b))
* restore ONC step navigation and table styling ([#1399](https://github.com/HHS/simpler-grants-pdf-builder/issues/1399)) ([c90a137](https://github.com/HHS/simpler-grants-pdf-builder/commit/c90a1370cb029cab39b5bb48f6faeb0b00b21d5e))
* use the full FDA logo on NOFO covers ([#1404](https://github.com/HHS/simpler-grants-pdf-builder/issues/1404)) ([77389e4](https://github.com/HHS/simpler-grants-pdf-builder/commit/77389e428f2e7788dd09864a5fb09eba01df8c99))


### Documentation

* add an OpDiv theme onboarding checklist ([#1405](https://github.com/HHS/simpler-grants-pdf-builder/issues/1405)) ([293996c](https://github.com/HHS/simpler-grants-pdf-builder/commit/293996cb7c6065b2912832e34b41c1c911c790c3))


### Miscellaneous Chores

* scope temporary Grype exceptions to Python 3.14.10 ([b771149](https://github.com/HHS/simpler-grants-pdf-builder/commit/b77114911844c6af0e229886123f1b754818284d))

## [3.63.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.63.0...nofos-v3.63.1) (2026-11-17)


### Bug Fixes

* set eRA BYB for SAMHSA Word imports ([947f1b6](https://github.com/HHS/simpler-grants-pdf-builder/commit/947f1b628ea84867a55a7ef23d409e2c702a93aa))
* show the contact icon in inline help callouts ([#1393](https://github.com/HHS/simpler-grants-pdf-builder/issues/1393)) ([98f9a85](https://github.com/HHS/simpler-grants-pdf-builder/commit/98f9a8514a128af6fccb549240ba553364d959da))


### Documentation

* reconcile revised AS exchange requirements and validation ([#1398](https://github.com/HHS/simpler-grants-pdf-builder/issues/1398)) ([4d4eb16](https://github.com/HHS/simpler-grants-pdf-builder/commit/4d4eb16ea0e30df6b902840966841645523def0d))
* record SAMHSA Word import pilot results ([#1396](https://github.com/HHS/simpler-grants-pdf-builder/issues/1396)) ([60135d8](https://github.com/HHS/simpler-grants-pdf-builder/commit/60135d8de93a3edf8158679780cfea6d5a3069cb))

## [3.63.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.62.2...nofos-v3.63.0) (2026-11-17)


### Features

* onboard FDA with a draft portrait theme ([#1383](https://github.com/HHS/simpler-grants-pdf-builder/issues/1383)) ([d7e0f8a](https://github.com/HHS/simpler-grants-pdf-builder/commit/d7e0f8a9c2dd7c9081fa41f461e327b16f6a474b))
* standardize HRSA expense table widths on import ([#1379](https://github.com/HHS/simpler-grants-pdf-builder/issues/1379)) ([e3de507](https://github.com/HHS/simpler-grants-pdf-builder/commit/e3de507c26d64c4f70772fbf4a70fa75a32a7f1f))


### Documentation

* clarify Readability Checker launch readiness ([13d29aa](https://github.com/HHS/simpler-grants-pdf-builder/commit/13d29aa09255ed2b7ce135811e322d8f217ddcd4))
* clarify Readability Checker pilot launch steps ([b421b43](https://github.com/HHS/simpler-grants-pdf-builder/commit/b421b43ae1769dc83875b120975cb68bc449c0b5))
* document the AI contribution evaluation pilot ([#1381](https://github.com/HHS/simpler-grants-pdf-builder/issues/1381)) ([a8042b0](https://github.com/HHS/simpler-grants-pdf-builder/commit/a8042b09a7909cbbd4868995a88ce8fc413d8b40))
* enroll import evaluation tasks as they arise ([#1386](https://github.com/HHS/simpler-grants-pdf-builder/issues/1386)) ([aa0fdc3](https://github.com/HHS/simpler-grants-pdf-builder/commit/aa0fdc362b86cd921c1a8188019e412cb7fc30d3))
* record completed Readability Checker verification ([164f357](https://github.com/HHS/simpler-grants-pdf-builder/commit/164f35733f7afb428ef7712b1ada9bc6fd2f4ff2))
* record firewall masking deferral in launch readiness ([18804ba](https://github.com/HHS/simpler-grants-pdf-builder/commit/18804ba3dfdd24149a3cfa0a5b2a4621fdda652c))
* record the first AI contribution evaluation dry run ([#1384](https://github.com/HHS/simpler-grants-pdf-builder/issues/1384)) ([7052477](https://github.com/HHS/simpler-grants-pdf-builder/commit/705247700e87a69fb7fd33685ba4dcb96dcb36df))
* record the Word email link evaluation dry run ([#1385](https://github.com/HHS/simpler-grants-pdf-builder/issues/1385)) ([22edd97](https://github.com/HHS/simpler-grants-pdf-builder/commit/22edd97ee8ae9b769af657a6d2dfa6aac093d155))
* streamline Readability Checker launch review ([c9463a4](https://github.com/HHS/simpler-grants-pdf-builder/commit/c9463a4dbca4dc443f172adcfe20cf7b6a9e4812))


### Miscellaneous Chores

* bump the python-minor-and-patch group with 4 updates ([#1380](https://github.com/HHS/simpler-grants-pdf-builder/issues/1380)) ([41a54ff](https://github.com/HHS/simpler-grants-pdf-builder/commit/41a54ff85eb8cbdbf32ff43b1b6fb533742b708e))

## [3.62.2](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.62.1...nofos-v3.62.2) (2026-11-16)


### Bug Fixes

* link the footer to the HHS Digital Accessibility Statement ([#1377](https://github.com/HHS/simpler-grants-pdf-builder/issues/1377)) ([8951539](https://github.com/HHS/simpler-grants-pdf-builder/commit/89515390813c600d2c62b354e350fe2204b59537))
* use the HHS favicon across the PDF Builder ([#1373](https://github.com/HHS/simpler-grants-pdf-builder/issues/1373)) ([8b7f3c2](https://github.com/HHS/simpler-grants-pdf-builder/commit/8b7f3c2fd0214d85e78567c96ebc9ad147741ecc))

## [3.62.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.62.0...nofos-v3.62.1) (2026-11-15)


### Documentation

* make readability readiness doc scannable for leadership ([#1370](https://github.com/HHS/simpler-grants-pdf-builder/issues/1370)) ([4ea57e6](https://github.com/HHS/simpler-grants-pdf-builder/commit/4ea57e6f9862ee4dbb858e0c428ccc14e4bc3431))
* say both Readability Checker switches must be off to pause all uploads ([#1372](https://github.com/HHS/simpler-grants-pdf-builder/issues/1372)) ([f6ad2b9](https://github.com/HHS/simpler-grants-pdf-builder/commit/f6ad2b9fe9a01a051ae68d86372abd1318345ae9))

## [3.62.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.61.0...nofos-v3.62.0) (2026-11-15)


### Features

* serve the Readability Checker from one URL and retire the pilot route ([#1368](https://github.com/HHS/simpler-grants-pdf-builder/issues/1368)) ([4bb3821](https://github.com/HHS/simpler-grants-pdf-builder/commit/4bb38215e9166ab8e78ccc5f2be39bf94b0cc1d3))

## [3.61.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.60.0...nofos-v3.61.0) (2026-11-15)


### Features

* adopt hhs-nofo-metrics 0.8.1 for Word readability scope ([#1366](https://github.com/HHS/simpler-grants-pdf-builder/issues/1366)) ([b0ea20b](https://github.com/HHS/simpler-grants-pdf-builder/commit/b0ea20bb04d86bdffbf2c3e4eb2c888eeb332e96))
* show recognized Word readability exclusions ([#1350](https://github.com/HHS/simpler-grants-pdf-builder/issues/1350)) ([d0ac018](https://github.com/HHS/simpler-grants-pdf-builder/commit/d0ac01821c13fd4c9206a9686a0f3eda8ea17681))


### Bug Fixes

* show Readability Checker values with the panel's precision ([#1365](https://github.com/HHS/simpler-grants-pdf-builder/issues/1365)) ([9046f0c](https://github.com/HHS/simpler-grants-pdf-builder/commit/9046f0cf00ba3dd88fef5e94ec6f64d72159e7b5))


### Continuous Integration

* require DOCX_EXPORT.md updates for Word export changes ([#1363](https://github.com/HHS/simpler-grants-pdf-builder/issues/1363)) ([613a328](https://github.com/HHS/simpler-grants-pdf-builder/commit/613a328afa43029f71573c737d6b9091eaf494cc))

## [3.60.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.59.1...nofos-v3.60.0) (2026-11-15)


### Features

* standardize note paragraphs in imported NOFOs ([#1349](https://github.com/HHS/simpler-grants-pdf-builder/issues/1349)) ([512162e](https://github.com/HHS/simpler-grants-pdf-builder/commit/512162e7bc638ab53dc2c2c872d00d06ad7c6d8c))
* support Word uploads in the public Readability Checker ([5510343](https://github.com/HHS/simpler-grants-pdf-builder/commit/55103431de0ea5f1fadeeeaafd2361fb5156ef0d))


### Bug Fixes

* keep unmarked scoring-table point values on one line ([#1357](https://github.com/HHS/simpler-grants-pdf-builder/issues/1357)) ([0bf182e](https://github.com/HHS/simpler-grants-pdf-builder/commit/0bf182e6dccb03bbfa4f85cf5c41e74cd86b89a0))
* keep Word export result in memory and fix lint on main ([#1356](https://github.com/HHS/simpler-grants-pdf-builder/issues/1356)) ([f165324](https://github.com/HHS/simpler-grants-pdf-builder/commit/f16532491d014252b81da1df7be4d2dc98d21c9c))
* omit duplicate tagline subsection from Step 1 on import ([#1328](https://github.com/HHS/simpler-grants-pdf-builder/issues/1328)) ([5bf4458](https://github.com/HHS/simpler-grants-pdf-builder/commit/5bf44584f4378d8df9388085a51738d15207e114))
* send Word export logs to the console in deployed environments ([#1354](https://github.com/HHS/simpler-grants-pdf-builder/issues/1354)) ([b659298](https://github.com/HHS/simpler-grants-pdf-builder/commit/b659298fe611b604e33bc21892fd126348336ff7))


### Documentation

* document Word (DOCX) export data flow and storage ([#1352](https://github.com/HHS/simpler-grants-pdf-builder/issues/1352)) ([abbcbf3](https://github.com/HHS/simpler-grants-pdf-builder/commit/abbcbf3da7be7954b3361a5dcdffe99ce49567e1))
* index Readability Checker launch evidence ([#1359](https://github.com/HHS/simpler-grants-pdf-builder/issues/1359)) ([52ffb20](https://github.com/HHS/simpler-grants-pdf-builder/commit/52ffb200134e58b7653c52b9b799c119dd3b1837))
* record Readability Checker upload format decision ([98a249c](https://github.com/HHS/simpler-grants-pdf-builder/commit/98a249ca95f244d8304de018383b894dfc0b073c))

## [Unreleased]

### Bug Fixes

* Preserve applicant instructions that follow a duplicate Step 1 tagline in Word imports and re-imports ([#1327](https://github.com/HHS/simpler-grants-pdf-builder/issues/1327)).

## [3.59.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.59.0...nofos-v3.59.1) (2026-11-13)


### Bug Fixes

* remove readability panel Recalculate button, show Try again only on failure ([#1346](https://github.com/HHS/simpler-grants-pdf-builder/issues/1346)) ([e46014e](https://github.com/HHS/simpler-grants-pdf-builder/commit/e46014eabe277f95c5288f00f204080fb1577156))

## [3.59.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.58.1...nofos-v3.59.0) (2026-11-13)


### Features

* add Office of Grants and HHS policy link rows to the footer ([#1344](https://github.com/HHS/simpler-grants-pdf-builder/issues/1344)) ([144f057](https://github.com/HHS/simpler-grants-pdf-builder/commit/144f057e1d1501766cfa5345aa168c37dcd78a16))


### Miscellaneous Chores

* bump soupsieve from 2.9.2 to 4.0 ([#1342](https://github.com/HHS/simpler-grants-pdf-builder/issues/1342)) ([83fdc9a](https://github.com/HHS/simpler-grants-pdf-builder/commit/83fdc9a686aa46e3108a5f4c034b69c86874eec2))

## [3.58.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.58.0...nofos-v3.58.1) (2026-11-12)


### Bug Fixes

* ignore CVE-2026-119170 for Python 3.14.10 in Grype scan ([#1338](https://github.com/HHS/simpler-grants-pdf-builder/issues/1338)) ([8c62497](https://github.com/HHS/simpler-grants-pdf-builder/commit/8c624979d3787a702abb09b27d17c14c820e4606))
* show Readability Checker upload notice as a slim info alert above the file input ([#1332](https://github.com/HHS/simpler-grants-pdf-builder/issues/1332)) ([9989781](https://github.com/HHS/simpler-grants-pdf-builder/commit/9989781f1b5bb12401cff7698c1b2dd484ef78cd))
* stack Readability Checker and Builder footer links in one column on small screens ([#1340](https://github.com/HHS/simpler-grants-pdf-builder/issues/1340)) ([32e99f8](https://github.com/HHS/simpler-grants-pdf-builder/commit/32e99f8394245ff0957c2cc55d79c02d13a802d9))

## [3.58.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.57.1...nofos-v3.58.0) (2026-11-12)


### Features

* onboard ONC with a group and branded NOFO theme ([#1324](https://github.com/HHS/simpler-grants-pdf-builder/issues/1324)) ([13617f2](https://github.com/HHS/simpler-grants-pdf-builder/commit/13617f221c426fe76ed8eba394784f0e7dbd997a))
* warn when subsection email addresses need links ([#1320](https://github.com/HHS/simpler-grants-pdf-builder/issues/1320)) ([68cf22c](https://github.com/HHS/simpler-grants-pdf-builder/commit/68cf22caa65a48b85d37c44824c7633c73c9c719))


### Bug Fixes

* link NOFO Builder header on the public Readability Checker ([#1334](https://github.com/HHS/simpler-grants-pdf-builder/issues/1334)) ([4b33ac5](https://github.com/HHS/simpler-grants-pdf-builder/commit/4b33ac52b26cf07f85bc71cdcf04ad118f045ffa))


### Documentation

* add a Readability Checker launch risk and response plan ([#1319](https://github.com/HHS/simpler-grants-pdf-builder/issues/1319)) ([ec8862b](https://github.com/HHS/simpler-grants-pdf-builder/commit/ec8862b58d7234072d1f55d7b4876fb0d216df18))
* clarify AS November 10 integration assumptions ([#1323](https://github.com/HHS/simpler-grants-pdf-builder/issues/1323)) ([1777bda](https://github.com/HHS/simpler-grants-pdf-builder/commit/1777bda3e570d4d1f83867647713ae01dfa4f8f6))
* record Readability Checker dev storage evidence ([#1322](https://github.com/HHS/simpler-grants-pdf-builder/issues/1322)) ([c5aee10](https://github.com/HHS/simpler-grants-pdf-builder/commit/c5aee10ec63b4cde554046f03331517787a7977d))
* record signed-out dev logging evidence ([#1325](https://github.com/HHS/simpler-grants-pdf-builder/issues/1325)) ([5831b6f](https://github.com/HHS/simpler-grants-pdf-builder/commit/5831b6f878e50592126e35fe4902d635ccecdcba))

## [3.57.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.57.0...nofos-v3.57.1) (2026-11-09)


### Bug Fixes

* preserve empty note headings with reference evidence ([#1305](https://github.com/HHS/simpler-grants-pdf-builder/issues/1305)) ([780b2a6](https://github.com/HHS/simpler-grants-pdf-builder/commit/780b2a6c5951482bd789331448ccc259bedbb1fb))
* reclaim abandoned Readability Checker uploads ([9b0817f](https://github.com/HHS/simpler-grants-pdf-builder/commit/9b0817f973cd355dd6d66a11366c99280d9b26ad))
* show PDF Contents layout in NOFO theme summary ([#1309](https://github.com/HHS/simpler-grants-pdf-builder/issues/1309)) ([4dfd10d](https://github.com/HHS/simpler-grants-pdf-builder/commit/4dfd10db709b5def66f20f5dc28d57f01bf5ef7f))
* upgrade zlib in the Builder image ([872cf9a](https://github.com/HHS/simpler-grants-pdf-builder/commit/872cf9acf635507e9f0754808dccd21f1beb05cf))


### Documentation

* clarify Readability Checker 429 responses ([74eed50](https://github.com/HHS/simpler-grants-pdf-builder/commit/74eed5047ca653f2b1e1844c692d17bd358567f0))
* reconcile November 9 AS requirements proposal ([#1318](https://github.com/HHS/simpler-grants-pdf-builder/issues/1318)) ([8e660d2](https://github.com/HHS/simpler-grants-pdf-builder/commit/8e660d2580072376b242b1ef1d7bc0fabf8fc68a))
* record dev PDF Contents validation ([#1306](https://github.com/HHS/simpler-grants-pdf-builder/issues/1306)) ([00018e5](https://github.com/HHS/simpler-grants-pdf-builder/commit/00018e58c5bb4bf467cb3c15e061f32f7c72299e))


### Miscellaneous Chores

* bump the python-minor-and-patch group with 3 updates ([#1314](https://github.com/HHS/simpler-grants-pdf-builder/issues/1314)) ([1c03e89](https://github.com/HHS/simpler-grants-pdf-builder/commit/1c03e89babacebad0946aa66afb80a29750dc76c))


### Continuous Integration

* exempt automated release PRs from description lint ([#1308](https://github.com/HHS/simpler-grants-pdf-builder/issues/1308)) ([721cf38](https://github.com/HHS/simpler-grants-pdf-builder/commit/721cf388076185b75a4c4af2aa55099c9ec370be))
* exempt Dependabot PRs from description lint ([#1317](https://github.com/HHS/simpler-grants-pdf-builder/issues/1317)) ([04e0497](https://github.com/HHS/simpler-grants-pdf-builder/commit/04e0497e10cec976fee06ee563c52250a8b1225f))

## [3.57.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.56.2...nofos-v3.57.0) (2026-11-06)


### Features

* add bounded local design fidelity evidence ([#1164](https://github.com/HHS/simpler-grants-pdf-builder/issues/1164)) ([8dc3b0c](https://github.com/HHS/simpler-grants-pdf-builder/commit/8dc3b0c4ec5ef8bb0cd0934420753bf4b015486a))
* add FY27 portrait PDF Contents layouts ([#1294](https://github.com/HHS/simpler-grants-pdf-builder/issues/1294)) ([681c4e6](https://github.com/HHS/simpler-grants-pdf-builder/commit/681c4e6600275c6935fb8e00ebc45410e98c8c67))
* add NOFO group filters for Bloom users ([#1275](https://github.com/HHS/simpler-grants-pdf-builder/issues/1275)) ([afb3b59](https://github.com/HHS/simpler-grants-pdf-builder/commit/afb3b5957954816169dfc67dd533449144f90b45))
* trace recognized Metadata consumption ([#1165](https://github.com/HHS/simpler-grants-pdf-builder/issues/1165)) ([75de4b0](https://github.com/HHS/simpler-grants-pdf-builder/commit/75de4b00189659cc6fb011ab7d72a1ba3c5bfd13))


### Bug Fixes

* align Readability Checker PDF limits at 5 MiB ([#1287](https://github.com/HHS/simpler-grants-pdf-builder/issues/1287)) ([51c8550](https://github.com/HHS/simpler-grants-pdf-builder/commit/51c8550ce1d58571955275030f32442c0b5daa44))
* allow analysis of PDFs at the 5 MiB limit ([d08450b](https://github.com/HHS/simpler-grants-pdf-builder/commit/d08450bcebdfabf7feba7596488d2a4962c74c43))
* consolidate endnote warnings and support repeated manual references ([#1282](https://github.com/HHS/simpler-grants-pdf-builder/issues/1282)) ([b82b71f](https://github.com/HHS/simpler-grants-pdf-builder/commit/b82b71fa10abdb7b61cceb73399a403dd75f3d43))
* default SAMHSA imports to text-only covers ([#1285](https://github.com/HHS/simpler-grants-pdf-builder/issues/1285)) ([92f1753](https://github.com/HHS/simpler-grants-pdf-builder/commit/92f1753d4922876d8af3eb3227fe8d212a03b563))
* install Trivy from verified GitHub release ([#1279](https://github.com/HHS/simpler-grants-pdf-builder/issues/1279)) ([a948dbe](https://github.com/HHS/simpler-grants-pdf-builder/commit/a948dbe27a6d80aa0e46ca3dba7c0649885ecb6b))
* Remove isolated bold from trailing punctuation on NOFO import ([#1289](https://github.com/HHS/simpler-grants-pdf-builder/issues/1289)) ([0a90923](https://github.com/HHS/simpler-grants-pdf-builder/commit/0a90923bd0c613bfdaa9beabae0eec9ec8b879dc))
* restore Word email links on import ([#1290](https://github.com/HHS/simpler-grants-pdf-builder/issues/1290)) ([0590543](https://github.com/HHS/simpler-grants-pdf-builder/commit/05905430a1f460c9c3a8f58522d8c57e462c5e21))
* select CMS Light for CMS OpDiv imports ([#1277](https://github.com/HHS/simpler-grants-pdf-builder/issues/1277)) ([8b5b637](https://github.com/HHS/simpler-grants-pdf-builder/commit/8b5b6377371310861be9fc3cb4432aedef6ae7fc))
* update HRSA Before You Begin requirements wording ([#1295](https://github.com/HHS/simpler-grants-pdf-builder/issues/1295)) ([74163dc](https://github.com/HHS/simpler-grants-pdf-builder/commit/74163dcf382a2807d214c29b345c965aff070b33))


### Documentation

* clarify how to track actionable review findings ([#1293](https://github.com/HHS/simpler-grants-pdf-builder/issues/1293)) ([3f7bfb1](https://github.com/HHS/simpler-grants-pdf-builder/commit/3f7bfb157baf9b1f34144ebc42e46a2e09a479ca))
* propose bounded AS Word retrieval and delivery plan ([#1280](https://github.com/HHS/simpler-grants-pdf-builder/issues/1280)) ([b0dd1e2](https://github.com/HHS/simpler-grants-pdf-builder/commit/b0dd1e24376db4c602d40428b7c41745d0d9ed09))


### Miscellaneous Chores

* mirror approved scoped Python runtime exception ([#1284](https://github.com/HHS/simpler-grants-pdf-builder/issues/1284)) ([6c76a47](https://github.com/HHS/simpler-grants-pdf-builder/commit/6c76a47660bfd8085e736e12ed5fbc9b44fbd8c5))

## [3.56.2](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.56.1...nofos-v3.56.2) (2026-11-03)


### Bug Fixes

* default CDC imports to CDC Portrait ([#1269](https://github.com/HHS/simpler-grants-pdf-builder/issues/1269)) ([d41a957](https://github.com/HHS/simpler-grants-pdf-builder/commit/d41a9571d5e754a24c2eaaab557fba07652f8428))
* default IHS imports to the IHS light theme ([#1261](https://github.com/HHS/simpler-grants-pdf-builder/issues/1261)) ([3c1e035](https://github.com/HHS/simpler-grants-pdf-builder/commit/3c1e0351ea0096f06452179cea36cd93c4726616))
* Read PDF metadata after Assistance listing fields ([#1272](https://github.com/HHS/simpler-grants-pdf-builder/issues/1272)) ([478b60c](https://github.com/HHS/simpler-grants-pdf-builder/commit/478b60c14a15431860ce6a5e8b4e0c16a93b6999))


### Documentation

* add a shared agent workflow for drafting GitHub issues ([#1267](https://github.com/HHS/simpler-grants-pdf-builder/issues/1267)) ([50b22f4](https://github.com/HHS/simpler-grants-pdf-builder/commit/50b22f44c643de5288db4330590a187d4511140d))
* allow agents to file issues when asked ([#1273](https://github.com/HHS/simpler-grants-pdf-builder/issues/1273)) ([52be4d7](https://github.com/HHS/simpler-grants-pdf-builder/commit/52be4d70550a704f5a7202ee1d2a7f2d3e9ddb26))
* compare FY27 contents layout prototypes ([#1264](https://github.com/HHS/simpler-grants-pdf-builder/issues/1264)) ([e038ba7](https://github.com/HHS/simpler-grants-pdf-builder/commit/e038ba780a28151db3d6b05abfeaa24abb6666a8))
* refine contents alignment and single-column fallback ([#1268](https://github.com/HHS/simpler-grants-pdf-builder/issues/1268)) ([7077475](https://github.com/HHS/simpler-grants-pdf-builder/commit/7077475fd24db7dc9130a405e2ef43343e599806))
* require agents to complete the PR template ([#1270](https://github.com/HHS/simpler-grants-pdf-builder/issues/1270)) ([07703b0](https://github.com/HHS/simpler-grants-pdf-builder/commit/07703b0b2adb9c963b403e0b7837baf9230aa43d))


### Miscellaneous Chores

* add gated dev upload read observations ([#1265](https://github.com/HHS/simpler-grants-pdf-builder/issues/1265)) ([6ec470b](https://github.com/HHS/simpler-grants-pdf-builder/commit/6ec470b87e51884474c8d42ece981ff2c93ea34b))
* bump pypdf from 6.21.2 to 6.21.4 ([#1259](https://github.com/HHS/simpler-grants-pdf-builder/issues/1259)) ([831f5f9](https://github.com/HHS/simpler-grants-pdf-builder/commit/831f5f95495e7d36047e0dccade2230ccac418df))
* bump the python-minor-and-patch group with 3 updates ([#1262](https://github.com/HHS/simpler-grants-pdf-builder/issues/1262)) ([bf66ead](https://github.com/HHS/simpler-grants-pdf-builder/commit/bf66ead076c3ba763870f440b2675c906e1609aa))

## [3.56.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.56.0...nofos-v3.56.1) (2026-10-30)


### Bug Fixes

* keep saved Word comparisons available to metrics viewers ([#1255](https://github.com/HHS/simpler-grants-pdf-builder/issues/1255)) ([ba6aee5](https://github.com/HHS/simpler-grants-pdf-builder/commit/ba6aee5768d269a6cb6443065ef04f6cca6c0270))
* reopen NOFO side navigation on iOS Safari after jumping to a section ([#1258](https://github.com/HHS/simpler-grants-pdf-builder/issues/1258)) ([5e1e911](https://github.com/HHS/simpler-grants-pdf-builder/commit/5e1e911c73167b880a1f41b350d1ef9c55450c13))

## [3.56.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.55.0...nofos-v3.56.0) (2026-10-29)


### Features

* add Word passive sentence comparisons to Readability Checker metrics ([#1249](https://github.com/HHS/simpler-grants-pdf-builder/issues/1249)) ([74e7479](https://github.com/HHS/simpler-grants-pdf-builder/commit/74e7479d1cf1f8c39e77bc3752298c8e096c989c))


### Bug Fixes

* arrange small-screen footer links in two columns ([#1246](https://github.com/HHS/simpler-grants-pdf-builder/issues/1246)) ([db66172](https://github.com/HHS/simpler-grants-pdf-builder/commit/db661721a883c0d63ada784644f21c5ef610b2b1))
* distinguish disabled public readability from service failures ([#1250](https://github.com/HHS/simpler-grants-pdf-builder/issues/1250)) ([6e57ed9](https://github.com/HHS/simpler-grants-pdf-builder/commit/6e57ed9f1e0923d1360f76532a83f9478fef80a0))
* render error pages safely for invalid hosts ([#1252](https://github.com/HHS/simpler-grants-pdf-builder/issues/1252)) ([a5077ba](https://github.com/HHS/simpler-grants-pdf-builder/commit/a5077ba3954803a3a9d3a2d1fdd059bee683276b))
* space comparison confirmation below calculation notes ([#1253](https://github.com/HHS/simpler-grants-pdf-builder/issues/1253)) ([ef30a00](https://github.com/HHS/simpler-grants-pdf-builder/commit/ef30a0004b6cbe3c41d6420e75c200c742be82fe))

## [3.55.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.54.0...nofos-v3.55.0) (2026-10-28)


### Features

* add candidate-only local design interface ([#1162](https://github.com/HHS/simpler-grants-pdf-builder/issues/1162)) ([d27af07](https://github.com/HHS/simpler-grants-pdf-builder/commit/d27af07096343784d81f93459da70ac4442cd5cf))
* add HHS agency identifier to application footers ([#1241](https://github.com/HHS/simpler-grants-pdf-builder/issues/1241)) ([718b85f](https://github.com/HHS/simpler-grants-pdf-builder/commit/718b85f07292e95c1b17b33a77c694cb34889aaf))
* add revision-bound synthetic candidate review ([#1163](https://github.com/HHS/simpler-grants-pdf-builder/issues/1163)) ([502aa2f](https://github.com/HHS/simpler-grants-pdf-builder/commit/502aa2fda2635741559c6e0cf449b37bfbf89321))
* record Readability Calculator file categories ([#1228](https://github.com/HHS/simpler-grants-pdf-builder/issues/1228)) ([93e8601](https://github.com/HHS/simpler-grants-pdf-builder/commit/93e86011f870dd81be479f6403395da27b9de1a8))


### Bug Fixes

* adopt readability metrics 0.7.0 and definition modifier profiles ([#1244](https://github.com/HHS/simpler-grants-pdf-builder/issues/1244)) ([471ede1](https://github.com/HHS/simpler-grants-pdf-builder/commit/471ede15a2ea21a74d2346bf94ead5de926a4133))
* clarify drafting-stage PDF readability scope ([#1060](https://github.com/HHS/simpler-grants-pdf-builder/issues/1060)) ([2c16815](https://github.com/HHS/simpler-grants-pdf-builder/commit/2c168159f2f771c4749c9ebd11acc16b96ea1251))
* clarify Readability Calculator usage for PDF and Word ([#1120](https://github.com/HHS/simpler-grants-pdf-builder/issues/1120)) ([2a98942](https://github.com/HHS/simpler-grants-pdf-builder/commit/2a98942716fd9002780448914ba0e8446ad88f91))
* restore Standard image cover choice for HRSA NOFOs ([#1225](https://github.com/HHS/simpler-grants-pdf-builder/issues/1225)) ([da2f568](https://github.com/HHS/simpler-grants-pdf-builder/commit/da2f568f01890172ce37ffa352342b9427431963))
* use Readability Checker naming consistently ([#1236](https://github.com/HHS/simpler-grants-pdf-builder/issues/1236)) ([be2d551](https://github.com/HHS/simpler-grants-pdf-builder/commit/be2d551e3a6527447c6c5ddc7b1f3f514e0388ce))


### Documentation

* add Readability Calculator launch readiness plan ([#1239](https://github.com/HHS/simpler-grants-pdf-builder/issues/1239)) ([8cac8f6](https://github.com/HHS/simpler-grants-pdf-builder/commit/8cac8f601dab8375a59227efbf098f66538817b0))
* explain scalable NOFO design system architecture ([#1196](https://github.com/HHS/simpler-grants-pdf-builder/issues/1196)) ([c3fad94](https://github.com/HHS/simpler-grants-pdf-builder/commit/c3fad94c1e559f016b8934b280bed8432b60feb2))
* investigate shared design impact and render traceability ([#1237](https://github.com/HHS/simpler-grants-pdf-builder/issues/1237)) ([8ac6e76](https://github.com/HHS/simpler-grants-pdf-builder/commit/8ac6e76d10fc8a1dc4abd82c3504b2fe6877e11f))
* organize documentation and clarify placement rules ([#1243](https://github.com/HHS/simpler-grants-pdf-builder/issues/1243)) ([e66b6ca](https://github.com/HHS/simpler-grants-pdf-builder/commit/e66b6ca49e6fd42cc645c9100589aea0aa41f04c))
* reuse existing repository issue labels ([#1233](https://github.com/HHS/simpler-grants-pdf-builder/issues/1233)) ([41184e5](https://github.com/HHS/simpler-grants-pdf-builder/commit/41184e5c80f4b75f7f47b49e7f382ed21f0bbe45))

## [3.54.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.53.2...nofos-v3.54.0) (2026-10-26)


### Features

* manage document history reader through Constance ([#1220](https://github.com/HHS/simpler-grants-pdf-builder/issues/1220)) ([1d2cefb](https://github.com/HHS/simpler-grants-pdf-builder/commit/1d2cefb61d0d87c9dbd44382cb4d6aa65697c214))


### Bug Fixes

* align Constance breadcrumbs with Django admin markup ([#1222](https://github.com/HHS/simpler-grants-pdf-builder/issues/1222)) ([e802b98](https://github.com/HHS/simpler-grants-pdf-builder/commit/e802b989ead225683d67262e8931abe722b8f657))


### Miscellaneous Chores

* bump boto3 from 1.43.109 to 1.43.111 in the python-minor-and-patch group ([#1223](https://github.com/HHS/simpler-grants-pdf-builder/issues/1223)) ([b430087](https://github.com/HHS/simpler-grants-pdf-builder/commit/b43008749a0544fd98fa257d5f68d3ddcb7e2bcf))

## [3.53.2](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.53.1...nofos-v3.53.2) (2026-10-26)


### Bug Fixes

* align readability retention and privacy guidance ([#1219](https://github.com/HHS/simpler-grants-pdf-builder/issues/1219)) ([1600d6d](https://github.com/HHS/simpler-grants-pdf-builder/commit/1600d6d87abdd55a2cd21134c7509e1979e875de))
* keep admin styles and scripts aligned with Django ([#1212](https://github.com/HHS/simpler-grants-pdf-builder/issues/1212)) ([5c60b2f](https://github.com/HHS/simpler-grants-pdf-builder/commit/5c60b2fdcee271607dece901796fd91d87655599))
* keep NOFO jump navigation highlighting on the selected section ([#1218](https://github.com/HHS/simpler-grants-pdf-builder/issues/1218)) ([26b9c85](https://github.com/HHS/simpler-grants-pdf-builder/commit/26b9c85902c09da692f15280e35d65796a2a3689))
* restore bounded history with separate backfill cutover ([#1187](https://github.com/HHS/simpler-grants-pdf-builder/issues/1187)) ([b3e23b2](https://github.com/HHS/simpler-grants-pdf-builder/commit/b3e23b2f33515fe28482108cff9a2016f9a88ca6))
* warn about unstructured endnote content ([#1192](https://github.com/HHS/simpler-grants-pdf-builder/issues/1192)) ([1cacc30](https://github.com/HHS/simpler-grants-pdf-builder/commit/1cacc30b7d41b369c19b7a8789bd419f5a36f763))

## [3.53.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.53.0...nofos-v3.53.1) (2026-10-25)


### Bug Fixes

* keep consecutive Word bullets together across list IDs ([#1201](https://github.com/HHS/simpler-grants-pdf-builder/issues/1201)) ([2683103](https://github.com/HHS/simpler-grants-pdf-builder/commit/2683103c994c0b97bb5387c82ec096159b925b38))
* omit empty optional tail headings on import ([#1209](https://github.com/HHS/simpler-grants-pdf-builder/issues/1209)) ([4664953](https://github.com/HHS/simpler-grants-pdf-builder/commit/4664953b72aaef7548c0aaebad485524b8d86caf))
* point first side nav link to Basic information ([31c8637](https://github.com/HHS/simpler-grants-pdf-builder/commit/31c8637786798a0a1a402aa6abc5ec251c10631b))
* preserve adjacent mixed list boundaries in Markdown ([#1204](https://github.com/HHS/simpler-grants-pdf-builder/issues/1204)) ([032dc6a](https://github.com/HHS/simpler-grants-pdf-builder/commit/032dc6a822ab9b24a962160309a3f33c9f6e410a))
* preserve native Word endnote cross-references on import ([#1211](https://github.com/HHS/simpler-grants-pdf-builder/issues/1211)) ([dc59aec](https://github.com/HHS/simpler-grants-pdf-builder/commit/dc59aec39a9eae6dfa958ceec99f0f23bd64f08c))
* preserve Word line breaks inside emphasized text ([#1202](https://github.com/HHS/simpler-grants-pdf-builder/issues/1202)) ([72dc5aa](https://github.com/HHS/simpler-grants-pdf-builder/commit/72dc5aaf1da9ffb3a7c1db46c7fb944f4f6989e6))
* repair literal bullet groups during NOFO import ([c7ae30e](https://github.com/HHS/simpler-grants-pdf-builder/commit/c7ae30e2b9da0e7964c841dc97d3cbb560cb9ae4))


### Documentation

* renumber duplicate import rule IDs ([c7ae30e](https://github.com/HHS/simpler-grants-pdf-builder/commit/c7ae30e2b9da0e7964c841dc97d3cbb560cb9ae4))


### Miscellaneous Chores

* **deps:** update pypdf, virtualenv, filelock for vulnerability scan ([31c8637](https://github.com/HHS/simpler-grants-pdf-builder/commit/31c8637786798a0a1a402aa6abc5ec251c10631b))

## [3.53.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.52.4...nofos-v3.53.0) (2026-10-23)


### Features

* add bounded synthetic design candidate operations ([#1160](https://github.com/HHS/simpler-grants-pdf-builder/issues/1160)) ([57094f2](https://github.com/HHS/simpler-grants-pdf-builder/commit/57094f2d45fb73dc7501d904291c2bc0a90e9aa5))
* connect synthetic design candidates to isolated local HTML review ([#1161](https://github.com/HHS/simpler-grants-pdf-builder/issues/1161)) ([e0106b9](https://github.com/HHS/simpler-grants-pdf-builder/commit/e0106b9cf34f212d9bb78feade3e375291291c7c))


### Bug Fixes

* remove instruction boxes with spacing differences and manager labels ([#1199](https://github.com/HHS/simpler-grants-pdf-builder/issues/1199)) ([c63200e](https://github.com/HHS/simpler-grants-pdf-builder/commit/c63200e8655f37cfa64fecd3c048cb730abb125f))
* repair recognized eligibility organization bullets on import ([#1193](https://github.com/HHS/simpler-grants-pdf-builder/issues/1193)) ([0848b9f](https://github.com/HHS/simpler-grants-pdf-builder/commit/0848b9f0594848297425e90934d3c1d60e896250))
* retain missing link destinations in publication warnings ([#1191](https://github.com/HHS/simpler-grants-pdf-builder/issues/1191)) ([038f330](https://github.com/HHS/simpler-grants-pdf-builder/commit/038f330b91e54040b2a828076cfb5faa9a761224))
* upgrade Black to patch image scan finding ([#1195](https://github.com/HHS/simpler-grants-pdf-builder/issues/1195)) ([a18c093](https://github.com/HHS/simpler-grants-pdf-builder/commit/a18c0934ca7ee69fc77e848af731882cdb1a68d1))


### Miscellaneous Chores

* bump pypdf from 6.19.0 to 6.21.1 ([#1182](https://github.com/HHS/simpler-grants-pdf-builder/issues/1182)) ([79dd6e0](https://github.com/HHS/simpler-grants-pdf-builder/commit/79dd6e02e303298723de1c0a8910df464e3c676e))
* bump virtualenv from 21.14.2 to 21.14.9 ([#1183](https://github.com/HHS/simpler-grants-pdf-builder/issues/1183)) ([8d43eee](https://github.com/HHS/simpler-grants-pdf-builder/commit/8d43eee1f1a1cf7768787929130a14bb3aeb4a17))

## [3.52.4](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.52.3...nofos-v3.52.4) (2026-10-21)


### Bug Fixes

* clarify Word readability report scope ([#1170](https://github.com/HHS/simpler-grants-pdf-builder/issues/1170)) ([0eb2c6a](https://github.com/HHS/simpler-grants-pdf-builder/commit/0eb2c6a9264dc83f047f8edeacb61d6f5d60c831))
* prepare dev candidate without document history backfill ([#1166](https://github.com/HHS/simpler-grants-pdf-builder/issues/1166)) ([3a2efda](https://github.com/HHS/simpler-grants-pdf-builder/commit/3a2efda734bfd003fc9482d888729bf7042fd423))
* preserve Strong1 bold formatting during Word import ([#1181](https://github.com/HHS/simpler-grants-pdf-builder/issues/1181)) ([5ac6983](https://github.com/HHS/simpler-grants-pdf-builder/commit/5ac6983c1f845e12c0e127f35c3649ebdd1b2b14))
* reduce ACF standard-image cover title sizes ([#1167](https://github.com/HHS/simpler-grants-pdf-builder/issues/1167)) ([ad121f6](https://github.com/HHS/simpler-grants-pdf-builder/commit/ad121f6c56c7c1317be4890765e6162d2a3dd3fc))
* update Pillow and certifi to unblock deployment scans ([#1172](https://github.com/HHS/simpler-grants-pdf-builder/issues/1172)) ([187b4ea](https://github.com/HHS/simpler-grants-pdf-builder/commit/187b4ead2abb1a31d811576dd8eaeec9ae430d83))


### Documentation

* align Word handoff foundations with current AS pilot ([#1176](https://github.com/HHS/simpler-grants-pdf-builder/issues/1176)) ([71a344d](https://github.com/HHS/simpler-grants-pdf-builder/commit/71a344d6aba7916dd96ba7c57fc388df32c7c86f))
* document NOFO quality review and product-improvement triage ([#1179](https://github.com/HHS/simpler-grants-pdf-builder/issues/1179)) ([5b7b513](https://github.com/HHS/simpler-grants-pdf-builder/commit/5b7b5137199c4d5bda3dcf93cb24053754983cfa))


### Miscellaneous Chores

* allow Python minor updates in Dependabot group ([#1174](https://github.com/HHS/simpler-grants-pdf-builder/issues/1174)) ([a29b936](https://github.com/HHS/simpler-grants-pdf-builder/commit/a29b936bf585a0cb3070a7a1b5128fe51cc6f377))
* bump the python-minor-and-patch group across 1 directory with 3 updates ([#1175](https://github.com/HHS/simpler-grants-pdf-builder/issues/1175)) ([49fb8db](https://github.com/HHS/simpler-grants-pdf-builder/commit/49fb8dbc509297a0fe438ff156458e80e421a7cd))
* bump the python-minor-and-patch group with 10 updates ([#1177](https://github.com/HHS/simpler-grants-pdf-builder/issues/1177)) ([3baf6cc](https://github.com/HHS/simpler-grants-pdf-builder/commit/3baf6ccae68b1196d6d8174aa099be390daed789))
* bump the python-minor-and-patch group with 2 updates ([#1137](https://github.com/HHS/simpler-grants-pdf-builder/issues/1137)) ([2bdf247](https://github.com/HHS/simpler-grants-pdf-builder/commit/2bdf247889823fdb3ea3d299aae5c2074bddc2ff))

## [3.52.3](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.52.2...nofos-v3.52.3) (2026-10-20)


### Bug Fixes

* bound document history queries and preserve deleted events ([#1143](https://github.com/HHS/simpler-grants-pdf-builder/issues/1143)) ([33552ed](https://github.com/HHS/simpler-grants-pdf-builder/commit/33552ed202e8f5e611e864d162cfa0dfcacff8b9))
* keep isolated native-note return links inline on import ([#1141](https://github.com/HHS/simpler-grants-pdf-builder/issues/1141)) ([5fe16ad](https://github.com/HHS/simpler-grants-pdf-builder/commit/5fe16ad6493534c9329f7258425effc2b9005298))
* keep marked scoring-table point values together in editor previews ([#1139](https://github.com/HHS/simpler-grants-pdf-builder/issues/1139)) ([753749f](https://github.com/HHS/simpler-grants-pdf-builder/commit/753749f66616e8bbad7227044d9745c5720a7d3b))


### Documentation

* Clarify HTML-only local agent design review ([#1159](https://github.com/HHS/simpler-grants-pdf-builder/issues/1159)) ([d3d5121](https://github.com/HHS/simpler-grants-pdf-builder/commit/d3d5121430788c45c07192212b0ddc7f04b148a0))
* propose bounded agent design pilot and reuse plan ([#1154](https://github.com/HHS/simpler-grants-pdf-builder/issues/1154)) ([a77415c](https://github.com/HHS/simpler-grants-pdf-builder/commit/a77415cba0582eb93bf54da8395b0bd037ff3387))
* Refresh editor tasks for recent import, review and readability changes ([#1153](https://github.com/HHS/simpler-grants-pdf-builder/issues/1153)) ([060e793](https://github.com/HHS/simpler-grants-pdf-builder/commit/060e793658b4c7f01ba88d30771eeeb1c0d04170))
* Require Editor Tasks review in the contribution workflow ([#1156](https://github.com/HHS/simpler-grants-pdf-builder/issues/1156)) ([7feb3ab](https://github.com/HHS/simpler-grants-pdf-builder/commit/7feb3ab2c06c78c0c268efe17e06236f9222af8f))


### Tests

* add synthetic design pilot fixtures and walkthrough evidence ([#1157](https://github.com/HHS/simpler-grants-pdf-builder/issues/1157)) ([43b8c8c](https://github.com/HHS/simpler-grants-pdf-builder/commit/43b8c8c22a0656043d77ef4d0e620834caa0973a))

## [3.52.2](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.52.1...nofos-v3.52.2) (2026-10-19)


### Bug Fixes

* clarify introduction import errors for preceding template guidance ([#1129](https://github.com/HHS/simpler-grants-pdf-builder/issues/1129)) ([7498537](https://github.com/HHS/simpler-grants-pdf-builder/commit/7498537f1f355d68136cd8a7c70ecf0d8cfa8d08))
* continue numbered items across imported table rows ([#1127](https://github.com/HHS/simpler-grants-pdf-builder/issues/1127)) ([289a164](https://github.com/HHS/simpler-grants-pdf-builder/commit/289a164c616bfb330a0916a874d196643d9989d1))
* remove introductory bell icon from the table of contents ([#1131](https://github.com/HHS/simpler-grants-pdf-builder/issues/1131)) ([87edf74](https://github.com/HHS/simpler-grants-pdf-builder/commit/87edf74d304af13212aa6a7ad4fe83fcd45e7a08))
* remove introductory heading description from the editor ([#1135](https://github.com/HHS/simpler-grants-pdf-builder/issues/1135)) ([3a1cd44](https://github.com/HHS/simpler-grants-pdf-builder/commit/3a1cd442fcc8f212d52b5b44067cf0a23c9f1dec))
* select ACL theme from OpDiv on new imports ([#1133](https://github.com/HHS/simpler-grants-pdf-builder/issues/1133)) ([037e1e6](https://github.com/HHS/simpler-grants-pdf-builder/commit/037e1e67e649df56dadc81d39b24fe5baf2e5719))

## [3.52.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.52.0...nofos-v3.52.1) (2026-10-16)


### Bug Fixes

* adopt corrected passive profiles across readability paths ([#1123](https://github.com/HHS/simpler-grants-pdf-builder/issues/1123)) ([7a5672a](https://github.com/HHS/simpler-grants-pdf-builder/commit/7a5672a645e453da4d5894f9edd7d982689a88aa))
* preserve native Word list markers and hierarchy ([#1125](https://github.com/HHS/simpler-grants-pdf-builder/issues/1125)) ([223a633](https://github.com/HHS/simpler-grants-pdf-builder/commit/223a63399f6f38a5dc2e056efc250cb63179d3bb))


### Miscellaneous Chores

* bump boto3 from 1.43.98 to 1.43.105 in the python-minor-and-patch group ([#1102](https://github.com/HHS/simpler-grants-pdf-builder/issues/1102)) ([a350ba7](https://github.com/HHS/simpler-grants-pdf-builder/commit/a350ba729e6ac4adf4c04a816dddce98829b4d4a))

## [3.52.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.51.0...nofos-v3.52.0) (2026-10-15)


### Features

* import FY27 introductory content as editable sections ([#1118](https://github.com/HHS/simpler-grants-pdf-builder/issues/1118)) ([11c26b9](https://github.com/HHS/simpler-grants-pdf-builder/commit/11c26b961d6f46b16b1233929299e590a098c962))
* support Word uploads in standalone readability reports ([#1112](https://github.com/HHS/simpler-grants-pdf-builder/issues/1112)) ([e0843f6](https://github.com/HHS/simpler-grants-pdf-builder/commit/e0843f6a38c69bf1e552c4122472f761d447473b))


### Bug Fixes

* link explicit URLs and DOI identifiers in imported endnote citations ([#1117](https://github.com/HHS/simpler-grants-pdf-builder/issues/1117)) ([0556e03](https://github.com/HHS/simpler-grants-pdf-builder/commit/0556e03fd3a0a12653322c7ab3d71bcbb2c98342))
* preserve PDF download checkpoints after Word import ([#1116](https://github.com/HHS/simpler-grants-pdf-builder/issues/1116)) ([a40d30a](https://github.com/HHS/simpler-grants-pdf-builder/commit/a40d30a29790d8cf27b574651dd9aec9d28176f5))


### Documentation

* clarify current Announcement Services pilot workflow ([#1109](https://github.com/HHS/simpler-grants-pdf-builder/issues/1109)) ([49b7cf5](https://github.com/HHS/simpler-grants-pdf-builder/commit/49b7cf5f07b08becd8b22e9efbb694e5ba47f959))
* remove retired PDF retrieval proposal ([#1110](https://github.com/HHS/simpler-grants-pdf-builder/issues/1110)) ([12b1518](https://github.com/HHS/simpler-grants-pdf-builder/commit/12b1518de3bcba216d9c515317a749079a557101))


### Code Refactoring

* isolate HTML processing from application runtime ([#1106](https://github.com/HHS/simpler-grants-pdf-builder/issues/1106)) ([cf6e923](https://github.com/HHS/simpler-grants-pdf-builder/commit/cf6e92312dc8e44f060162a4c18cb74a68e6d9ae))
* separate document processing from import workflow ([#1063](https://github.com/HHS/simpler-grants-pdf-builder/issues/1063)) ([1e92725](https://github.com/HHS/simpler-grants-pdf-builder/commit/1e92725ba56c9f429a9e4981a81e827a22567126))

## [3.51.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.50.4...nofos-v3.51.0) (2026-10-13)


### Features

* import fields from authoritative Metadata blocks ([#1099](https://github.com/HHS/simpler-grants-pdf-builder/issues/1099)) ([b454abd](https://github.com/HHS/simpler-grants-pdf-builder/commit/b454abd50bc921b60332aba7b8069b4eaf1e6b78))


### Bug Fixes

* consume recognized Metadata blocks during Builder import ([#1104](https://github.com/HHS/simpler-grants-pdf-builder/issues/1104)) ([38efa0d](https://github.com/HHS/simpler-grants-pdf-builder/commit/38efa0da7a6316df13cb0e75c25fd85083be01bf))
* ignore a leading Word Title paragraph on import ([#1098](https://github.com/HHS/simpler-grants-pdf-builder/issues/1098)) ([4a48c19](https://github.com/HHS/simpler-grants-pdf-builder/commit/4a48c19388c048cdf0fa20397c6de4ea84cc09ad))
* import scoped Basic information tagline into metadata ([#1095](https://github.com/HHS/simpler-grants-pdf-builder/issues/1095)) ([b1ebffb](https://github.com/HHS/simpler-grants-pdf-builder/commit/b1ebffb3019c0cd02ce601c4033572cfa8863fbf))
* keep linked checkbox table text together ([#1103](https://github.com/HHS/simpler-grants-pdf-builder/issues/1103)) ([6a699a0](https://github.com/HHS/simpler-grants-pdf-builder/commit/6a699a03fd77061ad441978761289b23abd93bdc))
* preserve callouts while removing Word instruction boxes ([#1090](https://github.com/HHS/simpler-grants-pdf-builder/issues/1090)) ([0b45b1a](https://github.com/HHS/simpler-grants-pdf-builder/commit/0b45b1a59a01e33b59b9d70a280eba46688394d5))
* support new and legacy deadline sidebar callouts ([#1092](https://github.com/HHS/simpler-grants-pdf-builder/issues/1092)) ([860fede](https://github.com/HHS/simpler-grants-pdf-builder/commit/860fedea55403b803d4085c810a67247850ee6ae))


### Documentation

* remove the FAQ entry on indenting text with blockquotes ([#1086](https://github.com/HHS/simpler-grants-pdf-builder/issues/1086)) ([6fb08ac](https://github.com/HHS/simpler-grants-pdf-builder/commit/6fb08accdf9b9c71e9a0ba48b19a787eb5e70108))
* state three HHS style guide points in the style guide ([#1088](https://github.com/HHS/simpler-grants-pdf-builder/issues/1088)) ([44c37ab](https://github.com/HHS/simpler-grants-pdf-builder/commit/44c37ab473baa49292b626cd9bbdd92c5489ff3d))

## [3.50.4](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.50.3...nofos-v3.50.4) (2026-10-11)


### Documentation

* add a NOFO design standards page and clarify table captions ([#1084](https://github.com/HHS/simpler-grants-pdf-builder/issues/1084)) ([a80e889](https://github.com/HHS/simpler-grants-pdf-builder/commit/a80e889fb691f72a2c3a85ea064f475b0b80e5ee))
* add a public NOFO Builder FAQ page ([#1083](https://github.com/HHS/simpler-grants-pdf-builder/issues/1083)) ([b200a8c](https://github.com/HHS/simpler-grants-pdf-builder/commit/b200a8cb0f00f0bc6042a1177d6394692f17dca3))
* add SimplerNOFOs Style Guide as a Markdown page ([#1079](https://github.com/HHS/simpler-grants-pdf-builder/issues/1079)) ([100e2b7](https://github.com/HHS/simpler-grants-pdf-builder/commit/100e2b7826850ba83c8ff72808f842b4ffcda54a))
* describe NOFO statuses by group and show the bold Table: caption format ([#1082](https://github.com/HHS/simpler-grants-pdf-builder/issues/1082)) ([5db4d1c](https://github.com/HHS/simpler-grants-pdf-builder/commit/5db4d1cac628ea64fed1efd613060ac841e00f82))
* remove the HRSA-specific heading limit and clarify optional line breaks ([#1085](https://github.com/HHS/simpler-grants-pdf-builder/issues/1085)) ([48032cf](https://github.com/HHS/simpler-grants-pdf-builder/commit/48032cf1fd0c5c4669e81ab810d29549b76c5fb1))


### Miscellaneous Chores

* bump boto3 from 1.43.96 to 1.43.98 in the python-minor-and-patch group ([#1029](https://github.com/HHS/simpler-grants-pdf-builder/issues/1029)) ([a00b562](https://github.com/HHS/simpler-grants-pdf-builder/commit/a00b5625f884c68f321b085e0d1b278d431fe597))

## [3.50.3](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.50.2...nofos-v3.50.3) (2026-10-09)


### Bug Fixes

* prevent stale subsection forms from overwriting newer edits ([#1076](https://github.com/HHS/simpler-grants-pdf-builder/issues/1076)) ([25f7d47](https://github.com/HHS/simpler-grants-pdf-builder/commit/25f7d474f4c10508b480c37271f8162cbe7ac7d1))


### Documentation

* add NOFO Builder editor task reference ([#1077](https://github.com/HHS/simpler-grants-pdf-builder/issues/1077)) ([77f19ae](https://github.com/HHS/simpler-grants-pdf-builder/commit/77f19ae64f77631f76bc88a7454cf61236c3fd43))

## [3.50.2](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.50.1...nofos-v3.50.2) (2026-10-08)


### Bug Fixes

* match readability alert to estimate reliability ([#1062](https://github.com/HHS/simpler-grants-pdf-builder/issues/1062)) ([e7c4aae](https://github.com/HHS/simpler-grants-pdf-builder/commit/e7c4aae8eb60254fd6014623c4c6f2089f7351da))
* preserve div-wrapped import headings and content ([#1055](https://github.com/HHS/simpler-grants-pdf-builder/issues/1055)) ([d8aef56](https://github.com/HHS/simpler-grants-pdf-builder/commit/d8aef56fb8891355a53a39cc581d796875afe799))
* preserve referenced list-item targets during import ([#1057](https://github.com/HHS/simpler-grants-pdf-builder/issues/1057)) ([de3bfc2](https://github.com/HHS/simpler-grants-pdf-builder/commit/de3bfc29756b40f5acb494954ae4d7310b1c0d94))
* preserve standalone images during HTML import ([#1056](https://github.com/HHS/simpler-grants-pdf-builder/issues/1056)) ([250cc11](https://github.com/HHS/simpler-grants-pdf-builder/commit/250cc11a18e095b2caf124a893afc806b956e65c))
* preserve table structure when importing HTML captions ([#1054](https://github.com/HHS/simpler-grants-pdf-builder/issues/1054)) ([669e2c3](https://github.com/HHS/simpler-grants-pdf-builder/commit/669e2c34b2ee80ad7e995e699643a5a2818797d6))


### Documentation

* link UI patterns from the contribution workflow ([#1045](https://github.com/HHS/simpler-grants-pdf-builder/issues/1045)) ([729b85d](https://github.com/HHS/simpler-grants-pdf-builder/commit/729b85d66b7d266b6c89bb75dcde7299e3f5970b))


### Tests

* characterize reusable import and translation boundaries ([#1053](https://github.com/HHS/simpler-grants-pdf-builder/issues/1053)) ([4ff55ea](https://github.com/HHS/simpler-grants-pdf-builder/commit/4ff55ea1dca4aed58fd2cc5db9a89d6b46cbd573))

## [3.50.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.50.0...nofos-v3.50.1) (2026-10-07)


### Bug Fixes

* align PDF upload errors with shared file input styling ([#1038](https://github.com/HHS/simpler-grants-pdf-builder/issues/1038)) ([9e2b397](https://github.com/HHS/simpler-grants-pdf-builder/commit/9e2b397ebea37fbd6fffc578b035b6e7157ab541))
* make long-heading import errors actionable ([#1040](https://github.com/HHS/simpler-grants-pdf-builder/issues/1040)) ([#1043](https://github.com/HHS/simpler-grants-pdf-builder/issues/1043)) ([db11424](https://github.com/HHS/simpler-grants-pdf-builder/commit/db114247b18062c4fceb2eab1fe1c95c6070ed5a))

## [3.50.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.49.1...nofos-v3.50.0) (2026-10-06)


### Features

* add restricted authenticated PDF readability pilot ([#1035](https://github.com/HHS/simpler-grants-pdf-builder/issues/1035)) ([1c59834](https://github.com/HHS/simpler-grants-pdf-builder/commit/1c598342006844b2434c557321cb8a93b0fad911))
* align PDF checker navigation, disclosures, and progress feedback ([#1037](https://github.com/HHS/simpler-grants-pdf-builder/issues/1037)) ([2b2d7f1](https://github.com/HHS/simpler-grants-pdf-builder/commit/2b2d7f16db4405e7d01f529a37d09b6f468d4367))


### Bug Fixes

* increase main content heading spacing without page-start gaps ([#1034](https://github.com/HHS/simpler-grants-pdf-builder/issues/1034)) ([e3bd48d](https://github.com/HHS/simpler-grants-pdf-builder/commit/e3bd48dff9325e4e0c7f4e45ca3977bdde093ca0))

## [3.49.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.49.0...nofos-v3.49.1) (2026-10-05)


### Bug Fixes

* keep PDF downloads quiet and sticky section captions flush ([#1031](https://github.com/HHS/simpler-grants-pdf-builder/issues/1031)) ([baa2b29](https://github.com/HHS/simpler-grants-pdf-builder/commit/baa2b29af57e05b28a5779e5c173f8d39e1a8a80))
* mark “Latest updates” footer links as external using the same USWDS ([772ccab](https://github.com/HHS/simpler-grants-pdf-builder/commit/772ccabdcfdf3142c23ad39acfb37a12f29a5de3))
* mark Latest updates footer links as external ([#1027](https://github.com/HHS/simpler-grants-pdf-builder/issues/1027)) ([772ccab](https://github.com/HHS/simpler-grants-pdf-builder/commit/772ccabdcfdf3142c23ad39acfb37a12f29a5de3))
* refresh readability saves and keep section headings visible after PDF download ([#1030](https://github.com/HHS/simpler-grants-pdf-builder/issues/1030)) ([85bf5f0](https://github.com/HHS/simpler-grants-pdf-builder/commit/85bf5f03bbed5e34139198add13dc580dc9fd261))

## [3.49.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.48.0...nofos-v3.49.0) (2026-10-05)


### Features

* show a "Latest release" banner for 5 business days after each release  ([#1025](https://github.com/HHS/simpler-grants-pdf-builder/issues/1025)) ([0238404](https://github.com/HHS/simpler-grants-pdf-builder/commit/0238404a13a01ae05f2be64ec055e724291d9a72))

## [3.48.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.47.1...nofos-v3.48.0) (2026-10-03)


### Features

* auto-save a readability snapshot on import and re-import ([#1021](https://github.com/HHS/simpler-grants-pdf-builder/issues/1021)) ([1dfb51e](https://github.com/HHS/simpler-grants-pdf-builder/commit/1dfb51eb61cbbbc2683e00f04445f944fb61bb85))
* save a readability snapshot when the PDF is downloaded ([#1024](https://github.com/HHS/simpler-grants-pdf-builder/issues/1024)) ([43178cc](https://github.com/HHS/simpler-grants-pdf-builder/commit/43178cce42eb2c149e1223c8d161b5cad7014bd8))


### Bug Fixes

* temporarily safelist unreleased Python tempfile fix ([#1022](https://github.com/HHS/simpler-grants-pdf-builder/issues/1022)) ([8620f9d](https://github.com/HHS/simpler-grants-pdf-builder/commit/8620f9d9133384914424f6ba6f0b64f89859dde7))

## [3.47.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.47.0...nofos-v3.47.1) (2026-10-02)


### Bug Fixes

* exclude Bloomworks and staging NOFOs from saved readability metrics ([#1018](https://github.com/HHS/simpler-grants-pdf-builder/issues/1018)) ([eddac8f](https://github.com/HHS/simpler-grants-pdf-builder/commit/eddac8f71344f0fd7253b767536100fd13b70865))


### Documentation

* clarify readability history across NOFO lifecycle ([#1019](https://github.com/HHS/simpler-grants-pdf-builder/issues/1019)) ([831aae2](https://github.com/HHS/simpler-grants-pdf-builder/commit/831aae23d6e60f5e6aa818092c5da84b6c4f49ed))

## [3.47.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.46.0...nofos-v3.47.0) (2026-10-02)


### Features

* add SAMHSA user group ([#1004](https://github.com/HHS/simpler-grants-pdf-builder/issues/1004)) ([0c74ff0](https://github.com/HHS/simpler-grants-pdf-builder/commit/0c74ff00696048807aea8ae21e02b9be134c1194))
* add saved readability checkpoints and history ([#1014](https://github.com/HHS/simpler-grants-pdf-builder/issues/1014)) ([b714111](https://github.com/HHS/simpler-grants-pdf-builder/commit/b714111ebdce01b5a938ecbf413a6a700b0227ce))
* auto-size "Point value" columns in scoring tables ([#1008](https://github.com/HHS/simpler-grants-pdf-builder/issues/1008)) ([dd8c867](https://github.com/HHS/simpler-grants-pdf-builder/commit/dd8c867143642c5076e0b2bc441c725905f73606))


### Bug Fixes

* protect production GrabzIt Word export ([#1002](https://github.com/HHS/simpler-grants-pdf-builder/issues/1002)) ([9391867](https://github.com/HHS/simpler-grants-pdf-builder/commit/9391867299dc87c7446ec041e8b5a35b0c7ff79c)), closes [#1000](https://github.com/HHS/simpler-grants-pdf-builder/issues/1000)
* temporarily safelist unreleased Python tarfile fix ([#1017](https://github.com/HHS/simpler-grants-pdf-builder/issues/1017)) ([a25cb05](https://github.com/HHS/simpler-grants-pdf-builder/commit/a25cb05e600e5a547e91fa21a03a8621181ec146))
* update NOFO metadata field guidance ([#1001](https://github.com/HHS/simpler-grants-pdf-builder/issues/1001)) ([de47d52](https://github.com/HHS/simpler-grants-pdf-builder/commit/de47d52f1d3654632aa6fc7d456f7569eeb1d186))
* upgrade virtualenv and remove unused Login.gov sign-in ([#1011](https://github.com/HHS/simpler-grants-pdf-builder/issues/1011)) ([08cd880](https://github.com/HHS/simpler-grants-pdf-builder/commit/08cd880952a67a6cdf87899e3f9c0f9839012a40))


### Documentation

* clarify PDF publishing scope ([#1015](https://github.com/HHS/simpler-grants-pdf-builder/issues/1015)) ([94721a5](https://github.com/HHS/simpler-grants-pdf-builder/commit/94721a55b54dc2769cbdae24a755bedc7cab37b8))
* consolidate repository documentation ([#1016](https://github.com/HHS/simpler-grants-pdf-builder/issues/1016)) ([33b7e9a](https://github.com/HHS/simpler-grants-pdf-builder/commit/33b7e9a9887eb877e90da5b3865b0439ad640aa2))
* draft approved PDF retrieval proposal for Announcement Services ([#1010](https://github.com/HHS/simpler-grants-pdf-builder/issues/1010)) ([755ce2d](https://github.com/HHS/simpler-grants-pdf-builder/commit/755ce2d35cb5e856d7ebeb80af2a6498eb4fe6e9))


### Miscellaneous Chores

* bump boto3 from 1.43.93 to 1.43.96 in the python-minor-and-patch group across 1 directory ([#1006](https://github.com/HHS/simpler-grants-pdf-builder/issues/1006)) ([de4bc0b](https://github.com/HHS/simpler-grants-pdf-builder/commit/de4bc0bc77bb7adf56b797e2bc6c01e1444fa56f))
* bump pypdf from 6.16.1 to 6.19.0 ([#1012](https://github.com/HHS/simpler-grants-pdf-builder/issues/1012)) ([4ae72c0](https://github.com/HHS/simpler-grants-pdf-builder/commit/4ae72c0aec7836c603f7a3beb546e38cf2d59809))
* bump urllib3 from 2.7.0 to 2.8.0 ([95c4a85](https://github.com/HHS/simpler-grants-pdf-builder/commit/95c4a85c8b2f5962aa5bcb96b917bb783bb2884c))

## [3.46.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.45.0...nofos-v3.46.0) (2026-09-30)


### Features

* add gated content-free PDF pilot metrics ([#990](https://github.com/HHS/simpler-grants-pdf-builder/issues/990)) ([b9b696f](https://github.com/HHS/simpler-grants-pdf-builder/commit/b9b696f403e7a7e8dbd45a7245d3dfe50d8398ec))
* make the import-errors OpDiv filter match the metrics dashboard ([#994](https://github.com/HHS/simpler-grants-pdf-builder/issues/994)) ([50c8222](https://github.com/HHS/simpler-grants-pdf-builder/commit/50c822245bace032c5037172fd714184ee3cf6eb))


### Bug Fixes

* add spacing below metadata without tagline ([#996](https://github.com/HHS/simpler-grants-pdf-builder/issues/996)) ([c154b41](https://github.com/HHS/simpler-grants-pdf-builder/commit/c154b414aa513dd13fd5c2907bcbc365f00e0d0f))
* assign SAMHSA theme from OpDiv metadata ([#995](https://github.com/HHS/simpler-grants-pdf-builder/issues/995)) ([69891dc](https://github.com/HHS/simpler-grants-pdf-builder/commit/69891dcc3470cec0983b59a695e784c23f2b99b2))
* upgrade PyJWT to 2.15.1 to resolve Anchore findings ([#1003](https://github.com/HHS/simpler-grants-pdf-builder/issues/1003)) ([2cc7bc0](https://github.com/HHS/simpler-grants-pdf-builder/commit/2cc7bc06f7b416904fc5c36d760a35f5c8ed5181))


### Miscellaneous Chores

* bump the python-minor-and-patch group across 1 directory with 3 updates ([70be937](https://github.com/HHS/simpler-grants-pdf-builder/commit/70be93717f03c6caf185378a4940e02b2ea02c4e))

## [3.45.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.44.0...nofos-v3.45.0) (2026-09-29)


### Features

* add synthetic Word handoff identity and lifecycle foundation ([#963](https://github.com/HHS/simpler-grants-pdf-builder/issues/963)) ([47f164a](https://github.com/HHS/simpler-grants-pdf-builder/commit/47f164acd6e4060b29702fcb3a8569ac36e60bf0))


### Bug Fixes

* assign duplicating user as NOFO designer ([#989](https://github.com/HHS/simpler-grants-pdf-builder/issues/989)) ([92be7b4](https://github.com/HHS/simpler-grants-pdf-builder/commit/92be7b4eca01c06090e8bfd46ebc6db5676fa20f))
* sanitize readability request and framework error logs ([#987](https://github.com/HHS/simpler-grants-pdf-builder/issues/987)) ([f2aff6c](https://github.com/HHS/simpler-grants-pdf-builder/commit/f2aff6ca6eb40cc6be64c769035eb6dcd49b2d44))

## [3.44.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.43.0...nofos-v3.44.0) (2026-09-28)


### Features

* add privacy notice to PDF readability upload page ([#979](https://github.com/HHS/simpler-grants-pdf-builder/issues/979)) ([70eb2ef](https://github.com/HHS/simpler-grants-pdf-builder/commit/70eb2ef9106e0444764ae8a71abe82588b27f30f))


### Bug Fixes

* continue ACF alignment list numbering ([#984](https://github.com/HHS/simpler-grants-pdf-builder/issues/984)) ([48aa983](https://github.com/HHS/simpler-grants-pdf-builder/commit/48aa983f1a5345ea0317fb26a6407660d323b612))
* prevent duplicate Word custom endnote markers ([#983](https://github.com/HHS/simpler-grants-pdf-builder/issues/983)) ([5a5fe62](https://github.com/HHS/simpler-grants-pdf-builder/commit/5a5fe62327757423a50886958134696ad46bf41a))

## [3.43.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.42.0...nofos-v3.43.0) (2026-09-25)


### Features

* add configurable PDF format recognition foundation ([#973](https://github.com/HHS/simpler-grants-pdf-builder/issues/973)) ([9ee68cd](https://github.com/HHS/simpler-grants-pdf-builder/commit/9ee68cd1fb2c4a64fb7f1382f3e26a12e9a4bc12))
* add loose NOFO recognition for PDF pilot ([#978](https://github.com/HHS/simpler-grants-pdf-builder/issues/978)) ([9fd2799](https://github.com/HHS/simpler-grants-pdf-builder/commit/9fd27994e92e931153b5f86635930e3e258accbf)), closes [#969](https://github.com/HHS/simpler-grants-pdf-builder/issues/969)
* add the USWDS government website banner to every page ([#966](https://github.com/HHS/simpler-grants-pdf-builder/issues/966)) ([a797e02](https://github.com/HHS/simpler-grants-pdf-builder/commit/a797e02fcd43ffaac27f15f519c654d793e2cd58))


### Bug Fixes

* adopt metrics 0.5.4 parity corrections ([#965](https://github.com/HHS/simpler-grants-pdf-builder/issues/965)) ([21f0c2f](https://github.com/HHS/simpler-grants-pdf-builder/commit/21f0c2fbabb97aa5c088e82085a58879aa828d5d))


### Documentation

* document Word import drift findings ([#977](https://github.com/HHS/simpler-grants-pdf-builder/issues/977)) ([85e1572](https://github.com/HHS/simpler-grants-pdf-builder/commit/85e157296a898ff231a09f0aab75d1e2352083f8))
* record PDF readability pilot release checks ([#972](https://github.com/HHS/simpler-grants-pdf-builder/issues/972)) ([a0e92ca](https://github.com/HHS/simpler-grants-pdf-builder/commit/a0e92cad7a6b2ce786c6b58411dae5735531f110))


### Code Refactoring

* extract reusable NOFO PDF generation service ([#975](https://github.com/HHS/simpler-grants-pdf-builder/issues/975)) ([20ffad7](https://github.com/HHS/simpler-grants-pdf-builder/commit/20ffad7b0e55a71444003913ab493d0bab6c9ff1))

## [3.42.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.41.0...nofos-v3.42.0) (2026-09-24)


### Features

* add Appendix action to NOFO editor ([#964](https://github.com/HHS/simpler-grants-pdf-builder/issues/964)) ([f6f9a04](https://github.com/HHS/simpler-grants-pdf-builder/commit/f6f9a04beb2877c665d2848c5f247a0a806446cc))
* add default-off PDF readability report pilot ([#948](https://github.com/HHS/simpler-grants-pdf-builder/issues/948)) ([fbeeefa](https://github.com/HHS/simpler-grants-pdf-builder/commit/fbeeefa3130968378e86fab2111df8b4363ce7a4))


### Bug Fixes

* align Builder readability input and PDF content scope ([#946](https://github.com/HHS/simpler-grants-pdf-builder/issues/946)) ([3d632e3](https://github.com/HHS/simpler-grants-pdf-builder/commit/3d632e3217d08b9795b672d5326d0c5936e54e18))

## [3.41.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.40.0...nofos-v3.41.0) (2026-09-21)


### Features

* copy endnote warning issues ([#937](https://github.com/HHS/simpler-grants-pdf-builder/issues/937)) ([6afca71](https://github.com/HHS/simpler-grants-pdf-builder/commit/6afca71f341eab670a5f16b3c5b2d8e5f25933db))


### Bug Fixes

* adopt metrics 0.5.3 and mark older snapshots non-current ([#928](https://github.com/HHS/simpler-grants-pdf-builder/issues/928)) ([43df914](https://github.com/HHS/simpler-grants-pdf-builder/commit/43df9146134bc301fc235a3574c580fcb0334f1c))
* allow OpDiv users to search NOFOs ([#942](https://github.com/HHS/simpler-grants-pdf-builder/issues/942)) ([cda1275](https://github.com/HHS/simpler-grants-pdf-builder/commit/cda12757dd315387a0c24a215699ae48659c9196))
* say "your current version" in the readability panel copy ([#926](https://github.com/HHS/simpler-grants-pdf-builder/issues/926)) ([1cd21b1](https://github.com/HHS/simpler-grants-pdf-builder/commit/1cd21b169001507d5e47b79a8307761943316ad6))
* suggest Word style repair for trailing heading outliers ([#939](https://github.com/HHS/simpler-grants-pdf-builder/issues/939)) ([27fde0b](https://github.com/HHS/simpler-grants-pdf-builder/commit/27fde0b99628505843c888b226990d05171b876f))


### Miscellaneous Chores

* bump boto3 in the python-minor-and-patch group across 1 directory ([de1575f](https://github.com/HHS/simpler-grants-pdf-builder/commit/de1575f75288a06eb07ca278f24d1d32b6f716c5))

## [3.40.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.39.1...nofos-v3.40.0) (2026-09-17)


### Features

* default CDC NOFOs to the text-only cover ([#925](https://github.com/HHS/simpler-grants-pdf-builder/issues/925)) ([ede09d1](https://github.com/HHS/simpler-grants-pdf-builder/commit/ede09d1581c1273aa3747f3f72a225611b2b8f19))


### Bug Fixes

* exclude administrative metadata from readability metrics ([#921](https://github.com/HHS/simpler-grants-pdf-builder/issues/921)) ([70ec2a1](https://github.com/HHS/simpler-grants-pdf-builder/commit/70ec2a16958f2c59a67ca5f72b08eb0fc95ac7e9))

## [3.39.1](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.39.0...nofos-v3.39.1) (2026-09-17)


### Bug Fixes

* classify Google Docs and no-destination links outside broken internal links ([#920](https://github.com/HHS/simpler-grants-pdf-builder/issues/920)) ([c7a4531](https://github.com/HHS/simpler-grants-pdf-builder/commit/c7a45312a6e86045c190118b7db8daba7c758c33))
* import an underscore-only tagline as blank ([#919](https://github.com/HHS/simpler-grants-pdf-builder/issues/919)) ([a045b97](https://github.com/HHS/simpler-grants-pdf-builder/commit/a045b97de55d7957215921e6925657c28b6d5ab6))


### Tests

* pin how duplication treats the "Before you begin" variant ([#917](https://github.com/HHS/simpler-grants-pdf-builder/issues/917)) ([4a5c180](https://github.com/HHS/simpler-grants-pdf-builder/commit/4a5c1804eef81a532ab9a505570c32a0f3948197))

## [3.39.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.38.0...nofos-v3.39.0) (2026-09-17)


### Features

* give every import error a specific message and a documented catalog ([#914](https://github.com/HHS/simpler-grants-pdf-builder/issues/914)) ([5f060ff](https://github.com/HHS/simpler-grants-pdf-builder/commit/5f060ff2dc7b7755d4d9fdaea71d3b256726d2fa))
* **metrics:** show which import errors are behind the error rate ([#916](https://github.com/HHS/simpler-grants-pdf-builder/issues/916)) ([f9398de](https://github.com/HHS/simpler-grants-pdf-builder/commit/f9398dea1d7f301f174324f4de4d185e86033aab))

## [3.38.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.37.0...nofos-v3.38.0) (2026-09-16)


### Features

* add HRSA requirements for new NOFO imports ([#911](https://github.com/HHS/simpler-grants-pdf-builder/issues/911)) ([065be97](https://github.com/HHS/simpler-grants-pdf-builder/commit/065be973dc04a5dad7ea1d1dfec44261ac3f2825))
* **metrics:** add paragraph metric and responsive five-card layout ([#903](https://github.com/HHS/simpler-grants-pdf-builder/issues/903)) ([0822c29](https://github.com/HHS/simpler-grants-pdf-builder/commit/0822c2928ddfddce40f10cfeed890c63855fe946))


### Bug Fixes

* number canonical ACF priority lists on import ([#910](https://github.com/HHS/simpler-grants-pdf-builder/issues/910)) ([a2bb2ea](https://github.com/HHS/simpler-grants-pdf-builder/commit/a2bb2ea4f2e9d90db360b2fa10c6b3270cbe3b39))
* repair endnote warning location links ([#906](https://github.com/HHS/simpler-grants-pdf-builder/issues/906)) ([8fd4d7a](https://github.com/HHS/simpler-grants-pdf-builder/commit/8fd4d7a97cd1bfef66ec5107a4b7b4620d9eb63c))

## [3.37.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.36.0...nofos-v3.37.0) (2026-09-14)


### Features

* manage metrics viewer access in Django admin ([#895](https://github.com/HHS/simpler-grants-pdf-builder/issues/895)) ([887914f](https://github.com/HHS/simpler-grants-pdf-builder/commit/887914fe0646aba3892aa481b4de578663e5e936))
* **metrics:** show Tier 2 clearance metrics ([#900](https://github.com/HHS/simpler-grants-pdf-builder/issues/900)) ([88dd7df](https://github.com/HHS/simpler-grants-pdf-builder/commit/88dd7df84f941a47e8b91a793c3b518d65a46d8c))


### Bug Fixes

* align metrics page layout with existing pages ([#893](https://github.com/HHS/simpler-grants-pdf-builder/issues/893)) ([17eaba4](https://github.com/HHS/simpler-grants-pdf-builder/commit/17eaba448416898d1ed70abd626c3f1244509fba))
* **metrics:** use Internal label in metrics accordion copy ([#897](https://github.com/HHS/simpler-grants-pdf-builder/issues/897)) ([9f76194](https://github.com/HHS/simpler-grants-pdf-builder/commit/9f76194d22843cca7581e72ea2219b4b94c1d2f9))
* stabilize container security scans ([#898](https://github.com/HHS/simpler-grants-pdf-builder/issues/898)) ([9118e1b](https://github.com/HHS/simpler-grants-pdf-builder/commit/9118e1b5211a0bc7ba7311ff7d287228612e4bd9))
* use TLS for Word conversion provider requests ([#883](https://github.com/HHS/simpler-grants-pdf-builder/issues/883)) ([2d8134e](https://github.com/HHS/simpler-grants-pdf-builder/commit/2d8134eb3c8cf8449b0829332634d413d3752102))


### Documentation

* add NOFO import rules reference and PR template ([#896](https://github.com/HHS/simpler-grants-pdf-builder/issues/896)) ([6ecdfa1](https://github.com/HHS/simpler-grants-pdf-builder/commit/6ecdfa1f1cd2952d74dd9437e23750b6da62538e))

## [3.36.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.35.0...nofos-v3.36.0) (2026-09-11)


### Features

* add "Metrics viewers" permission and gated metrics page skeleton ([#867](https://github.com/HHS/simpler-grants-pdf-builder/issues/867)) ([7993c3c](https://github.com/HHS/simpler-grants-pdf-builder/commit/7993c3c2e48f882fcab1131d33fc7ebd65cd7a53))
* add ImportAttempt tracking for import quality metrics ([#866](https://github.com/HHS/simpler-grants-pdf-builder/issues/866)) ([d2cd0ed](https://github.com/HHS/simpler-grants-pdf-builder/commit/d2cd0edc0f1a4efd77537ffb8883abf9b304b469))
* add NOFO Builder usage & quality metrics page (step 4) ([#869](https://github.com/HHS/simpler-grants-pdf-builder/issues/869)) ([3c1035f](https://github.com/HHS/simpler-grants-pdf-builder/commit/3c1035f93354e79f253419323f56cdc5eda7ab18))
* add query layer for usage & quality metrics ([#868](https://github.com/HHS/simpler-grants-pdf-builder/issues/868)) ([2d3b505](https://github.com/HHS/simpler-grants-pdf-builder/commit/2d3b505ca1a3021bb4dbaef231812e02c96bbd02))
* filter Builder metrics by OpDiv ([#887](https://github.com/HHS/simpler-grants-pdf-builder/issues/887)) ([333bb4c](https://github.com/HHS/simpler-grants-pdf-builder/commit/333bb4c968614ac9a8b1db28cb9267ae20ea61b4))
* link bracketed endnotes during Word import ([#885](https://github.com/HHS/simpler-grants-pdf-builder/issues/885)) ([650260d](https://github.com/HHS/simpler-grants-pdf-builder/commit/650260da827433770db6a9413f4e4945256556ff))


### Bug Fixes

* explain status-dependent NOFO actions ([#860](https://github.com/HHS/simpler-grants-pdf-builder/issues/860)) ([e9710ca](https://github.com/HHS/simpler-grants-pdf-builder/commit/e9710ca12fa1e35bb908f7f9ed4fc1e15cc3b2ca))
* mirror upstream grype ignores for new Python stdlib CVEs ([#889](https://github.com/HHS/simpler-grants-pdf-builder/issues/889)) ([554de8f](https://github.com/HHS/simpler-grants-pdf-builder/commit/554de8f50194b254d10675e368577d6668193523))
* pass the built Docker image via artifact, not cache, in code scans ([#890](https://github.com/HHS/simpler-grants-pdf-builder/issues/890)) ([c84fd3c](https://github.com/HHS/simpler-grants-pdf-builder/commit/c84fd3ca0620d35648d5d596e87870fa0faa60e8))
* preserve historical Builder metrics after record deletion ([#874](https://github.com/HHS/simpler-grants-pdf-builder/issues/874)) ([6a2514e](https://github.com/HHS/simpler-grants-pdf-builder/commit/6a2514ee9987f9e4591065047373abb6d4c9b6fd))
* prevent PDF preview from rendering the login page ([#879](https://github.com/HHS/simpler-grants-pdf-builder/issues/879)) ([2f80b9f](https://github.com/HHS/simpler-grants-pdf-builder/commit/2f80b9f868996c9566d75c80bb8610a8d5852c78))


### Documentation

* add metrics dashboard setup and access guidance ([#892](https://github.com/HHS/simpler-grants-pdf-builder/issues/892)) ([b178b15](https://github.com/HHS/simpler-grants-pdf-builder/commit/b178b15db90368b70d3fe37ef0c9814b5b321b8e))


### Miscellaneous Chores

* bump the python-minor-and-patch group across 1 directory with 2 updates ([#891](https://github.com/HHS/simpler-grants-pdf-builder/issues/891)) ([1d2364d](https://github.com/HHS/simpler-grants-pdf-builder/commit/1d2364d060dad2e485db08fdb62a2122989255d1))
* **deps:** prefix pip Dependabot commit messages for PR title lint ([#881](https://github.com/HHS/simpler-grants-pdf-builder/issues/881)) ([d2b0bbd](https://github.com/HHS/simpler-grants-pdf-builder/commit/d2b0bbd03352af0d8b0194173c9938778361ffa0))

## [3.35.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.34.0...nofos-v3.35.0) (2026-09-08)


### Features

* add structured assistance listing (CFDA) number field to Nofo, flag-gated ([#861](https://github.com/HHS/simpler-grants-pdf-builder/issues/861)) ([430a55e](https://github.com/HHS/simpler-grants-pdf-builder/commit/430a55e94ea676aa56a3b8f7c283b1f0982540eb))
* warn editors about long callout boxes ([#857](https://github.com/HHS/simpler-grants-pdf-builder/issues/857)) ([8b9a027](https://github.com/HHS/simpler-grants-pdf-builder/commit/8b9a027ce47760daf3f017e91efd135ddd39534a))


### Bug Fixes

* increase spacing below PDF H3 headings ([#864](https://github.com/HHS/simpler-grants-pdf-builder/issues/864)) ([a559e79](https://github.com/HHS/simpler-grants-pdf-builder/commit/a559e793d3406d537d14b8b86ec910a0bfada7bb))
* prevent shared footer overflow on narrow screens ([#871](https://github.com/HHS/simpler-grants-pdf-builder/issues/871)) ([e25cda4](https://github.com/HHS/simpler-grants-pdf-builder/commit/e25cda46b88a1071121cec0c8e173fcc20fa39bd))

## [3.34.0](https://github.com/HHS/simpler-grants-pdf-builder/compare/nofos-v3.33.0...nofos-v3.34.0) (2026-09-03)


### Features

* add publish-to-SGG permission gate (OpDiv Admins and Superusers) ([#854](https://github.com/HHS/simpler-grants-pdf-builder/issues/854)) ([dce5f12](https://github.com/HHS/simpler-grants-pdf-builder/commit/dce5f12a7d7534c940645e1a2b6e8cd68251fda7))
* persist readability metric snapshots for NOFOs ([#834](https://github.com/HHS/simpler-grants-pdf-builder/issues/834)) ([479bc76](https://github.com/HHS/simpler-grants-pdf-builder/commit/479bc76fc8d5f4863df28c4e46835a9af5fb9207))


### Bug Fixes

* capitalize NOFO in group filter label on NOFO index page ([#850](https://github.com/HHS/simpler-grants-pdf-builder/issues/850)) ([1e7827e](https://github.com/HHS/simpler-grants-pdf-builder/commit/1e7827e4b593980566eb13f24ccd14ef92f2a98d))


### Miscellaneous Chores

* add release-please automation for CHANGELOG and release PRs ([#848](https://github.com/HHS/simpler-grants-pdf-builder/issues/848)) ([87f0695](https://github.com/HHS/simpler-grants-pdf-builder/commit/87f069577e827c37e48d8c9054b749a0b0bed770))
* **deps:** update django-ninja to 1.6.3 and boto3 to 1.43.72 ([#849](https://github.com/HHS/simpler-grants-pdf-builder/issues/849)) ([014b24e](https://github.com/HHS/simpler-grants-pdf-builder/commit/014b24e9571a9591c543d4f084d8efe47865d1ee))

## [3.33.0] - 2026-05-26

### Added

- Added a new "group": NIH: National Institutes of Health
  - NOFOs can now be assigned to this group, as well as users

### Fixed

- Fixed the Group display in the title on the index page
  - It used to say "Nih in progress NOFOs", now it says "NIH in progress NOFOs"

### Migrations

- Add "NIH" group to NOFOs
- Add "NIH" group to CompareDocuments
- Add "NIH" group to ContentGuide
- Add "NIH" group to ContentGuideInstance
- Add "NIH" group to BloomUser

## [3.32.0] - 2026-05-20

### Added

- Added a new user role called "OpDiv Admin"
- Opdiv Admins can manage users for their group, including:
  - See all users in their group
  - Add a new user to their group
  - Delete a user from their group
  - Edit users (including reset passwords) for users in their group
  - Note that OpDiv admins can add/delete other OpDiv admins
- Added a new user role called "Composer Admin"
  - This replaces the previous role which was the inbuilt "is_staff"
  - There are no new permissions or behaviours for a Composer Admin user
- We are reusing a lot of the team management UI for this, which is why we built it

### Changed

- Change the Microsoft feedback form to a new one
- Remove "required" validation for these NOFO attributes:
  - Agency
  - Subagency
  - Subagency 2
  - Tagline
- The ByB page eRA variant now always says "eRA Commons Registration"

### Migrations

- Add migration for "is_opdiv_admin" on the user model
- Add migration for "is_composer_admin" on the user model

## [3.31.0] - 2026-04-28

### Added

- Allow superusers to see all users
- Allow superusers to add new users
- Allow superusers to delete users
- Add edit operations for other users:
  - Edit name
  - Edit group
  - Edit password
  - Edit superuser status (if a bloom employee)
- Add a "Using this Guide" variant of the BYB page for HRSA's content guide

### Fixed

- Don't double up on strong tags in callout boxes

### Migrations

- Add migration to change description of Group for BloomUser

## [3.30.0] - 2026-04-15

### Added

- Added new designer: Andrea C
- Allow adding a new subsection as the first subsection in a NOFO
- Add an export view for a ContentGuide (not a ContentGuideInstance)
- Add export functionality to "Download" cells on composer index table

### Changed

- Return to the page you were on after deleting a subsection
  - Scroll down to the subsection just _before_ the one you deleted
- Return to the page you were on after adding a subsection
  - Scroll down to newly added subsection

### Fixed

- Fix the ASPR logo
- Prevent adding subsections to NOFOs other than the one you are looking at
- Remove unneeded margin under application date
- Add titles for "export" views
- Stronger sanitization for NOFO metadata on document import
- Add new NIH logo to prevent undesired visual artefact

### Migrations

- Add migration for new HRSA designer

## [3.29.0] - 2026-03-17

### Added

- Add 2 new coaches: Ashley and Jennifer

### Fixed

- Stop 1-cell tables getting a "table--callout-box" class
- More explicit "set cookie" logic for grabzit

## Migrations

- Migrations for 2 new coaches: "ashley", and "jennifer"

## [3.28.0] - 2026-03-10

### Added

- Added a new Before You Begin page option to the NOFO Builder: "BYB page with eRA"

### Migrations

- Add new "before_you_begin" attribute: "era"

## [3.27.0] - 2026-03-05

### Added

- Add a new option to NOFOs: export
  - Exporting to Word is a MAJOR release but not a breaking one

## [3.26.0] - 2026-02-25

### Added

- Added new theme: "NIH Light"
- Add a "Duplicate NOFO action"

### Fixed

- Decompose empty headings during import
- Fix for no longer removing "bolded" images
- Use relative urls for fonts and image srcs

### Migrations

- Add new theme "portrait-nih-white"

## [3.25.0] - 2026-01-20

### Added

- Add smaller size for very large right column callout boxes
- Add a diff UI for subsection body updates in the NOFO Builder

### Changed

- NOFO numbers that include "RFA-" will default to the CDC theme
- Default "getting started" accordion to open on Composer index pages

### Fixed

- The API now returns optional fields in an optional manner
  - (Works for GET and POST)
- Show validation message for "no opdiv" import error
- Allow whitespace before "Opdiv:" keyword when looking for Opdiv
  - This works for all "suggest\_\*" functions
- Show names of untitled subsections in the "not started" alert for composer writers
- No more line-breaks on the composer subsection accordion tags
- Make "small" font size smaller for right-col callout boxes

## [3.24.0] - 2026-01-06

### Added

- Added new theme: "SAMHSA Light"
- Add "README" overview to the composer app
- Add an audit history page for the Composer Writer app
- Add a "compare" page for UPDATE audit actions in the Composer Writer

### Changed

- Use pencil icon for "Build your application" step
- Automatically assign "optional" to ContentGuideInstance subsections based on instructions
- Allow title casing for "Key Facts" and "Key Dates" subsections
- Add "thin" icon variant for IHS theme

### Fixed

- Fixed how instructions are associated with subsections when creating a ContentGuideInstance
- Explicitly mark "Style Bold" text as bold on import
- Don't duplicate sections and subsections by repeatedly confirming a draft NOFO
- Fix how callout box phrases with a colon ":" are bolded if they already have bold styling
- Update django-ninja (included a breaking change)

## [3.23.0] - 2025-12-10

### Added

- Add preview page for NOFO writers
  - Make sure preview page hides hidden sections and shows values for variables

### Changed

- Upgrade Python from 3.12.12 to 3.14.2
- Show a title derived from subsection.body for subsections with no name on Composer pages
- Prefill "key facts" variables with values from the NOFO Writer "details" page
- Add new style for variables with filled-in values
- Add "optional" and "hidden" labels to the "Guide to tags"
  - Auto-open "Guide to tags" when looking at a newly-created ContentGuideInstance
- Published content guides on "start" page now sorted by latest updated
- [Temporary] Prefill OpDiv field of "staging" ContentGuideInstances with "CDC" name
- Remove the lock icon from instructions for NOFO writers

### Fixed

- Add a fix for importing ContentGuides
- "Admin" link for superusers now works as expected for ContentGuideInstances
- Don't show the "hidden" field on subsection edit page for "variables" subsections
- NOFO Composer header links to admin/writer index depending on current url
- Hide edit buttons for locked, non-optional subsections
- Add html ID attribute to callout boxes with no headings
- Standardize table widths for composer index pages
- Standardize vertical spacing for the top of the section_overview page

## [3.22.0] - 2025-12-08

### Added

- Add Composer screen for NOFO Writer variable editing
- Add "Show/Hide" radios to subsection editing screen for optional subsections
  - Hide the rest of the inputs (except done) if user selects "hide" option
- Add subsection labels to writer section overview
- Add "new draft NOFO" alert to writer section overview for new drafts
- Add "Not started" alert to writer section overview for no-longer-new drafts

### Migrations

- Add fields to ContentGuideSubsection:
  - variables
  - hidden

## [3.21.0] - 2025-12-06

### Added

- Added "Writer" flow
  - Writer dashboard
  - Writer "start" page: pick from published content guides
  - Writer "details" page: add your NOFO info
  - Writer "Yes/No" conditional questions
  - Writer section overview page
  - Writer subsection edit page for subsection.body
- Add "status" to ContentGuideSubsections
- Remove "enabled" from ContentGuideSubsections
- Add "expand all" button to section overview page

### Changed

- System Admin content guide creation routes are just for "staff" users
- Move "configure section" link to top of section overview page

### Migrations

- Add new fields to ContentGuideInstance:
  - activity_code
  - federal_assistance_listing
  - statutory_authority
  - tagline
  - author
  - subject
  - keywords
- Add new field to ContentGuideSubsection:
  - status
- Remove field from ContentGuideSubsection:
  - enabled

## [3.20.0] - 2025-10-31

### Added

- Add "Published" status to ContentGuides
- Add a publishing and unpublishing flow for ContentGuides
- Create a duplicate ContentGuide when unpublishing a ContentGuide
  - This is so that we can track version history of published ContentGuides

### Changed

- Show an "Archived" warning banner when viewing an archived ContentGuide

### Migrations

- Add new "published" status for ContentGuide objects
- Remove "active" and "retired" statuses for ContentGuide objects

## [3.19.0] - 2025-10-31

### Added

- Add right-aligned "Preview" button to Section overview pages in Composer
- Add "Optional/Required" field to Subsection edit field
- Add labels to the subsection edit radio button labels
- Add a "search NOFOs" page for superusers
- Add an "OpDiv" column to the admin view for a NOFO
- Add functionality for adding/deleting a Content Guide subsection
- Add "preview" page for Composer
- Added syntax highlighting to Ace editor for {variables}
- Add django-markdown-editor markdown extension for wrapping {variables} with spans

## Removed

- Remove "Yes/No" as an edit_mode option (replaced by "Required/Optional" field)

### Changed

- Add updated_display and created_display utils for consistent date presentation in index tables
- Detect presence of variables ("{var}") on composer import
- Change Composer tags to new format
- Scroll-to-top button now on multiple composer pages
- Allow "instructions" to be edited like a subsection body

### Migrations

- Add a new ContentGuideInstance model for NOFO writers
- Change up ContentGuideSection to point back to either a ContentGuide _or_ a ContentGuideInstance (but not both)
- Remove "yes_no" edit mode for ContentGuideSubsection
- Add new "optional" field to ContentGuideSubsection

## [3.18.0] - 2025-10-31

### Added

- Add "instructions" to matching subsections

### Changed

- Change labels on ConentGuideSubsection accordions to match prototype
- Use "locked" by default for new ContentGuideSubsections
- Hide the first ConentGuideSubsection of a group if:
  - it has no body
  - it has no instructions
  - it has the same name as the group

### Fixed

- Show "destructive" alert message when deleting a Content Guide

### Migrations

- Default new ContentGuideSubsection edit_type values to "locked"

## [3.17.0] - 2025-10-28

### Changed

- Updated list of coaches and designers
  - Retired coaches:
    - Aarti
    - Alex
    - Emily
    - Hannah
    - July
  - Retired designers:
    - Abbey
    - Emily B
    - Emily I
    - Jackie
    - Kevin
  - New coaches:
    - Laura
    - Sara D
    - Sara T
  - New designer:
    - Ben B

### Migrations

- Updated list of coaches and designers 👆

## [3.16.0] - 2025-10-24

### Added

- Add new app: "composer"
  - Add index view
  - Add import view
  - Add archive view
  - Add edit title view
  - Add "section" overview (with accordions)
  - Add subsection edit view

### Changed

- Cleaned up the martor text editor to look more like Annie's designs
  - Larger text
  - Active button is blue
  - Black border, squared edges

### Fixed

- Docraptor live mode should be a boolean, otherwise it is always true
- Removed trailing slash from the couple of URLs that (unintentionally) had them

### Migrations

- Add new "composer" data models: ContentGuide, ContentGuideSection, ContentGuideSubsection

## [3.15.0] - 2025-10-15

### Added

- Added a new app: "compare"
  - Compare will be "guides" renamed, because "guides" is no longer relevant

### Changed

- Invalidate all links to NOFO Compare for now

## Removed

- Removed all "guides" data and references
- Removed (unused) view for editing a CompareDoc subsection
- Remove all files related to "guides" app
- Remove (almost) all code related to DOCRAPTOR_LIVE_MODE
- Remove the view for NOFO import compare: we don't need it now that there is a "compare" app

### Migrations

- Remove all 'guides' models and data

## [3.14.0] - 2025-10-13

### Added

- Add new field to Document objects: "updated_by"
  - It stores the logged in user who made the most recent edit

### Fixed

- Remove "get all audit events" function that runs when editing a NOFO

### Migrations

- Add 'updated_by' val to NOFO and ContentGuide

## [3.13.0] - 2025-10-10

### Changed

- Downgrade Python from 3.13.x to 3.12.12

## [3.12.0] - 2025-10-03

### Added

- Add "NOFO Compare" to header
- Add "Step" title to side nav for NOFO Compare

### Changed

- Submit a support ticket footer link is visible for all users
- "Compare" is a new option in "NOFO Actions" drop down
- Change all references to "Content guides" to just say "Documents" on Compare side of things
- Many improvements to side nav for NOFO Compare
  - Highlight background colour of "ADD", "DELETE", "CHANGED" in side nav
  - "ADD" has blue outline now
  - Add sticky "Step" headers between the nav items in the side nav
  - Auto scroll side nav items as we scroll down the document
  - Keep the index number of nav items as we scroll past sections

### Migrations

- Add migration for new "from_nofo" field to ContentGuide objects

## [3.11.0] - 2025-09-30

### Removed

- Remove 'h7s' check from NOFO warnings
  - Since we upgraded DocRaptor, we have stopped manually tagging them, so there is no action to take anymore.
- Remove the "LIVE/TEST" toggle in the header
  - Now, the buttons themselves will download different kinds of PDFs

### Changed

- Show "check broken links" and "check heading errors" in a tabbed interface
- Remove "external links" option from NOFO actions menu. Add it to the "Things to check" section.
- Added new HRSA designer: Kerry

### Migrations

- Add migration for new HRSA designer

## [3.10.0] - 2025-09-16

### Added

- Add "Before You Begin" page setting for superusers and 1 other user
- Add "Nofo actions" dropdown menu, align with NOFO title
  - Move print buttons down below
  - Remove NOFO action buttons in blue box
- Add name of user who last updated a NOFO for more transparency

### Migrations

- Change 'sole_source_justification' boolean val into 'before_you_begin' ENUM

### Changed

- Remove "status" table on nofo_edit page, in favour of status picker in blue box.
- Move "↑ Top" button on NOFO Edit page to bottom right
- Rearrange print buttons, so that "Download PDF" always prints a 'live' NOFO

### Fixed

- Remove 1px outline from table headings in PDFs

## [3.9.0] - 2025-09-05

### Changed

- Use "pipeline: 11" which uses the newest Prince release, Prince 16
  - More details here: https://www.princexml.com/releases/16/
- Use USWDS sortable table for NOFO index instead of 3rd party library

### Fixed

- Show deletions in compare page in order
- Fix martor bug in admin console where subsection content could not be edited
- Fix next query param redirect on login
- Retrieving NOFO audit history is more efficient
- Remove JS code from "Page break" input on subsection edit page
  - Same functionality, but simpler implementation
- Fix bug on /compare page if no subsections are selected

## [3.8.0] - 2025-08-21

### Added

- Content Guides have "groups" now
  - Most users can only see content guides from their group
  - Bloom users can see content guides from all groups
- Add edit table to Content Guide edit page
  - Allows everyone to edit name
  - Allows bloom users to edit group
- Add site header admin link for Content Guides
- Add "created" and "updated" fields to admin view for a NOFO

### Changed

- Admin management panel for Content Guides is cleaned up
  - Looks a lot like the admin management panel for NOFOs does
- Demote heading sizes inside of sections with no title pages
- Application Checklist subsection only gets a page-break when in Step 5

### Fixed

- Fix site header admin link for Section pages
- Fix CSS for Application Checklist tables in Step 3
  - Some very specific CSS would only apply if the tables were in Step 5
  - Other too general CSS should only apply to tables in Step 5
- Show "Have questions?" callout box inline when it is _not_ in step 1
- Shave .5 px off small toc items now that we have seen some GS-exported templates

### Migrations

- Change help text for the "group" attribute of a BaseNOFO
  - It is now shorter and more general so that it works for both kinds of objects

## [3.7.2] - 2025-08-18

### Fixed

- Fix Word import bug by downgrading python-mammoth

## [3.7.1] - 2025-08-18

### Changed

- Use trash can icons for the "delete" column on Content Guides index
- NOFO status picker in blue box on nofo_edit page is now a select box (previously a link)
- Set full-width tables for this section is now a checkbox (previously a button)
- Change "active" nav link on compare page to blue
- Don't show "Have questions?" subsection in Content Guide

### Fixed

- Center trash can icons for the "delete" column on Content Guides index
- Add failure notification messages on Content Guide compare page if AJAX update fails (or partially fails)
- Fixed height for the "filenames" sticky header on diff page
- Disable "compare" buttons when no subsections are selected on Content Guide edit page
- Require 3 contiguous characters in heading before merging subsections in diff (previously, it was 1 character)
- Remove empty elements in diff side-by-side comparisons

## [3.7.0] - 2025-08-06

### Added

- Export a CSV list of changes from the Content Guide compare page

### Changed

- Change Content Guide index page to add more onboarding help
- Use filename without suffix as default Content Guide name
- Change site header to say "NOFO Boilerplate Compare" for "/guides" urls
- Completely redo Content Guide edit page
  - Add checkboxes to select/deselect which subsections to compare

### Migrations

- Add migration to change label of content_guide.title to refer to "name", not "title"

## [3.6.0] - 2025-08-05

### Changed

- Huge rewrite of HTML diffing engine
- Content Guide Compare page now supports a side-by-side diff or consolidated diff
- Content Guide import now defaults all "comparison_type" fields to "body"

### Migrations

- Add migration for setting all "comparison_type" fields to "body" on import

## [3.5.0] - 2025-08-05

### Added

- Implement image uploads for NOFO cover images
  - Users can now add, edit, or remove cover images their NOFOs
  - Superusers can see a listing of all images uploaded and which NOFO they belong to
- Add left-hand floating menu for in-page navigation of a NOFO's major (H2) headings
- Add button for users to apply full-width tables per section
  - Add emoji icon near the "Configure section" link if full-width tables are active
- Add cover image for CDC-RFA-DP-25-0014
- Add a page for superusers to see manually uploaded images
- Add an ADR (Architecture Decision Record) for which diff library we are planning to use

### Changed

- Find and replace functions can replace hrefs if formatted as links
- Replace multiple icons in a table cell, should it come to that

### Fixed

## [3.4.1] - 2025-07-14

### Added

- Add new nav breadcrumb for "Build your application"

### Changed

- Show "Find & Replace" and "Page breaks" button in review states
- Don't allow "Find & Replace" or "Page breaks" after publishing
  - Once published, NOFOs should generally not be edited
- Create "Edit" links for tables where all values are on 1 page
  - This means we remove the "Edit" links from table rows (for individual values)
- Change all app logs to JSON strings
  - Fixes very long multi-line console output in our app logs in prod
- Remove "import" and "export" buttons to NOFO models and audit events
- Set app timeout time in gunicorn to 90 seconds (was previously 900 seconds)

### Migrations

- Change "DOGE" status to "Dep Sec" (Deputy Secretary) status

## [3.4.0] - 2025-06-25

### Added

- Add cover image for DGHP FY25 NOFOs
- Add a new status: "DOGE"

### Migrations

- Add migration for new "DOGE" status

## [3.3.0] - 2025-06-25

### Added

- Add new theme: CDC Portrait (DGHP)
- Add new image(s) for HHS-2026-IHS-​IPP​-​0001​

### Changed

- DO find and replace subsection.name values on Find + Replace page
- DO NOT replace URLs on Find + Replace page
- More comprehensive error messages for section.name and subsection.name validation errors
  - Delete NOFOs with heading errors now, don't keep them
- Use "extract content" function in all find+replace types of interfaces
- NOFO title and short name are separated now
  - It made sense to group them before, but the "matched values" logic for the title field makes the double inputs really messy.

### Fixed

- Fix contextual button text for "Save" title, "Remove" page breaks, and "Replace" values

### Migrations

- Add migration for new DGHP theme

## [3.2.2] - 2025-06-16

### Added

- Add a warning message to ".rodeo" domain and ".dev" domain
  - Now that we have multiple versions of the NOFO Builder up, we want to prevent people from using the wrong one

## [3.2.1] - 2025-06-10

### Changed

- Removed django-version-number
  - This library was preventing us from upgrading Django beyond 5.1
- Updated most of the libraries:
  - Can't update markdown past 3.5 because of martor

## [3.2.0] - 2025-06-09

### Added

- Add "Find and replace" functionality
  - Allows you to find a term within the body of the NOFO and change it everywhere
- Add "Remove page breaks" functionality
  - Allows you to bulk remove page breaks you may have added
  - Note that the original 3 page breaks can't be removed this way
- Allow `<br>` tags in heading strings
- Add cover images for HHS-2025-ACF-OCS-EF-0177, ACF-OCS-EE-0118
- Add healthcheck endpoint at /health
- Add `db-migrate` command that can be run from built container
- Add "import" and "export" buttons to NOFO models and audit events

### Changed

- Consolidate Theme options (Theme, Cover, Icon style) on one page
  - This means we removed the 3 individual edit pages (and views, forms, etc)
- Temporarily stop logging audit events for model updates
- Temporarily set the app timeout time for 15 minutes
- Add the "Important: public information" subsection after _last_ matching subsection
- Show agency name (instead of subagency) on front cover for HHS-2025-ACF-OCS-EF-0177 and HHS-2025-ACF-OCS-EE-0118

### Fixed

- Show audit events for deleted subsections on the "All updates for NOFO" page
- Add AWS Load Balancer domain to ALLOWED_HOSTS
- Add current hostname to ALLOWED_HOSTS if using a private IP range starting with "10."
- Refresh AWS DB connection password periodically

## [3.1.0] - 2025-05-12

### Added

- Add configuration in settings.py for AWS database connection

### Changed

- Changed top-level app directory from `./bloom_nofos/` to `./nofos`
- IHS not-selected top nav link borders on section pages are white
- Tag docker images built with Makefile with latest git sha (or "latest")
- Show sticky flash message for edits on nofo_edit page

### Fixed

- match_view_url needed to be updated to look for uuid vals in urls

## [3.0.0] - 2025-05-07

### Changed

- Use uuids for NOFO.id, section.id, subsection.id
- [BREAKING] All NOFO urls are broken because of the database migration
- Use uuids for ContentGuide.id, section.id, subsection.id
- [BREAKING] All Content Guide urls are broken because of the database migration

### Added

- Add script to download all NOFOs and ContentGuides to a .csv

### Changed

- Makefile commands can be run from a Docker image

### Migrations

- Change id fields from integers to UUIDs for our main models
  - Includes: NOFO, Section, Subsection, ContentGuide, ContentGuideSection, and Subsection
- Remove the separate `uuid` field that is no longer needed

## [2.17.0] - 2025-05-05

### Added

- Added a Makefile so that we can lint and run tests and stuff

### Changed

- Dockerfile now uses python -slim image, not python -alpine image
- Dockerfile runs as non-root user, which is a security best-practice

### Migrations

- Add `uuid` field to NOFOs, Sections, and Subsections (and ContentGuide equivalents)
  - Note that the `uuid` field is not being used for anything yet, it just exists

## [2.16.0] - 2025-05-04

### Added

- Compare content guides
- Delete a content guide
- Use width classes for HTML tables on nofo_edit page
- Add cover image for HHS-2025-IHS-ALZ-0002
- Early concept of "change this everywhere" feature for application deadline
- 4 new cover images for ACF nofos:
  - hhs-2025-acf-ofa-fn-0015.jpg
  - hhs-2025-acf-ofa-zd-0013.jpg
  - hhs-2025-acf-ofa-zj-0014.jpg
  - hhs-2025-acf-ofa-zb-0109.jpg

### Changed

- Update Python version to 3.13.2
- Editing a content guide name from the nofo_edit page works better
- Show HTML table classnames on nofo_edit page and martor preview
- Don't show ADDs on Content Guide compare screen
- Don't show red lines on Content Guide compare screen
- "nofo_compare" function accepts a list of statuses to exclude
  - for example, we don't want to show the matches on the diff page

## [2.15.0] - 2025-04-18

### Added

- Add License: CC0 1.0 Universal (Public Domain Dedication)

### Changed

- Allow any number of "required strings" for content guide subsections
  - More correctly, up to 100

## [2.14.0] - 2025-04-14

### Added

- Added a real "edit" page for Content Guides
- Add in an "edit" page for Content Guide Subsections

### Migrations

- Update options for comparison_type of a Content Guide Subsection

## [2.13.0] - 2025-04-10

### Added

- Add completely new app: guides
  - Add basic functionality: we can import a content guide and edit its title
- Added a separate page for the NOFO exports
  - It is now possible to export for all users in your group
- Added a real "edit" page for Content Guides
- Add in an "edit" page for Content Guide Subsections

### Changed

- Change cover page "modifications" message for HRSA NOFOs
  - "Modified [date]. Review updates." → "Last modifed [date]. Review updates."

### Fixed

- Fix to allow unbolded "Other required forms:" string in appliction checklist
- Fix link to edit modification date in the subsection edit page for the mods table
- Fix for nested lists no longer importing correctly

### Migrations

- Add migrations for subclassing all of our Nofo models
  - a ContentGuide is related but not the same as a Nofo

## [2.12.0] - 2025-03-31

### Added

- Show audit events since modifying a NOFO on its own page
  - Also provide a markdown table that people can copy and paste
- Show the modification date in the subsection edit page for the mods table
- Add links in nofo_edit page "actions" box to new audit page and mods date
- Added initial version of RandyReport on account pages
  - The name will have to change for sure
- Add default column classes to HTML tables on import
  - Previously, it was just markdown tables
- Show previous heading level on "create subsection" page

### Changed

- Added new HRSA designers
  - Dvora
  - Jennifer
  - Marco
- Removed former HRSA designers
  - Doretha
  - Gwen
  - Shonda
- Removed former Bloom coaches
  - Idit
  - Mick
  - Morgan
  - Sara
  - Shane
- Also match "Annoucement type/version: Initial" when we slam that Modifications button

### Migrations

- Add migration for added/removed designers & coaches

## [2.11.0] - 2025-03-21

### Added

- Add 2 new statuses: Paused and Cancelled

### Changed

- When you save a subsection, the nofo_edit page loads at the top of that subsection
  - Same when you add a new subsection
  - Same with the "back" link
- Change index page to show 4 groupings: in progress, published, paused, cancelled
  - Remove "all", since probably nobody uses this
- "Add modifications" now finds all instances of "Announcement type: New" and changes them to say "Announcement type: Modified"

### Migrations

- Add migration for new statues

## [2.10.0] - 2025-03-19

### Added

- Added "Past versions" to the nofo audit history page
- Added a tooltip to the box emoji that explains the subsection is a callout box

### Changed

- Update Python version to 3.12.2
- "Live mode" timeout is 5 minutes
- Archived NOFOs can't be edited in any way
  - This includes hiding all the edit UI links

### Fixed

- Published NOFOs can't have subsections added or removed

## [2.9.0] - 2025-03-18

### Added

- Reimporting a NOFO saves a past revision of that NOFO from now on
  - We don't expose this in the UI yet, but it is now IMPOSSIBLE to wipe out your past NOFO by reimporting another NOFO over it

### Changed

- Temporarily set the "Live mode" timeout to 90 minutes
- Add rounded corners by default to all inline images
- Breadcrumb links now have a 5px top border
- Allow page break styles within tables
- Allow empty sections
  - No longer creating a default empty subsection when a section is created
- Error message tooltips match colour blocks at the top on nofo_edit page

### Fixed

- Remove "Jump to a step": we don't have links here anymore so they should go
- Normalize whitespace for MS Word AI-generated alt text

### Removed

- Super duper custom callout box from the front cover of HRSA-24-014
  - Replaced with the "modifications" setting

### Migrations

- Add "successor" field to NOFO model

## [2.8.0] - 2025-03-12

### Added

- Add new theme: "CDC Portrait (DHP)"
- Added "Login.gov" user attributes to admin page
- Add explanation for `429` links on the external links status table

### Changed

- Green button colour 🟢
- Lower word count for smaller "Key dates"/"Key facts" callout boxes (>= 80 chars, up from >86)
- Change top nav breadcrumb colours for section pages in DHP theme
- Rotate certs for login.gov staging
- Remove "local" cert: only 2 envs exist now
- Update style map for "w:" and "heading 8" styles
- Use MS form for feedback form (no longer using Airtable)

### Fixed

- Solve "page break" floating at the top in Safari
- Login page once again displays errors correctly

### Migrations

- Add migration for the new DHP theme

## [2.7.0] - 2025-03-05

### Added

- Add hint text to "Add page break?" radio buttons
- Adds login.gov as an authentication option

### Changed

- "Top" link is more visible on nofo_edit page
- "Preview" tab is more visible (blue background)
- Markdown Guide button is more visible (orange background)

### Fixed

- Don't apply default list-style-type styling to lists with "type" attribute

### Migrations

- Adds login.gov ID to users model

## [2.6.0] - 2025-02-27

### Added

- Added the status to the edit_nofo actions box, with a link to the "edit status" page

### Fixed

- Make sure the "Last changed" time on the NOFO edit page is in EST
- Fix the "compare" page for when there are NO changes

### Migrations

- Added a new theme: 'portrait-cdc-dhp'

## [2.5.0] - 2025-02-26

### Added

- Add new "{id}/compare" route for comparing a new NOFO document to an existing one
- Add a "modifications" status to published NOFOs:
  - Only "published" NOFOs can be modified
  - There is a 'modified' message on the cover page
  - There is a new setting in the NOFO edit page allowing you to set a modifications date
  - A "Modifications" section is added to the end of your NOFO:
    - This section shows up in the table of contents, but it does not have a section page
    - It comes with 1 subsection: a table for you to list changes and the date
      of those changes

### Changed

- Use a MS 365 form for feedback instead of a Google Form
- Breadcrumb links are no longer clickable (instead, they are just visual indicators)
- When you open a NOFO Builder PDF in Acrobat, the Bookmarks tab will be open by default
- "Important: public information" callout box will appear after specific subsection names in section 3 of new NOFOs
  - If no matching subsection names are found, it will appear at the end of section 3 like normal

### Fixed

- Fixed a bunch of things in the diff interface:
  - Use full-word diffs, so `<del>January</del><ins>March</ins>` instead of `<del>Janu</del><ins>M</ins>ar<del>y</del><ins>ch</ins>`
  - Show linebreaks that exist in body content (easier for lists, for example)
  - Reclassify whitespace-only changes as "MATCH" not "UPDATE" (in markdown, they generally don't matter)
  - Hide the "Basic information" subsection because it duplicates information
- Fix for more list styles that were not importing correctly ("List Bullet1, Bullet 2", etc)

### Migrations

- Added a new attribute to NOFO model: "modifications", a datetime object (default null)

## [2.4.0] - 2025-02-13

### Added

- Add classes to Table of Contents based on number of items
  - The idea is to shrink the table of contents a bit if lots of items show up
- Add a new icon for "award" (only for 2 CDC NOFOs for now)
- Add 2 new images for CDC-RFA-CE-25-0114-b
- Add cover image for CDC-RFA-CK-25-0125 and CDC-RFA-JG-25-0178
- Add inline images for CDC-RFA-CE-25-0114
- Can use 'page-break' to add a page-break in markdown body
- Add confirmation page for re-importing a NOFO if the IDs don't match up
- Add "Important: public information" callout box to section 3 of new NOFOs
- Adds Login.gov as an authentication option

### Changed

- All page break visuals say "page-break" now, dropped the "-before", "-after"
- In the nofo section editor, page breaks added to a section now say "page-break"
  - Previously, it was just a dashed line, but nobody knew what that meant
- Loop through sections to create breadcrumbs
  - Support "Understand Review, Selection, and Award" as a new section name
- Preserve existing page breaks when a NOFO is reimported
  - Note that this is a best-guess effort: if subsections are renamed, page breaks can't be preserved
- DocRaptor IPs can now be updated by superadmin users
- Requires Login.gov certs and ENV vars to be set for devs.

### Fixed

- Retry failed external link requests so that more of them will show up green
- H7 warning notice at the top of a NOFO now handles h7s in markdown body as well
- Preserve heading links for h7 headings (other heading levels worked before, but not h7s)
- Remove unneeded nested lists "li > ul > li" for BYB page and appendices
- Page breaks were not possible to add to subsections without a heading
- page-break-after was briefly not working
- Small ToC links are all the same colour

### Migrations

- Add "Important: public information" subsection to non-archived, non-published NOFOs
- Adds login.gov ID to users model

## [2.3.0] - 2025-01-17

### Fixed

- NCIPC Teal theme link colour is now darker to meet AAA contrast

### Migrations

- New theme: NCIPC Blue
- Rename previous theme: DOP → NCIPC Teal

## [2.2.0] - 2025-01-14

### Added

- Add script for exporting reimport audit events
- Add cover images for:
  - CDC-RFA-CE-25-0114
  - HHS-2025-ACF-IOAS-OTIP-ZV-0002
  - HRSA-25-020
  - HRSA-25-021
  - HRSA-25-029
  - HRSA-25-033
  - HRSA-25-082
- Add "highlight-strong" class to shared CSS
- Add more style map rules for bullets
- Added "Link text" to the external links page
- Added default subsection and order behavior to Section model

### Changed

- Styling changes to external links page for acommodate more cols
- Style maps are better at handling lists when importing .docx files
- Before You Begin page uses 'sole_source_justification' to show alternate version, not a specific NOFO ID

### Fixed

- Fixes issue where archiving a NOFO would fail due to validation checks requiring at least one section
- Links starting with "file:///" should be flagged as broken links
- Hotfix to make viewing content tables easier in edit view
- Return sections by "order" for nofo.get_first_subsection()
- Return sections and subsections by "order" in the API response

### Migrations

- Add 'sole_source_justification' boolean field to Nofo objects

## [2.1.0] - 2025-01-10

### Added

- Add cover image for HRSA-25-044, HRSA-25-066

### Migrations

- Add "Jana", our new NOFO Designer
- Add "Shonda" and "Lynda" as HRSA Designers

## [2.0.0] - 2025-01-10

### Added

- Add heading styles for H7s in edit and preview modes
- Add cover image for HRSA-25-007, HRSA-25-042
- Add 2 inline images for HRSA-25-066
- Add list style for quint nested lis
- Add new error messaging for NOFO validation
- Added validation rules for NOFO models

### Changed

- Improve validation and error handling for section titles and subsections
  - [BREAKING] Make Section model's name and html_id fields required
  - [BREAKING] OpDiv: required in NOFO document, or else they won't import
  - [BREAKING] Nofos must have a section
  - [BREAKING] Sections must have a subsection
  - Add custom HeadingValidationError class for clearer error messages
  - Add data migration to populate empty fields with valid values
  - Update tests to handle new validation requirements
- Change heading sizes in edit mode
- Remove "Fix in Word and reimport." note in warning message
- Change ACF heading styles
  - h1s: 36 pt, 700
  - h4s: 600
  - h7s: 11.5pt, 600, #264a64
- Change how sublist headings are identified in application checklist
  - headings with links must also not have a checkbox
  - cells with "Narratives" are headings now
- All tables in appendices are full-width
- Speed up "create_nofo" function
  - Batch create sections and subsections in "\_build_nofo"
- All links are blue now, not black
- White background in svg circle in HRSA light

### Fixed

- Fix for links after colons in callout boxes
  - Visually, they would look like "Key:Link", now they look like "Key: Link"

### Migrations

- Require "name" and "html_id" for section
- "nofo.title" 250 chars or less
- "section.title" 250 chars or less
- "subsection.title" 400 chars or less

## [1.42.0] - 2023-12-24

### Added

- Add cover image for CDC-RFA-IP-25-0007
- Add cover image for CMS-2V2-25-001
  - Also add inline images
- Add utility classes for different list counters

### Changed

- Updates to CMS theme:
  - Fix background and text colour for cover page
  - "Standard" icons are blue
  - Tighter line-height for h5s
  - Smaller, bolder h7s
- Speed up "add_headings_to_nofo" function
  - Precompile regex patterns for heading ID substitution
  - Batch update sections and subsections

### Fixed

- Don't demote h7s, since there is no lower heading level

## [1.41.0] - 2023-12-18

### Added

- Add cover images for HSRA-25-032, HSRA-25-075, CMS-3Y3-25-001
- Add a new custom CDC theme: CDC (IOD)
- Add new "staging" group for users to test NOFO Builder safely
- Add new API endpoints for importing and exporting NOFOs

### Changed

- Find ranges for numbered sublists: include "8 to 15." and "8 — 15." (emdash)
- H7 styling in ACF now bold and slightly smaller (12.5pt)
- Add links are CMS blue (no more links in the theme colour)

### Migrations

- Add new user group: "staging"
- Add new theme: "portrait-cdc-iod"
- Make some fields nullable: "filename", "inline_css", "subagency2"

## [1.40.0] - 2023-12-16

### Added

- Add new command for downloading NOFOs with published times
- Add new command to count all section name lengths and subsection name lengths
- Add inline image for CDC-RFA-25-0061
- Add cover image for HRSA-25-019
- Add cover image for HHS-2025-ACF-ECD-TH-0106
- Add cover image for HSRA-25-071

### Changed

- Decompose instructions boxes that start with "Instructions for new nofo team"
- Made the import button more dynamic

### Fixed

- Loading gif also used on re-import page
- bug: since adding replace_links, replace_chars was not being applied

### Migrations

- Add one new coach ("Sara") and 1 new HRSA designer ("KieuMy")

## [1.39.0] - 2023-12-04

### Added

- Add loading state to 'import' pages with little galloping horse gif
  - Import doc files and import JSON files
- Add new command for downloading all 'print' audit events

### Changed

- Setting "Live" mode is only good for 5 minutes
  - After 5 minutes have gone by, it will revert to "Test" mode again

### Fixed

- Creating superusers from the terminal doesn't set the 'force_password_reset'
  flag
- Reduce horizontal hit area for radio buttons (was previously full-width)
- Link to NOFO in success message for JSON import
- Remove borders and left padding from `<fieldset>` elements by default

### Migrations

- Migrate some audit events with string values for "changed_fields" to valid
  JSON

## [1.38.0] - 2023-11-29

### Added

- Added ability to export and import NOFOs as JSON
  - Only superusers can do this!
- Add script to pull links from all non-archived NOFOs
- Add inline image for CDC-RFA-JG-25-0055
- New cover images for HRSA-25-036, HRSA-25-080
- Add dash (⁃) as bullet for all quadruple nested bullets

### Changed

- Cloned NOFO statuses automatically set to "draft", regardless of original
  status
- Condense Before You Begin page for NOFO: CDC-RFA-PS-25-0008
  - This will be a sole-source thing, but for now it's just for this one
- Tighter line-lengths for `<a>` tags in the application checklist table
  - Helps to visually distinguish several multi-line anchor tags in the same
    cell

### Removed

- Remove admin-only view to export all NOFO links
  - We used this once ever

### Fixed

- Replace "www.grants.gov/web/grants/search-grants.html" with
  "grants.gov/search-grants"
- Replace "www.grants.gov/web/grants/forms/sf-424-family.html" with
  "grants.gov/forms/forms-repository/sf-424-family"
- Replace "www.cdc.gov/grants/dictionary/index.html" with
  "www.cdc.gov/grants/dictionary/index.html"

## [1.37.0] - 2023-11-21

### Added

- 2 new HRSA designers, and 1 new Bloom Coach
- 2 new images, for HRSA-25-70, HRSA-25-76
- Support src="data:..." images in the NOFO Builder 🖼️
- Add "Heading level" `<select>` to subsection edit page
  - Remove Heading level hint text from Subsection name label
  - Remove "h2" from the options from heading level
    - H2s are for Sections, not Subsections

### Changed

- Make text in right hand callout box smaller if too many words
- Titles with 166 chars or more now get the smaller classname
- White table borders are now 3px instead of 2px
  - More emphasis on the line, basically

### Fixed

- Mention the name of the preceding subsection on the 'New subsection' page
- Do not bold paragraph in th that follows a strong
- Add 33% and 66% width classes
- Tables with no rows no longer crash the app

### Migrations

- "Stephanie V" instead of "Stephanie" for HRSA

## [1.36.0] - 2023-11-19

### Added

- 2 new HRSA designers, and 1 new Bloom Coach

### Migrations

- (Same) 2 new HRSA designers, and 1 new Bloom Coach

## [1.35.0] - 2023-11-18

### Added

- Added a new "migrate" step to migrate the database before deploying the app
  - migrate waits for the tests to pass
  - deploy waits for migrate to pass

### Changed

- Smallen the font size (even more) for NOFOs with very, very long titles (> 230
  chars)
- Add bold font-weight to the first paragraph in a table heading

### Fixed

- Only deploy the app if the "test" job finishes successfully
  - Previously, it would always deploy

### Migrations

- Update some of the field descriptions on the NOFO object

## [1.34.0] - 2023-11-18

### Added

- Added (small) cover image for HRSA-25-026

### Changed

- Always show user permissions in the same order on the admin screens
- Force emails to lowercase when new users are created
- Automatically lowercase email addresses during login attempts

### Migrations

- Default "force reset password" field to True for new users

## [1.33.0] - 2023-11-18

### Added

- New alert box for NOFOs that have H7 headings
  - H7 headings need to be manually fixed in the PDF
- New column for the heading level in the nofo_edit view
  - Slight change to subsection_edit page to match new heading tag styling
- Add image for CDC 0047
  - Add alt image for CDC 0047
- Automatically assign all new PEPFAR NOFOs to cdc-pepfar.jpg

### Changed

- Smallen the font size (again) for NOFOs with very long titles (> 170 chars)

### Fixed

- Preserve bookmark targets that have been getting stripped out
- Convert literal asterisks to `&ast;` inside of HTML PARAGRAPHS in table cells
  - We did this for lists already but paragraphs need the same treatment
- Criteria tables with a page break or table in front of them should also be
  full-width

## [1.32.0] - 2023-11-09

### Changed

- Autodeploys from GH Actions

## [1.31.0] - 2023-11-08

### Added

- Add new view to verify individual external URL responses
- Add button to copy list of broken links on nofo_edit page
- Add new coaches and designers
  - Remove a couple of retired coaches
- Add audit events for printing, importing or reimporting a NOFO

### Changed

- Un-bold paragraphs in table headings
  - Means that multi-line table headings are unbolded by default
- Remove stroke on CDC logo svg
- Add CSS class to add bullets to lists
- "Adam 👀" is now "Ready for QA"
  - We are cleaning up our act, to my enormous disappointment
- Change the string values for the cover image names

### Fixed

- H7 elements are properly recognized as subsections
- Add migration to fix previous "PRINT..." audit events that were not JSON
  formatted
- Convert literal asterisks to `&ast;` inside of HTML lists in table cells
- More left padding on callout box lists that are NOT in the right hand column
- More specific CSS selector for application table divs
- Application list checkbox cells that are not sublists have bottom borders
- "Adam 👀" status needs yellow highlight background

## [1.30.0] - 2023-10-28

### Added

- Convert 'Heading 7' styles from Word
- Add cover image for CDC-RFA-DD-25-0157
- Add cover image for CDC-RFA-DP-25-0024
- Add cover image for HRSA-25-068
- Add cover image for HRSA-25-025
- Add cover image for HRSA-25-027

### Changed

- Allow users to remove subagency and subagency 2
- HRSA tagline is now HRSA blue!
- Show subagency under the logo on the small image page, not subagency 2
  - For HRSA, show the agency, not the subagency
- Reimporting a NOFO that already has a cover image won't replace the image
- Change heading links on NOFO view page
- "Other required forms" and "attachments" are sublist headings in application
  table

### Fixed

- Restructure HTML in the Application Checklists for better styling
  - Previously, I was using a CSS hack because I didn't have enough elements to
    style
- 'Criterion' tables are always small
- Find ranges for numbered sublists
  - Match for "8-15.", "8 - 15.", "8 through 15."
  - Remove the border under "Attachments"
- ids inserted using markdown attributes should not show up as 'broken links'
- Added more known styles for the mammoth style map

## [1.29.0] - 2023-10-19

### Added

- Ignore single-celled tables that include the phrase "-specific instructions"
  - These are new instructions boxes
- Add cover image for CDC-RFA-DP-25-0012

### Changed

- Add "TEST" to the audit event for a printed NOFO if we are in test mode

### Fixed

- Add broken bookmark links to alert box
  - Add styling for broken bookmark links
- Update DocRaptor env var
- Fix CDC logo text for all backgrounds in portrait mode
- Hide "alt text" row when cover style is text only
- Manually return a 500 response when an exception is raised by requests lib

## [1.28.0] - 2023-10-11

### Added

- Link in the footer to CHANGELOG so latest changes are visible
- Manually add audit event when printing a NOFO
- Add image for HRSA-25-67
- Add image for HRSA-25-63
- Add default column widths for application checklist
  - Col 1: 45%, col 2: 40%, col 3: 15%
- Add link to submit a support ticket for HRSA users
- Add cover_image and cover_image_alt_text fields
  - If there is a cover image, then the 'alt text' field shows up on nofo_edit
    page

### Changed

- Use Firefox user agent for the "check links" page
- Essential change to favicon
- Change CDC blue to `0057b7` instead of `005eaa`
- Tables with "Criterion" header are table--small

### Fixed

- Fixed: Wrap all text that says "de minimis" with `<em>` tags
- Show order number of subsection with no name in alert boxes for broken links
- Case-insensitive match when looking for hrefs to convert to new header ids
- Preserve line breaks in table heading cells
- Add missing svg images from USWDS

## [1.27.0] - 2023-10-03

### Added

- Highlight improperly nested headings on the "nofo_edit" page
  - Test for:
    - Consecutive headings at the same level, no text between
    - Consecutive headings where second is larger, no text between
    - Subsequent headings that skip levels, with text between
  - Color them red, add a light red background, add a tooltip with error message
- Highlight broken links on the "nofo_edit" page
  - Color them red, add a light red background, add a tooltip
- Add little "copy" icon button that copies ids to the clipboard
  - For section ids
  - For subsection ids
  - Add "#" to beginning of ids
- Add uswds JavaScript files to the base theme file (not the NOFO theme file)
  - The motivation for this is so that we can get tooltips to work
- Add a group filter ("Bloom/All") for Bloom users on NOFO index

### Changed

- Added "re-import to fix" instruction to alert boxes
- No bueno was not bueno
- Add default width classes to markdown tables with 3,4,5 cols
- Updated column headers on NOFO index table
- "Top" link on nofo_edit page is always visible
  - Appearing and disappearing was causing issues
- Rename "NOFO data" to "Basic information"
- Remove "Basic information" from "Step 1"
- More if/else logic to support 2 application dates 😖

### Fixed

- Fix outline for back link on nofo_edit page
- Reduce left-hand spacing for bullets in callout boxes
- Make sure large tables have full-width table styles applied

## [1.26.0] - 2023-09-13

### Added

- count_updates script can optionally show user ids for individual nofos
- Add "archived" field to NOFOs
  - Don't show archived NOFOs on NOFO list page
  - Add warning banner for archived NOFOs to "view" and "edit" pages
  - Deleting NOFOs now just archives them
  - Archived NOFOs can only be seen by Bloom users

### Changed

- Try to keep callout boxes all on one page
  - Increase right padding for callout boxes
  - Move them up
  - Reduce vertical padding
- Uniform link colours matching the USWDS
- Accept numbered sublists in application checklist

### Fixed

- "Logout" link was broken, so it's fixed
- "Preview" link in markdown editor has "USA Blue" link text
- Specify exact Python version in Dockerfile
- Fix 2 broken cover images
- preserve_heading_links function now accounts for multiple links preceding
  headings
- Fix for heading links where the HTML id includes an ampersand

## [1.25.0] - 2023-08-27

### Added

- Add 'section_detail' page to add and remove subsections
  - 'section_detail' page must be manually visited for now
- Added mailto link to the 400 page
- Add cover image for "cdc-eh-25-011"
- Add cover image for "rfa-ce-25-149"
- Add a command line function can return all edits per nofo or for all nofos
- Sections called "Modifications" should also not have a cover page

### Changed

- Updated most of the libraries:
  - Can't update markdown past 3.5 because of martor
  - Can't update django past 5.0.8 because of django-easy-audit
- Change the floating header on NOFO edit page
  - Print buttons float now
  - Added "add or remove subsections"
  - Better little icon for the "top" button
- Changed URL patterns for subsections (include the section id as well)
- Very small update on "Before you begin" page
- Smallen cover page title if longer and there is an image
- Use svg arrows for the back links, not unicode arrows

### Fixed

- Automatic Endnotes "h1" heading would mess up documents where h2s are the
  highest heading level
- Fix an if condition that was broken for callout boxes
- Make sure footnote/endnote in-text refs are <sup>-wrapped
  - This means that footnote will work for callout boxes and on the "edit" page
- Smaller list number sizes for endnotes

## [1.24.0] - 2023-08-09

### Added

### Changed

- Accept NOFOs with H2s as the highest-level heading
  - No longer demote headings in these NOFO documents
- Replace weird unicodes in the application table checklist on import
  - No longer have a list of acceptable substitutes in
    "replace_unicode_with_icon.py"
- Fix reading order for right col callout boxes
- Default cover page for HRSA NOFOs now the text theme
- Reimporting a nofo changes all the "Nofo data" as well
  - Set the nofo.title as well
  - Re-importing redirects to edit page, not index page
- Remove tables that start with the phrase: "Instructions for NOFO Writers:"
- Add "br" after 'Have questions?'
- Put subsection 'other actions' into a little accordion box
  - We don't want people to click them accidentally

### Fixed

- Make sure "preserve_links_in_headings" finds all links in headings
- Fix for erroneously replacing heading IDs which were subsets of other ids
- Preserve existing links to table headings when importing documents
- Fix for "preserve_table_headings": also include empty links preceding headings
- Remove empty "absolute--right-col" wrapper for sections that don't need it
- One more format fix for the "Have questions?" callout box
- Preserve 'endnotes' as well, not just 'footnotes'
  - Make sure that endnotes get `<sup>`-wrapped as well
- Make sure that inline CSS makes it in properly

## [1.23.0] - 2023-07-26

### Added

- Add a user-visible route to delete a subsection
- Filter the available THEMES by a user's group
- Filter the available NOFO DESIGNERS by a user's group
- Admins can now clone a NOFO
- Show last login time for user accounts on admin screen
- Add the error reporting form to the 500 page
- Add JS file to sort the nofo index table
  - Added a comment in the pyptoject.toml file about it

### Changed

- Redirect logged-in users from the homepage to the index page
- Import look for heading/broken links that look like `#_`
  - "preserve_heading_links" function more inclusive about what ids it preserves
  - "find_broken_links" function more inclusive about what ids it preserves
- Disabled input for subsections with no subsection name
- Broken internal links widget works properly now
- Footnote ids are preserved during initial HTML import for DOCX files
- Remove "Group" from Nofo index page for non-bloom users

### Fixed

- When replacing IDs in our "preserve_heading_ids" method on import, find and
  replace for old links
- Add more stylemaps to my mammoth import config
- Deleting a NOFO is chill now (no 404 error)
- Solve layout bug where buttons next to each other wouldn't be rounded
- Add empty value to nofo designers
- Fixed permissions issue with viewing subsections
- Migrate old nofo.designer value in previously published nofos
- Application checklist boxes become umlauts sometimes
- Remove Normal_0 style map

## [1.22.0] - 2023-07-12

### Added

- Add "group" to NOFOs (represents the OpDiv the NOFO is associated with)
- Add "group" to users (represents the OpDiv that the user comes from)

### Changed

- Update Python version to 3.11.9
- Allow 'bloom' users to change a NOFO's group
- Add read-only group to user table
- Add read-only group to nofo index table and nofo edit page
- Set NOFO group to user's group during import
- Non-bloom users can only see NOFOs from their group

### Fixed

- Revert mammoth style maps for bullets
  - Mammoth actually converts them properly, so I am ignoring ListParagraphs
    explicitly
- Always return the first subsection by order in the nofo template
- Remove GroupAccessObjectMixin from the Detail view to allow for printing (we
  have other restrictions on that one)
- Remove "start_server.sh" file to resolve Dockerfile warning

## [1.21.0] - 2023-06-26

### Added

- Major release: Uploading .docx files are (mostly) equivalent to the .html
  imports
- Add admin-only route to export all external links from a NOFO
- Add CSS class for light blue table backgrounds (previously this was an inline
  fix)
- Add new theme: CMS blue
  - Works in no-text mode or hero image mode
- Reconstruct footnotes for the .docx imports
- Added "filename" field to store filename along with the NOFO

### Changed

- Do not remove headers from tables with a rowspan other than one
- Clean up table output in markdown conversion
  - Pretty print the HTML and remove classnames when table HTML is used
- More style maps added based on an early version of HHS-2026-ACL-AOD-DDUC
- Ignore "FootnoteReference" warning messages when importing .docx files
  - There is currently no way to build style maps for these
- Insert a "next page" link before the running header nav
  - Hopefully this allows screenreader users to avoid that focus trap
  - Update: removed this

### Fixed

- Change on-screen text around file importing to refer to .docx files before
  .html
- Wrap soup in a body tag if there isn't one.
- Remove classes in HTML uls and ols
- Catch broken links that look like "about:blank"
- Add endnotes header to the .docx files as well
  - Do not add an Endnotes header if one already exists
- Fix asterisks causing unintentional italics
- Do not swap out icons if table cells contain multiple instances
- Fix for weird lists that look like this:
  `<ul><li><ul><li><ul><li><ul><li>Item</li></ul></li></ul></li></ul></li></ul>`
  - We were seeing them in docx imports
- Add tbody tags to tables imported from .docx files
  - Previously all the cells became `<th>` elements, in a huge `<thead>` (with
    no tbody)
- Unwrap empty `<sup>` tags, which are lying around in Word exports for some
  reason
  - Also unwrap empty `<em>` tags
- Broken heading/bookmark links from docx files show up on the edit page
- Bookmark links followed by a paragraph are preserved
  - Add classes for bookmark levels
- Heading links for docx documents are preserved
- Alt text for the CMS logo is fixed
- White logo for the CMS logo shows up in browser PDF readers
- If consecutive lists don't have classnames, do not join them.
- Add a fix for callout boxes imported from .docx files

## [1.20.0] - 2023-05-20

### Added

- Allow .docx imports
  - Using a library called mammoth to covert .docx files to HTML
  - Created a new constance-configurable variable called "strict mode" for .docx
    imports
  - Added a list of known styles for the mammoth style map
- Add a Prince role mapping to the CSS theme
  - Basically, we are mapping `div[role="heading"]` to a paragraph tag
- Add information on creating users to the README
- Try adding a bookmark heading level 7

### Changed

- Use PNG logos for ASPR on cover page
- Consolidate the coach and designer onto the same page
- Strikeout & disable print buttons on localhost
- Colour changes for the ASPR theme
- Updated README with improved setup instructions

### Fixed

- Better new CDC logo

## [1.19.0] - 2023-04-25

### Added

- Add "superuser status" to the users add + edit page
- Add thin icons now that somebody has asked for them
  - Only visible for NOFOs using the ACF theme
- Added new button group for "View PDF | View HTML | Download PDF"
- Allow images as background of section pages
  - Don't actually add the image in CSS, we will do that using inline CSS for
    now
- Wrap all text that says "de minimis" with `<em>` tags
- Cover image for CDC-RFA-DP-24-0025
- Add section page background images for 0025
  - Add black and white images to test
- Add new CDC logo

### Changed

- Harmonize the page-break-befores and make them searchable
  - page-break-after
  - column-break-before
  - column-break-after
- Change the header nav
  - Add a link to the admin backend for the NOFO for superusers
  - Remove the "Logout" link which nobody uses

### Fixed

- Menu doesn't disappear until ~680px now, not 1024px like before
- Application checklist borders weren't computing properly for ballot boxes,
  hmmm
- Unwrap "empty" spans instead of decomposing them
  - Spaces were getting missed sometimes, now they aren't
- "combine multiple links" function now joins 3 or more links in a row if needed
  - previously, it would only join 2 at a time

## [1.18.0] - 2023-04-08

### Added

- Added section ids to the table captions on hover in edit mode
- Nested lists now work with ols as well as uls
  - Supports intermixing them as well (eg: ul, ol, ul)
  - nested ols use "a,b,c" instead of "1,2,3"
  - double-nested ols use "i,ii,iii"
    - also include new ol styling on edit pages
- Add "align-top"/"align-bottom" classes for table headings and cells
- Added new styling for "page-break-after|before" elements in edit view

### Changed

- Longer timeout time in gunicorn
- Changed NOFO number for ACF 0039
- Lengthen final list items that don't need the avoid-page-break class to 85
  chars

### Fixed

- Removed a bunch of custom CSS rules now that we have NOFO-specific CSS
- Checklist icons are usually "◻" (medium square) but sometimes "☐" (ballot box)
- Solve weird page break bug affecting section 4 headings
- "Get Ready" in nav to match the section title (uppercase "R")
- Smaller padding for v v big table in ACL 0029

## [1.17.0] - 2023-03-29

### Added

- New theme: ASPR (white)
  - Removed the blue theme because we don't need it

### Changed

- Remove all nbsps on import, rather than piecemeal
- Only newline `<strong>` tags in right column callout boxes
- Add "page-break-before: avoid" to short final list items
- Bigger CMS logo
- Swap out `<img>` logos for `<svg>` logos
  - ACF
  - ACL
  - ASPR
  - CDC
  - CMS
  - HHS
  - HRSA
  - IHS
- Swap out the alert `<img>` for an `<svg>` on the HRSA 14 cover

### Fixed

- Add subsection order number to page title if there is no subsection name
- Update the date on the little callout box for HRSA 14
- Move the CMS logo down so that it aligns better with text baseline on cover
  page
- Clean up cover page for ACF medium image
- Show the right heading level for callout boxes with headings
- Never show "Contacts and support" sublinks in ToC, no matter the
  capitalization

## [1.16.0] - 2023-03-25

### Added

- Added cover image for HHS-2024-ACF-ACYF-EV-0039
- Added (back) the little callout box for HRSA 14

### Changed

- Use "Write" in the running nav for section 3 if the section name inclues
  "Write"
- Change ACL line-height to 1.4
- Bigger logo for CDC all-text
- Use SVG icons instead of img icons for table of contents
  - Finally, I can get rid of all those hardcoded images
- H7 'headings' in ACF are now 13pt
- Slightly less padding on the main NOFO index page table
- Remove the name of the subagency from the CMS cover page
- Default to text covers for ACF and ACL
- Default to standard icons for ACL
  - Also hide the edit link
- Smaller h1 font size for HHS-2024-ACF-ACYF-EV-0039

### Fixed

- The check for Basic information headings is more robust
- Handle HTML in strings for the wrap_text_before_colon_in_strong function
- Remove static_icon function and all static images associated with it
- Shipped a fix for NBSP tags in headings
- Properly tag the TOC and TOCI after seeing some error logs

## [1.15.0] - 2023-03-09

### Added

- Add utility classes for table rows
- Edit links float now for improved clickability
- New "icon style" attribute for NOFOs

### Changed

- New default image for the preview NOFOs
- Double default timeout to 59 seconds
- Allow markdown content in taglines
- Ensmallen the H5 and H6 headings for the CMS theme
- Use <svg> icons instead of <img>s in section cover pages

### Fixed

- Rename folder for CDC-RFA-EH24-0044
- Smaller h1 on the title page if the title is too long
- All sections should trigger a page break before
- Stop sequential tables eating each other
- Remove 65% width for criteria tables
- Use official version of martor, no longer relying on a forked version
- Add pale blue background to CMS medium cover header
- Small CSS tweak to avoid orphan on HHS-2024-ACF-OPRE-YE-0195
- Fix double backslashes in table cells on import
- Application table fixes
  - Better understanding of when a cell is in a sublist
  - CSS is more precise

## [1.14.0] - 2023-03-08

### Added

- Add "page-break-before" class on import to 3 subsections:
  - "eligibility", "program description", and "application checklist"
- Add "designer" field to Nofo object
- Add "created" field to Nofo object
  - Updates whenever the Nofo is changed or its (sub)sections
- Show Nofo number on the "title" page
- Added another one-off: a callout box to the cover page of HRSA 014
- Cover image for CMS-1W1-24-001

### Changed

- Tag the table of contents list as a TOC
- Replace "before you begin" icon with SVG, not image
- Hide BYB Adobe Reader callout box on ACL 0025
- Nofo listing table on the main page
  - Show Coach and Designer
  - Show "Updated" instead of "Created"
  - Flip the "Edit" and "View" links
- Only show NOFO last updated times in table if they were updated today
- Remove ACF blue theme, since it is not allowed right now
- Rename "Medium image" to "Small image" for cover page options
- Light Blue icon for HRSA blue theme on ByB page

### Fixed

- Pencil icon SVG should show up for "write" or "prepare"
- Adjustments to fit the table of contents on one page
- Absolutely position checkbox svg to emulate bullets
- HRSA section pages now have white icons again
- Headings in first row of HTML tables (not markdown) have proper CSS styling
  - Borders are back!
- Links in table headings (what) should be currentColor
- Sort nofo table by last updated
  - Limit first column to 25% width otherwise it's ugly
- Smaller H6 size for ACF
- Allow importing Nofos with <a> tags with no href
- Fix adjusting icons in the ToC for the ACF default theme

## [1.13.0] - 2023-03-01

### Added

- It is now possible to switch between "Test" and "live" from the UI
- Cover image for CDC-RFA-EH-24-0044
- Add `<strong>` tags to classes with `font-size: 700` on import
  - skip table headings, and large font classes, but otherwise strong ’em up
- Add ids to page headings for table of contents and before you begin
- Added a new class for ACF white callout boxes (applied manually)
- Added link from subsection edit page to admin page and vice versa
  - Only for superusers
- Add class to empty table rows
- Add "Appendicies" to list of headings without section pages
- Add HRSA blue border svg images

### Changed

- For ACF Nofos, move the "Adobe Reader" annoucement to the Before you Begin
  page
  - For all Nofos except HRSA
- Two more href patterns for the "broken links" widget: "/" links and google
  docs domains
- Extra margin above running footer

### Fixed

- Add custom classnames to callout box subsections
- Fixed imports when font sizes contain decimal pt sizes
- Hotfix: CSS update for moving table of contents up in 1 Nofo
- Shaved off the fill on the checkbox SVG which was fatter than the others

## [1.12.0] - 2023-02-26

### Added

- Add link checker to looks for bad external links
  - Add button to the NOFO edit page for the broken link checker
- Add 'print' button to NOFO edit view
- Text only cover page for HRSA light theme
- Add new NOFO field: icon_path
  - Can be used to change ToC colour
- Added inline images for HRSA 016

### Changed

- Allow for importing tables with colspans or rowspans
  - (They will just be rendered as HTML rather than markdown)
- Change the azure callout boxes to grey in ORR theme
- Show NOFOs that have not been published as the default view
- No red tagline in ORR theme
- Return error messages to users for 400-level errors

### Fixed

- Fix application checklist styles for HRSA
- When section 3 said "prepare" instead of "write", the icon didn't show up
- FIXED: martor’s busted markdown link regex
  - https://github.com/pcraig3/django-markdown-editor/commit/9d78dd0bab9a4bfebcc4841794f6f5d54ad6d91a
- "Border" icons rather than "filled" for ORR theme
- Solid cover background for ORR theme
- Indent application checklists in portrait mode

## [1.11.0] - 2023-02-16

### Added

- Added ACL theme
  - With all-text cover
- Added HTML id to the headers
  - also a little 'copy' button
- Add new NOFO status: "In review"
  - In review NOFOs can’t be edited

### Changed

- Change cover image folder for NOFO whose number changed
- Hide header column configuration options for portrait NOFOs
- Change IHS tagline to blue
- Change small headings to black
- Group the themes together in the theme select widget

### Fixed

- Text only cover page: application date does not break line
- IHS logo smaller than HHS logo
- IHS smaller headings are Arial Bold
- Fix top white bar for CDC blue theme
  - Fix top white bar for CDC blue theme (hero)

## [1.10.0] - 2023-02-13

### Added

- Allow importing docs here callout boxes are not followed by headings
- Add numbers to empty sections in the edit view
- Add callout box indicator in edit view
- Callout box indicator to individual subsection edit view
- Add IHS theme (white)
  - With big text cover page
- Add visual indicator to the NOFO edit page for page/column breaks

### Changed

- Add white band to cover page DOP theme heading
- Allow for colspan header rows with blue backgrounds
- We can give tables classes and they keep them

### Fixed

- Longer width for subsection cover page in-section nav links

## [1.9.0] - 2023-02-12

### Added

- Create get_logo function so that logic for returning logos is contained
  - Get it to work for HRSA and ACF
- Added ACF white theme
- Added "big text cover" versions for ACF in both colours
- Cover for CDC-RFA-TU24-0137
- New form to add spaces in the order of a section
- Generate ID automatically when generating a new subsection with a name
- Really bad last-minute fixes for the CDC DOP NOFOs

### Changed

- Kind of new theme: CDC Portrait DOP with a dark teal colour
- Changes to big-text covers
  - Don't break line for (sub)agency
  - Unbold the Opportunity number
  - More top padding
- Blue tagline for ACF
- Application checklist for ACF
- Preserve "start" attribute in ols on import
- Changed name of the Django Admin area
- No name needed to create new subsections now
- Show NOFO number in the admin next to the sections, to make navigation easier
- Less weight "opportunity number" on cover pages

### Fixed

- Add scroll-margin-top to header cells on NOFO edit page
- Mostly fixed the neglected ACF theme
- Fix the landscape medium image cover for CDC
- Hide sub-bullets for 'Contacts and Support'
- Nudge header nav for section headers down a bit
- Allow "start" attribute in markdown so lists don't always have to start at 1
- Show subsections in admin ordered by the "order" property

## [1.8.0] - 2023-02-08

### Added

- Added an "avoid column break" value to subsections
- Added a little alert box on the edit nofo page to list broken links
  - A broken link has an href that starts with "#h." or "#id."

### Changed

- Removed Yes/No column CSS
- Combine <a> tags on import if they are consecutive and have the same href

### Fixed

- Add white line to the cover page for medium image landscape theme CDC
- Adding page breaks to headings overrides other CSS rules we might have

## [1.7.0] - 2023-02-07

### Added

- New theme: CDC Landscape DOP with a dark teal colour
- Cover images for CDC-RFA-CE-24-0068, CDC-RFA-CE-24-0120
- Add "References" to section titles that don't need section page
- Added utility width classes we can use for table headings

### Changed

- 65% first-column width for all tables after "Criteria" in Step 4
- Keep "Table: " in table captions
- Remove grey top border over tables in landscape mode
- Hardcode "Yes/No" table headers to 17% width
- Stop merit paragraphs from flowing into a new column

### Fixed

- Remove blue line from the cover page for Hero image landscape CDC

## [1.6.0] - 2023-02-06

### Added

- Added Subagency2
- Add classnames to subsection headers arbitrarily
  - In the UI, we allow page-breaks, column-breaks, or None
- Add visual indicators for page breaks and column breaks
  - Only apply page/column break rules for "@media screen"

### Changed

- Darker table borders
- Smaller vertical padding on header in portrait cover page
- Tables with captions all have bolded captions and a line on top
- Empty tables are 100% still and have 25px height rows
- Pale blue background on cover page footer in landscape mode
  - Still on cover page header in portrait mode
- Tables which are 4 columns or over will now always be large, even if they are
  empty
- Remove single column layout for Step 4
  - But make sure "criteria" tables are col-span: all
- In landscape mode, small tables without captions are 100% width

### Fixed

- Add HTML ids and classes to callout box headers
- Un-indent application checklist table cells with links in them
- Small tables with captions don't need col-span: all
- Single asterisks in table cells now escaped automatically

## [1.5.0] - 2023-02-05

### Added

- Find for metadata tags in the imported doc, add to meta tags

### Fixed

- Preserve p tags in imported table cells with more than 1 child
- CDC landscape medium image is normal again

## [1.4.0] - 2023-02-05

### Added

- Add 'white' and 'blue' variant of CDC logo
- Cover image for 0016
- Allow for checklists in tables (wow amazing)
- Added a "column-break-before|after" templatetag for landscape

### Changed

- Remove HHS logo from CDC medium image cover page
  - Stretch image across the page, so it is left aligned.
- HTML in imported tables now leaves p tags if the cell has ul/ol elements
- Return nofos by most recently created
- Change "page-break-after|before" paragraphs into hrs like Google does
- Add nofo.number to icon picking logic

### Fixed

- Use right colours for the CDC portrait medium image cover
- Links in table cells with icons
- Links in callout boxes are preserved
- Reimporting a NOFO re-calculates heading IDs
- Strip messy spans and NBSPs in tables on import
- Center cover images
- Allow saving content for callout boxes in the UI editor

## [1.3.1] - 2023-02-01

### Added

- Added images for next 3 NOFO covers

### Changed

- Refactor the templatetag for returning icons
  - Moved the logic out of the template and into the templatetag function

### Fixed

- Small fixes to wording of "Before you begin" page
  - Push down icon on "Before you begin" page to match other icons
- Strip weird whitespace from NOFO headers on import
- Creating HTML ids for sections and subsections is now atomic
  - This should stop empty HTML ids making it through

## [1.3.0] - 2023-01-31

### Added

- Add CMS theme (portrait + white + icons)

### Changed

- Standardize Opdiv + Agency + Subagency rules for cover page and basic info

### Fixed

- Say "SAM.gov" on Before you Begin page (not "Sam.gov")
- Remove col-span rules (CDC landscape) that no one asked for

## [1.2.0] - 2023-01-30

### Added

- Added "add_section_page" attribute to sections
  - Sections without section pages are not in the ToC and don't have custom
    section title pages
  - Add "no section page" sections to ToC
- Add Endnotes to the imported HTML
  - Decided to manually fix the weird endnotes
- Add success alert that links back to the edited subsection

### Changed

- Add new HRSA blue colour and swap it in as main theme colour
- Add new HRSA red colour for accent colour
- Top breaking pages on h3s
  - Allow H3s to be manually page broken

### Fixed

- Use Helvetica Condensed for the header and footer of HRSA theme
- Use the right icon colour for HRSA theme Before you Begin page
- Remove tagline when not needed
- Adjust tables with new HRSA colour
- Callout box alternative colours for HRSA

## [1.1.0] - 2023-01-24

### Added

- CDC portrait theme
  - Add blue and white variants
- Right column for callout boxes in portrait
- Split text for apply-by date on cover page
- Add "status" key to NOFOs
  - Status is now shown on NOFO index rather than coach
- Paragraph elements containing "page-break-before" function as manual page
  breaks
  - also: paragraph elements containing "page-break-after" function as manual
    page breaks
- Add page break checkbox to subsection headings
- Handle inline images
  - Add HRSA 017 images to the repo
- Add a way to change settings from the Django admin
  - Add a link to toggle this

### Changed

- Bumped heading levels to be closer to the USWDS
  - changed heading colours
- Added page breaks for h3s
- Add colspan: all to headings after the 'purpose' heading
- Remove "coach" from import flow, since we aren't using it
- Add 10px margin for p tags that follow p tags
- A bunch of last minute changes to heading sizes for the 0139
- Turned off "test" mode for printing
- Move callout boxes in right margin until after "Basic information"
  - Change h5 callout box titles to h4
- Remove grey top bar from tables in portrait

### Fixed

- Don't accept markdown files in the import anymore
- Fix: Don't add empty 'class' attribute to headings
- Fix: remove Google tracking information from URLs

## [1.0.0] - 2023-01-22

- First NOFO published! (not true in the end)

### Fixed

- Strip empty HTML tags so that NOFOs don't blow up on import

## [0.0.16] - 2023-01-19

### Added

- New combined CDC and HHS logo
  - Dropped the footer logo
- Callout box for the in-PDF nav instructions
  - Add PDF svg icon
- Alternate callout-box style
- Icons are revamped
  - Now all svgs are in the colour they will end up being displayed as

### Changed

- Fixed the border above tables, reduced spacing underneath
- Use NOFO title for PDF title
- Change body heading sizes to match typescale
  - Larger for h3, h4, h5
- CDC white theme uses vibrant blue everywhere in place of dark blue
- Even in the white theme, the "hero" cover page uses blue background and white
  text
- Use 50% width for section 4 (other than tables)
  - Same with "Before you begin" page
- Tables with 3 cols are "large", and have grey top bar
  - Before it was only for tables with captions
- Clean up header nav colours
- Standardize heading colours
- Underline page numbers in table of contents
- Increase space after lists
- Reduce footer padding: move it on top to separate footer from page content
- Prefer filling in column over balancing them

### Fixed

- Show arrow svgs on bolded li elements in table cells
- Contacts and support section is not a step
- Fix: Headings have less top spacing if they follow another heading

## [0.0.15] - 2023-01-17

### Added

- Added hero image cover style
  - Added new field to nofo: 'cover'
  - Built white and blue themes for CDC
  - HRSA theme needs review

### Changed

- Choose cover image based on directory path matching nofo number

### Fixed

- Reduce list left padding
- Callout box headings are h5s

## [0.0.14] - 2023-01-16

### Added

- Solve for nested lists during HTML import

### Changed

- Section 4 is now 1 column since it was too challenging
- Tables are now only large based on columns, not rows
- Table captions only if preceding text starts with "Table: "
  - Also add a horizontal bar above tables with captions
- Reduce spacing under headings
- Increase spacing under tables

### Fixed

- Fix: Application table styling for CDC 'light' theme
  - Also general table headings in 'light' theme

## [0.0.13] - 2023-01-15

### Added

- Solve for nested lists during HTML import

### Changed

- Shrink vertical margins of list items
- Larger left-padding for lists
  - Shrink vertical margins of lists themselves to match list items
- Slightly lessen table cell padding

## [0.0.12] - 2023-01-13

### Added

- Add new coach: Julie

### Fixed

- Fix: duplicate ids for headers being generated
- Fix: Run NOFO output through HTML validation
- Fix: Internal links broke (eg, Questions callout box)
- Fix: Subsection editing borken

## [0.0.11] - 2023-01-12

### Changed

- Use `pt` sizing for all font-sizes, which means a bunch of things shifted
  around

## [0.0.10] - 2023-01-11

### Added

- Added icon to Before you begin page
  - Before you begin page is in the table of contents

### Changed

- Smallen the font-size partout
  - Tables are even smaller
- New image for the cover page

### Fixed

- CSS for the application table makes it look like a sublist

## [0.0.9] - 2023-01-10

### Added

- Guess the opdiv, agency, subagency
- Add tagline and subagency to NOFO
  - No body text under the "Basic information" subsection is displayed
- Single cell tables become callout boxes
  - Add questions callout box with icon

### Changed

- Move callout boxes after the summary

### Fixed

- Fixed extra spaces that were showing up in links

## [0.0.8] - 2023-01-09

### Changed

- Watermark the image we're using so we don't publish it accidentally
- Add classes to tables based on row count as well as column count

### Fixed

- Swap unicode square for empty checkbox svg in "Application Checklist" table
- Swap unicode arrows for svg up/down arrows in table lists
- Remove empty list items from the DOM

## [0.0.7] - 2023-01-08

### Fixed

- Handle h6s, make them into h7s (ps once rendered)
- Find NOFO name and number if nested in spans
- Handle lists in table cells

## [0.0.6] - 2023-01-05

### Added

- Added a new theme: Administration for Children and Families (ACF)
- Guess the application deadline from the content

### Fixed

- New ACF logo svg file

## [0.0.5] - 2023-01-04

### Added

- Added a button to print the current NOFO to PDF
  - Only works in prod, not locally
  - Increased the number of gunicorn workers, otherwise I was blocking myself

## [0.0.4] - 2023-01-03

### Added

- Added icons to the table of contents page

### Fixed

- Fix styling for CDC NOFO (eg, table styles)

## [0.0.3] - 2023-01-02

### Added

- Added icons to the section title pages
- Add favicon

### Fixed

- View page looks more like rendered NOFO

## [0.0.2] - 2023-12-30

### Added

- Before you start page

### Fixed

- Subsections showing up out of order in prod

## [0.0.1] - 2023-12-29

### Added

- Added a changelog and a version number 👍
