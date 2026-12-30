import csv
from pathlib import Path
import tempfile
import unittest

from analysis_pipeline import ROOT, clean_rows, query_results, run


def example(customer_id=1, category='Clothing', rating='4.0', item='Shirt'):
    return {'Customer ID': str(customer_id), 'Gender': 'Female', 'Item Purchased': item,
        'Category': category, 'Purchase Amount (USD)': '50', 'Review Rating': rating,
        'Subscription Status': 'No', 'Discount Applied': 'Yes',
        'Previous Purchases': '6', 'Payment Method': 'Credit Card'}


class CleaningTests(unittest.TestCase):
    def test_imputes_with_category_median(self):
        rows, audit = clean_rows([example(1, rating='3'), example(2, rating='5'), example(3, rating='')])
        self.assertEqual(rows[2]['review_rating'], 4)
        self.assertEqual(rows[2]['review_was_imputed'], 1)
        self.assertEqual(audit['missing_review_ratings_before'], 1)
        self.assertEqual(audit['missing_review_ratings_after'], 0)

    def test_uses_global_median_if_category_has_no_ratings(self):
        rows, _ = clean_rows([example(1, rating='3'), example(2, rating='5'),
            example(3, category='Beauty', rating='')])
        self.assertEqual(rows[2]['review_rating'], 4)

    def test_does_not_invent_zero_when_all_ratings_are_missing(self):
        rows, audit = clean_rows([example(rating='')])
        self.assertIsNone(rows[0]['review_rating'])
        self.assertEqual(audit['missing_review_ratings_after'], 1)
        self.assertEqual(audit['imputed_review_ratings'], 0)

    def test_rejects_duplicate_customer_ids(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            clean_rows([example(), example()])

    def test_rejects_nonpositive_and_nonfinite_amounts(self):
        for value in ('0', '-1', 'NaN', 'inf', 'bad'):
            with self.subTest(value=value):
                record = example()
                record['Purchase Amount (USD)'] = value
                with self.assertRaises(ValueError):
                    clean_rows([record])

    def test_rejects_fractional_identifiers_and_negative_history(self):
        for field, value in [('Customer ID', '1.5'), ('Customer ID', '0'),
                             ('Previous Purchases', '-1'), ('Previous Purchases', '2.5')]:
            with self.subTest(field=field, value=value):
                record = example()
                record[field] = value
                with self.assertRaises(ValueError):
                    clean_rows([record])

    def test_rejects_empty_data_and_missing_columns(self):
        for records in ([], [{}]):
            with self.assertRaises(ValueError):
                clean_rows(records)

    def test_rejects_unknown_subscription_status(self):
        record = example()
        record['Subscription Status'] = 'Maybe'
        with self.assertRaises(ValueError):
            clean_rows([record])

    def test_rejects_invalid_ratings(self):
        for value in ('-1', '6', 'NaN'):
            with self.assertRaises(ValueError):
                clean_rows([example(rating=value)])

    def test_rejects_missing_category(self):
        with self.assertRaises(ValueError):
            clean_rows([example(category=' ')])


class AnalysisTests(unittest.TestCase):
    def test_top_three_products_break_ties_deterministically(self):
        rows, _ = clean_rows([example(i, item=item) for i, item in enumerate(
            ['Belt', 'Dress', 'Shirt', 'Blouse'], start=1)])
        ranked = query_results(rows)['03_top_products_by_category']
        self.assertEqual([r['item_purchased'] for r in ranked], ['Belt', 'Blouse', 'Dress'])
        self.assertEqual([r['product_rank'] for r in ranked], [1, 2, 3])

    def test_repeat_segment_uses_strict_greater_than_five(self):
        first, second = example(1), example(2)
        first['Previous Purchases'] = '5'
        rows, _ = clean_rows([first, second])
        report = query_results(rows)['02_repeat_buyer_opportunity']
        self.assertEqual(sum(r['customers'] for r in report), 1)

    def test_bundled_data_audit_and_findings(self):
        source = ROOT/'customer_shopping_behavior.csv'
        before = source.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            audit, reports = run(source, directory)
            self.assertEqual(audit['rows'], 3900)
            self.assertEqual(audit['original_columns'], 18)
            self.assertEqual(audit['missing_review_ratings_before'], 37)
            self.assertEqual(audit['missing_review_ratings_after'], 0)
            self.assertEqual(audit['date_columns_present'], [])
            gender = {r['gender']: r for r in reports['06_revenue_by_gender']}
            self.assertEqual(gender['Male']['revenue'], 157890)
            self.assertEqual(gender['Female']['revenue'], 75191)
            subscribers = {r['subscription_status']: r for r in reports['01_subscription_comparison']}
            self.assertEqual(subscribers['Yes']['average_purchase'], 59.49)
            self.assertEqual(subscribers['No']['average_purchase'], 59.87)
            repeat = {r['subscription_status']: r for r in reports['02_repeat_buyer_opportunity']}
            self.assertEqual(repeat['No']['customers'], 2518)
            self.assertEqual(len(reports), 6)
            self.assertTrue((Path(directory)/'findings.md').is_file())
            self.assertNotIn(b'\r\n', (Path(directory)/'01_subscription_comparison.csv').read_bytes())
            with (Path(directory)/'cleaned_customer.csv').open(newline='', encoding='utf-8') as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 3900)
        self.assertEqual(source.read_bytes(), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
