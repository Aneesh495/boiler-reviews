"""Validate the configured worker delay without starting services."""

import os
import unittest
from unittest.mock import patch

from boiler_reviews.config import Settings


class WorkerPollIntervalTests(unittest.TestCase):
    def test_invalid_intervals_fail_at_configuration(self):
        for value in ("nan", "inf", "-inf", "0", "-0.25"):
            with self.subTest(value=value), patch.dict(os.environ, {"WORKER_POLL_SECONDS": value}, clear=True):
                with self.assertRaisesRegex(ValueError, "WORKER_POLL_SECONDS"):
                    Settings.from_env()

    def test_positive_fractional_interval(self):
        with patch.dict(os.environ, {"WORKER_POLL_SECONDS": "0.125"}, clear=True):
            self.assertEqual(Settings.from_env().worker_poll_seconds, 0.125)

    def test_default_interval(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(Settings.from_env().worker_poll_seconds, 1.0)
