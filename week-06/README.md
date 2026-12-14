# Module 6 sales report

This command-line tool ranks sales by item, customer or payment method. It can rank by the amount paid or by the number of units sold. All three assignment levels are complete.

## Run from a fresh copy

Start in the repository folder that contains both `week-06/` and `module-06/`. The first holds the program and its settings. The second holds the original input at `module-06/data/sales_week3.csv`. Relative input and output paths start in the folder where you run the command.

### Windows PowerShell

```powershell
py -m venv week-06\.venv
.\week-06\.venv\Scripts\python.exe -m pip install -r week-06\requirements.txt
Copy-Item week-06\.env.example week-06\.env
.\week-06\.venv\Scripts\python.exe week-06\report.py
```

### Ubuntu, WSL or macOS

```bash
python3 -m venv week-06/.venv
source week-06/.venv/bin/activate
python3 -m pip install -r week-06/requirements.txt
cp week-06/.env.example week-06/.env
python3 week-06/report.py
```

The two dependencies are pinned. A fresh Python 3.12 environment passed this import check. PyYAML 6.0.4 also has a prebuilt package for Python 3.15 on Windows ARM64. [PyYAML release files](https://pypi.org/project/PyYAML/6.0.4/#files)

```console
$ python3 -c "import yaml, dotenv; print('both imported')"
both imported
```

## Read the result

The input has 24 orders. The default report counts 17, drops six invalid rows and skips one cancelled order. **Ilish 1kg** leads by revenue at **BDT 4,560.00**. **Miniket Chal 5kg** leads by quantity with **7 units**. The summary shows **BDT 14,030.75** for all counted orders, even when the table shows only the top two.

These examples use the activated environment in Bash. In PowerShell, use `.\week-06\.venv\Scripts\python.exe` in place of `python3`.

```bash
python3 week-06/report.py --help
python3 week-06/report.py --by quantity --top 3
python3 week-06/report.py --group customer
python3 week-06/report.py --group payment
python3 week-06/report.py --include-cancelled --group payment --top 1
python3 week-06/report.py --format json --top 2
python3 week-06/report.py --format csv --out week-06/top_items.csv
echo $?
```

The cancelled order is `ORD200206`, paid by bkash. Including it raises bkash revenue from BDT 7,087.50 to BDT 7,382.00. The last report command writes the header and five data rows to `top_items.csv`. The masked key, row errors and summary go to the terminal on standard error, so the CSV or JSON contains only the ranking.

| Exit code | Meaning |
| --- | --- |
| `0` | The report ran and every row passed validation. |
| `1` | The report ran and dropped one or more broken rows. This is the expected result for the supplied file. |
| `2` | The command, settings or file path prevented the report from running. |

In PowerShell, use `$LASTEXITCODE` after the report command to see its exit code.

## Which setting wins?

The program starts with built-in defaults. Values in `config.yaml` override them. The environment variables `REPORT_SOURCE`, `REPORT_TOP`, `REPORT_BY` and `REPORT_GROUP` override YAML. A flag supplied on the command line has the final say. Use `--log-level DEBUG` to see the source of each setting.

The YAML file sets `top` to 5. These three Bash runs show the actual rankings printed to standard output.

```console
$ python3 week-06/report.py --top 2
rank  item                    revenue
   1  Ilish 1kg               4560.00
   2  Miniket Chal 5kg        4341.75
```

```console
$ REPORT_TOP=3 python3 week-06/report.py
rank  item                    revenue
   1  Ilish 1kg               4560.00
   2  Miniket Chal 5kg        4341.75
   3  Apel 1kg                1657.50
```

```console
$ REPORT_TOP=3 python3 week-06/report.py --top 2
rank  item                    revenue
   1  Ilish 1kg               4560.00
   2  Miniket Chal 5kg        4341.75
```

All three runs also printed these same lines to standard error.

```text
API key: sk-demo...3f9a
   ERROR    line 10 dropped — quantity is not a number: 'five'
   ERROR    line 13 dropped — order_id is empty
   ERROR    line 15 dropped — bad date: '20-11-2026'
   ERROR    line 17 dropped — quantity is zero or negative: 0
   ERROR    line 21 dropped — amount is not a number: 'ninety'
   ERROR    line 24 dropped — expected 8 fields, got 7
17 rows counted · 6 dropped · 1 cancelled · total BDT 14030.75
```

## Git status and the local key

This screenshot comes from a temporary repository containing the assignment and a local copy of `.env.example` named `.env`. Git lists the example file. The last command shows the ignore rule that matches the local `.env` file.

![Terminal showing git status and the ignore rule for the local environment file](git-status.png)

## One setting I nearly hard-coded

I nearly put `default=5` on the `--top` argument. That would give the program a 5 even when the user left out the flag, hiding a value such as `REPORT_TOP=3`. I kept 5 in the built-in settings and let an omitted flag keep its usual value of `None`.
