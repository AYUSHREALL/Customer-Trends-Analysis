"""Reproducible classroom-data analysis. Uses only Python's standard library."""
import argparse
import csv
import json
import math
from pathlib import Path
import sqlite3
from statistics import median

ROOT = Path(__file__).resolve().parent
COLUMNS = (
    'customer_id', 'gender', 'item_purchased', 'category', 'purchase_amount',
    'review_rating', 'subscription_status', 'discount_applied',
    'previous_purchases', 'payment_method', 'review_was_imputed',
)
SOURCE_FIELDS = (
    'Customer ID', 'Gender', 'Item Purchased', 'Category', 'Purchase Amount (USD)',
    'Review Rating', 'Subscription Status', 'Discount Applied',
    'Previous Purchases', 'Payment Method',
)


def number(value, field, row, integer=False):
    try:
        parsed = float(value)
        if not math.isfinite(parsed) or (integer and not parsed.is_integer()):
            raise ValueError
        return int(parsed) if integer else parsed
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f'Row {row}: invalid {field}') from None


def clean_rows(records):
    if not records:
        raise ValueError('Dataset is empty')
    if set(SOURCE_FIELDS) - records[0].keys():
        raise ValueError('Missing required source columns')
    rows, seen, ratings = [], set(), {}
    for position, record in enumerate(records, start=2):
        item = {key: record.get(source) for key, source in zip(COLUMNS, SOURCE_FIELDS)}
        for field in ('gender', 'item_purchased', 'category', 'payment_method'):
            if not isinstance(item[field], str) or not item[field].strip():
                raise ValueError(f'Row {position}: missing {field}')
            item[field] = item[field].strip()
        item['customer_id'] = number(item['customer_id'], 'customer ID', position, True)
        if item['customer_id'] <= 0 or item['customer_id'] in seen:
            raise ValueError(f'Row {position}: duplicate or invalid customer ID')
        seen.add(item['customer_id'])
        item['purchase_amount'] = number(item['purchase_amount'], 'purchase amount', position)
        item['previous_purchases'] = number(item['previous_purchases'], 'previous purchases', position, True)
        if item['purchase_amount'] <= 0 or item['previous_purchases'] < 0:
            raise ValueError(f'Row {position}: invalid amount or purchase history')
        for field in ('subscription_status', 'discount_applied'):
            if item[field] not in ('Yes', 'No'):
                raise ValueError(f'Row {position}: {field} must be Yes or No')
        raw_rating = item['review_rating']
        missing = raw_rating is None or str(raw_rating).strip() == ''
        item['review_was_imputed'] = int(missing)
        item['review_rating'] = None if missing else number(raw_rating, 'review rating', position)
        if not missing:
            if not 0 <= item['review_rating'] <= 5:
                raise ValueError(f'Row {position}: review rating must be 0-5')
            ratings.setdefault(item['category'], []).append(item['review_rating'])
        rows.append(item)

    all_ratings = [rating for values in ratings.values() for rating in values]
    fallback = median(all_ratings) if all_ratings else None
    for item in rows:
        if item['review_rating'] is None:
            category_values = ratings.get(item['category'], [])
            item['review_rating'] = median(category_values) if category_values else fallback
            item['review_was_imputed'] = int(item['review_rating'] is not None)
    audit = {
        'rows': len(rows), 'original_columns': len(records[0]),
        'unique_customer_ids': len(seen),
        'missing_review_ratings_before': sum(
            record.get('Review Rating') is None or str(record['Review Rating']).strip() == ''
            for record in records),
        'imputed_review_ratings': sum(row['review_was_imputed'] for row in rows),
        'missing_review_ratings_after': sum(row['review_rating'] is None for row in rows),
        'date_columns_present': [key for key in records[0] if 'date' in key.lower()],
        'scope': 'Classroom customer-purchase observations; not production payment processing data',
    }
    return rows, audit


def query_results(rows):
    with sqlite3.connect(':memory:') as connection:
        connection.row_factory = sqlite3.Row
        connection.execute('''CREATE TABLE customer (
            customer_id INTEGER PRIMARY KEY, gender TEXT, item_purchased TEXT,
            category TEXT, purchase_amount REAL, review_rating REAL,
            subscription_status TEXT, discount_applied TEXT,
            previous_purchases INTEGER, payment_method TEXT, review_was_imputed INTEGER
        )''')
        connection.executemany('INSERT INTO customer VALUES (' + ','.join('?' for _ in COLUMNS) + ')',
            [tuple(row[column] for column in COLUMNS) for row in rows])
        return {path.stem: [dict(record) for record in connection.execute(path.read_text(encoding='utf-8'))]
                for path in sorted((ROOT/'sql').glob('*.sql'))}


def write_csv(path, records):
    if not records:
        raise ValueError(f'No rows to export: {path.name}')
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


def run(input_path, output_dir):
    with Path(input_path).open(encoding='utf-8-sig', newline='') as stream:
        records = list(csv.DictReader(stream))
    rows, audit = clean_rows(records)
    results = query_results(rows)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output/'cleaned_customer.csv', rows)
    for name, records in results.items():
        write_csv(output/(name + '.csv'), records)
    (output/'quality_summary.json').write_text(json.dumps(audit, indent=2) + '\n', encoding='utf-8')

    subscriptions = {r['subscription_status']: r for r in results['01_subscription_comparison']}
    repeat = {r['subscription_status']: r for r in results['02_repeat_buyer_opportunity']}
    gender = {r['gender']: r for r in results['06_revenue_by_gender']}
    lines = ['# Verified customer analysis', '',
        f"- Dataset: {audit['rows']:,} rows; {audit['original_columns']} original columns.",
        f"- Missing review ratings: {audit['missing_review_ratings_before']} before cleaning; "
        f"{audit['missing_review_ratings_after']} after cleaning.", '',
        '## Subscription comparison',
        '| Subscription | Customers | Average purchase (USD) | Revenue (USD) |',
        '| --- | ---: | ---: | ---: |']
    for status in ('Yes', 'No'):
        if status in subscriptions:
            r = subscriptions[status]
            lines.append(f"| {status} | {r['customers']} | {r['average_purchase']:.2f} | {r['revenue']:.2f} |")
    lines += ['', '## Repeat-buyer opportunity',
        'Repeat buyer here means Previous Purchases > 5; it is a dataset-defined segment, not a retention rate.']
    for status in ('Yes', 'No'):
        if status in repeat:
            lines.append(f"- Subscription {status}: {repeat[status]['customers']} records.")
    lines += ['', '## Revenue by gender']
    for key in sorted(gender):
        lines.append(f"- {key}: USD {gender[key]['revenue']:,.2f}.")
    lines += ['', '## Interpretation and limits',
        '- Compare subscription conversion among frequent buyers as a hypothesis for further testing.',
        '- These are descriptive associations. The data does not establish a subscription-caused increase in spending.',
        '- This file has one observation per customer and no transaction timestamps. It cannot establish retention cohorts or payment success/failure rates.',
        '- Payment method labels describe recorded purchases; no live card/UPI processing, settlement, or reconciliation is represented.',
        '- Do not treat an observed segment size as measured business impact or extrapolate this sample to a live customer population.', '']
    (output/'findings.md').write_text('\n'.join(lines), encoding='utf-8')
    return audit, results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'customer_shopping_behavior.csv')
    parser.add_argument('--output', type=Path, default=ROOT/'outputs/verified_analysis')
    args = parser.parse_args()
    audit, results = run(args.input, args.output)
    print(f"Validated {audit['rows']:,} records; exported {len(results)} SQL analyses to {args.output}")
