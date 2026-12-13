# SQL injection

Scripts and queries recorded while testing a SQL filter. The extraction script
builds the payload and parses the response; the query file is a read-only
reference for the behaviour the filter was supposed to enforce.

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [dailybugle-joomla-error-based.py](dailybugle-joomla-error-based.py) | Python | [Daily Bugle](../../writeups/TRY/Hard/dailybugle.md) | Sends an error-based payload through the `list[fullordering]` parameter and reads the extracted value from the duplicate-key error. |
| [released-products.sql](released-products.sql) | SQL | [SQL injection in a WHERE clause](../../writeups/PortSwigger/SQL-injection/SQL-injection-vulnerability-in-WHERE-clause-allowi.md) | The normal product filter: one category and released products only. The lab removed the `released` predicate through the same parameter. |

The Joomla script is a partial record. The author stops the extract after the
`query()` helper and notes that the full script walks databases, tables and user
rows, so the file here builds and sends a single payload rather than dumping the
table. Read the writeup for the observed output.

The query file is a fixture from the lab database, not a statement captured from
a production system. It shows which predicate the filter applied before the
injection changed it.
