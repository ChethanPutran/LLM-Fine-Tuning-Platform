"""Sweep search spaces (grid, random, TPE) and the median pruner (core/features/sweeps)."""

from __future__ import annotations

import random

import pytest

from backend.core.features.sweeps import pruner, space
from backend.core.features.sweeps.models import Parameter, ParameterKind, Strategy, SweepError

LR = Parameter("learning_rate", ParameterKind.LOG_UNIFORM, low=1e-5, high=1e-2)
BATCH = Parameter("batch_size", ParameterKind.CHOICE, values=(16, 32))
LAYERS = Parameter("n_layer", ParameterKind.INT_UNIFORM, low=1, high=3)


def test_grid_walks_every_combination_in_order_then_ends() -> None:
    grid = [BATCH, LAYERS]
    assert space.grid_size(grid) == 6
    points = [space.grid_point(grid, i) for i in range(6)]
    assert points[0] == {"batch_size": 16, "n_layer": 1} and points[-1] == {"batch_size": 32, "n_layer": 3}
    assert len({tuple(p.items()) for p in points if p}) == 6
    assert space.grid_point(grid, 6) is None


def test_invalid_spaces_are_refused_with_a_reason() -> None:
    with pytest.raises(SweepError, match="endless"):
        space.validate_space([LR], Strategy.GRID)
    with pytest.raises(SweepError, match="empty"):
        space.validate_space([], Strategy.RANDOM)
    with pytest.raises(SweepError, match="once"):
        space.validate_space([BATCH, BATCH], Strategy.RANDOM)
    with pytest.raises(SweepError, match="low > 0"):
        space.validate_space([Parameter("learning_rate", ParameterKind.LOG_UNIFORM, 0, 1)], Strategy.RANDOM)
    space.validate_space([LR, BATCH, LAYERS], Strategy.BAYESIAN)


def test_random_points_stay_in_range_and_repeat_with_the_seed() -> None:
    first = [space.random_point([LR, BATCH, LAYERS], random.Random(f"sw:{n}")) for n in range(20)]
    again = [space.random_point([LR, BATCH, LAYERS], random.Random(f"sw:{n}")) for n in range(20)]
    assert first == again
    for p in first:
        assert 1e-5 <= p["learning_rate"] <= 1e-2 and p["batch_size"] in (16, 32) and 1 <= p["n_layer"] <= 3


def test_tpe_starts_random_then_samples_near_the_good_trials() -> None:
    rng = random.Random(1)
    assert set(space.tpe_point([LR], [], [], True, rng)) == {"learning_rate"}
    # Good trials all have a learning rate near 1e-3; bad ones near the ends of the range.
    finished = [({"learning_rate": 1e-3}, 0.9), ({"learning_rate": 1.1e-3}, 0.88)]
    finished += [({"learning_rate": v}, 0.2) for v in (1e-5, 2e-5, 8e-3, 9e-3, 1e-2, 1.5e-5)]
    picks = [space.tpe_point([LR], finished, [], True, random.Random(n))["learning_rate"] for n in range(30)]
    near = sum(1 for v in picks if 2e-4 <= v <= 5e-3)
    assert near >= 20, picks


def test_tpe_prefers_the_choice_the_good_trials_used() -> None:
    finished = [({"batch_size": 32}, 0.1), ({"batch_size": 32}, 0.12)]
    finished += [({"batch_size": 16}, 0.9) for _ in range(6)]
    picks = [space.tpe_point([BATCH], finished, [], False, random.Random(n))["batch_size"] for n in range(20)]
    assert picks.count(32) >= 15


def test_epoch_values_take_the_last_point_of_each_epoch() -> None:
    series = [
        {"step": 1, "epoch": 0.5, "val_accuracy": 0.3},
        {"step": 2, "epoch": 1.0, "val_accuracy": 0.4},
        {"step": 3, "epoch": 1.5, "val_accuracy": 0.5},
        {"step": 4, "train_loss": 1.0},
    ]
    assert pruner.epoch_values(series, "val_accuracy") == {1: 0.4, 2: 0.5}
    assert pruner.epochs_completed(series) == 1
    assert pruner.last_value(series, "val_accuracy") == 0.5


def test_median_pruner_needs_warmup_and_peers() -> None:
    others = [{2: 0.8}, {2: 0.7}, {2: 0.9}]
    assert pruner.should_prune({1: 0.1, 2: 0.5}, others, maximize=True, warmup_epochs=2)
    assert not pruner.should_prune({2: 0.85}, others, maximize=True, warmup_epochs=2)
    assert not pruner.should_prune({1: 0.1}, [{1: 0.8}, {1: 0.9}], maximize=True, warmup_epochs=2)  # warming up
    assert not pruner.should_prune({2: 0.1}, [{2: 0.8}], maximize=True, warmup_epochs=0)  # one peer only
    assert pruner.should_prune({2: 1.5}, [{2: 0.8}, {2: 0.9}], maximize=False, warmup_epochs=0)
