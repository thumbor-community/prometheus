# -*- coding: utf-8 -*-
from thumbor.config import Config

Config.define(
        'PROMETHEUS_SCRAPE_PORT',
        8000,
        'Port the prometheus client should listen on',
        'Metrics'
)

Config.define(
        'PROMETHEUS_USE_HISTOGRAMS',
        False,
        'Use Histogram instead of Summary for timing metrics (enables percentile calculations)',
        'Metrics'
)

Config.define(
        'PROMETHEUS_LATENCY_BUCKETS',
        [0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
        'Latency histogram bucket boundaries in seconds (only used when PROMETHEUS_USE_HISTOGRAMS is True)',
        'Metrics'
)
