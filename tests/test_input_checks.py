"""Tests of the input handling: is_data_ok, sampling frequency types and window parameters."""

import numpy as np
import pytest

from sdypy.FRF import FRF

FS = 1000
N_SAMPLES = 2000
NO_DOUBLE_IMPACT_CHECK = {'double_impact_limit': np.inf}


def _random(*shape):
    return np.random.default_rng(0).normal(size=shape + (N_SAMPLES,))


def _overflowed(data, *index):
    data = data.copy()
    data[index] = np.clip(data[index], -1, 1)
    return data


@pytest.fixture
def obj():
    return FRF(FS, fft_len=N_SAMPLES)


# --- is_data_ok -------------------------------------------------------------

@pytest.mark.parametrize("n_exc, n_resp", [(1, 1), (1, 3), (3, 1), (2, 3), (3, 2)])
def test_is_data_ok_checks_every_dof(obj, n_exc, n_resp):
    exc, resp = _random(2, n_exc), _random(2, n_resp)
    assert obj.is_data_ok(exc, resp, **NO_DOUBLE_IMPACT_CHECK) is True
    for meas in range(2):
        for dof in range(n_exc):
            assert obj.is_data_ok(_overflowed(exc, meas, dof), resp, **NO_DOUBLE_IMPACT_CHECK) is False
        for dof in range(n_resp):
            assert obj.is_data_ok(exc, _overflowed(resp, meas, dof), **NO_DOUBLE_IMPACT_CHECK) is False


@pytest.mark.parametrize("shape", [(), (2,)])
def test_is_data_ok_1d_and_2d(obj, shape):
    exc, resp = _random(*shape), _random(*shape)
    last = tuple(n - 1 for n in shape)
    assert obj.is_data_ok(exc, resp, **NO_DOUBLE_IMPACT_CHECK) is True
    assert obj.is_data_ok(exc, _overflowed(resp, *last, slice(None)), **NO_DOUBLE_IMPACT_CHECK) is False


def test_is_data_ok_finds_double_impact_in_any_excitation(obj):
    single = np.zeros(N_SAMPLES)
    single[10:15] = np.hanning(7)[1:-1]
    double = single + 0.5 * np.roll(single, 100)
    resp = _random(1, 1)
    # the ratio is approx. 0.03 for this single and 0.14 for the double impact
    options = {'overflow_samples': N_SAMPLES + 1, 'double_impact_limit': 0.08}
    assert obj.is_data_ok(np.array([[single, single]]), resp, **options) is True
    assert obj.is_data_ok(np.array([[single, double]]), resp, **options) is False


# --- sampling frequency -----------------------------------------------------

@pytest.mark.parametrize("fs", [1000., np.int64(1000), np.float64(1000), (1000., 1000), [np.int64(1000), 1000.]])
def test_sampling_freq_number_types(fs):
    exc, resp = _random(), _random(1)[0][::-1]
    reference = FRF(FS, exc, resp)
    actual = FRF(fs, exc, resp)
    np.testing.assert_array_equal(actual.get_f_axis(), reference.get_f_axis())
    np.testing.assert_array_equal(actual.get_FRF(), reference.get_FRF())


def test_non_integer_sampling_freq():
    obj = FRF(51.2, _random(), _random())
    assert obj.get_f_axis()[-1] == pytest.approx(25.6)


@pytest.mark.parametrize("fs", ['1000', None, ('1000', 1000), (1000,)])
def test_invalid_sampling_freq(fs):
    with pytest.raises(Exception, match="sampling_freq|must be numbers"):
        FRF(fs, _random(), _random())


@pytest.mark.parametrize("sampling_freq", [None, 1000, 1000.])
def test_sep005_float_fs(sampling_freq):
    exc, resp = _random(), _random()[::-1]
    timeseries = [[{'data': data, 'fs': float(FS), 'name': name, 'quantity': quantity, 'unit_str': unit}]
                  for data, name, quantity, unit in ((exc, 'force', 'f', 'N'), (resp, 'acc', 'a', 'm/s^2'))]
    actual = FRF(sampling_freq, *timeseries)
    np.testing.assert_array_equal(actual.get_FRF(), FRF(FS, exc, resp).get_FRF())
    with pytest.raises(ValueError, match="must match"):
        FRF(999.5, *timeseries)


# --- window parameters ------------------------------------------------------

@pytest.mark.filterwarnings("ignore:force window")
@pytest.mark.parametrize("name", ['force', 'exponential', 'kaiser'])
@pytest.mark.parametrize("suffix", ['', ':', ':abc'])
def test_window_without_parameter(name, suffix):
    for window in (name + suffix, (name + suffix, 'none'), ('none', name + suffix)):
        with pytest.raises(ValueError, match=f"'{name}' needs a numeric parameter"):
            FRF(FS, fft_len=N_SAMPLES, window=window)


@pytest.mark.parametrize("window", ['hann', 'kaiser:5', ('force:0.1', 'exponential:0.01')])
def test_valid_windows(window):
    assert FRF(FS, _random(), _random(), window=window).get_FRF().shape == (1, 1, N_SAMPLES // 2 + 1)


def test_unknown_window_is_named_in_the_error():
    with pytest.raises(Exception, match="given triangle"):
        FRF(FS, fft_len=N_SAMPLES, window='triangle')
