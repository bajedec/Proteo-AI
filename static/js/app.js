/**
 * PROTEO AI — Controlador de interfaz
 * Equipo Baje de C++ · Universidad Continental
 *
 * Conserva el contrato con FastAPI: POST /api/process (multipart),
 * GET /health y GET /api/download/{filename}.
 */

document.addEventListener('DOMContentLoaded', () => {
  const $ = (id) => document.getElementById(id);

  // ---------------------------------------------------------------------------
  // Referencias del DOM
  // ---------------------------------------------------------------------------
  const dropzone = $('dropzone');
  const dropzoneEmpty = $('dropzoneEmpty');
  const dropzonePreview = $('dropzonePreview');
  const uploadPreviewImg = $('uploadPreviewImg');
  const fileInput = $('fileInput');
  const loadSampleBtn = $('loadSampleBtn');
  const emptySampleBtn = $('emptySampleBtn');
  const removeFileBtn = $('removeFileBtn');
  const fileNameLabel = $('fileNameLabel');
  const fileSpecsLabel = $('fileSpecsLabel');
  const fileError = $('fileError');
  const activeProjectLabel = $('activeProjectLabel');

  const statusPill = $('statusPill');
  const statusText = $('statusText');
  const runAiBtn = $('runAiBtn');
  const runBtnText = $('runBtnText');

  const lineWeightInput = $('lineWeightInput');
  const lineWeightVal = $('lineWeightVal');
  const rdpInput = $('rdpInput');
  const rdpVal = $('rdpVal');
  const toggleBg = $('toggleBg');
  const presetBtns = document.querySelectorAll('.style-preset-btn');

  const engineModeBtns = document.querySelectorAll('.engine-mode-btn');
  const engineModeBadge = $('engineModeBadge');
  const planosControlsGroup = $('planosControlsGroup');
  const animeControlsGroup = $('animeControlsGroup');
  const configHint = $('configHint');
  const animeProfileBtns = document.querySelectorAll('.anime-profile-btn');
  const profileHint = $('profileHint');
  const animeSeedInput = $('animeSeedInput');
  const animeStepsInput = $('animeStepsInput');
  const animeStepsVal = $('animeStepsVal');
  const animeGuidanceInput = $('animeGuidanceInput');
  const animeGuidanceVal = $('animeGuidanceVal');
  const animeStrengthInput = $('animeStrengthInput');
  const animeStrengthVal = $('animeStrengthVal');
  const animeControlnetInput = $('animeControlnetInput');
  const animeControlnetVal = $('animeControlnetVal');

  const viewBtns = document.querySelectorAll('.view-mode-btn');
  const viewportCanvas = $('viewportCanvas');
  const viewportEmpty = $('viewportEmpty');
  const canvasTransformLayer = $('canvasTransformLayer');
  const cadGridOverlay = $('cadGridOverlay');
  const processingOverlay = $('processingOverlay');
  const processingText = $('processingText');
  const processingSubtext = $('processingSubtext');
  const viewportHintText = $('viewportHintText');

  const compareModeView = $('compareModeView');
  const compareBeforeImg = $('compareBeforeImg');
  const compareAfterImg = $('compareAfterImg');
  const compareBeforeClip = $('compareBeforeClip');
  const compareDivider = $('compareDivider');
  const outputPlaceholder = $('outputPlaceholder');
  const afterBadgeText = $('afterBadgeText');

  const splitGridView = $('splitGridView');
  const leftCanvasPanel = $('leftCanvasPanel');
  const previewInput = $('previewInput');
  const previewOutput = $('previewOutput');
  const splitOutputPlaceholder = $('splitOutputPlaceholder');
  const splitAfterBadgeText = $('splitAfterBadgeText');
  const singleViewLabel = $('singleViewLabel');
  const sketchTargets = document.querySelectorAll('.sketch-target');

  const zoomOutBtn = $('zoomOutBtn');
  const zoomInBtn = $('zoomInBtn');
  const zoomResetPill = $('zoomResetPill');
  const zoomFitBtn = $('zoomFitBtn');
  const toggleGridBtn = $('toggleGridBtn');
  const toggleInvertBtn = $('toggleInvertBtn');
  const togglePanBtn = $('togglePanBtn');
  const footerZoomStatus = $('footerZoomStatus');

  const statLatency = $('statLatency');
  const statPolylines = $('statPolylines');
  const statStatus = $('statStatus');
  const resultTitle = $('resultTitle');
  const resultName = $('resultName');
  const resultMeta = $('resultMeta');

  const downloadsGrid = $('downloadsGrid');
  const downloadCardDxf = $('downloadCardDxf');
  const downloadCardSvg = $('downloadCardSvg');
  const downloadCardPng = $('downloadCardPng');
  const downloadDxf = $('downloadDxf');
  const downloadSvg = $('downloadSvg');
  const downloadPng = $('downloadPng');
  const exportHint = $('exportHint');
  const exportNote = $('exportNote');
  const pngCardTitle = $('pngCardTitle');
  const pngCardDesc = $('pngCardDesc');

  const techMode = $('techMode');
  const techEngine = $('techEngine');
  const techSpace = $('techSpace');
  const techApi = $('techApi');
  const techAuth = $('techAuth');
  const techVersion = $('techVersion');
  const techStatus = $('techStatus');
  const footerVersion = $('footerVersion');

  const aboutDialog = $('aboutDialog');
  const aboutBtn = $('aboutBtn');
  const aboutBtnFooter = $('aboutBtnFooter');
  const aboutCloseBtn = $('aboutCloseBtn');
  const toastContainer = $('toastContainer');

  // ---------------------------------------------------------------------------
  // Estado
  // ---------------------------------------------------------------------------
  let currentFile = null;
  let currentPreviewUrl = null;
  let activeEngineMode = 'planos';
  let activeAnimeProfile = 'general';
  let activePreset = 'blueprint';
  let isBgIsolated = true;
  let activeViewMode = 'compare';
  let downloadUrls = { dxf: null, svg: null, png: null };
  let isProcessing = false;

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
  const MAX_FILE_BYTES = 10 * 1024 * 1024;
  const ALLOWED_EXTENSIONS = ['png', 'jpg', 'jpeg'];
  const TRANSPARENT_PIXEL = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'/%3E";

  const MODE_COPY = {
    planos: {
      badge: 'Motor local · SegFormer-B0 + OpenCV',
      cta: 'Generar boceto técnico',
      configHint: 'Ajusta el estilo del trazo y la simplificación.',
      processing: 'Vectorizando tu imagen en local…',
      processingSub: 'El procesamiento ocurre en tu equipo y suele tardar unos segundos.',
      title: 'Boceto técnico',
      afterBadge: 'BOCETO',
      exportHint: 'DXF R2010 · SVG · PNG',
    },
    anime: {
      badge: 'Motor remoto · ZeroGPU',
      cta: 'Generar ilustración anime',
      configHint: 'Elige el perfil y, si quieres, ajusta los parámetros.',
      processing: 'Generando tu ilustración en el Space…',
      processingSub: 'La primera generación puede tardar más mientras el Space se prepara.',
      title: 'Ilustración anime',
      afterBadge: 'ILUSTRACIÓN',
      exportHint: 'PNG · ilustración',
    },
  };

  const PROFILE_HINTS = {
    general: 'Ilustración equilibrada para fotos cotidianas.',
    portrait: 'Rostros y retratos con rasgos bien definidos.',
    character: 'Personajes completos, pose y vestuario.',
    background: 'Paisajes, interiores y escenarios.',
  };
  // ---------------------------------------------------------------------------
  // Utilidades de estado y notificaciones
  // ---------------------------------------------------------------------------
  function showToast(message, type = 'info') {
    if (!toastContainer) return;
    const toast = document.createElement('div');
    toast.className = `toast toast--${type}`;
    const dot = document.createElement('span');
    dot.className = 'toast-dot';
    const text = document.createElement('span');
    text.className = 'toast-text';
    text.textContent = message;
    toast.append(dot, text);
    toastContainer.appendChild(toast);

    requestAnimationFrame(() => toast.classList.add('is-visible'));
    setTimeout(() => {
      toast.classList.remove('is-visible');
      setTimeout(() => toast.remove(), 240);
    }, 3600);
  }

  const HEADER_STATUS = {
    active: 'status-pill is-active',
    busy: 'status-pill is-busy',
    error: 'status-pill is-error',
  };

  const RESULT_STATUS = {
    ready: 'badge badge-ready',
    busy: 'badge badge-busy',
    success: 'badge badge-success',
    error: 'badge badge-error',
  };

  function setHeaderStatus(state, text) {
    if (statusPill) statusPill.className = HEADER_STATUS[state] || HEADER_STATUS.active;
    if (statusText) statusText.textContent = text;
  }

  function setResultStatus(state, text) {
    if (!statStatus) return;
    statStatus.className = RESULT_STATUS[state] || RESULT_STATUS.ready;
    statStatus.textContent = text;
  }

  function formatFileSize(bytes) {
    const mb = bytes / (1024 * 1024);
    if (mb >= 1) return `${mb.toFixed(2)} MB`;
    return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  }

  // ---------------------------------------------------------------------------
  // Controles deslizantes: relleno de pista y lectura de valores
  // ---------------------------------------------------------------------------
  function updateSliderTrack(input) {
    if (!input) return;
    const min = parseFloat(input.min);
    const max = parseFloat(input.max);
    const val = parseFloat(input.value);
    const pct = max > min ? ((val - min) / (max - min)) * 100 : 0;
    input.style.setProperty('--pct', `${pct.toFixed(1)}%`);
  }

  function bindRange(input, output, format) {
    if (!input) return;
    updateSliderTrack(input);
    if (!output) return;
    const sync = () => {
      updateSliderTrack(input);
      output.textContent = format(parseFloat(input.value));
    };
    input.addEventListener('input', sync);
    sync();
  }

  bindRange(lineWeightInput, lineWeightVal, (v) => `${v.toFixed(2)} pt`);
  bindRange(rdpInput, rdpVal, (v) => `ε ${v.toFixed(2)}`);
  bindRange(animeStepsInput, animeStepsVal, (v) => String(Math.round(v)));
  bindRange(animeGuidanceInput, animeGuidanceVal, (v) => v.toFixed(1));
  bindRange(animeStrengthInput, animeStrengthVal, (v) => v.toFixed(2));
  bindRange(animeControlnetInput, animeControlnetVal, (v) => v.toFixed(2));

  // ---------------------------------------------------------------------------
  // Modo de trabajo y perfiles
  // ---------------------------------------------------------------------------
  function updateModeControls() {
    const isAnime = activeEngineMode === 'anime';
    const copy = MODE_COPY[activeEngineMode] || MODE_COPY.planos;

    planosControlsGroup?.classList.toggle('is-hidden', isAnime);
    animeControlsGroup?.classList.toggle('is-hidden', !isAnime);

    if (engineModeBadge) engineModeBadge.textContent = copy.badge;
    if (configHint) configHint.textContent = copy.configHint;
    if (runBtnText) runBtnText.textContent = copy.cta;
    if (resultTitle) resultTitle.textContent = copy.title;
    if (singleViewLabel) singleViewLabel.textContent = isAnime ? 'Solo ilustración' : 'Solo boceto';
    if (afterBadgeText) afterBadgeText.textContent = copy.afterBadge;
    if (splitAfterBadgeText) splitAfterBadgeText.textContent = copy.afterBadge;
    if (exportHint) exportHint.textContent = copy.exportHint;
    if (exportNote) exportNote.classList.toggle('is-hidden', !isAnime);

    downloadCardDxf?.classList.toggle('is-hidden', isAnime);
    downloadCardSvg?.classList.toggle('is-hidden', isAnime);
    downloadsGrid?.classList.toggle('is-single', isAnime);

    if (pngCardTitle) pngCardTitle.textContent = isAnime ? 'Ilustración final' : 'Boceto en imagen';
    if (pngCardDesc) {
      pngCardDesc.textContent = isAnime ? 'Imagen PNG en alta calidad' : 'Vista rápida del resultado';
    }
    if (techMode) techMode.textContent = isAnime ? 'Anime (remoto)' : 'Planos 2D';
    if (techEngine) techEngine.textContent = isAnime ? 'Hugging Face ZeroGPU' : 'SegFormer-B0 + OpenCV';

    engineModeBtns.forEach((btn) => {
      const active = btn.dataset.engineMode === activeEngineMode;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-checked', String(active));
    });
  }

  engineModeBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const nextMode = btn.dataset.engineMode || 'planos';
      if (nextMode === activeEngineMode) return;
      activeEngineMode = nextMode;
      updateModeControls();
      clearResult();
      setHeaderStatus('active', 'Activo');
      showToast(
        nextMode === 'anime'
          ? 'Modo Anime activo: la ilustración se genera en un Space remoto.'
          : 'Modo Planos activo: el boceto se procesa en tu equipo.',
        'info'
      );
    });
  });

  animeProfileBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeAnimeProfile = btn.dataset.animeProfile || 'general';
      animeProfileBtns.forEach((b) => {
        const active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-pressed', String(active));
      });
      if (profileHint) profileHint.textContent = PROFILE_HINTS[activeAnimeProfile] || PROFILE_HINTS.general;
    });
  });

  presetBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      activePreset = btn.dataset.preset || 'blueprint';
      presetBtns.forEach((b) => {
        const active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-pressed', String(active));
      });
    });
  });

  // ---------------------------------------------------------------------------
  // Aislar sujeto
  // ---------------------------------------------------------------------------
  if (toggleBg) {
    toggleBg.addEventListener('click', () => {
      isBgIsolated = !isBgIsolated;
      toggleBg.setAttribute('aria-checked', String(isBgIsolated));
    });
  }

  // ---------------------------------------------------------------------------
  // Comparador antes / después
  // ---------------------------------------------------------------------------
  function updateHintText() {
    if (!viewportHintText) return;
    if (activeViewMode === 'compare') {
      viewportHintText.textContent =
        `Divisor: ${Math.round(splitPercent)}% · Rueda: zoom · Arrastrar: mover`;
    } else {
      viewportHintText.textContent =
        `Zoom ${Math.round(zoomLevel * 100)}% · Rueda: zoom · Arrastrar: mover`;
    }
  }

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
    setSplitPosition(((clientX - rect.left) / rect.width) * 100);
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

    compareModeView.addEventListener('click', (e) => {
      if (isPanMode || isSpacePressed || isPanning) return;
      if (e.target.closest('#compareDivider')) return;
      updateSplitFromClientX(e.clientX);
    });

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

  // ---------------------------------------------------------------------------
  // Zoom y desplazamiento del lienzo
  // ---------------------------------------------------------------------------
  function applyCanvasTransform() {
    if (canvasTransformLayer) {
      canvasTransformLayer.style.transform = `translate(${panX}px, ${panY}px) scale(${zoomLevel})`;
    }
    const pctText = `${Math.round(zoomLevel * 100)}%`;
    if (zoomResetPill) zoomResetPill.textContent = pctText;
    if (footerZoomStatus) footerZoomStatus.textContent = pctText;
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

  zoomInBtn?.addEventListener('click', () => setZoom(zoomLevel + ZOOM_STEP));
  zoomOutBtn?.addEventListener('click', () => setZoom(zoomLevel - ZOOM_STEP));
  zoomResetPill?.addEventListener('click', resetView);
  zoomFitBtn?.addEventListener('click', resetView);

  if (viewportCanvas) {
    viewportCanvas.addEventListener('wheel', (e) => {
      e.preventDefault();
      setZoom(zoomLevel + (e.deltaY < 0 ? 0.15 : -0.15));
    }, { passive: false });

    viewportCanvas.addEventListener('dblclick', (e) => {
      if (e.target.closest('#compareDivider')) return;
      resetView();
    });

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

  // ---------------------------------------------------------------------------
  // Alternancias del lienzo: grilla, inversión y modo mover
  // ---------------------------------------------------------------------------
  function setToggleActive(btn, active) {
    if (!btn) return;
    btn.classList.toggle('is-active', active);
    btn.setAttribute('aria-pressed', String(active));
  }

  if (toggleGridBtn && cadGridOverlay) {
    toggleGridBtn.addEventListener('click', () => {
      isGridVisible = !isGridVisible;
      cadGridOverlay.style.opacity = isGridVisible ? '1' : '0';
      setToggleActive(toggleGridBtn, isGridVisible);
    });
  }

  if (toggleInvertBtn) {
    toggleInvertBtn.addEventListener('click', () => {
      isSketchInverted = !isSketchInverted;
      sketchTargets.forEach((img) => img.classList.toggle('sketch-inverted', isSketchInverted));
      setToggleActive(toggleInvertBtn, isSketchInverted);
    });
  }

  if (togglePanBtn) {
    togglePanBtn.addEventListener('click', () => {
      isPanMode = !isPanMode;
      setToggleActive(togglePanBtn, isPanMode);
      updateViewportCursor();
    });
  }

  // ---------------------------------------------------------------------------
  // Selector de vista: comparar, lado a lado o resultado único
  // ---------------------------------------------------------------------------
  viewBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeViewMode = btn.dataset.mode || 'compare';
      viewBtns.forEach((b) => {
        const active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-selected', String(active));
      });

      if (activeViewMode === 'compare') {
        compareModeView?.classList.remove('is-hidden');
        splitGridView?.classList.add('is-hidden');
      } else {
        compareModeView?.classList.add('is-hidden');
        splitGridView?.classList.remove('is-hidden');
        const isSingle = activeViewMode === 'single';
        splitGridView?.classList.toggle('is-single', isSingle);
        leftCanvasPanel?.classList.toggle('is-hidden', isSingle);
      }
      resetView();
    });
  });

  // ---------------------------------------------------------------------------
  // Imágenes de entrada y salida
  // ---------------------------------------------------------------------------
  function updateInputImages(srcUrl) {
    if (previewInput) previewInput.src = srcUrl;
    if (compareBeforeImg) compareBeforeImg.src = srcUrl;
  }

  function updateOutputImages(srcUrl) {
    if (previewOutput) previewOutput.src = srcUrl;
    if (compareAfterImg) compareAfterImg.src = srcUrl;
  }

  function syncViewportVisibility() {
    const hasFile = Boolean(currentFile);
    viewportEmpty?.classList.toggle('is-hidden', hasFile);
    canvasTransformLayer?.classList.toggle('is-hidden', !hasFile);
  }

  function setTechStatus(text) {
    if (techStatus) techStatus.textContent = text;
  }

  function setFileError(message) {
    if (!fileError) return;
    fileError.textContent = message;
    fileError.classList.remove('is-hidden');
    dropzone?.classList.add('is-invalid');
  }

  function clearFileError() {
    if (fileError) {
      fileError.textContent = '';
      fileError.classList.add('is-hidden');
    }
    dropzone?.classList.remove('is-invalid');
  }

  function setActiveProjectName(filename) {
    if (activeProjectLabel) activeProjectLabel.textContent = filename || 'Sin archivo';
  }

  // ---------------------------------------------------------------------------
  // Limpieza de resultados y descargas
  // ---------------------------------------------------------------------------
  function clearResult() {
    downloadUrls = { dxf: null, svg: null, png: null };

    [
      [downloadDxf, downloadCardDxf],
      [downloadSvg, downloadCardSvg],
      [downloadPng, downloadCardPng],
    ].forEach(([button, card]) => {
      if (button) button.disabled = true;
      card?.classList.add('is-disabled');
    });

    if (compareAfterImg) {
      compareAfterImg.src = TRANSPARENT_PIXEL;
      compareAfterImg.classList.add('is-hidden');
    }
    if (previewOutput) {
      previewOutput.src = TRANSPARENT_PIXEL;
      previewOutput.classList.add('is-hidden');
    }
    outputPlaceholder?.classList.remove('is-hidden');
    splitOutputPlaceholder?.classList.remove('is-hidden');

    if (statLatency) statLatency.textContent = '— s';
    if (statPolylines) {
      statPolylines.textContent = '—';
      statPolylines.removeAttribute('title');
    }
    if (resultTitle) resultTitle.textContent = MODE_COPY[activeEngineMode].title;
    if (resultName) resultName.textContent = currentFile ? currentFile.name : 'Sin resultado todavía';
    if (resultMeta) {
      resultMeta.textContent = currentFile
        ? `${formatFileSize(currentFile.size)} · Lista para procesar`
        : 'Sube una imagen para comenzar.';
    }

    setResultStatus('ready', currentFile ? 'Imagen lista' : 'Listo');
    setTechStatus('En espera');
    if (!currentFile) setHeaderStatus('active', 'Activo');
  }

  // ---------------------------------------------------------------------------
  // Selección, validación y vista previa de archivos
  // ---------------------------------------------------------------------------
  function handleFileSelected(file) {
    const extension = file.name.includes('.') ? file.name.split('.').pop().toLowerCase() : '';

    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      setFileError('Formato no compatible. Usa una imagen PNG, JPG o JPEG.');
      showToast('Formato no válido. Usa archivos .PNG, .JPG o .JPEG.', 'error');
      return;
    }
    if (file.size === 0) {
      setFileError('El archivo está vacío. Elige otra imagen.');
      showToast('El archivo está vacío.', 'error');
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setFileError('La imagen supera el máximo de 10 MB. Reduce su tamaño e inténtalo de nuevo.');
      showToast('La imagen supera el máximo de 10 MB.', 'error');
      return;
    }

    clearFileError();
    currentFile = file;

    if (currentPreviewUrl) URL.revokeObjectURL(currentPreviewUrl);
    currentPreviewUrl = URL.createObjectURL(file);

    if (uploadPreviewImg) uploadPreviewImg.src = currentPreviewUrl;
    updateInputImages(currentPreviewUrl);

    if (fileNameLabel) fileNameLabel.textContent = file.name;
    if (fileSpecsLabel) {
      fileSpecsLabel.textContent = `${extension.toUpperCase()} · ${formatFileSize(file.size)}`;
    }
    setActiveProjectName(file.name);

    dropzoneEmpty?.classList.add('is-hidden');
    dropzonePreview?.classList.remove('is-hidden');

    clearResult();
    syncViewportVisibility();
    setHeaderStatus('active', 'Activo');
    showToast(`Imagen lista: ${file.name}`, 'success');
  }

  function removeSelectedFile() {
    currentFile = null;
    if (currentPreviewUrl) {
      URL.revokeObjectURL(currentPreviewUrl);
      currentPreviewUrl = null;
    }
    if (fileInput) fileInput.value = '';
    if (uploadPreviewImg) uploadPreviewImg.removeAttribute('src');
    if (fileNameLabel) fileNameLabel.textContent = 'imagen.png';
    if (fileSpecsLabel) fileSpecsLabel.textContent = 'PNG · 0.0 MB';

    dropzonePreview?.classList.add('is-hidden');
    dropzoneEmpty?.classList.remove('is-hidden');
    setActiveProjectName('Sin archivo');
    updateInputImages(TRANSPARENT_PIXEL);

    clearFileError();
    clearResult();
    syncViewportVisibility();
    showToast('Imagen quitada. Puedes elegir otra.', 'info');
  }

  if (dropzone && fileInput) {
    dropzone.addEventListener('click', (e) => {
      if (e.target.closest('button')) return;
      fileInput.click();
    });

    dropzone.addEventListener('keydown', (e) => {
      if (e.target !== dropzone) return;
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        fileInput.click();
      }
    });

    ['dragenter', 'dragover'].forEach((eventName) => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        dropzone.classList.add('is-dragover');
      });
    });

    ['dragleave', 'drop'].forEach((eventName) => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        dropzone.classList.remove('is-dragover');
      });
    });

    dropzone.addEventListener('drop', (e) => {
      const files = e.dataTransfer?.files;
      if (files && files.length > 0) handleFileSelected(files[0]);
    });

    fileInput.addEventListener('change', (e) => {
      if (e.target.files && e.target.files.length > 0) handleFileSelected(e.target.files[0]);
    });
  }

  removeFileBtn?.addEventListener('click', (e) => {
    e.stopPropagation();
    removeSelectedFile();
  });

  async function loadSampleImage() {
    try {
      const response = await fetch('/static/img/sample_input.jpg');
      if (!response.ok) throw new Error('Imagen de ejemplo no disponible.');
      const blob = await response.blob();
      const sampleFile = new File([blob], 'proteo_ejemplo.jpg', { type: blob.type || 'image/jpeg' });
      handleFileSelected(sampleFile);
    } catch (err) {
      console.error(err);
      showToast('No se pudo cargar la imagen de ejemplo.', 'error');
    }
  }

  loadSampleBtn?.addEventListener('click', (e) => {
    e.stopPropagation();
    loadSampleImage();
  });
  emptySampleBtn?.addEventListener('click', loadSampleImage);

  // ---------------------------------------------------------------------------
  // Procesamiento contra FastAPI
  // ---------------------------------------------------------------------------
  async function executeAiProcessing() {
    if (isProcessing) return;

    if (!currentFile) {
      setFileError('Selecciona una imagen para continuar.');
      showToast('Selecciona una imagen antes de generar.', 'warning');
      dropzone?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      return;
    }

    const isAnime = activeEngineMode === 'anime';
    const copy = MODE_COPY[activeEngineMode];
    isProcessing = true;

    clearFileError();
    if (runAiBtn) runAiBtn.disabled = true;
    if (runBtnText) runBtnText.textContent = isAnime ? 'Generando ilustración…' : 'Procesando imagen…';
    setHeaderStatus('busy', 'Procesando');
    setResultStatus('busy', 'Procesando');
    setTechStatus('Procesando');
    if (processingText) processingText.textContent = copy.processing;
    if (processingSubtext) processingSubtext.textContent = copy.processingSub;
    processingOverlay?.classList.remove('is-hidden');
    viewportEmpty?.classList.add('is-hidden');
    canvasTransformLayer?.classList.remove('is-hidden');
    if (resultTitle) resultTitle.textContent = copy.title;

    const formData = new FormData();
    formData.append('file', currentFile);
    formData.append('mode', activeEngineMode);
    formData.append('preset', activePreset);
    formData.append('line_weight', lineWeightInput?.value ?? '1.5');
    formData.append('rdp_tolerance', rdpInput?.value ?? '1.2');
    formData.append('isolate_bg', String(isBgIsolated));
    formData.append('anime_profile', activeAnimeProfile);

    if (isAnime) {
      const seed = animeSeedInput?.value.trim();
      if (seed) formData.append('seed', seed);
      formData.append('steps', animeStepsInput?.value ?? '35');
      formData.append('guidance_scale', animeGuidanceInput?.value ?? '7');
      formData.append('strength', animeStrengthInput?.value ?? '0.75');
      formData.append('controlnet_scale', animeControlnetInput?.value ?? '0.65');
    }

    try {
      const response = await fetch('/api/process', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        let detail = `No se pudo procesar la imagen (HTTP ${response.status}).`;
        try {
          const errorData = await response.json();
          if (typeof errorData.detail === 'string') {
            detail = errorData.detail;
          } else if (Array.isArray(errorData.detail)) {
            detail = 'Revisa los parámetros de configuración e inténtalo de nuevo.';
          }
        } catch {
          /* respuesta sin cuerpo JSON */
        }
        throw new Error(detail);
      }

      const result = await response.json();
      const latency = Number(result.latency);
      const latencyText = Number.isFinite(latency) ? `${latency.toFixed(2)} s` : '— s';

      updateOutputImages(result.sketch_url);
      compareAfterImg?.classList.remove('is-hidden');
      previewOutput?.classList.remove('is-hidden');
      outputPlaceholder?.classList.add('is-hidden');
      splitOutputPlaceholder?.classList.add('is-hidden');

      if (statLatency) statLatency.textContent = latencyText;
      if (statPolylines) {
        if (result.mode === 'anime') {
          const profile = (result.profile || activeAnimeProfile || 'general').toString();
          statPolylines.textContent = `Perfil ${profile}`;
          statPolylines.title = `Semilla ${result.seed ?? 'aleatoria'}`;
        } else {
          const polylines = Number(result.polylines) || 0;
          statPolylines.textContent = `${polylines.toLocaleString('es-PE')} polilíneas`;
          statPolylines.title = 'Polilíneas vectoriales generadas';
        }
      }

      const generatedName = decodeURIComponent((result.sketch_url || '').split('/').pop() || '');
      if (resultName) resultName.textContent = generatedName || currentFile.name;
      if (resultMeta) {
        resultMeta.textContent = `Desde ${currentFile.name} · ${latencyText}`;
      }

      downloadUrls = {
        dxf: result.dxf_url || null,
        svg: result.svg_url || null,
        png: result.png_url || result.sketch_url || null,
      };

      const applyDownload = (button, card, url) => {
        if (button) button.disabled = !url;
        card?.classList.toggle('is-disabled', !url);
      };
      applyDownload(downloadDxf, downloadCardDxf, downloadUrls.dxf);
      applyDownload(downloadSvg, downloadCardSvg, downloadUrls.svg);
      applyDownload(downloadPng, downloadCardPng, downloadUrls.png);

      setHeaderStatus('active', 'Activo');
      setResultStatus('success', 'Completado');
      setTechStatus('Completado');

      showToast(
        result.mode === 'anime'
          ? `Ilustración generada en ${latencyText}.`
          : `Boceto generado: ${Number(result.polylines) || 0} polilíneas en ${latencyText}.`,
        'success'
      );
    } catch (err) {
      console.error(err);
      setHeaderStatus('error', 'Error');
      setResultStatus('error', 'Error');
      setTechStatus('Error');
      showToast(err.message || 'No se pudo procesar la imagen.', 'error');
    } finally {
      isProcessing = false;
      if (runAiBtn) runAiBtn.disabled = false;
      if (runBtnText) runBtnText.textContent = MODE_COPY[activeEngineMode].cta;
      processingOverlay?.classList.add('is-hidden');
    }
  }

  runAiBtn?.addEventListener('click', executeAiProcessing);

  // ---------------------------------------------------------------------------
  // Descargas
  // ---------------------------------------------------------------------------
  function handleDownload(key, label) {
    const url = downloadUrls[key];
    if (!url) {
      showToast(`Primero genera el resultado para descargar ${label}.`, 'warning');
      return;
    }
    window.location.href = url;
    showToast(`Descargando ${label}…`, 'info');
  }

  downloadDxf?.addEventListener('click', () => handleDownload('dxf', '.DXF'));
  downloadSvg?.addEventListener('click', () => handleDownload('svg', '.SVG'));
  downloadPng?.addEventListener('click', () => handleDownload('png', '.PNG'));

  // ---------------------------------------------------------------------------
  // Información real del servicio (/health)
  // ---------------------------------------------------------------------------
  async function loadServiceInfo() {
    try {
      const response = await fetch('/health', { headers: { Accept: 'application/json' } });
      if (!response.ok) throw new Error('Estado no disponible.');
      const data = await response.json();

      const version = data.version ? `v${data.version}` : '—';
      if (techVersion) techVersion.textContent = version;
      if (footerVersion) footerVersion.textContent = version;
      if (techSpace) techSpace.textContent = data.anime_space_id || 'No configurado';
      if (techApi) techApi.textContent = data.anime_api_name || '—';
      if (techAuth) {
        techAuth.textContent = data.anime_auth_mode === 'public' ? 'Pública' : 'Token HF';
      }
    } catch (err) {
      console.warn('No se pudo leer /health:', err);
      if (techVersion) techVersion.textContent = '—';
      if (footerVersion) footerVersion.textContent = '—';
    }
  }

  // ---------------------------------------------------------------------------
  // Acerca de
  // ---------------------------------------------------------------------------
  function openAbout() {
    if (aboutDialog && typeof aboutDialog.showModal === 'function') aboutDialog.showModal();
  }

  aboutBtn?.addEventListener('click', openAbout);
  aboutBtnFooter?.addEventListener('click', openAbout);
  aboutCloseBtn?.addEventListener('click', () => aboutDialog?.close());
  aboutDialog?.addEventListener('click', (e) => {
    if (e.target === aboutDialog) aboutDialog.close();
  });

  // ---------------------------------------------------------------------------
  // Atajos de teclado
  // ---------------------------------------------------------------------------
  function isTypingTarget(element) {
    if (!element) return false;
    const tag = element.tagName?.toLowerCase();
    return ['input', 'textarea', 'select'].includes(tag) || element.isContentEditable;
  }

  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      if (!isProcessing) executeAiProcessing();
      return;
    }
    if (e.code === 'Space' && !isTypingTarget(document.activeElement) &&
        document.activeElement?.tagName !== 'BUTTON') {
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

  // ---------------------------------------------------------------------------
  // Inicialización
  // ---------------------------------------------------------------------------
  clearResult();
  updateModeControls();
  syncViewportVisibility();
  setHeaderStatus('active', 'Activo');
  setSplitPosition(50);
  applyCanvasTransform();
  loadServiceInfo();
});

