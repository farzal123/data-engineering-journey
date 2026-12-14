# Module 5 assignment

The programs read `sales_week3_dirty.csv`, check each order and record why a row was rejected. The first program uses functions. The second runs the same checks with extractor, transformer and loader classes. All three levels are complete.

## Run

Extract the ZIP and open a terminal in the folder containing `week-05`. Run these commands with Python 3.7 or newer. The programs use only the Python standard library.

```bash
cd week-05
python3 robust_report.py
python3 etl_classes.py
```

The first Python command runs Level 1. The second runs Levels 2 and 3. In Level 3, the first two reads fail on purpose. The program waits 0.1 seconds and then 0.2 seconds. The third attempt reads all 30 rows.

## Check the results

Of the 30 data rows, 22 passed and eight were rejected. Two of the 22 accepted orders were cancelled. They appear in the clean files. The other 20 orders, including the returned order, contributed **Tk 19,564.25** in sales.

The rejected rows are on lines **4, 7, 9, 12, 16, 20, 25 and 28** of the input file. The header is line 1. Eight rejected rows out of 30 give a failure rate of **26.7%**, above the 5% limit.

## Output files

| File in `output/` | What to look for |
| --- | --- |
| `rejected.csv` | Eight line numbers, each with an error type and a reason. All three levels write this file. |
| `orders_week3_clean.csv` | The 22 accepted orders, in input order. |
| `orders_week3_clean.json` | The same 22 orders. Quantities and amounts are JSON numbers. |
| `pipeline.log` | Each accepted and rejected line, plus the retry messages. Each run appends to the log. |

The ZIP includes the generated files so you can inspect them immediately. The included `.gitignore` keeps the `output/` folder out of Git.

## Why the retry class works

`RetryingExtractor` is an `Extractor`, so the pipeline can call its `extract()` method as usual.  
It also holds another extractor, which reads the data while the wrapper handles retries.  
A future `ApiExtractor` can use the same wrapper if it follows the same contract and raises `TransientError` for temporary failures.
