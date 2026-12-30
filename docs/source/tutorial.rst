Tutorial
========

This page explains the arguments and methods of the ``FRF`` class. For complete examples with plots see the
:doc:`showcase <Showcase>`, for the full reference the :doc:`code documentation <code_documentation>`.

Installation
------------

.. code-block:: console

   $ pip install sdypy-FRF

Quick example
-------------

A mass-spring-damper system is excited by a random force; its FRF is estimated from the force and the acceleration:

.. code:: python

    import numpy as np
    from scipy import signal
    from sdypy import FRF

    # simulated measurement: force [N] and acceleration [m/s^2]
    sampling_freq = 1000  # Hz, must be an int
    time = np.arange(20 * sampling_freq) / sampling_freq
    force = np.random.default_rng(0).normal(size=len(time))
    m, c, k = 1., 20., 4e5  # natural frequency: approx. 100 Hz
    _, acceleration, _ = signal.lsim(([1, 0, 0], [m, c, k]), force, time)

    a = FRF.FRF(sampling_freq, exc=force, resp=acceleration, exc_type='f', resp_type='a',
                window='hann', nperseg=2000, fft_len=2000)

    freq = a.get_f_axis()
    H1 = a.get_FRF(frf_form='accelerance')
    coherence = a.get_coherence()

Creating the ``FRF`` object
---------------------------

These are all the arguments with their default values (only ``sampling_freq`` has no default):

.. code:: python

    a = FRF.FRF(
        sampling_freq,
        exc=None,
        resp=None,
        exc_type='f',
        resp_type='a',
        window='none',
        resp_delay=0.,
        weighting='linear',
        fft_len=None,
        nperseg=None,
        noverlap=None,
        archive_time_data=False,
        frf_estimator='H1',
        copy=True,
        analytical_inverse=False
    )

``sampling_freq``
~~~~~~~~~~~~~~~~~
Sampling frequency in Hz. An ``int`` applies to both the excitation and the response. If they were sampled at different
frequencies, pass a tuple or list of two ``int`` values, ``(excitation, response)``; the signal with the higher sampling
frequency is then downsampled to the lower one. Both signals must cover the same duration.

.. note::
    Other number types, such as ``float`` or ``numpy.int64``, raise an exception; convert them with ``int()``.

``exc`` and ``resp``
~~~~~~~~~~~~~~~~~~~~
Excitation and response signals. They can be given here or added later with ``add_data()``, see `Adding data`_.

``exc_type`` and ``resp_type``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Measured quantities:

=========  ============  ============  =============
Value      Quantity      ``exc_type``  ``resp_type``
=========  ============  ============  =============
``'f'``    force         yes           no
``'a'``    acceleration  yes           yes
``'v'``    velocity      yes           yes
``'d'``    displacement  yes           yes
``'e'``    strain        yes           yes
=========  ============  ============  =============

``resp_type`` determines how the FRF is converted between receptance, mobility and accelerance. Strain is not
converted: it is treated like displacement. ``exc_type`` does not affect the result.

``window``
~~~~~~~~~~
There are two ways to apply windows:

- **One string**, e.g. ``'hann'``: the window is applied to each segment when the spectra are computed. Use it for
  random signals and together with ``nperseg``.
- **Two strings** (tuple or list), e.g. ``('force:0.1', 'exponential:0.01')``: the first window is applied to the whole
  excitation signal and the second to the whole response signal. Use it for impact testing.

Available windows are ``'none'``, ``'hann'``, ``'hamming'``, ``'bartlett'``, ``'blackman'`` and the following three, which
need a parameter after a colon:

- ``'force:0.1'``: keeps the first 10 % of the signal and sets the rest to zero,
- ``'exponential:0.1'``: decays to 10 % of the starting amplitude at the end of the signal,
- ``'kaiser:5'``: Kaiser window with the shape parameter beta = 5.

``resp_delay``
~~~~~~~~~~~~~~
Time delay of the response relative to the excitation in seconds, used for phase correction. Use a positive value if the
response was recorded later than the excitation. All estimators are divided by
:math:`e^{-\mathrm{i}\,\omega\,t_d}`, where :math:`t_d` is ``resp_delay``.

.. note::
    In sdypy-FRF up to 1.6.1 (and in pyFRF since 1.1.1) the sign was reversed: a delayed response needed a negative
    value. If you used a negative ``resp_delay`` for this reason, change its sign. The ODS estimator was not corrected.

``weighting``
~~~~~~~~~~~~~
Weighting used when measurements are added in several steps with ``add_data()``: ``'linear'`` or ``'exponential'``. For
exponential weighting give the number of averages, e.g. ``'exponential:5'``; without it the weighting is linear.
Measurements added in one step are always averaged linearly.

``fft_len``
~~~~~~~~~~~
Length of the FFT; longer than the data (or segment) means zero-padding. If ``None``, the length of the excitation signal is
used, so ``fft_len`` is required if the object is created without data.

``nperseg`` and ``noverlap``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~
``nperseg`` is the length of the segments over which the spectra are averaged. If ``None``, the whole signal is one segment.
It must not be greater than ``fft_len`` or the length of the signal.

``noverlap`` is the number of samples by which the segments overlap, by default ``nperseg // 2``.

``archive_time_data``
~~~~~~~~~~~~~~~~~~~~~
If ``True``, all added signals are kept and returned by ``get_archive()`` as ``(excitation, response)`` lists. This can use a
lot of memory.

``frf_estimator``
~~~~~~~~~~~~~~~~~
Estimator returned by ``get_FRF()`` by default: ``'H1'``, ``'H2'``, ``'Hv'`` or ``'ODS'``.

``copy``
~~~~~~~~
If ``True``, the signals are copied. If ``False``, excitation and response windows are applied to your arrays in place.

``analytical_inverse``
~~~~~~~~~~~~~~~~~~~~~~
Used only with multiple inputs. If ``False``, spectral matrices are inverted with the pseudoinverse, which is robust to
ill-conditioned matrices. ``True`` uses the faster direct inverse, which assumes well-conditioned matrices.

Adding data
-----------
Signals are passed as ``exc`` and ``resp`` when the object is created, or later:

.. code:: python

    a.add_data(exc, resp)

Each call updates the averaged spectra, so ``add_data()`` can be called after every measurement.

Array shapes
~~~~~~~~~~~~
The general shape is 3D; the shorter forms are for a single excitation or response location (DOF):

- 3D: ``(n_measurements, exc_dofs or resp_dofs, time_series)``,
- 2D: ``(n_measurements, time_series)``,
- 1D: ``(time_series,)``, a single measurement.

.. note::
    A 2D array always means several measurements at one DOF. For one measurement at several DOFs use a 3D array
    of shape ``(1, dofs, time_series)``.

SEP 5 timeseries
~~~~~~~~~~~~~~~~
Instead of arrays, ``exc`` and ``resp`` can be timeseries as defined in
`SEP 5 <https://github.com/sdypy/sdypy/blob/main/docs/seps/sep-0005.rst>`_: one dictionary per measurement, or a list of them.
Both signals must be given this way:

.. code:: python

    exc = [{'data': force, 'fs': 1000, 'name': 'force', 'quantity': 'f', 'unit_str': 'N'}]
    resp = [{'data': acceleration, 'fs': 1000, 'name': 'acceleration', 'quantity': 'a', 'unit_str': 'm/s^2'}]

    a = FRF.FRF(sampling_freq=None, exc=exc, resp=resp)

``data`` has the shape ``(time_series,)`` or ``(dofs, time_series)``. The sampling frequency (``fs``, an ``int``) and the types
(``quantity``) are read from the timeseries, so leave ``exc_type`` and ``resp_type`` at their defaults. To check a list of
timeseries, use ``FRF.assert_sep005()``.

Checking data
-------------
``is_data_ok()`` returns ``False`` if a signal is overflowed or if the excitation contains a double impact (impact testing).
It only checks the data and does not add it:

.. code:: python

    if a.is_data_ok(exc, resp, overflow_samples=3, double_impact_limit=1e-3, verbose=0):
        a.add_data(exc, resp)

- ``overflow_samples``: number of samples equal to the maximum that counts as overflow,
- ``double_impact_limit``: ratio of the frequency content of the double and the single hit; a smaller value is more sensitive,
- ``verbose``: ``1`` prints what was found.

.. note::
    For 3D arrays the method expects equally many excitation and response DOFs. With one excitation and several responses only
    the first response is checked; to check them all, call the method for each response separately.

Frequency and time axis
-----------------------
Available after data has been added:

.. code:: python

    freq = a.get_f_axis()  # frequency [Hz]
    w = a.get_w_axis()     # angular frequency [rad/s]
    df = a.get_df()        # frequency resolution [Hz]
    time = a.get_t_axis()  # time [s]; if nperseg is set, of one segment

Obtaining the FRF
-----------------

``get_FRF()``
~~~~~~~~~~~~~
This is the preferred way to get the FRF. The result is an array of shape ``(resp_dofs, exc_dofs, frequencies)``:

.. code:: python

    frf = a.get_FRF(frf_estimator='default', frf_form='receptance')

``frf_estimator`` is ``'default'`` (the one set when the object was created) or one of:

==========  =====================  ==================================================================
Estimator   Inputs                 Typical use
==========  =====================  ==================================================================
``'H1'``    single and multiple    noise mostly in the response
``'H2'``    single and multiple    noise mostly in the excitation
``'Hv'``    single                 noise in both signals
``'ODS'``   single                 operating deflection shapes
==========  =====================  ==================================================================

The magnitude of the ODS estimator is the square root of the response auto-spectrum, so it is not normalised by the
excitation; its phase is that of the response relative to the excitation, as in H1.

.. note::
    In sdypy-FRF up to 1.6.1 the phase of the ODS estimator was wrong: it was computed from the conjugated cross-spectrum.

``frf_form`` is ``'receptance'`` (displacement/force), ``'mobility'`` (velocity/force) or ``'accelerance'``
(acceleration/force).

.. note::
    If the response is acceleration or velocity, the value at 0 Hz is not defined (``nan`` or ``inf``). Skip it when
    plotting, e.g. ``frf[0, 0, 1:]``.

Direct methods
~~~~~~~~~~~~~~
Each estimator also has its own method, which always returns receptance:

.. code:: python

    H1 = a.get_H1()
    H2 = a.get_H2()
    Hv = a.get_Hv()
    ods_frf = a.get_ods_frf()

Coherence
---------
The coherence has the shape ``(resp_dofs, frequencies)``:

.. code:: python

    coh = a.get_coherence()

.. note::
    Coherence is meaningful only with averaging, i.e. with several measurements or segments. With one input and a single
    average it equals 1 at all frequencies.

Old argument names
------------------
In sdypy-FRF 0.3.0 (pyFRF 1.5.0) some arguments were renamed. The old names still work, but raise a ``DeprecationWarning``:

=================  =============  =================
Where              Old name       New name
=================  =============  =================
``FRF()``          ``frf_type``   ``frf_estimator``
``get_FRF()``      ``type``       ``frf_estimator``
``get_FRF()``      ``form``       ``frf_form``
=================  =============  =================
