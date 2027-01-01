# Chibi Image Compressor Plan

## Goal

Build a hybrid image-compression tool that produces very small files while preserving strong perceptual quality.

The compressor will combine:

- modern image codecs for efficient compression
- automatic codec and quality selection
- perceptual-quality measurement
- optional ML restoration to reduce artifacts at very low bitrates

## Important quality constraint

At extremely small file sizes, exact pixel-perfect reconstruction is not always possible. The product should therefore optimize for **perceptual quality** rather than lossless reconstruction unless the user explicitly chooses lossless mode.

## Working assumptions

- Local-first processing for privacy.
- Support common input formats: JPEG, PNG, WebP, AVIF, and TIFF.
- Prioritize AVIF and WebP output, with JPEG/PNG compatibility fallbacks.
- Build the compression engine first, then the interface, then ML enhancement.
- Prefer pretrained or lightweight ML models before considering custom training.
- Start with a Python compression library and CLI, then add a web UI.

## Proposed architecture

```text
chibi-image-compressor/
  compressor/          # Core compression library
    analyzer.py        # Input inspection and content classification
    encoder.py         # Codec-specific encoding
    optimizer.py       # Codec/quality search and selection
    metrics.py         # SSIM, PSNR, perceptual-quality measurement
    pipeline.py        # End-to-end compression workflow
  cli/                 # Command-line interface
  backend/             # Local API, added after the core works
  web/                 # Browser UI, added after backend API
  ml/                  # Optional restoration/enhancement experiments
  benchmarks/          # Test corpus and benchmark reports
  tests/               # Unit and integration tests
```

## Compression pipeline

1. Inspect the input image:
   - dimensions
   - file size
   - format
   - alpha channel
   - color profile
   - metadata
   - photographic versus graphic content
2. Normalize input where appropriate.
3. Strip unnecessary metadata while preserving required orientation/color information.
4. Optionally resize according to user settings.
5. Encode with multiple codec and quality combinations.
6. Measure:
   - compressed file size
   - SSIM
   - PSNR
   - perceptual quality where available
7. Select the smallest output satisfying the selected quality target.
8. Optionally decode and enhance the compressed result with ML restoration.
9. Save output and report compression statistics.

## User-facing modes

- **Best quality** — conservative compression with minimal visible loss
- **Balanced** — default size/quality tradeoff
- **Smallest size** — aggressive compression with acceptable perceptual quality
- **Target file size** — search for settings that fit a requested size
- **Custom quality** — manual quality slider
- **Lossless** — no intentional visual information loss where supported

## Codec strategy

### AVIF

- Primary codec for very-low-bitrate photographic images.
- Often produces the smallest files at comparable visual quality.
- Can be slow, so settings should balance compression time and size.

### WebP

- Broad compatibility.
- Good fallback when AVIF support or encoding speed is problematic.

### JPEG / MozJPEG

- Compatibility output for users who need legacy support.
- Usually less efficient than AVIF/WebP at low bitrates.

### PNG optimization

- Useful for screenshots, flat graphics, transparency, and lossless requirements.
- Should not be the default for photographs.

### JPEG XL

- Potentially excellent compression.
- Include only if practical tooling and platform support are acceptable.

## ML enhancement strategy

ML should be added only after establishing a codec baseline.

Potential uses:

- artifact removal after aggressive compression
- learned detail restoration
- optional super-resolution when downscaling is allowed
- quality-aware preprocessing before encoding
- later experiments with end-to-end learned compression

Decision rule: use ML only when benchmarks show a real improvement in the size/quality tradeoff compared with codec-only compression.

## Quality metrics

Use several signals rather than relying on codec quality numbers:

- compressed file size
- compression ratio
- SSIM for structural similarity
- PSNR as a secondary signal
- LPIPS or another perceptual metric when practical
- manual visual inspection for final validation

Thresholds should be calibrated using a benchmark image corpus rather than chosen blindly.

## Implementation phases

### Phase 1 — Compression core MVP

**Objective:** create a working compression engine and CLI.

Tasks:

- [ ] Initialize the Python project structure.
- [ ] Add image loading and validation.
- [ ] Add metadata and orientation handling.
- [ ] Implement AVIF encoding.
- [ ] Implement WebP encoding.
- [ ] Implement JPEG fallback encoding.
- [ ] Implement optimized PNG encoding for suitable images.
- [ ] Add manual quality controls.
- [ ] Add batch compression.
- [ ] Report original size, output size, and percentage saved.
- [ ] Add initial unit tests.

Acceptance criteria:

- compresses at least JPEG, PNG, and WebP inputs
- outputs AVIF, WebP, JPEG, or PNG depending on settings
- reports accurate size savings
- handles invalid or unsupported files with clear errors
- passes lint/type checks and tests

### Phase 2 — Smart optimizer

**Objective:** automatically select codec and compression settings.

Tasks:

- [ ] Build a benchmark corpus of photos, screenshots, graphics, transparent images, and large images.
- [ ] Implement SSIM measurement.
- [ ] Implement PSNR measurement.
- [ ] Add codec comparison for each image.
- [ ] Implement automatic quality search.
- [ ] Implement target-file-size mode.
- [ ] Add compression presets.
- [ ] Record benchmark results.
- [ ] Tune preset thresholds using benchmark data.

Acceptance criteria:

- automatic mode chooses the smallest output meeting configured quality constraints
- target-size mode reliably approaches requested file sizes when feasible
- impossible target sizes produce a clear explanation rather than silent failure
- benchmark results are reproducible

### Phase 3 — User interface

**Objective:** make the compressor easy to use.

Tasks:

- [ ] Add local backend API.
- [ ] Add drag-and-drop image upload.
- [ ] Add batch processing UI.
- [ ] Add compression presets and custom controls.
- [ ] Add resize controls.
- [ ] Add before/after visual comparison.
- [ ] Show original size, compressed size, ratio, and savings.
- [ ] Add progress indicators and cancellation.
- [ ] Add empty, loading, error, and success states.
- [ ] Make UI responsive on desktop and mobile.

Acceptance criteria:

- user can compress and download individual or batch images
- comparison view is clear and interactive
- errors are understandable
- interface works on desktop and mobile widths

### Phase 4 — Hybrid ML restoration

**Objective:** evaluate and integrate optional ML enhancement.

Tasks:

- [ ] Research lightweight pretrained restoration models.
- [ ] Select candidate models based on quality, speed, licensing, and size.
- [ ] Build an evaluation harness comparing codec-only versus codec-plus-ML.
- [ ] Implement artifact-removal inference.
- [ ] Optionally test super-resolution for downscaled images.
- [ ] Benchmark perceptual quality and runtime.
- [ ] Expose ML restoration as an optional setting.
- [ ] Document model sources and licenses.

Acceptance criteria:

- ML restoration can be enabled or disabled explicitly
- benchmark demonstrates whether it improves perceptual quality
- model failures do not corrupt or silently replace outputs
- runtime and memory use remain acceptable

### Phase 5 — Packaging and hardening

**Objective:** make the project reliable and distributable.

Tasks:

- [ ] Add comprehensive tests.
- [ ] Add linting and type checking.
- [ ] Handle large images safely.
- [ ] Add memory and timeout protections.
- [ ] Add structured logging without exposing private data.
- [ ] Add installation documentation.
- [ ] Add usage documentation.
- [ ] Verify behavior on Windows.
- [ ] Consider packaging as a desktop or local web application.

Acceptance criteria:

- clean build/test/lint pass
- large and malformed images fail safely
- no secrets or private image data are logged
- installation and usage instructions are reproducible

## Initial benchmark corpus

The benchmark set should include:

- high-resolution photographs
- noisy low-light photos
- portraits
- screenshots with text
- flat UI graphics
- transparent PNGs
- images with gradual gradients
- already-compressed JPEGs
- very large images
- small images

For each benchmark, record:

- input format and dimensions
- input file size
- selected codec and settings
- output file size
- compression ratio
- encoding time
- SSIM/PSNR/perceptual metrics
- visual notes

## Success definition

The project is successful when it can:

- significantly reduce image size compared with the original
- preserve strong visual quality at the selected compression level
- choose sensible codec settings automatically
- process batches reliably
- clearly explain failures and impossible compression targets
- demonstrate measurable benefit from the hybrid ML stage before making it a default

## Immediate next step

Implement **Phase 1** by creating the initial Python project, compression library, CLI, and tests.
