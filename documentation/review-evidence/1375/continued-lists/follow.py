from verify_lists import example, render

s = example("fields")
for name, case in [
    (
        "leading general prose",
        s.replace(
            "Amount: Up to $4,000.", "General guidance.</p><p>Amount: Up to $4,000."
        ),
    ),
    ("missing terminal field", s.rsplit("<p>How to apply:", 1)[0]),
    ("repeat final field", s.replace("All awards", "How to apply: All awards")),
    ("late gap", s.replace('start="4"', 'start="6"')),
    ("late override", s.replace('start="4"><li>', 'start="4"><li value="6">')),
    ("late restart", s.replace('start="4"', 'start="1"')),
    ("late marker", s.replace('start="4"', 'start="4" type="a"')),
    (
        "unrelated first paragraph",
        s.replace("Amount:", "Separate paragraph.</p><p>Amount:"),
    ),
    ("anonymous colon", example("activities").replace("Key tasks:", ":")),
    ("source starts", s.replace("<ol start=", '<ol type="1" start=')),
]:
    soup = render(case)
    print(
        name,
        [
            len(o.find_all("li", recursive=False))
            for o in soup.find_all("ol", recursive=False)
        ],
    )
soup = render(s + "<ol><li>East</li><li>West</li></ol>")
print(
    "next list",
    [
        len(o.find_all("li", recursive=False))
        for o in soup.find_all("ol", recursive=False)
    ],
    soup.find(string="All awards depend on available funds.").find_parent("li") is None,
)
