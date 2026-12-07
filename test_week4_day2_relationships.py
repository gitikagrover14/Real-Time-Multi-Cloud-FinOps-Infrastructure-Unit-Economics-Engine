"""Offline relational modeling tests; uses a temporary SQLite DB, not Gitika's MySQL."""
import csv
import sqlite3
import unittest
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'outputs/taeyun/week4'


def records(filename):
    with (P/filename).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


class TestRelationships(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dim=records('day2_dim_cost_center_UNAPPROVED.csv')
        cls.fact=records('day2_billing_row_mapping_AUDIT_ONLY.csv')
        cls.conn=sqlite3.connect(':memory:')
        cls.conn.execute('PRAGMA foreign_keys=ON')
        cls.conn.executescript('''
            CREATE TABLE centers (CostCenterKey TEXT PRIMARY KEY, approved INTEGER NOT NULL);
            CREATE TABLE facts (
               row_ordinal INTEGER PRIMARY KEY, CostCenterKey TEXT NOT NULL,
               BilledCents INTEGER NOT NULL, EffectiveCents INTEGER NOT NULL,
               FOREIGN KEY(CostCenterKey) REFERENCES centers(CostCenterKey)
            );
        ''')
        cls.conn.executemany('INSERT INTO centers VALUES (?,?)',[(r['CostCenterKey'],0) for r in cls.dim])
        def cents(s): return int(Decimal(s)*100)
        cls.conn.executemany('INSERT INTO facts VALUES (?,?,?,?)',[(int(r['LocalSourceRowOrdinal']),r['CostCenterKey'],cents(r['SourceBilledCostUSD']),cents(r['SourceEffectiveCostUSD'])) for r in cls.fact])
    @classmethod
    def tearDownClass(cls):cls.conn.close()

    def test_fk_integrity(self):self.assertEqual(self.conn.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_join_does_not_duplicate_rows(self):
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM facts f JOIN centers d ON f.CostCenterKey=d.CostCenterKey').fetchone()[0],4433)
    def test_join_reconciles_cost(self):
        billed,effective=self.conn.execute('SELECT SUM(BilledCents),SUM(EffectiveCents) FROM facts f JOIN centers d ON f.CostCenterKey=d.CostCenterKey').fetchone()
        self.assertEqual(billed,33267883)
        self.assertEqual(effective,21388747)
    def test_approved_only_returns_no_rows(self):
        self.assertEqual(self.conn.execute('SELECT COUNT(*) FROM facts f JOIN centers d ON f.CostCenterKey=d.CostCenterKey WHERE d.approved=1').fetchone()[0],0)
    def test_unallocated_kept_not_granted(self):
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM facts WHERE CostCenterKey='CC_UNALLOCATED'").fetchone()[0],10)

if __name__=='__main__':unittest.main()
