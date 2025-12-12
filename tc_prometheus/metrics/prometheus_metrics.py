#!/usr/bin/python
# -*- coding: utf-8 -*-

# Licensed under the MIT license:
# http://www.opensource.org/licenses/mit-license
# Copyright (c) 2017 Simon Effenberg <savar@schuldeigen.de>
# Copyright (c) 2017 Thumbor Community Extensions

from os import environ

from prometheus_client import Counter, Histogram, start_http_server, Summary, multiprocess
from prometheus_client.core import CollectorRegistry
from thumbor.metrics import BaseMetrics


class Metrics(BaseMetrics):

    def __init__(self, config):
        super().__init__(config)
        self.config = config

        if not hasattr(Metrics, 'http_server_started'):
            port = config.PROMETHEUS_SCRAPE_PORT
            if isinstance(port, str):
                port = int(port)
            if environ.get('PROMETHEUS_MULTIPROC_DIR') is not None:
                registry = CollectorRegistry()
                multiprocess.MultiProcessCollector(registry)
                start_http_server(port, registry=registry)
            else:
                start_http_server(port)
            Metrics.http_server_started = True
            Metrics.counters = {}
            Metrics.summaries = {}
            Metrics.histograms = {}

        # hard coded mapping right now
        self.mapping = {
                'response.status': ['statuscode'],
                'response.format': ['extension'],
                'response.bytes': ['extension'],
                'response.time': ['statuscode_extension'],
                'original_image.status': ['statuscode', 'networklocation'],
                'original_image.fetch.count': ['statuscode', 'networklocation'],
                'original_image.fetch.latency': ['statuscode', 'networklocation'],
        }

    def incr(self, metricname, value=1):
        name, labels = self.__data(metricname)

        if name not in Metrics.counters:
            Metrics.counters[name] = Counter(name, name, labels.keys())

        counter = Metrics.counters[name]

        if len(labels) != 0:
            counter = counter.labels(**labels)

        counter.inc(value)

    def timing(self, metricname, value):
        name, labels = self.__data(metricname)

        if self.config.PROMETHEUS_USE_HISTOGRAMS:
            # Use Histogram for better percentile calculations
            # Convert milliseconds to seconds for Prometheus best practices
            value_in_seconds = value / 1000.0

            if name not in Metrics.histograms:
                buckets = self.config.PROMETHEUS_LATENCY_BUCKETS
                Metrics.histograms[name] = Histogram(name, name, labels.keys(), buckets=buckets)

            metric = Metrics.histograms[name]

            if len(labels) != 0:
                metric = metric.labels(**labels)

            metric.observe(value_in_seconds)
        else:
            # Use Summary with millisecond values for backwards compatibility (default behavior)
            if name not in Metrics.summaries:
                Metrics.summaries[name] = Summary(name, name, labels.keys())

            metric = Metrics.summaries[name]

            if len(labels) != 0:
                metric = metric.labels(**labels)

            metric.observe(value)

    def __data(self, metricname):
        basename = self.__basename(metricname)

        return (self.__format(basename), self.__labels(basename, metricname))

    def __format(self, basename):
        # stolen from https://github.com/prometheus/statsd_exporter
        # _ -> __
        # - -> __
        # . -> _

        # following prometheus advice to prefix names with the app name
        return "thumbor_{0}".format(
            basename.replace('_','__').replace('-','__').replace('.','_')
        )

    def __labels(self, name, metricname):
        if name not in self.mapping:
            return {}

        # the split('.', MAXSPLIT) is mainly necessary to get the correct
        # stuff for original_image.fetch where the networklocation is
        # something like 'domain' so like 'test.com' and would be splitted at
        # least 1 time too often
        values = metricname.replace(name + '.', '').split('.', len(self.mapping[name])-1)
        labels = {}
        for index, label in enumerate(self.mapping[name]):
            labels[label] = values[index] if index < len(values) else None

        return labels

    def __basename(self, metricname):
        for mapped in self.mapping.keys():
            if metricname.startswith(mapped + "."):
                metricname = mapped
        return metricname
    