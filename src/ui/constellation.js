/**
 * Interactive HTML5 Canvas Leitmotif Constellation (Astrolabe Edition).
 * Supports 140+ Ring Cycle leitmotifs arranged across two concentric rings:
 * - Inner ring: Core Deryck Cooke motifs
 * - Outer ring: Full Ring Cycle leitmotif archive grouped by thematic family
 * Labels appear cleanly for active & hovered motifs to keep the stage serene and legible.
 */

const DEFAULT_FAMILY_ORDER = ['nature', 'forest', 'gods', 'heroic', 'doom'];

const DEFAULT_FAMILY_COLORS = {
  nature: '#5b8c8e',
  forest: '#789c68',
  gods: '#d4a84f',
  heroic: '#c86d44',
  doom: '#a84239',
};

export class ConstellationView {
  constructor(canvas, motives, { onSummon, onHover, getNextMotifs, onToggleSelect, families } = {}) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.onSummon = onSummon || (() => {});
    this.onHover = onHover || (() => {});
    this.getNextMotifs = getNextMotifs || (() => []);
    this.onToggleSelect = onToggleSelect || (() => {});

    this.familyOrder = [...DEFAULT_FAMILY_ORDER];
    this.familyColors = { ...DEFAULT_FAMILY_COLORS };
    this.motives = [];
    this.innerMotives = [];
    this.outerMotives = [];

    this.nodes = [];
    this.nodeById = new Map();
    this.activeSlots = [];
    this.activeKeyName = 'E♭ major';
    this.isPlaying = false;
    this.dynamicLevel = 0.6;
    this.selectedFamilies = new Set();
    this.selectedMotifIds = new Set();

    // Transient visual effects
    this.pulses = [];
    this.threads = [];
    this.hoveredId = null;

    this.width = 0;
    this.height = 0;
    this.cx = 0;
    this.cy = 0;
    this.outerRadius = 210;
    this.innerRadius = 148;

    this.setMotives(motives, families, { skipResize: true });

    this.bindEvents();
    this.resize();
    this.rafId = requestAnimationFrame((t) => this.render(t));
  }

  setMotives(motives, families = null, { skipResize = false } = {}) {
    if (Array.isArray(families) && families.length > 0) {
      this.familyOrder = families.map((f) => f.id);
      this.familyColors = Object.fromEntries(families.map((f) => [f.id, f.color || '#c9a252']));
    } else {
      this.familyOrder = [...DEFAULT_FAMILY_ORDER];
      this.familyColors = { ...DEFAULT_FAMILY_COLORS };
    }

    const cmp = (a, b) => sortByFamily(a, b, this.familyOrder);
    this.motives = motives || [];
    this.innerMotives = this.motives.filter((m) => m.ring === 'inner' || m.source === 'cooke').sort(cmp);
    this.outerMotives = this.motives.filter((m) => m.ring !== 'inner' && m.source !== 'cooke').sort(cmp);

    if (this.innerMotives.length === 0) {
      this.innerMotives = [...this.motives].sort(cmp);
      this.outerMotives = [];
    }

    this.pulses = [];
    this.threads = [];
    this.hoveredId = null;
    this.selectedFamilies.clear();
    this.selectedMotifIds.clear();

    if (!skipResize) {
      this.resize();
    }
  }

  bindEvents() {
    window.addEventListener('resize', () => this.resize());
    if (typeof ResizeObserver !== 'undefined' && this.canvas.parentElement) {
      this._resizeObserver = new ResizeObserver(() => this.resize());
      this._resizeObserver.observe(this.canvas.parentElement);
    }

    this.canvas.addEventListener('mousemove', (e) => {
      const rect = this.canvas.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const hit = this.hitTest(x, y);
      const nextId = hit ? hit.motif.id : null;
      if (nextId !== this.hoveredId) {
        this.hoveredId = nextId;
        this.canvas.style.cursor = hit ? 'pointer' : 'default';
      }
      this.onHover(hit ? hit.motif : null, e.clientX, e.clientY);
    });

    this.canvas.addEventListener('mouseleave', () => {
      this.hoveredId = null;
      this.canvas.style.cursor = 'default';
      this.onHover(null, 0, 0);
    });

    this.canvas.addEventListener('click', (e) => {
      const rect = this.canvas.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const hit = this.hitTest(x, y);
      if (hit) {
        if (e.shiftKey) {
          this.onToggleSelect(hit.motif.id);
        } else {
          this.onSummon(hit.motif.id);
        }
      }
    });
  }

  resize() {
    const rect = this.canvas.parentElement.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.width = Math.max(300, rect.width);
    this.height = Math.max(260, rect.height);
    this.canvas.width = Math.floor(this.width * dpr);
    this.canvas.height = Math.floor(this.height * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    this.cx = this.width / 2;
    this.cy = this.height / 2 + 6;
    const minDim = Math.min(this.width, this.height);
    this.outerRadius = Math.max(118, Math.min(minDim * 0.40, 265));
    this.innerRadius = this.outerMotives.length > 0 ? this.outerRadius * 0.68 : this.outerRadius;

    this.layoutNodes();
  }

  layoutNodes() {
    this.nodes = [];
    this.nodeById.clear();

    const placeRing = (list, radius, ringName) => {
      const count = list.length;
      for (let i = 0; i < count; i++) {
        const motif = list[i];
        const angle = -Math.PI / 2 + (i / count) * Math.PI * 2;
        const x = this.cx + Math.cos(angle) * radius;
        const y = this.cy + Math.sin(angle) * radius;
        const node = {
          motif,
          angle,
          radius,
          ring: ringName,
          x,
          y,
          color: this.familyColors[motif.family] || '#c9a252',
        };
        this.nodes.push(node);
        this.nodeById.set(motif.id, node);
      }
    };

    placeRing(this.innerMotives, this.innerRadius, 'inner');
    if (this.outerMotives.length > 0) {
      placeRing(this.outerMotives, this.outerRadius, 'outer');
    }
  }

  hitTest(x, y) {
    let best = null;
    let bestDist = 18;
    for (const node of this.nodes) {
      const d = Math.hypot(x - node.x, y - node.y);
      if (d < bestDist) {
        bestDist = d;
        best = node;
      }
    }
    return best;
  }

  setSelection({ families = [], motifIds = [] } = {}) {
    this.selectedFamilies = new Set(families);
    this.selectedMotifIds = new Set(motifIds);
  }

  hasSelection() {
    return this.selectedFamilies.size > 0 || this.selectedMotifIds.size > 0;
  }

  isNodeSelected(motif) {
    if (!this.hasSelection()) return true;
    if (this.selectedMotifIds.has(motif.id)) return true;
    if (this.selectedFamilies.has(motif.family)) return true;
    return false;
  }

  updateFromEngine(snapshot) {
    this.activeSlots = snapshot.slots;
    this.activeKeyName = snapshot.keyName;
    this.isPlaying = snapshot.isPlaying;
    this.dynamicLevel = snapshot.dynamicLevel;
  }

  triggerNotePulse(motifId, velocity = 0.6) {
    const node = this.nodeById.get(motifId);
    if (!node) return;
    this.pulses.push({
      x: node.x,
      y: node.y,
      radius: 7,
      maxRadius: 24 + velocity * 18,
      alpha: 0.58,
      color: node.color,
    });
    if (this.pulses.length > 56) {
      this.pulses.shift();
    }
  }

  triggerTransition(fromId, toId) {
    if (!this.nodeById.has(fromId) || !this.nodeById.has(toId)) return;
    this.threads.push({
      fromId,
      toId,
      alpha: 0.85,
    });
    if (this.threads.length > 18) {
      this.threads.shift();
    }
  }

  render(nowMs) {
    const ctx = this.ctx;
    ctx.clearRect(0, 0, this.width, this.height);

    const activeByMotif = new Map();
    for (const s of this.activeSlots) {
      activeByMotif.set(s.motifId, s);
    }

    // 1. Ceremonial astrolabe rings
    ctx.save();
    ctx.beginPath();
    ctx.arc(this.cx, this.cy, this.outerRadius, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(201, 162, 82, 0.14)';
    ctx.lineWidth = 1;
    ctx.stroke();

    if (this.outerMotives.length > 0) {
      ctx.beginPath();
      ctx.arc(this.cx, this.cy, this.innerRadius, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(201, 162, 82, 0.12)';
      ctx.lineWidth = 1;
      ctx.stroke();
    }

    ctx.beginPath();
    ctx.arc(this.cx, this.cy, this.innerRadius * 0.56, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(201, 162, 82, 0.06)';
    ctx.lineWidth = 1;
    ctx.stroke();

    // Central tonal emblem when playing
    if (this.isPlaying) {
      const breathe = 1 + Math.sin(nowMs * 0.0014) * 0.04 * this.dynamicLevel;
      const glowR = this.innerRadius * 0.45 * breathe;
      const grad = ctx.createRadialGradient(this.cx, this.cy, 2, this.cx, this.cy, glowR);
      grad.addColorStop(0, `rgba(201, 162, 82, ${0.15 * this.dynamicLevel})`);
      grad.addColorStop(1, 'rgba(201, 162, 82, 0)');
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(this.cx, this.cy, glowR, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = 'rgba(239, 232, 216, 0.86)';
      ctx.font = '500 22px "Cormorant Garamond", Georgia, serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(this.activeKeyName, this.cx, this.cy - 7);

      ctx.fillStyle = 'rgba(168, 159, 142, 0.65)';
      ctx.font = '400 10px "Inter", sans-serif';
      ctx.fillText(`${this.motives.length} LEITMOTIFS`, this.cx, this.cy + 13);
    }
    ctx.restore();

    // 2. Active co-playing harmonic chords (curved golden threads)
    const activeNodes = this.activeSlots
      .filter((s) => !s.fadingOut)
      .map((s) => this.nodeById.get(s.motifId))
      .filter(Boolean);

    for (let i = 0; i < activeNodes.length; i++) {
      for (let j = i + 1; j < activeNodes.length; j++) {
        const a = activeNodes[i];
        const b = activeNodes[j];
        ctx.save();
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.quadraticCurveTo(this.cx, this.cy, b.x, b.y);
        ctx.strokeStyle = 'rgba(226, 190, 112, 0.34)';
        ctx.lineWidth = 1.4;
        ctx.stroke();
        ctx.restore();
      }
    }

    // 3. Fading transition trails
    for (let i = this.threads.length - 1; i >= 0; i--) {
      const tr = this.threads[i];
      const a = this.nodeById.get(tr.fromId);
      const b = this.nodeById.get(tr.toId);
      if (a && b) {
        ctx.save();
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.quadraticCurveTo(this.cx, this.cy, b.x, b.y);
        ctx.strokeStyle = `rgba(226, 190, 112, ${tr.alpha * 0.45})`;
        ctx.lineWidth = 1.4;
        ctx.setLineDash([4, 5]);
        ctx.stroke();
        ctx.restore();
      }
      tr.alpha -= 0.0045;
      if (tr.alpha <= 0.01) {
        this.threads.splice(i, 1);
      }
    }

    // 3b. Gossamer Markov preview threads for hovered motif
    if (this.hoveredId) {
      const src = this.nodeById.get(this.hoveredId);
      const nexts = this.getNextMotifs(this.hoveredId);
      if (src && nexts.length > 0) {
        const maxW = nexts[0].weight || 1;
        for (const item of nexts) {
          const dst = this.nodeById.get(item.id);
          if (!dst || dst.motif.id === src.motif.id) continue;
          const strength = 0.22 + 0.36 * (item.weight / maxW);
          ctx.save();
          ctx.beginPath();
          ctx.moveTo(src.x, src.y);
          ctx.quadraticCurveTo(this.cx, this.cy, dst.x, dst.y);
          ctx.strokeStyle = `rgba(226, 190, 112, ${strength})`;
          ctx.lineWidth = 1.1;
          ctx.setLineDash([2, 4]);
          ctx.stroke();

          ctx.beginPath();
          ctx.arc(dst.x, dst.y, 5.5, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(226, 190, 112, ${strength + 0.15})`;
          ctx.lineWidth = 1.1;
          ctx.setLineDash([]);
          ctx.stroke();
          ctx.restore();
        }
      }
    }

    // 4. Note event ripples
    for (let i = this.pulses.length - 1; i >= 0; i--) {
      const p = this.pulses[i];
      ctx.save();
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
      ctx.strokeStyle = hexToRgba(p.color, p.alpha);
      ctx.lineWidth = 1.3;
      ctx.stroke();
      ctx.restore();

      p.radius += 0.65;
      p.alpha *= 0.94;
      if (p.alpha < 0.02 || p.radius > p.maxRadius) {
        this.pulses.splice(i, 1);
      }
    }

    // 5. Motif nodes (inactive first, then active/hovered on top)
    const highlightedNodes = [];
    for (const node of this.nodes) {
      const slot = activeByMotif.get(node.motif.id);
      const isHovered = this.hoveredId === node.motif.id;
      if (slot || isHovered) {
        highlightedNodes.push({ node, slot, isHovered });
        continue;
      }

      const isDimmed = this.hasSelection() && !this.isNodeSelected(node.motif);
      const isPinnedPool = this.selectedMotifIds.has(node.motif.id);
      const baseR = isPinnedPool ? (node.ring === 'inner' ? 5.2 : 4.0) : (node.ring === 'inner' ? 4.4 : 2.9);

      ctx.save();
      ctx.beginPath();
      ctx.arc(node.x, node.y, baseR, 0, Math.PI * 2);
      ctx.fillStyle = isDimmed ? 'rgba(112, 104, 91, 0.20)' : hexToRgba(node.color, node.ring === 'inner' ? 0.90 : 0.76);
      ctx.fill();
      if (isPinnedPool) {
        ctx.beginPath();
        ctx.arc(node.x, node.y, baseR + 2.4, 0, Math.PI * 2);
        ctx.strokeStyle = 'rgba(226, 190, 112, 0.85)';
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }
      ctx.restore();
    }

    // Draw highlighted (active / hovered) nodes and their crisp labels on top
    for (const { node, slot, isHovered } of highlightedNodes) {
      const baseR = slot ? (slot.fadingOut ? 6.5 : 8.5) : 7.0;

      // Halo
      const haloR = slot ? 22 : 15;
      const grad = ctx.createRadialGradient(node.x, node.y, 2, node.x, node.y, haloR);
      grad.addColorStop(0, hexToRgba(node.color, slot && !slot.fadingOut ? 0.48 : 0.28));
      grad.addColorStop(1, hexToRgba(node.color, 0));
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(node.x, node.y, haloR, 0, Math.PI * 2);
      ctx.fill();

      // Cycle progress arc
      if (slot && !slot.fadingOut) {
        ctx.save();
        ctx.beginPath();
        ctx.arc(
          node.x,
          node.y,
          baseR + 5,
          -Math.PI / 2,
          -Math.PI / 2 + Math.PI * 2 * (slot.progress || 0)
        );
        ctx.strokeStyle = '#e2be70';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.restore();
      }

      // Node core
      ctx.save();
      ctx.beginPath();
      ctx.arc(node.x, node.y, baseR, 0, Math.PI * 2);
      ctx.fillStyle = node.color;
      ctx.fill();
      ctx.strokeStyle = '#efe8d8';
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.restore();

      // Crisp floating label for active nodes (hovered already shows rich tooltip)
      if (slot && !slot.fadingOut && this.width >= 480) {
        const labelR = node.radius + (node.ring === 'outer' ? 20 : 18);
        const cosA = Math.cos(node.angle);
        const sinA = Math.sin(node.angle);
        const lx = this.cx + cosA * labelR;
        const ly = this.cy + sinA * labelR;

        ctx.save();
        ctx.font = '500 12px "Inter", sans-serif';
        ctx.textBaseline = 'middle';
        ctx.textAlign = Math.abs(cosA) < 0.12 ? 'center' : cosA > 0 ? 'left' : 'right';

        // Subtle dark pill backing so label is always crystal clear over nearby dots
        const text = node.motif.name;
        const tw = ctx.measureText(text).width;
        const padX = 6;
        const bx = ctx.textAlign === 'center' ? lx - tw / 2 - padX
          : ctx.textAlign === 'left' ? lx - padX
          : lx - tw - padX;
        ctx.fillStyle = 'rgba(14, 13, 11, 0.84)';
        ctx.beginPath();
        ctx.roundRect(bx, ly - 10, tw + padX * 2, 20, 4);
        ctx.fill();

        ctx.fillStyle = '#efe8d8';
        ctx.fillText(text, lx, ly);
        ctx.restore();
      }
    }

    this.rafId = requestAnimationFrame((t) => this.render(t));
  }
}

function sortByFamily(a, b, familyOrder = DEFAULT_FAMILY_ORDER) {
  const fa = familyOrder.indexOf(a.family);
  const fb = familyOrder.indexOf(b.family);
  const oa = fa === -1 ? 999 : fa;
  const ob = fb === -1 ? 999 : fb;
  if (oa !== ob) return oa - ob;
  return String(a.exNumber).localeCompare(String(b.exNumber), undefined, { numeric: true });
}

function hexToRgba(hex, alpha) {
  const clean = hex.replace('#', '');
  const r = parseInt(clean.slice(0, 2), 16);
  const g = parseInt(clean.slice(2, 4), 16);
  const b = parseInt(clean.slice(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}
