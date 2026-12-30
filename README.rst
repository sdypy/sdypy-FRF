|pytest| |docs| |PyPI|

sdypy-FRF
=========

Frequency response functions as used in structural dynamics.

``sdypy-FRF`` estimates frequency response functions (FRFs) from measured excitation and response signals. It is part
of the `SDyPy <https://github.com/sdypy/sdypy>`_ framework and holds the code that was developed as the
`pyFRF <https://github.com/ladisk/pyFRF>`_ package; pyFRF is now a thin port of this package.

Features:

- FRF estimators H1 and H2 (single and multiple inputs), Hv and ODS (single input), and coherence,
- FRFs as receptance, mobility or accelerance,
- averaging over segments of a signal and over repeated measurements, which can be added one by one,
- windows for impact testing (force, exponential) and for random excitation (Hann, Hamming, ...),
- overflow and double-impact detection,
- NumPy arrays or `SEP 5 <https://github.com/sdypy/sdypy/blob/main/docs/seps/sep-0005.rst>`_ timeseries as input.

Installation
------------

.. code:: console

    $ pip install sdypy-FRF

The package is also installed with the whole framework (``pip install sdypy``). Python 3.13 or newer is required.

Basic usage
-----------

The example simulates a mass-spring-damper system excited by a random force and estimates its FRF:

.. code:: python

    import numpy as np
    from scipy import signal
    from sdypy import FRF

    # simulated measurement: force [N] and acceleration [m/s^2]
    sampling_freq = 1000  # Hz
    time = np.arange(20 * sampling_freq) / sampling_freq
    force = np.random.default_rng(0).normal(size=len(time))
    m, c, k = 1., 20., 4e5  # natural frequency: approx. 100 Hz
    _, acceleration, _ = signal.lsim(([1, 0, 0], [m, c, k]), force, time)

    # estimate the FRF, averaging over segments of 2000 samples
    a = FRF.FRF(
        sampling_freq,
        exc=force,
        resp=acceleration,
        exc_type='f',
        resp_type='a',
        window='hann',
        nperseg=2000,
        fft_len=2000,
    )

    freq = a.get_f_axis()
    H1 = a.get_FRF(frf_estimator='H1', frf_form='accelerance')  # shape: (resp_dofs, exc_dofs, frequencies)
    coherence = a.get_coherence()                               # shape: (resp_dofs, frequencies)

Measurements can also be added one by one; ``fft_len`` is then required when the object is created. Here
``measurements`` stands for your own pairs of excitation and response arrays:

.. code:: python

    a = FRF.FRF(sampling_freq, fft_len=2000, window=('force:0.1', 'exponential:0.01'))

    for exc, resp in measurements:
        if a.is_data_ok(exc, resp):  # no overflow or double impact
            a.add_data(exc, resp)

    receptance = a.get_FRF()  # H1 receptance by default

Documentation
-------------

The documentation is at `sdypy-frf.readthedocs.io <https://sdypy-frf.readthedocs.io/en/latest/>`_:

- `Tutorial <https://sdypy-frf.readthedocs.io/en/latest/tutorial.html>`_: all arguments and methods explained,
- `Showcase <https://sdypy-frf.readthedocs.io/en/latest/Showcase.html>`_: synthetic, impact-test and MIMO examples
  (`notebook <https://github.com/sdypy/sdypy-FRF/blob/main/examples/Showcase.ipynb>`_),
- `Code documentation <https://sdypy-frf.readthedocs.io/en/latest/code_documentation.html>`_: reference of the public API.

Related packages
----------------

- `sdypy-EMA <https://github.com/sdypy/sdypy-EMA>`_: experimental and operational modal analysis
- `sdypy-io <https://github.com/sdypy/sdypy-io>`_: input/output in structural dynamics (UFF and LVM files)
- `sdypy-excitation <https://github.com/sdypy/sdypy-excitation>`_: excitation signals as used in structural dynamics and vibration fatigue

Contributing and citing
-----------------------

Contributions are welcome, see the `contributing guide <https://github.com/sdypy/sdypy-FRF/blob/main/CONTRIBUTING.rst>`_.
To cite the package, use the metadata in `CITATION.cff <https://github.com/sdypy/sdypy-FRF/blob/main/CITATION.cff>`_.

.. |pytest| image:: https://github.com/sdypy/sdypy-FRF/actions/workflows/python-package.yml/badge.svg
    :target: https://github.com/sdypy/sdypy-FRF/actions
.. |docs| image:: https://readthedocs.org/projects/sdypy-frf/badge/?version=latest
    :target: https://sdypy-frf.readthedocs.io/en/latest/
.. |PyPI| image:: https://img.shields.io/pypi/v/sdypy-FRF
    :target: https://pypi.org/project/sdypy-FRF/
