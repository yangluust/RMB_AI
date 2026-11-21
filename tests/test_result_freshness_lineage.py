"""Guard against missed named inputs and downstream report dependencies."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'report/code'))
from audit_result_freshness import recorded_inputs, transitive_closure, history, PROJECT, EXTERNAL

class FreshnessLineageTests(unittest.TestCase):
    def test_named_path_and_hash_labels_are_joined(self):
        h='a'*64
        value={'input_paths':{'strict_panel':'/data/fd.csv.gz'},'input_sha256':{'strict_panel':h}}
        self.assertEqual(recorded_inputs(value),{'/data/fd.csv.gz':h})

    def test_nested_mixed_input_schemas(self):
        a,b,c='a'*64,'b'*64,'c'*64
        value={'stages':[{'input_hashes':{'data/fd.csv':a}},{'source':{'path':'/results/audit.json','sha256':b}}], 'report':{'input_paths':{'model':'/results/model.csv'},'input_sha256':{'model':c}}}
        self.assertEqual(recorded_inputs(value),{'data/fd.csv':a,'/results/audit.json':b,'/results/model.csv':c})

    def test_transitive_report_dependency_and_cycle(self):
        graph={'audit':{'fd'},'selection':{'audit'},'model':{'fd'},'report':{'selection','model','report'},'independent':{'raw'}}
        self.assertEqual(transitive_closure(graph,{'fd'}),{'fd','audit','selection','model','report'})

    def test_only_preserved_result_roots_are_history(self):
        self.assertTrue(history(PROJECT/'Baseline Regression/Revision Probability/output/diagnostics.json'))
        self.assertFalse(history(PROJECT/'Baseline Regression/Revision Probability/output/with_gaps/diagnostics.json'))
        self.assertTrue(history(EXTERNAL/'output/remaining_work/authorized_estimation/baseline/signed_revision/diagnostics.json'))
        self.assertFalse(history(EXTERNAL/'output/fd_freshness_sync/with_gaps/baseline/signed_revision/diagnostics.json'))

if __name__=='__main__':unittest.main()
