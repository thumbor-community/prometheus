# Thumbor Prometheus Metrics Plugin [![Build Status](https://travis-ci.org/thumbor-community/prometheus.svg?branch=master)](https://travis-ci.org/thumbor-community/prometheus)

Collecting Thumbor runtime metrics using the prometheus\_client and exposes them
via an HTTP endpoint on a configurable port.

## Installation

```bash
# latest stable
pip install tc_prometheus

# master branch
pip install -e git+https://github.com/thumbor-community/prometheus.git@master#egg=tc_prometheus
```

## Configuration

```python
# thumbor.conf
METRICS = 'tc_prometheus.metrics.prometheus_metrics'

# optional with defaults
PROMETHEUS_SCRAPE_PORT = 8000 # Port the prometheus client should listen on

# Histogram mode (opt-in feature for percentile calculations)
PROMETHEUS_USE_HISTOGRAMS = False # Set to True to enable histogram metrics instead of summaries
PROMETHEUS_LATENCY_BUCKETS = [0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0] # Bucket boundaries in seconds
```

### Histogram vs Summary Metrics

By default, `tc_prometheus` uses **Summary** metrics for timing/latency measurements. This maintains backwards compatibility with existing installations.

For more detailed latency analysis including percentile calculations (p50, p95, p99), you can opt in to **Histogram** metrics:

```python
# Enable histogram mode for better percentile calculations
PROMETHEUS_USE_HISTOGRAMS = True

# Customize bucket boundaries to match your latency profile
# Buckets are in seconds (Thumbor's millisecond values are automatically converted)
# Default: [0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]
# Example for fast CDN-backed serving (50ms-5s typical):
PROMETHEUS_LATENCY_BUCKETS = [0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0]
# Example for slower processing (100ms-1min typical):
PROMETHEUS_LATENCY_BUCKETS = [0.1, 0.5, 1.0, 5.0, 10.0, 30.0, 60.0]

# Note: When using histograms, metric values are stored in seconds (Prometheus best practice).
# Summary mode (default) continues to use milliseconds for backwards compatibility.
```

**Important:** Switching from Summary to Histogram changes the metric type and will break existing dashboards and alerts. Plan your migration carefully:

1. Histogram metrics expose `_bucket`, `_count`, and `_sum` time series
2. Summary metrics expose quantiles directly (`_sum`, `_count`)
3. **Unit change**: Histogram values are in seconds, Summary values are in milliseconds
4. You'll need to update PromQL queries, dashboards, and alerts when switching

**When to use Histograms:**
- You need accurate percentile calculations (p95, p99)
- You want to aggregate latencies across multiple instances
- You need more granular latency distribution visibility
- You're willing to update dashboards/alerts for the migration

**When to keep Summaries:**
- You have existing dashboards and alerts that would break
- You don't need detailed percentile analysis
- You want to minimize cardinality in your metrics

## Multiprocess support

In case thumbor is to be started with multiple processes using the `--processes` argument, the prometheus
client can handle that by the administrator setting the environment variable `PROMETHEUS_MULTIPROC_DIR`.
Please read the corresponding [documentation](https://prometheus.github.io/client_python/multiprocess/) to
understand the implications of that.

Basic example:

```sh
set -e
export PROMETHEUS_MULTIPROC_DIR=/tmp/thumbor/proc_dir
mkdir -p "$PROMETHEUS_MULTIPROC_DIR"
rm -rf "$PROMETHEUS_MULTIPROC_DIR"/* # this is crucial on the 2nd and following runs, but check the documentation
thumbor --processes `nproc` -c /path/to/thumbor.conf
```

## Upgrade notes

### from 3.x to 4.x
The metric with the name `original_image.fetch` was renamed to two different ones with the names
`original_image.fetch.count` and `original_image.fetch.latency`.

**This requires at least thumbor in version [7.7.5](https://github.com/thumbor/thumbor/releases/tag/7.7.5)**

**Please make sure to adjust all recording rules, alerting rules and dashboards which are relying on these metrics.**

### from 2.x to 3.x
All metrics of type `counter` have had before an enforced postfix of `_incr` which is now gone. Therefore
all metrics of type `counter` are renamed and will not match with previously recorded metrics anymore.

**Please make sure to adjust all recording rules, alerting rules and dashboards which are relying on these counters.**

### from 1.x to 2.x
The switch from 1.x to 2.x is not requiring any change within thumbors configuration or the plugin itself.
The crucial difference is, that some metrics will be renamed, so that you might need to update your monitoring/alarming.
Also be aware that you will get a lot more metrics until the old ones cease to exit which can be okay but on big
installation it might create issues by itself.
