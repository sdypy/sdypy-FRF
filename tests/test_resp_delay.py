"""
Tests of the FRF phase: the ``resp_delay`` correction and the ODS estimator.

The response of a single-DOF system is shifted circularly by a whole number of
samples, so the measured FRF is exactly ``H * exp(-1j * w * delay)`` and a
correct ``resp_delay`` has to recover ``H``.
"""

import numpy as np
import pytest

from sdypy.FRF import FRF

FS = 1000
N_SAMPLES = 2000
W = 2 * np.pi * np.fft.rfftfreq(N_SAMPLES, 1 / FS)
# Receptance, natural frequency approx. 100 Hz. Scaled to unit static value: Hv subtracts
# S_FF from S_XX and loses precision if the two differ by many orders of magnitude.
H_TRUE = 4e5 / (4e5 - W**2 + 20j * W)


def _signals(delay_samples, n_exc=1):
    """Force and displacement, the latter recorded ``delay_samples`` late (negative: early)."""
    exc = np.random.default_rng(0).normal(size=(n_exc + 1, n_exc, N_SAMPLES))
    # each response DOF is driven by the excitation of the same index
    resp = np.fft.irfft(np.fft.rfft(exc) * H_TRUE, N_SAMPLES)
    return exc, np.roll(resp, delay_samples, axis=-1)


def _frf(delay_samples, resp_delay, n_exc=1):
    exc, resp = _signals(delay_samples, n_exc)
    return FRF(FS, exc=exc, resp=resp, resp_type='d', resp_delay=resp_delay)


def _assert_close(actual, expected):
    # skip the 0 Hz and Nyquist lines: detrending and the real-valued Nyquist bin
    np.testing.assert_allclose(actual[..., 1:-1], expected[..., 1:-1],
                               rtol=0, atol=1e-6 * np.abs(H_TRUE).max())


@pytest.mark.parametrize("delay_samples", [10, -10, 0])
@pytest.mark.parametrize("estimator", ['H1', 'H2', 'Hv'])
def test_resp_delay_recovers_frf(estimator, delay_samples):
    obj = _frf(delay_samples, resp_delay=delay_samples / FS)
    _assert_close(obj.get_FRF(frf_estimator=estimator)[0, 0], H_TRUE)


@pytest.mark.parametrize("estimator", ['H1', 'H2', 'Hv'])
def test_uncorrected_delay_lags_the_phase(estimator):
    obj = _frf(10, resp_delay=0.)
    _assert_close(obj.get_FRF(frf_estimator=estimator)[0, 0], H_TRUE * np.exp(-1j * W * 10 / FS))


@pytest.mark.parametrize("estimator", ['H1', 'H2'])
def test_resp_delay_recovers_frf_mimo(estimator):
    obj = _frf(10, resp_delay=10 / FS, n_exc=2)
    _assert_close(obj.get_FRF(frf_estimator=estimator), np.eye(2)[:, :, None] * H_TRUE)


def test_resp_delay_does_not_change_coherence():
    np.testing.assert_allclose(_frf(10, resp_delay=0.01).get_coherence()[:, 1:-1],
                               _frf(10, resp_delay=0.).get_coherence()[:, 1:-1])


@pytest.mark.parametrize("resp_type, order", [('d', 0), ('v', 1), ('a', 2)])
@pytest.mark.parametrize("delay_samples", [10, -10, 0])
def test_ods_phase_and_magnitude(delay_samples, resp_type, order):
    exc, resp = _signals(delay_samples)
    if order:  # displacement -> velocity / acceleration
        resp = np.fft.irfft(np.fft.rfft(resp) * (1j * W)**order, N_SAMPLES)
    obj = FRF(FS, exc=exc, resp=resp, resp_type=resp_type, resp_delay=delay_samples / FS)
    ods = obj.get_ods_frf()[0, 0, 1:-1]

    # phase of the response relative to the excitation, the same as in H1
    np.testing.assert_allclose(ods / np.abs(ods), (H_TRUE / np.abs(H_TRUE))[1:-1], rtol=0, atol=1e-6)
    # magnitude: square root of the response auto-spectrum, as receptance
    np.testing.assert_allclose(np.abs(ods), np.sqrt(obj.S_XX[0, 0, 1:-1].real) / W[1:-1]**order)
