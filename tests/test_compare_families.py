import tempfile
import unittest
from pathlib import Path

import pandas as pd

from compare_families import DAY, read_history, run, split

DATA = Path(__file__).resolve().parents[1] / 'docs/offline_review/history.csv'


class FamilyComparison(unittest.TestCase):
    def setUp(self):
        self.history = read_history(DATA)

    def test_target_and_boundary(self):
        tables, _, _, train, val = split(self.history)
        self.assertLess(tables['train_X'].index.max() + DAY, val.index.min())
        self.assertLess(train.index.max(), val.index.min())
        y = tables['validation_y']
        self.assertEqual(len(y), 144)
        self.assertEqual(y['us_aqi_t_plus_24h'].iloc[-1],
                         self.history.loc[y.index[-1]+DAY, 'us_aqi'])

    def test_gap(self):
        with self.assertRaises(ValueError):
            split(self.history.drop(self.history.index[250]))

    def test_holdout(self):
        self.history.index -= 31*DAY
        with self.assertRaisesRegex(ValueError, 'October'):
            split(self.history)

    def test_source(self):
        self.history['air_source'] = 'forecast'
        with self.assertRaises(ValueError):
            split(self.history)

    def test_ridge_and_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/'run'
            run(DATA, dest, ['Ridge'])
            scores = pd.read_csv(dest/'scores.csv')
            self.assertEqual(len(scores), 288)
            self.assertEqual(set(scores.model), {'Ridge','Previous day'})
            with self.assertRaises(FileExistsError):
                run(DATA, dest, ['Ridge'])

    def test_archived_scores(self):
        scores = pd.read_csv(DATA.with_name('scores.csv'))
        self.assertEqual(set(scores.model), {'Previous day','Ridge','LSTM','SARIMAX'})
        self.assertEqual(len(scores.groupby(['model','metric'])), 24)
        for _, group in scores.groupby(['model','metric']):
            self.assertEqual(sorted(group.horizon_hours), list(range(1,25)))
        self.assertTrue(scores[['rmse','mae']].ge(0).all().all())
