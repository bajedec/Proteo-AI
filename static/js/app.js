/**
 * PROTEO AI - Precision Dark Studio (CAD & Sketch Workstation)
 * Client-Side Controller (Frontend)
 * Autor: Saul Adain Huillca Rodriguez (Desarrollador Frontend)
 */

document.addEventListener('DOMContentLoaded', () => {
  // Upload & Inspector Elements
  const dropzone = document.getElementById('dropzone');
  const fileInput = document.getElementById('fileInput');
  const loadSampleBtn = document.getElementById('loadSampleBtn');
  const fileNameLabel = document.getElementById('fileNameLabel');
  const fileSpecsLabel = document.getElementById('fileSpecsLabel');
  const activeProjectLabel = document.getElementById('activeProjectLabel');
  const runAiBtn = document.getElementById('runAiBtn');
  const runBtnText = document.getElementById('runBtnText');

  // Sliders & Engine Controls
  const lineWeightInput = document.getElementById('lineWeightInput');
  const lineWeightVal = document.getElementById('lineWeightVal');
  const rdpInput = document.getElementById('rdpInput');
  const rdpVal = document.getElementById('rdpVal');
  const toggleBg = document.getElementById('toggleBg');
  const togglePin = document.getElementById('togglePin');
  const presetBtns = document.querySelectorAll('.style-preset-btn');

  // Viewport & Mode Elements
  const viewBtns = document.querySelectorAll('.view-mode-btn');
  const viewportCanvas = document.getElementById('viewportCanvas');
  const canvasTransformLayer = document.getElementById('canvasTransformLayer');
  const cadGridOverlay = document.getElementById('cadGridOverlay');
  const processingOverlay = document.getElementById('processingOverlay');
  const viewportHintText = document.getElementById('viewportHintText');

  // Compare Mode Elements
  const compareModeView = document.getElementById('compareModeView');
  const compareBeforeImg = document.getElementById('compareBeforeImg');
  const compareAfterImg = document.getElementById('compareAfterImg');
  const compareBeforeClip = document.getElementById('compareBeforeClip');
  const compareDivider = document.getElementById('compareDivider');

  // Side-by-Side / Single Mode Elements
  const splitGridView = document.getElementById('splitGridView');
  const leftCanvasPanel = document.getElementById('leftCanvasPanel');
  const previewInput = document.getElementById('previewInput');
  const previewOutput = document.getElementById('previewOutput');
  const sketchTargets = document.querySelectorAll('.sketch-target');

  // Zoom & Canvas Utility Buttons
  const zoomOutBtn = document.getElementById('zoomOutBtn');
  const zoomInBtn = document.getElementById('zoomInBtn');
  const zoomResetPill = document.getElementById('zoomResetPill');
  const zoomFitBtn = document.getElementById('zoomFitBtn');
  const toggleGridBtn = document.getElementById('toggleGridBtn');
  const toggleInvertBtn = document.getElementById('toggleInvertBtn');
  const togglePanBtn = document.getElementById('togglePanBtn');
  const footerZoomStatus = document.getElementById('footerZoomStatus');

  // Telemetry HUD & Export Buttons
  const statLatency = document.getElementById('statLatency');
  const statPolylines = document.getElementById('statPolylines');
  const statStatus = document.getElementById('statStatus');
  const downloadDxf = document.getElementById('downloadDxf');
  const downloadSvg = document.getElementById('downloadSvg');
  const downloadPng = document.getElementById('downloadPng');
  const toastContainer = document.getElementById('toastContainer');

  // Application State
  let currentFile = null;
  let activePreset = 'blueprint';
  let isBgIsolated = true;
  let activeViewMode = 'compare';
  let downloadUrls = { dxf: null, svg: null, png: null };

  // Interactive Canvas State (Comparator + Zoom/Pan)
  let splitPercent = 50;
  let isDraggingSplit = false;
  let zoomLevel = 1.0;
  let panX = 0;
  let panY = 0;
  let isPanMode = false;
  let isSpacePressed = false;
  let isPanning = false;
  let panStartX = 0;
  let panStartY = 0;
  let isGridVisible = true;
  let isSketchInverted = false;

  const MIN_ZOOM = 0.25;
  const MAX_ZOOM = 4.0;
  const ZOOM_STEP = 0.25;

  // -------------------------------------------------------------------------
  // 0. Toast Notification System (Zero native alert() popups)
  // -------------------------------------------------------------------------
  function showToast(message, type = 'info') {
    if (!toastContainer) return;
    const accents = {
      success: 'border-accent-emerald/50 text-accent-emerald',
      error: 'border-red-400/50 text-red-400',
      warning: 'border-accent-amber/50 text-accent-amber',
      info: 'border-accent-cyan/50 text-accent-cyan',
    };
    const dotColors = {
      success: 'bg-accent-emerald',
      error: 'bg-red-400',
      warning: 'bg-accent-amber',
      info: 'bg-accent-cyan',
    };

    const toast = document.createElement('div');
    toast.className = `pointer-events-auto flex items-center gap-2.5 px-3.5 py-2.5 rounded-lg bg-studio-surface/95 backdrop-blur border ${accents[type] || accents.info} shadow-[0_12px_28px_rgba(0,0,0,0.6)] text-xs transition-all duration-200 opacity-0 translate-y-1`;
    toast.innerHTML = `
      <span class="w-2 h-2 rounded-full flex-shrink-0 ${dotColors[type] || dotColors.info}"></span>
      <span class="text-ink-primary font-medium leading-snug">${message}</span>
    `;
    toastContainer.appendChild(toast);

    requestAnimationFrame(() => {
      toast.classList.remove('opacity-0', 'translate-y-1');
    });

    setTimeout(() => {
      toast.classList.add('opacity-0', 'translate-y-1');
      setTimeout(() => toast.remove(), 220);
    }, 3400);
  }

  // -------------------------------------------------------------------------
  // 1. Custom Slider Track Fill & Value Readouts
  // -------------------------------------------------------------------------
  function updateSliderTrack(input) {
    const min = parseFloat(input.min);
    const max = parseFloat(input.max);
    const val = parseFloat(input.value);
    const pct = ((val - min) / (max - min)) * 100;
    input.style.setProperty('--slider-pct', `${pct.toFixed(1)}%`);
  }

  if (lineWeightInput) {
    updateSliderTrack(lineWeightInput);
    lineWeightInput.addEventListener('input', (e) => {
      updateSliderTrack(e.target);
      lineWeightVal.textContent = `${parseFloat(e.target.value).toFixed(2)} pt`;
    });
  }

  if (rdpInput) {
    updateSliderTrack(rdpInput);
    rdpInput.addEventListener('input', (e) => {
      updateSliderTrack(e.target);
      rdpVal.textContent = `ε = ${parseFloat(e.target.value).toFixed(2)}`;
    });
  }

  // -------------------------------------------------------------------------
  // 2. Topology Preset Selection
  // -------------------------------------------------------------------------
  presetBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      presetBtns.forEach((b) => {
        b.classList.remove('bg-accent-cyan-soft', 'border-accent-cyan/60', 'text-accent-cyan', 'font-semibold');
        b.classList.add('bg-studio-elevated', 'border-line-subtle', 'text-ink-secondary', 'font-medium');
      });
      btn.classList.add('bg-accent-cyan-soft', 'border-accent-cyan/60', 'text-accent-cyan', 'font-semibold');
      btn.classList.remove('bg-studio-elevated', 'border-line-subtle', 'text-ink-secondary', 'font-medium');
      activePreset = btn.getAttribute('data-preset');
    });
  });

  // -------------------------------------------------------------------------
  // 3. Toggle Subject Isolation
  // -------------------------------------------------------------------------
  if (toggleBg) {
    toggleBg.addEventListener('click', () => {
      isBgIsolated = !isBgIsolated;
      toggleBg.setAttribute('aria-checked', String(isBgIsolated));
      if (isBgIsolated) {
        toggleBg.classList.replace('bg-studio-hover', 'bg-accent-cyan');
        togglePin.classList.replace('translate-x-0', 'translate-x-4');
        togglePin.classList.replace('bg-ink-secondary', 'bg-accent-cyan-fg');
      } else {
        toggleBg.classList.replace('bg-accent-cyan', 'bg-studio-hover');
        togglePin.classList.replace('translate-x-4', 'translate-x-0');
        togglePin.classList.replace('bg-accent-cyan-fg', 'bg-ink-secondary');
      }
    });
  }

  // -------------------------------------------------------------------------
  // 4. Interactive Before/After Split-Curtain Comparator
  // -------------------------------------------------------------------------
  function setSplitPosition(percent) {
    splitPercent = Math.max(2, Math.min(98, percent));
    if (compareBeforeClip) {
      compareBeforeClip.style.clipPath = `inset(0 ${100 - splitPercent}% 0 0)`;
    }
    if (compareDivider) {
      compareDivider.style.left = `${splitPercent}%`;
      compareDivider.setAttribute('aria-valuenow', String(Math.round(splitPercent)));
    }
    updateHintText();
  }

  function updateSplitFromClientX(clientX) {
    if (!compareModeView) return;
    const rect = compareModeView.getBoundingClientRect();
    if (rect.width <= 0) return;
    const pct = ((clientX - rect.left) / rect.width) * 100;
    setSplitPosition(pct);
  }

  if (compareDivider && compareModeView) {
    compareDivider.addEventListener('pointerdown', (e) => {
      e.stopPropagation();
      isDraggingSplit = true;
      compareDivider.setPointerCapture(e.pointerId);
    });

    compareDivider.addEventListener('pointermove', (e) => {
      if (!isDraggingSplit) return;
      e.stopPropagation();
      updateSplitFromClientX(e.clientX);
    });

    const endSplitDrag = (e) => {
      if (!isDraggingSplit) return;
      isDraggingSplit = false;
      if (compareDivider.hasPointerCapture(e.pointerId)) {
        compareDivider.releasePointerCapture(e.pointerId);
      }
    };
    compareDivider.addEventListener('pointerup', endSplitDrag);
    compareDivider.addEventListener('pointercancel', endSplitDrag);

    // Click anywhere on the stage (when not panning) to jump split curtain
    compareModeView.addEventListener('click', (e) => {
      if (isPanMode || isSpacePressed || isPanning) return;
      if (e.target.closest('#compareDivider')) return;
      updateSplitFromClientX(e.clientX);
    });

    // Keyboard accessibility on split handle
    compareDivider.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowLeft') {
        e.preventDefault();
        setSplitPosition(splitPercent - 3);
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        setSplitPosition(splitPercent + 3);
      }
    });
  }

  // -------------------------------------------------------------------------
  // 5. Zoom & Pan Engine (Wheel, Buttons, Drag, Keyboard)
  // -------------------------------------------------------------------------
  function applyCanvasTransform() {
    if (canvasTransformLayer) {
      canvasTransformLayer.style.transform = `translate(${panX}px, ${panY}px) scale(${zoomLevel})`;
    }
    const pctText = `${Math.round(zoomLevel * 100)}%`;
    if (zoomResetPill) zoomResetPill.textContent = pctText;
    if (footerZoomStatus) footerZoomStatus.textContent = `ZOOM: ${pctText}`;
    updateViewportCursor();
    updateHintText();
  }

  function setZoom(nextZoom) {
    zoomLevel = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, Math.round(nextZoom * 100) / 100));
    if (zoomLevel <= 1.0 && !isPanMode) {
      panX = 0;
      panY = 0;
    }
    applyCanvasTransform();
  }

  function resetView() {
    zoomLevel = 1.0;
    panX = 0;
    panY = 0;
    applyCanvasTransform();
  }

  function updateViewportCursor() {
    if (!viewportCanvas) return;
    if (isPanning) {
      viewportCanvas.style.cursor = 'grabbing';
    } else if (isPanMode || isSpacePressed || zoomLevel > 1.0) {
      viewportCanvas.style.cursor = 'grab';
    } else {
      viewportCanvas.style.cursor = 'default';
    }
  }

  function updateHintText() {
    if (!viewportHintText) return;
    if (activeViewMode === 'compare') {
      viewportHintText.textContent = `Rueda: Zoom · Arrastrar: Pan · Divisor: ${Math.round(splitPercent)}%`;
    } else {
      viewportHintText.textContent = `Rueda: Zoom (${Math.round(zoomLevel * 100)}%) · Arrastrar: Pan · Doble clic: Ajustar`;
    }
  }

  if (zoomInBtn) zoomInBtn.addEventListener('click', () => setZoom(zoomLevel + ZOOM_STEP));
  if (zoomOutBtn) zoomOutBtn.addEventListener('click', () => setZoom(zoomLevel - ZOOM_STEP));
  if (zoomResetPill) zoomResetPill.addEventListener('click', resetView);
  if (zoomFitBtn) zoomFitBtn.addEventListener('click', resetView);

  if (viewportCanvas) {
    // Wheel Zoom
    viewportCanvas.addEventListener('wheel', (e) => {
      e.preventDefault();
      const delta = e.deltaY < 0 ? 0.15 : -0.15;
      setZoom(zoomLevel + delta);
    }, { passive: false });

    // Double-click to reset zoom/pan
    viewportCanvas.addEventListener('dblclick', (e) => {
      if (e.target.closest('#compareDivider')) return;
      resetView();
    });

    // Pointer Drag to Pan
    viewportCanvas.addEventListener('pointerdown', (e) => {
      if (e.target.closest('#compareDivider')) return;
      const canPan = isPanMode || isSpacePressed || e.button === 1 || zoomLevel > 1.0;
      if (!canPan) return;

      isPanning = true;
      panStartX = e.clientX - panX;
      panStartY = e.clientY - panY;
      viewportCanvas.setPointerCapture(e.pointerId);
      updateViewportCursor();
    });

    viewportCanvas.addEventListener('pointermove', (e) => {
      if (!isPanning) return;
      panX = e.clientX - panStartX;
      panY = e.clientY - panStartY;
      applyCanvasTransform();
    });

    const endPan = (e) => {
      if (!isPanning) return;
      isPanning = false;
      if (viewportCanvas.hasPointerCapture(e.pointerId)) {
        viewportCanvas.releasePointerCapture(e.pointerId);
      }
      updateViewportCursor();
    };
    viewportCanvas.addEventListener('pointerup', endPan);
    viewportCanvas.addEventListener('pointercancel', endPan);
  }

  // -------------------------------------------------------------------------
  // 6. Canvas Utility Toggles (Grid, Invert Sketch, Pan Mode)
  // -------------------------------------------------------------------------
  function setToggleStyle(btn, active) {
    btn.setAttribute('aria-pressed', String(active));
    if (active) {
      btn.classList.add('bg-accent-cyan-soft', 'border-accent-cyan/40', 'text-accent-cyan');
      btn.classList.remove('border-transparent', 'text-ink-secondary');
    } else {
      btn.classList.remove('bg-accent-cyan-soft', 'border-accent-cyan/40', 'text-accent-cyan');
      btn.classList.add('border-transparent', 'text-ink-secondary');
    }
  }

  if (toggleGridBtn && cadGridOverlay) {
    toggleGridBtn.addEventListener('click', () => {
      isGridVisible = !isGridVisible;
      cadGridOverlay.classList.toggle('opacity-0', !isGridVisible);
      setToggleStyle(toggleGridBtn, isGridVisible);
    });
  }

  if (toggleInvertBtn) {
    toggleInvertBtn.addEventListener('click', () => {
      isSketchInverted = !isSketchInverted;
      sketchTargets.forEach((img) => img.classList.toggle('sketch-inverted', isSketchInverted));
      setToggleStyle(toggleInvertBtn, isSketchInverted);
    });
  }

  if (togglePanBtn) {
    togglePanBtn.addEventListener('click', () => {
      isPanMode = !isPanMode;
      setToggleStyle(togglePanBtn, isPanMode);
      updateViewportCursor();
    });
  }

  // -------------------------------------------------------------------------
  // 7. Viewport Mode Switcher (Compare | Side-by-Side | Single Sketch)
  // -------------------------------------------------------------------------
  viewBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      viewBtns.forEach((b) => {
        b.classList.remove('bg-studio-hover', 'border-line-strong', 'text-ink-primary', 'font-semibold');
        b.classList.add('border-transparent', 'text-ink-secondary', 'font-medium');
      });
      btn.classList.add('bg-studio-hover', 'border-line-strong', 'text-ink-primary', 'font-semibold');
      btn.classList.remove('border-transparent', 'text-ink-secondary', 'font-medium');

      activeViewMode = btn.getAttribute('data-mode');
      if (activeViewMode === 'compare') {
        compareModeView.classList.remove('hidden');
        splitGridView.classList.add('hidden');
      } else if (activeViewMode === 'side') {
        compareModeView.classList.add('hidden');
        splitGridView.classList.remove('hidden');
        splitGridView.classList.add('md:grid-cols-2');
        leftCanvasPanel.classList.remove('hidden');
      } else {
        compareModeView.classList.add('hidden');
        splitGridView.classList.remove('hidden');
        splitGridView.classList.remove('md:grid-cols-2');
        leftCanvasPanel.classList.add('hidden');
      }
      resetView();
    });
  });

  // -------------------------------------------------------------------------
  // 8. File Selection, Drag-and-Drop & Sample Loader
  // -------------------------------------------------------------------------
  function updateInputImages(srcUrl) {
    if (previewInput) previewInput.src = srcUrl;
    if (compareBeforeImg) compareBeforeImg.src = srcUrl;
  }

  function updateOutputImages(srcUrl) {
    if (previewOutput) previewOutput.src = srcUrl;
    if (compareAfterImg) compareAfterImg.src = srcUrl;
  }

  function setActiveProjectName(filename) {
    if (!activeProjectLabel) return;
    const base = filename.replace(/\.[^/.]+$/, '').replace(/[^a-zA-Z0-9_-]/g, '_').toUpperCase();
    activeProjectLabel.textContent = `${base || 'PROTEO_PROYECTO'}.DWG`;
  }

  function handleFileSelected(file) {
    const allowed = ['.png', '.jpg', '.jpeg'];
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    if (!allowed.includes(ext)) {
      showToast('Formato no válido. Usa archivos .PNG, .JPG o .JPEG.', 'error');
      return;
    }

    currentFile = file;
    fileNameLabel.textContent = file.name;
    const sizeMb = (file.size / (1024 * 1024)).toFixed(2);
    fileSpecsLabel.textContent = `${sizeMb} MB · Formato ${ext.toUpperCase()}`;
    setActiveProjectName(file.name);

    const reader = new FileReader();
    reader.onload = (event) => {
      updateInputImages(event.target.result);
    };
    reader.readAsDataURL(file);

    statStatus.textContent = 'FOTO CARGADA';
    statStatus.className = 'text-accent-cyan font-bold uppercase';
    showToast(`Imagen "${file.name}" lista para vectorizar.`, 'info');
  }

  if (dropzone && fileInput) {
    dropzone.addEventListener('click', (e) => {
      if (e.target.closest('#loadSampleBtn')) return;
      fileInput.click();
    });

    ['dragenter', 'dragover'].forEach((eventName) => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        dropzone.classList.add('border-accent-cyan', 'bg-studio-elevated');
      });
    });

    ['dragleave', 'drop'].forEach((eventName) => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        dropzone.classList.remove('border-accent-cyan', 'bg-studio-elevated');
      });
    });

    dropzone.addEventListener('drop', (e) => {
      const files = e.dataTransfer.files;
      if (files.length > 0) handleFileSelected(files[0]);
    });

    fileInput.addEventListener('change', (e) => {
      if (e.target.files.length > 0) handleFileSelected(e.target.files[0]);
    });
  }

  if (loadSampleBtn) {
    loadSampleBtn.addEventListener('click', async (e) => {
      e.stopPropagation();
      try {
        const res = await fetch('/static/img/sample_input.jpg');
        const blob = await res.blob();
        const sampleFile = new File([blob], 'proteo_auto_estudio.jpg', { type: 'image/jpeg' });
        handleFileSelected(sampleFile);
      } catch (err) {
        console.error(err);
        showToast('No se pudo cargar la imagen de ejemplo.', 'error');
      }
    });
  }

  // -------------------------------------------------------------------------
  // 9. Run AI Processing Request
  // -------------------------------------------------------------------------
  async function executeAiProcessing() {
    if (!currentFile) {
      showToast('Selecciona una imagen o haz clic en "Usar ejemplo" primero.', 'warning');
      return;
    }

    runAiBtn.disabled = true;
    runBtnText.textContent = 'Procesando en CPU...';
    statStatus.textContent = 'PROCESANDO';
    statStatus.className = 'text-accent-amber font-bold uppercase';
    if (processingOverlay) processingOverlay.classList.remove('hidden');

    const formData = new FormData();
    formData.append('file', currentFile);
    formData.append('preset', activePreset);
    formData.append('line_weight', lineWeightInput.value);
    formData.append('rdp_tolerance', rdpInput.value);
    formData.append('isolate_bg', isBgIsolated);

    try {
      const response = await fetch('/api/process', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Error al procesar la imagen.');
      }

      const result = await response.json();

      updateOutputImages(result.sketch_url);
      statLatency.textContent = `${result.latency}s LATENCIA`;
      statPolylines.textContent = `${Number(result.polylines).toLocaleString('es-PE')} POLILÍNEAS CAD`;
      statStatus.textContent = 'COMPLETADO';
      statStatus.className = 'text-accent-emerald font-bold uppercase';

      downloadUrls.dxf = result.dxf_url;
      downloadUrls.svg = result.svg_url;
      downloadUrls.png = result.png_url;

      document.querySelectorAll('.export-btn').forEach((btn) => {
        btn.classList.add('border-accent-cyan/50');
      });

      showToast(`Boceto CAD generado (${result.polylines} polilíneas en ${result.latency}s).`, 'success');
    } catch (err) {
      console.error(err);
      statStatus.textContent = 'ERROR';
      statStatus.className = 'text-red-400 font-bold uppercase';
      showToast(err.message || 'Error al procesar la imagen.', 'error');
    } finally {
      runAiBtn.disabled = false;
      runBtnText.textContent = 'Generar Boceto Técnico';
      if (processingOverlay) processingOverlay.classList.add('hidden');
    }
  }

  if (runAiBtn) {
    runAiBtn.addEventListener('click', executeAiProcessing);
  }

  // -------------------------------------------------------------------------
  // 10. Download Handlers & Keyboard Shortcuts
  // -------------------------------------------------------------------------
  function handleDownload(formatKey, label) {
    if (downloadUrls[formatKey]) {
      window.location.href = downloadUrls[formatKey];
      showToast(`Descargando archivo ${label}...`, 'info');
    } else {
      showToast(`Primero genera el boceto técnico para descargar ${label}.`, 'warning');
    }
  }

  if (downloadDxf) downloadDxf.addEventListener('click', () => handleDownload('dxf', '.DXF'));
  if (downloadSvg) downloadSvg.addEventListener('click', () => handleDownload('svg', '.SVG'));
  if (downloadPng) downloadPng.addEventListener('click', () => handleDownload('png', '.PNG'));

  // Keyboard shortcuts: Ctrl+Enter to Run AI, Space to temporary Pan, 0 to reset view
  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      if (!runAiBtn.disabled) executeAiProcessing();
    } else if (e.code === 'Space' && document.activeElement.tagName !== 'BUTTON' && document.activeElement.tagName !== 'INPUT') {
      isSpacePressed = true;
      updateViewportCursor();
    }
  });

  document.addEventListener('keyup', (e) => {
    if (e.code === 'Space') {
      isSpacePressed = false;
      updateViewportCursor();
    }
  });
});
