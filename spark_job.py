"""HTML and wiki extraction, followed by a full outer join of literary works."""
import argparse
import json
import time
from pathlib import Path
from pyspark import StorageLevel
from pyspark.sql import SparkSession
from extractors import extract_book, extract_wiki
from text_utils import normalize
from prepare import prepare


def read_json(sc, path):
    return sc.textFile(path + "/part-*").map(json.loads)


def save_json(records, path):
    # Spark writes several part files; no collect() of the Wikipedia dataset.
    records.map(lambda row: json.dumps(row, ensure_ascii=False)).saveAsTextFile(path)


def extract_html(sc, args):
    files = sc.wholeTextFiles(args.html + "/*.html", minPartitions=args.partitions)
    books = files.map(lambda item: extract_book(item[1], item[0].rsplit("/", 1)[-1])).filter(lambda b: b is not None)
    # Repeated saved pages must not duplicate books.
    books = books.map(lambda b: (b["id"], b)).reduceByKey(lambda a, b: min((a, b), key=lambda x: x["source_file"])).values()
    books.persist(StorageLevel.DISK_ONLY)
    count = books.count()
    save_json(books, args.output)
    return {"books": count, "html_files": files.count(), "authors": books.flatMap(lambda b: b["authors"]).distinct().count(),
            "editors": books.flatMap(lambda b: b["editors"]).distinct().count(), "books_without_authors": books.filter(lambda b: not b["authors"]).count()}


def extract_dump(sc, args):
    # Hadoop handles records spanning input splits. A line is NOT a wiki page.
    raw = sc.newAPIHadoopFile(
        args.dump, "org.apache.hadoop.mapreduce.lib.input.TextInputFormat",
        "org.apache.hadoop.io.LongWritable", "org.apache.hadoop.io.Text",
        conf={"textinputformat.record.delimiter": "</page>",
              "mapreduce.input.fileinputformat.split.maxsize": str(args.split_mb * 1024 * 1024)})
    records = raw.values().map(extract_wiki).filter(lambda page: page is not None)
    records.persist(StorageLevel.DISK_ONLY)
    counts = dict(records.map(lambda p: (p["kind"], 1)).reduceByKey(lambda a, b: a + b).collect())
    save_json(records, args.output)
    return {"retained_pages_by_kind": counts, "input_partitions": raw.getNumPartitions(), "dump": args.dump}


def finish_book(book, wiki):
    """One output row per matched pair, or per record present on only one side."""
    if book is not None:
        result = dict(book)
    else:
        # A wiki-only work must also be usable by the index and console.
        result = {
            "title": wiki["title"], "url": wiki["url"],
            "authors": wiki.get("authors", []), "editors": [],
            "author": "; ".join(wiki.get("authors", [])),
            "published_year": wiki.get("first_publication_year"),
            "publisher": wiki.get("publisher", ""),
            "description": wiki.get("summary", ""),
            "tags": wiki.get("genres", []), "author_bio": "",
        }
    result["source"] = "both" if book is not None and wiki is not None else (
        "fadedpage" if book is not None else "wiki")
    result["fadedpage_id"] = book["id"] if book is not None else ""
    if book is not None and wiki is not None:
        result["id"] = "fp:" + book["id"] + ":wiki:" + wiki["id"]
    elif book is not None:
        result["id"] = "fp:" + book["id"]
    else:
        result["id"] = "wiki:" + wiki["id"]
    result["wiki_book_match"] = {
        "status": "matched" if result["source"] == "both" else (
            "wiki_only" if wiki is not None else "unmatched"),
        "method": "title_exact" if result["source"] == "both" else "none",
        "author_checked": False,
    }
    if wiki is not None:
        result["wiki_book_match"]["wiki"] = wiki
    return result


def join_data(sc, args):
    books = read_json(sc, args.books).persist(StorageLevel.DISK_ONLY)
    wiki = read_json(sc, args.wiki).persist(StorageLevel.DISK_ONLY)
    # Older wiki caches can contain people; they are ignored here too.
    entities = wiki.filter(lambda p: p["kind"] == "book")
    # Each alias points to the full canonical entity, not to a redirect page.
    direct = entities.flatMap(lambda p: [(key, p) for key in p["keys"]])
    by_title = entities.map(lambda p: (normalize(p["title"]), p))
    redirects = wiki.filter(lambda p: p["kind"] == "redirect").map(lambda p: (normalize(p["target"]), normalize(p["title"])))
    redirected = redirects.join(by_title, args.partitions).map(lambda pair: (pair[1][0], pair[1][1]))
    aliases = direct.union(redirected)
    book_keys = books.flatMap(lambda b: [(key, b) for key in b["title_keys"]])
    joined = book_keys.fullOuterJoin(aliases, args.partitions)
    # Different aliases can produce the same pair. Keep each pair of IDs once.
    pairs = joined.values().filter(lambda pair: pair[0] is not None and pair[1] is not None)
    pairs = pairs.map(lambda pair: ((pair[0]["id"], pair[1]["id"]), pair)).reduceByKey(
        lambda a, b: a, args.partitions).persist(StorageLevel.DISK_ONLY)

    # A missing alias is not a missing book: another alias may have matched.
    # Subtract matched IDs from the original records, including records with no keys.
    matched_books = pairs.keys().map(lambda ids: (ids[0], None)).distinct()
    matched_wiki = pairs.keys().map(lambda ids: (ids[1], None)).distinct()
    left_only = books.map(lambda b: (b["id"], b)).subtractByKey(matched_books, args.partitions)
    right_only = entities.map(lambda w: (w["id"], w)).subtractByKey(matched_wiki, args.partitions)
    output = pairs.values().map(lambda pair: finish_book(pair[0], pair[1])).union(
        left_only.values().map(lambda b: finish_book(b, None))).union(
        right_only.values().map(lambda w: finish_book(None, w)))
    output.persist(StorageLevel.DISK_ONLY)
    save_json(output, args.output)
    groups = {"fadedpage": 0, "wiki": 0, "both": 0}
    groups.update(dict(output.map(lambda b: (b["source"], 1)).reduceByKey(lambda a, b: a + b).collect()))
    report = {
        "join_type": "full_outer", "records": sum(groups.values()), "records_by_source": groups,
        "input_fadedpage_books": books.count(), "input_wiki_books": entities.count(),
        "matched_fadedpage_books": matched_books.count(), "matched_wiki_books": matched_wiki.count(),
        "matching_rule": "exact normalized title/alias AND literary-work type",
        "multiple_matches": "all distinct pairs; no ambiguous rejection",
        "author_checked_for_work": False, "person_join": False, "redirect_support": "one hop",
    }
    output.unpersist()
    pairs.unpersist()
    books.unpersist()
    wiki.unpersist()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["html", "wiki", "join"])
    parser.add_argument("--html", default="/input/html")
    parser.add_argument("--dump", default="/input/wiki.xml")
    parser.add_argument("--books", default="data/books")
    parser.add_argument("--wiki", default="data/wiki")
    parser.add_argument("--output", required=True, help="New output directory; existing output is never overwritten")
    parser.add_argument("--partitions", type=int, default=16)
    parser.add_argument("--split-mb", type=int, default=128)
    parser.add_argument("--report", help="Optional statistics JSON path")
    args = parser.parse_args()
    if args.partitions < 1 or args.split_mb < 1:
        parser.error("Partitions and split size must be positive")
    prepare()
    started = time.perf_counter()
    spark = SparkSession.builder.appName("FadedPage-" + args.step).getOrCreate()
    sc = spark.sparkContext
    sc.setLogLevel("WARN")
    # Ship our small Python modules to executors, including when using spark-submit on a cluster.
    for name in ("extractors.py", "text_utils.py", "legacy.zip"):
        sc.addPyFile(str(Path(__file__).parent / name))
    try:
        report = {"html": extract_html, "wiki": extract_dump, "join": join_data}[args.step](sc, args)
        report.update(step=args.step, seconds=round(time.perf_counter() - started, 3), spark_version=spark.version,
                      master=sc.master, output=args.output)
        Path("reports").mkdir(exist_ok=True)
        report_path = Path(args.report) if args.report else Path("reports", Path(args.output).name + "_stats.json")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(report, indent=2, ensure_ascii=False))
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
