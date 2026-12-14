"""Levels 2 and 3. Read, check and save the week 3 orders using classes."""

import json
import os
import time
from abc import ABC, abstractmethod

import robust_report as report


CLEAN_CSV = os.path.join(report.OUTPUT_DIR, "orders_week3_clean.csv")
CLEAN_JSON = os.path.join(report.OUTPUT_DIR, "orders_week3_clean.json")


class Extractor(ABC):
    """Read rows from a source."""

    def __init__(self, source):
        self.source = source
        self.rows_read = 0

    @abstractmethod
    def extract(self):
        """Return (line number, row) pairs."""


class Transformer(ABC):
    """Check rows and keep a list of the rejected ones."""

    def __init__(self):
        self.rejected = []

    @abstractmethod
    def transform(self, rows):
        """Return the good records."""


class Loader(ABC):
    """Write records to a destination."""

    def __init__(self, target):
        self.target = target
        self.rows_written = 0

    @abstractmethod
    def load(self, records):
        """Write the records and count them."""


class CsvExtractor(Extractor):
    """Read and number the data rows in a CSV file."""

    def extract(self):
        rows = report.read_rows(self.source)
        self.rows_read = len(rows)
        return rows


class WeekTransformer(Transformer):
    """Apply the Level 1 checks to one file at a time."""

    def __init__(self):
        super().__init__()
        self.seen_ids = set()

    def transform(self, rows):
        self.rejected.clear()
        self.seen_ids.clear()
        return report.check_rows(rows, self.seen_ids, self.rejected)


class CsvLoader(Loader):
    """Write the good orders to CSV."""

    def load(self, records):
        report.write_csv(self.target, report.COLUMNS, records)
        self.rows_written = len(records)


class RejectLoader(Loader):
    """Write the rejected line numbers, error types and reasons to CSV."""

    def load(self, records):
        report.write_csv(self.target, report.REJECT_COLUMNS, records)
        self.rows_written = len(records)


class Pipeline:
    """Run an extractor, a transformer and the chosen loaders in order."""

    def __init__(self, extractor, transformer, loaders, reject_loader):
        self.extractor = extractor
        self.transformer = transformer
        self.loaders = loaders
        self.reject_loader = reject_loader

    def run(self):
        rows = self.extractor.extract()
        good = self.transformer.transform(rows)
        for loader in self.loaders:
            loader.load(good)
        self.reject_loader.load(self.transformer.rejected)
        return good


def show_files(loaders):
    """Print the number of rows written to each output file."""
    for loader in loaders:
        filename = os.path.relpath(loader.target, report.WEEK_DIR)
        print(f"  {type(loader).__name__:<12} {loader.rows_written:3} rows -> {filename}")


def level_2():
    """Run the class-based pipeline and print the same report as Level 1."""
    report.setup_logging()
    report.log.info("Level 2 - checking week 3 orders with classes")
    extractor = CsvExtractor(report.SOURCE)
    transformer = WeekTransformer()
    csv_loader = CsvLoader(CLEAN_CSV)
    reject_loader = RejectLoader(report.REJECTED_CSV)
    pipeline = Pipeline(extractor, transformer, [csv_loader], reject_loader)

    good = pipeline.run()
    report.print_summary("Level 2 - same job, built from classes",
                         extractor.rows_read, good, transformer.rejected)
    show_files([csv_loader, reject_loader])


class TransientError(Exception):
    """The source is temporarily unavailable."""


class FlakyCsvExtractor(CsvExtractor):
    """Simulate a drive that becomes available on the third attempt."""

    def __init__(self, source):
        super().__init__(source)
        self.attempts = 0

    def extract(self):
        self.attempts += 1
        if self.attempts <= 2:
            raise TransientError("network drive not available")
        return super().extract()


class RetryingExtractor(Extractor):
    """Give an extractor up to four attempts to read its source."""

    def __init__(self, inner):
        super().__init__(inner.source)
        self.inner = inner
        self.attempts = 0

    def extract(self):
        self.rows_read = 0
        delay = 0.1
        for attempt in range(1, 5):
            self.attempts = attempt
            try:
                rows = self.inner.extract()
            except TransientError as error:
                if attempt == 4:
                    report.log.error("Attempt %d failed (%s) - giving up", attempt, error)
                    raise
                report.log.warning("Attempt %d failed (%s) - retrying in %.1f s",
                                   attempt, error, delay)
                time.sleep(delay)
                delay *= 2
            else:
                self.rows_read = len(rows)
                return rows


class JsonLoader(Loader):
    """Write the good orders as a JSON list."""

    def load(self, records):
        os.makedirs(os.path.dirname(os.path.abspath(self.target)), exist_ok=True)
        with open(self.target, "w", encoding="utf-8") as target:
            json.dump(records, target, indent=2, ensure_ascii=False)
            target.write("\n")
        self.rows_written = len(records)


def level_3():
    """Run the same pipeline with retries and two output formats."""
    report.setup_logging()
    report.log.info("Level 3 - retrying the source and writing CSV and JSON")
    extractor = RetryingExtractor(FlakyCsvExtractor(report.SOURCE))
    loaders = [CsvLoader(CLEAN_CSV), JsonLoader(CLEAN_JSON)]
    reject_loader = RejectLoader(report.REJECTED_CSV)
    pipeline = Pipeline(extractor, WeekTransformer(), loaders, reject_loader)

    good = pipeline.run()
    print(f"  Level 3: {extractor.rows_read} rows read after {extractor.attempts} attempts, "
          f"{len(good)} good rows")
    show_files(loaders)


if __name__ == "__main__":
    level_2()
    print()
    level_3()
