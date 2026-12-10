# 04: Checks on every Occurrence

**What to build:** Every Occurrence's text runs through the Checks before the Order is saved. A failing value is kept exactly as printed and its Field is Flagged with a plain-sentence Reason naming the text.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] [Must] NPI Checks run on the digits after removing spaces and dashes: exactly 10 digits, Luhn with the `80840` prefix, first digit 1 or 2 (Reason says "outside the issued range"). `9182734556` is Flagged for check digit and range; `918-273-4556` formatting alone is not Flagged (brief req 3)
- [ ] [Must] DOB parses in the accepted formats (M/D/YYYY, M-D-YYYY, M/D/YY, YYYY-MM-DD, month-name forms). An impossible date (`2/30/24`), a two-digit year, a future date and an age over 120 are each Flagged, and the value stays as printed (brief req 3)
- [ ] [Should] Names containing anything other than letters (any script), spaces, hyphens, apostrophes and periods are Flagged; `José Núñez` is not
- [ ] [Should] "Today" is injectable, so age and future-date tests give the same answer every day
- [ ] [Later] NPPES registry lookup confirming the NPI exists, is an individual's and matches the provider name. Cut because it adds a network dependency and about 30 minutes; first below the cut line
