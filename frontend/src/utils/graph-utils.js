import * as d3 from 'd3';

import { CHART_TYPES, DATA_TYPES } from './constants';
import { convertIntToDateString, getDatatype, hexToRgba } from './utils';

export const createScale = (data, key, range, type, chartType, visibleSeries) => {
    if (chartType === CHART_TYPES.HISTOGRAM) {
        const extent = Object.entries(data)
            .filter(([key]) => visibleSeries.has(key))
            .reduce(
                ([min, max], [_, d]) => [
                    Math.min(min ?? d[0].binStart, d[0].binStart),
                    Math.max(max ?? d[d.length - 1].binEnd, d[d.length - 1].binEnd)
                ],
                [null, null]
            );

        return d3
            .scaleLinear()
            .domain(extent)
            .range([range[0], range[0] + range[1]]);
    }

    if (type === DATA_TYPES.DATE) {
        return d3
            .scaleTime()
            .domain(d3.extent(data, (d) => d[key]))
            .range(range)
            .nice();
    }

    if (type === DATA_TYPES.NUMBER) {
        const extent = d3.extent(data, (d) => d[key]);
        const rangeOfExtent = extent[extent.length - 1] - extent[0];
        const minValue = extent[0] - 0.01 * rangeOfExtent;
        return d3.scaleLinear().domain([minValue, extent[1]]).range(range).nice();
    }

    return d3
        .scaleBand()
        .domain(data.map((d) => d[key]))
        .range(range)
        .padding(0.1);
};

export const createYScales = (data, series, yAxes, height, chartType) => {
    const scales = {};

    yAxes.forEach((axis) => {
        const relevantSeries = series.filter((s) => s.yAxisKey === axis.key);
        if (chartType === CHART_TYPES.HISTOGRAM) {
            if (relevantSeries.length) {
                scales[axis.key] = d3
                    .scaleLinear()
                    .domain([
                        0,
                        Math.max(
                            ...Object.values(data)
                                .flat()
                                .map((d) => d.count)
                        )
                    ])
                    .range([height, 0])
                    .nice();
            }
        } else {
            const minValue = Math.min(
                0,
                d3.min(data, (d) => d3.min(relevantSeries, (s) => d[s.key]))
            );
            const maxValue = d3.max(data, (d) => d3.max(relevantSeries, (s) => d[s.key]));

            scales[axis.key] = d3
                .scaleLinear()
                .domain([minValue, maxValue * 1.1])
                .range([height, 0])
                .nice();
        }
    });

    return scales;
};

export const drawSeries = (
    container,
    { data, type, series, xScale, yScalesMap, xAxis, graphKey, setTooltip, chartRef, opacity }
) => {
    container.selectAll(`.${graphKey}`).remove();

    series.forEach((s) => {
        const yScale = yScalesMap[s.yAxisKey];

        const validData =
            type !== CHART_TYPES.HISTOGRAM ? data.filter((d) => d[s.key] ?? false) : data;
        const addTooltip = (selection) =>
            selection
                .on('mouseover', (event, d) => {
                    const svgRect = chartRef.current.getBoundingClientRect();
                    const tooltipX = event.clientX - svgRect.left;
                    const tooltipY = event.clientY - svgRect.top;

                    const tooltipContent = series
                        .map((s) => (d[s.key] != null ? `${s.name}: ${d[s.key]?.toFixed(2)}` : ''))
                        .filter((tooltip) => !!tooltip)
                        .join('\n');
                    setTooltip({
                        show: true,
                        content: `x: ${
                            getDatatype(d[xAxis.key]) === DATA_TYPES.NUMBER &&
                            xAxis.label.includes('Time')
                                ? convertIntToDateString(d[xAxis.key])
                                : d[xAxis.key]
                        }\n${tooltipContent}`,
                        x: tooltipX,
                        y: tooltipY + 20
                    });
                })
                .on('mouseout', () => setTooltip({ show: false }));

        if (type === CHART_TYPES.LINE || type === CHART_TYPES.LINE_AND_DOT) {
            const line = d3
                .line()
                .x((d) => xScale(d[xAxis.key]))
                .y((d) => yScale(d[s.key]))
                .defined((d) => d[s.key] !== undefined); // Skip undefined points

            container
                .append('path')
                .datum(validData)
                .attr('class', `line-${s.key} ${graphKey}`)
                .attr('fill', 'none')
                .attr('stroke', opacity ? hexToRgba(s.color, opacity) : s.color)
                .attr('stroke-width', 1.5)
                .attr('d', line);
        }

        if (type === CHART_TYPES.DOT || type === CHART_TYPES.LINE_AND_DOT) {
            addTooltip(
                container
                    .selectAll(null)
                    .data(validData)
                    .enter()
                    .append('circle')
                    .attr('class', `dot-${s.key} ${graphKey}`)
                    .attr('cx', (d) => xScale(d[xAxis.key]))
                    .attr('cy', (d) => yScale(d[s.key]))
                    .attr('r', 2)
                    .attr('fill', opacity ? hexToRgba(s.color, opacity) : s.color)
            );
        }

        if (type === CHART_TYPES.BAR) {
            const barWidth = 90;
            addTooltip(
                container
                    .selectAll(null)
                    .data(validData)
                    .enter()
                    .append('rect')
                    .attr('class', `bar-${s.key} ${graphKey}`)
                    .attr('x', (d) => xScale(d[xAxis.key]) - barWidth / 2)
                    .attr('y', (d) => yScale(Math.max(0, d[s.key])))
                    .attr('width', barWidth)
                    .attr('height', (d) => Math.abs(yScale(d[s.key]) - yScale(0)))
                    .attr('fill', s.color)
            );
        }

        if (type === CHART_TYPES.HISTOGRAM) {
            container
                .selectAll(null)
                .data(data?.[s.key])
                .enter()
                .append('rect')
                .attr('class', `histogram-bar-${s.key} ${graphKey}`)
                .attr('x', (d) => xScale(d?.binStart))
                .attr('y', (d) => yScale(d?.count))
                .attr('width', (d) => Math.max(xScale(d?.binEnd) - xScale(d?.binStart) - 1, 0))
                .attr('height', (d) => Math.abs(yScale(d?.count) - yScale(0)))
                .attr('fill', s.color)
                .on('mouseover', (event, d) => {
                    const { left, top } = chartRef.current.getBoundingClientRect();
                    setTooltip({
                        show: true,
                        content: `Parameter: ${s.key}\nRange: [${d?.binStart}, ${d?.binEnd}]\nCount: ${d?.count}`,
                        x: event.clientX - left,
                        y: event.clientY - top + 20
                    });
                })
                .on('mouseout', () => setTooltip({ show: false }));
        }
    });
};

export const drawGridLines = (container, xScale, yScale, width, height) => {
    container.selectAll('.grid-lines').remove();

    container
        .append('g')
        .attr('class', 'grid-lines vertical')
        .attr('opacity', 0.1)
        .call(d3.axisBottom(xScale).tickSize(height).tickFormat(''));

    container
        .append('g')
        .attr('class', 'grid-lines horizontal')
        .attr('opacity', 0.1)
        .call(d3.axisLeft(yScale).tickSize(-width).tickFormat(''));
};

export const transformToHistogramData = (data, series, binSize) => {
    return Object.fromEntries(
        series.map(({ key }) => {
            const values = data.map((item) => item[key]).filter((value) => value != null);
            const min = Math.min(...values),
                max = Math.max(...values);
            const thresholds = d3.range(min, max, binSize);
            const bins = d3.bin().domain([min, max]).thresholds(thresholds)(values);
            return [
                key,
                bins.map(({ x0: binStart, x1: binEnd, length: count }) => ({
                    binStart,
                    binEnd,
                    count
                }))
            ];
        })
    );
};
