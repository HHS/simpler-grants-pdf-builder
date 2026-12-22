# Subsection admin section picker — #1561

Local Django test client, SQLite, 250 test NOFOs with six sections each.
Opened the same subsection change form as a superuser. After warming the
form, counted statements with Django's database execution wrapper during
one GET, then timed five more GETs without instrumentation.

| Initial form GET | Before | After |
| --- | ---: | ---: |
| SQL statements | 1,505 | 5 |
| Parent NOFO selects | 1,500 | 0 |
| Section choices in HTML | 1,500 | 1 |
| Median server time (rounded) | 326 ms | 10 ms |

These are local measurements, not production latency estimates. Search
requests happen separately. In Chrome, searching for `TEST-000 Review`
returned the Review section on that NOFO. The admin tests exercise saving
the new selection and denying non-staff access.

Same field at 1280px before opening the picker:

**Before**

![Dropdown with Eligibility selected](before.png)

**After**

![Searchable picker with Eligibility selected](after.png)
