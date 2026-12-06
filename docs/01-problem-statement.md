### PROBLEM STATEMENT 
we are given with two. Both are the list of companies. we would write a program. 

The same company often appears in both files. But the two files do not write its name the same way. One
file says Reliance Industries Ltd. The other says RELIANCE INDUSTRIES LIMITED or Reliance Inds.

find which rows in file A and file B are the same company.
The files are register_a.csv and register_b.csv. Each has about 50,000 rows.

Your program must do this in under 90 seconds, on one CPU core, with no internet, on data it has never seen before.

| Column | Description |
|---|---|
| `record_id` | Unique row identifier within its own file. |
| `name` | Company name as recorded in the respective file. |
| `jurisdiction` | Two-letter country code. Sometimes empty. |
| `city` | City name. Sometimes empty or abbreviated. |
| `address_line` | Company address. Often empty or written in different formats. |
| `incorporated` | Incorporation date. Multiple date formats, sometimes only the year, and often empty. |
| `registry_ref` | File-specific reference number. Different across the two files and usually empty. |

### REQUIREMENTS 
1. matches.csv — your answer. Two columns. No header row.
a_record_id,b_record_id
One row for each pair you think is the same company. Order does not matter.
2. run.sh — one command that runs everything:
./run.sh register_a.csv register_b.csv matches.csv
It must work on a clean Linux computer with no internet. Include anything you need, or write exact install
steps in SETUP.md.