import { useEffect, useRef } from 'react';
import * as d3 from 'd3';

/* ---------------- CONFIG ---------------- */
const MIN_WIDTH = 120;
const MAX_WIDTH = 300; // Slightly wider to accommodate long tender titles
const PADDING_X = 20;
const PADDING_Y = 16;
const FONT_SIZE = 14;
const LINE_HEIGHT = 1.4;

/* ---------- TEXT MEASUREMENT ---------- */
const canvas = document.createElement('canvas');
const ctx = canvas.getContext('2d');
// Important: Font family must match exactly what is rendered below to prevent overflow
ctx.font = `${FONT_SIZE}px system-ui, sans-serif`;

function measureText(text) {
  return ctx.measureText(text).width;
}

function wrapText(text, maxWidth) {
  const words = (text || '').split(' ');
  const lines = [];
  let line = '';

  for (const word of words) {
    const test = line ? `${line} ${word}` : word;
    if (measureText(test) > maxWidth && line) {
      lines.push(line);
      line = word;
    } else {
      line = test;
    }
  }
  if (line) lines.push(line);
  return lines;
}

export default function D3Mindmap({ data }) {
  const svgRef = useRef(null);

  useEffect(() => {
    if (!data) return;

    // Clear previous render
    d3.select(svgRef.current).selectAll('*').remove();

    const width = window.innerWidth;
    const height = window.innerHeight;

    const svg = d3
      .select(svgRef.current)
      .attr('width', width)
      .attr('height', height)
      .style('background', 'transparent'); // Gradient is handled by the parent div

    const g = svg.append('g');

    /* ---------------- ZOOM (PAN & ZOOM) ---------------- */
    const zoom = d3
      .zoom()
      .scaleExtent([0.2, 2])
      .on('zoom', (e) => {
        g.attr('transform', e.transform);
      });

    svg.call(zoom).on('dblclick.zoom', null);

    // Initial positioning to center the root slightly to the left
    svg.call(zoom.transform, d3.zoomIdentity.translate(width / 4, height / 2).scale(0.8));

    /* ---------------- TREE LAYOUT ---------------- */
    // Increased vertical spacing (150) so tall boxes don't overlap
    const tree = d3.tree().nodeSize([150, 400]);
    const root = d3.hierarchy(data);

    // Collapse children initially for a cleaner first look (optional)
    root.descendants().forEach((d) => {
      if (d.depth > 0) {
        d._children = d.children;
        d.children = null;
      }
    });

    root.x0 = 0;
    root.y0 = 0;

    let nodeId = 0;

    function update(source) {
      tree(root);

      const nodes = root.descendants();
      const links = root.links();

      /* -------- CALCULATE EXACT NODE SIZES -------- */
      nodes.forEach((d) => {
        const text = d.data.name || 'Untitled';
        const textWidth = measureText(text);
        
        // Compute precise card dimensions
        const cardWidth = Math.min(MAX_WIDTH, Math.max(MIN_WIDTH, textWidth + PADDING_X * 2));
        const textMaxWidth = cardWidth - PADDING_X * 2;
        const lines = wrapText(text, textMaxWidth);
        
        // Add a 4px buffer height to absolutely guarantee no vertical cutoff
        const cardHeight = Math.ceil(lines.length * (FONT_SIZE * LINE_HEIGHT)) + PADDING_Y * 2 + 4;

        d.cardWidth = cardWidth;
        d.cardHeight = cardHeight;
        d.lines = lines;
        
        // Apply horizontal depth spacing
        d.y = d.depth * 400;
      });

      /* ---------------- LINKS ---------------- */
      const link = g.selectAll('.link').data(links, (d) => d.target.id);

      const linkEnter = link
        .enter()
        .insert('path', 'g')
        .attr('class', 'link')
        .attr('fill', 'none')
        .attr('stroke', '#a5b4fc') // Original light indigo line color
        .attr('stroke-width', 2)
        .attr('d', () => {
          const o = { x: source.x0, y: source.y0, cardWidth: source.cardWidth || 0 };
          return diagonal(o, o);
        });

      const linkUpdate = linkEnter.merge(link);

      linkUpdate
        .transition()
        .duration(400)
        .attr('d', (d) => diagonal(d.source, d.target));

      link
        .exit()
        .transition()
        .duration(400)
        .attr('d', () => {
          const o = { x: source.x, y: source.y, cardWidth: source.cardWidth || 0 };
          return diagonal(o, o);
        })
        .remove();

      /* ---------------- NODES ---------------- */
      const node = g.selectAll('.node').data(nodes, (d) => d.id || (d.id = ++nodeId));

      const nodeEnter = node
        .enter()
        .append('g')
        .attr('class', 'node')
        .attr('transform', () => `translate(${source.y0},${source.x0})`)
        .style('cursor', 'pointer')
        .on('click', (event, d) => {
          event.stopPropagation();
          if (!d.children && !d._children) return;

          if (d.children) {
            d._children = d.children;
            d.children = null;
          } else {
            d.children = d._children;
            d._children = null;
          }
          update(d);
        });

      /* CARD BACKGROUND */
      nodeEnter
        .append('rect')
        .attr('rx', 12)
        .attr('ry', 12)
        .attr('fill', '#ffffff')
        .attr('stroke', '#6366f1') // Original indigo border
        .attr('stroke-width', 1.5)
        .style('filter', 'drop-shadow(0 10px 15px rgba(0,0,0,0.08))');

      /* TEXT CONTENT */
      nodeEnter.each(function (d) {
        const fo = d3
          .select(this)
          .append('foreignObject')
          .attr('x', PADDING_X)
          .attr('y', -d.cardHeight / 2 + PADDING_Y)
          .attr('width', d.cardWidth - PADDING_X * 2)
          .attr('height', d.cardHeight - PADDING_Y * 2);

        const div = fo
          .append('xhtml:div')
          .style('display', 'flex')
          .style('flex-direction', 'column')
          .style('justify-content', 'center')
          .style('height', '100%')
          .style('font-size', `${FONT_SIZE}px`)
          .style('line-height', `${LINE_HEIGHT}`)
          .style('color', '#0f172a') // Original dark slate text
          .style('font-family', 'system-ui, sans-serif')
          .style('word-wrap', 'break-word');

        d.lines.forEach((line) => div.append('div').text(line));
      });

      /* EXPAND/COLLAPSE CONNECTOR DOT */
      nodeEnter
        .filter((d) => d.children || d._children)
        .append('circle')
        .attr('class', 'connector-dot')
        .attr('cx', (d) => d.cardWidth)
        .attr('cy', 0)
        .attr('r', 6)
        .attr('fill', '#ffffff')
        .attr('stroke', '#6366f1')
        .attr('stroke-width', 2);

      /* --- UPDATES --- */
      const nodeUpdate = nodeEnter.merge(node);

      nodeUpdate
        .transition()
        .duration(400)
        .attr('transform', (d) => `translate(${d.y},${d.x})`);

      // Update card dimensions
      nodeUpdate
        .select('rect')
        .attr('width', (d) => d.cardWidth)
        .attr('height', (d) => d.cardHeight)
        .attr('y', (d) => -d.cardHeight / 2);

      // Change dot appearance based on collapsed state
      nodeUpdate
        .select('.connector-dot')
        .transition()
        .duration(300)
        .attr('fill', (d) => (d._children ? '#6366f1' : '#ffffff'));

      /* --- EXITS --- */
      node
        .exit()
        .transition()
        .duration(400)
        .attr('transform', () => `translate(${source.y},${source.x})`)
        .style('opacity', 0)
        .remove();

      nodes.forEach((d) => {
        d.x0 = d.x;
        d.y0 = d.y;
      });
    }

    // Corrected to perfectly connect right edge of Source to left edge of Target
    function diagonal(s, d) {
      const startX = s.y + (s.cardWidth || 0); // Start exact right edge of source box
      const startY = s.x;
      const endX = d.y;                          // End exact left edge of target box
      const endY = d.x;
      const midX = (startX + endX) / 2;

      return `M ${startX} ${startY} 
              C ${midX} ${startY}, 
                ${midX} ${endY}, 
                ${endX} ${endY}`;
    }

    update(root);
  }, [data]);

  return <svg ref={svgRef} className="w-full h-full" style={{ outline: 'none' }} />;
}