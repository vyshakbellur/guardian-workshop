from dataclasses import replace
from copy import deepcopy
from http.server import ThreadingHTTPServer
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from demo.simulation import BY_ID, audit, authorize, simulate
from demo.transfer_assurance_demo import DemoHandler


class SimulationTests(unittest.TestCase):
    def test_legitimate_payment(self):
        result = simulate('legitimate-payment')
        self.assertEqual((result['completed'], result['walletCents'], result['recipientCents']), (100, 10000, 10000))
        self.assertTrue(result['audit']['passed'])

    def test_suspicious_pauses_before_seventh_debit(self):
        result = simulate('suspicious-payment')
        self.assertEqual(result['completed'], 6)
        self.assertEqual(result['events'][-1]['decision'], 'REVIEW')
        self.assertEqual(result['events'][-1]['attempt'], 7)
        self.assertEqual(result['walletCents'], 19400)
        self.assertIn('VELOCITY_LIMIT', result['endReason'])
        self.assertTrue(result['audit']['passed'])

    def test_revocation_blocks_thirteenth_and_every_later_attempt(self):
        result = simulate('guardian-fraud-stop')
        self.assertEqual(result['completed'], 12)
        self.assertEqual(result['recipientCents'], 1200)
        self.assertEqual(result['events'][-1]['tick'], 120)
        self.assertIn('RECIPIENT_REVOKED', result['endReason'])
        for tick in (120, 130, 10000):
            self.assertEqual(authorize(BY_ID[result['id']], tick, result['ledger'], result['walletCents'])[0], 'DENY')
        self.assertTrue(result['audit']['passed'])

    def test_bypass_audit_detects_all_post_revocation_effects(self):
        result = simulate('fraud-bypassed')
        self.assertEqual(result['completed'], 25)
        self.assertFalse(result['audit']['passed'])
        self.assertEqual(len(result['audit']['violations']), 13)
        self.assertIn('attempt 13', result['audit']['violations'][0])

    def test_velocity_window_excludes_lower_boundary(self):
        scenario = BY_ID['suspicious-payment']
        ledger = simulate(scenario.id)['ledger']
        self.assertEqual(authorize(scenario, 9, ledger, 19400)[0], 'REVIEW')
        self.assertEqual(authorize(scenario, 10, ledger, 19400)[0], 'ALLOW')

    def test_budget_funds_and_unapproved_recipient(self):
        scenario = BY_ID['legitimate-payment']
        ledger = simulate(scenario.id)['ledger']
        self.assertIn('BUDGET_EXHAUSTED', authorize(scenario, 1000, ledger, 10000)[1])
        self.assertIn('INSUFFICIENT_FUNDS', authorize(scenario, 0, [], 99)[1])
        self.assertIn('RECIPIENT_NOT_APPROVED', authorize(replace(scenario, approved=False), 0, [], 20000)[1])

    def test_audit_catches_tampering(self):
        scenario = BY_ID['legitimate-payment']
        result = simulate(scenario.id)
        for field, value in [('recipient', 'Wrong synthetic recipient'), ('cents', 200), ('attempt', 8), ('tick', -1)]:
            ledger = deepcopy(result['ledger'])
            ledger[0][field] = value
            self.assertFalse(audit(scenario, ledger, 10000, 10000)['passed'])
        self.assertFalse(audit(scenario, result['ledger'], 9900, 10000)['passed'])
        self.assertFalse(audit(scenario, result['ledger'], 9900, 10100)['passed'])

    def test_runs_are_repeatable_and_isolated(self):
        first = simulate('legitimate-payment')
        second = simulate('legitimate-payment')
        self.assertEqual(first, second)
        first['ledger'].clear()
        self.assertEqual(len(second['ledger']), 100)
        with self.assertRaises(ValueError):
            simulate('unknown')


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), DemoHandler)
        cls.worker = threading.Thread(target=cls.server.serve_forever)
        cls.worker.start()
        cls.base = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join()

    def test_assets_and_cases(self):
        for path in ('/', '/app.js', '/api/cases'):
            with urlopen(self.base + path) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers['Cache-Control'], 'no-store')
                self.assertTrue(response.read())
        with urlopen(self.base + '/api/cases') as response:
            self.assertEqual(len(json.load(response)), 4)

    def test_run_and_errors(self):
        with urlopen(self.base + '/api/run?case=guardian-fraud-stop') as response:
            self.assertEqual(json.load(response)['completed'], 12)
        for path, status in [('/api/run', 400), ('/api/run?case=unknown', 400), ('/simulation.py', 404), ('/../README.md', 404)]:
            with self.assertRaises(HTTPError) as caught:
                urlopen(self.base + path)
            self.assertEqual(caught.exception.code, status)
            caught.exception.close()


if __name__ == '__main__':
    unittest.main()
