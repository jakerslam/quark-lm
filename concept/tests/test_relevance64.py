from itertools import islice

from concept.benchmarks.cycle64 import relevance as q
from concept.benchmarks.cycle64.online import Replay


def test_replay_support_and_expiry():
    engine = Replay()
    engine.record(2, 'COMP', (1, 2, 2))
    assert not engine.order(2, 'online')
    engine.record(2, 'COMP', (-1, -1, -2))
    assert engine.order(2, 'online') == [
        ('COMP', word) for word in q.variants((1, 2, 2))
    ]
    assert not engine.order(1, 'online')
    for _ in range(31):
        engine.record(2)
    train = [(None, {'x': None, 'y': None}, False)]
    assert list(engine(train, 'online', {})) == list(islice(q.stream(2, [], True), 128))


def test_replay_window_and_duplicate_filter():
    engine = Replay()
    for i in range(1, 9):
        for _ in range(2):
            engine.record(2, 'COMP', (1,) * i + (2,))
    train = [(None, {'x': None, 'y': None}, False)]
    for arm in ('roles', 'within', 'online'):
        log = {}
        paths = list(islice(engine(train, arm, log), 128))
        keys = {(op, q.canonical(w)) for op, w, _ in paths}
        assert len(keys) == 128
        if arm == 'online':
            assert log['early'] == 10 and log['extra'] > 0
        else:
            assert keys == engine.window[2]


def test_conflicting_labels_cannot_be_replayed():
    data = dict(q.tasks.make(65401))['conflict']
    engine = Replay()
    for _ in range(2):
        engine.record(1, 'COMP', (1, -1))
    result = q.trial(None, data, 'online', planner=engine)
    assert result['early'] and not result['accepted']
    assert result['ops'] <= 2048 and result['count'] <= 128


def test_audit_budget_cannot_erase_validation():
    train, _, _ = dict(q.tasks.make(65401))[0]
    # Guarantee a first fit, then exhaust the budget only in the independent audit.
    nodes, env, _ = train[0]
    empty = {name: set() for name in env}
    example = (nodes, empty, True)
    result = q.trial(None, ([example], [example], [example] * 3000),
                     'online', planner=Replay())
    assert result['limit'] and result['accepted'] and not result['correct']
    assert result['word'] and result['ops'] == 2048
