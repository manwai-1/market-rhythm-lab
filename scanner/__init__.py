"""Market Rhythm Lab deterministic scanner.

The package builds static JSON from adjusted closes. It does not start a server
and it does not call yfinance unless ``fetch_closes(..., allow_network=True)``
is used, which only the ``--push`` command sets.
"""

__version__ = "1.0.0"
