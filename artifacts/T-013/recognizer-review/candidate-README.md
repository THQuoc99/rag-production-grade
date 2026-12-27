---
license: apache-2.0
base_model: PaddlePaddle/latin_PP-OCRv5_mobile_rec
base_model_relation: finetune
pipeline_tag: image-to-text
language:
  - vi
tags:
  - ocr
  - text-recognition
  - scene-text
  - vietnamese
  - paddleocr
  - onnx
  - rk3588
  - rknn
  - npu
  - rockchip
  - orange-pi-5
  - edge
---

# PP-OCRv5 mobile rec, Vietnamese — RK3588 RKNN

Fine-tuned and converted by [@dekthedev](https://huggingface.co/dekthedev) ([GitHub: hoanghero125](https://github.com/hoanghero125)).

A text-line recogniser for Vietnamese that runs on the **Rockchip RK3588 NPU** (Orange Pi 5, Rock 5 and
similar boards) and, through ONNX, on any CPU. It is
[PaddlePaddle/latin_PP-OCRv5_mobile_rec](https://huggingface.co/PaddlePaddle/latin_PP-OCRv5_mobile_rec) with
the output layer widened to every Vietnamese letter and fine-tuned on **synthetic text only**.

The stock latin recogniser has no output class for 90 of the 134 accented Vietnamese letters (all of
U+1EA0–U+1EF9: ạ ả ấ ầ ẩ ẫ ậ ắ ằ ẳ ẵ ặ ẹ ẻ ẽ ế ề ể ễ ệ ỉ ị ọ ỏ ố ồ ổ ỗ ộ ớ ờ ở ỡ ợ ụ ủ ứ ừ ử ữ ự ỳ ỵ ỷ ỹ and
capitals), so it cannot write words like *một*, *được* or *Việt*. This model can: 926-entry dictionary
(the 836 stock entries, unchanged and in the same order, plus those 90 letters), 928 output classes.

Measured on the [ViOCR-RK3588-Bench](https://huggingface.co/datasets/dekthedev/ViOCR-RK3588-Bench) against
PaddleOCR, EasyOCR and VietOCR.

## Files

| File | What it is | Size |
|---|---|---|
| `ppocrv5_vi_rec_48x320_fp16.rknn` | Recogniser, RK3588, fp16, input 1 x 3 x 48 x 320 | 5.4 MB |
| `ppocrv5_vi_rec_48x640_fp16.rknn` | same, width 640 | 5.5 MB |
| `ppocrv5_vi_rec_48x1280_fp16.rknn` | same, width 1280 | 5.6 MB |
| `ppocrv5_vi_rec.onnx` | Recogniser, ONNX (opset 11), dynamic batch and width | 8.1 MB |
| `vi_dict.txt` | Dictionary, one character per line (926 lines) | 3 KB |
| `ppocrv5_det_960_fp16_u8in.rknn` | Stock PP-OCRv5 mobile **detector** (weights unchanged), RK3588 fp16, 960 x 960, uint8 BGR NHWC input with mean / std inside | 5.0 MB |
| `ppocrv5_det.onnx` | The same detector as PaddlePaddle's ONNX, for the CPU backend | 4.8 MB |
| `ocr_rk.py` | Single-file detector + recogniser pipeline (RKNN or ONNX backend) | |
| `scripts/eval_rec.py`, `scripts/convert.py` | Evaluation on VinText crops; ONNX → RKNN conversion | |
| `train/*.yml` | PaddleOCR training configs, for reference (the data generator, the widened-head starting weights, the bucket sampler and the batch-norm recalibration script are not included) | |
| `eval/results.json`, `eval/results.csv` | All scores below | |

The RKNN files were built with **RKNN-Toolkit2 2.5.0** and run on RKNN runtime 2.3.2 or newer.

## Quick start

On the board (aarch64 Linux, Python 3.10+):

```bash
pip install numpy opencv-python-headless huggingface_hub rknn-toolkit-lite2==2.3.2
# RKNNLite loads /usr/lib/librknnrt.so, so the runtime has to live there
wget https://github.com/airockchip/rknn-toolkit2/raw/v2.3.2/rknpu2/runtime/Linux/librknn_api/aarch64/librknnrt.so
sudo cp librknnrt.so /usr/lib/librknnrt.so

hf download dekthedev/PP-OCRv5-mobile-rec-vi-synth-RK3588 --local-dir PP-OCRv5-mobile-rec-vi-synth-RK3588
python3 PP-OCRv5-mobile-rec-vi-synth-RK3588/ocr_rk.py photo.jpg
```

It prints each line with its confidence and the timings. On a PC, add `--backend onnx`
(`pip install onnxruntime`). From Python:

```python
from ocr_rk import PPOCR
ocr = PPOCR()                          # RKNN on NPU core 0; PPOCR(backend="onnx") on a CPU
for text, score, box in ocr("photo.jpg"):
    print(f"{score:.2f}  {text}")
```

**Using the recogniser alone:** BGR crop, resize to height 48 keeping the aspect ratio, pad on the right with
zeros to the smallest of 320 / 640 / 1280 that fits (longer lines are squeezed into 1280), scale to
`(x / 255 - 0.5) / 0.5`, NCHW float32, input name `x`. The output is `1 x (W/8) x 928` softmax scores; greedy CTC
decoding with class 0 = blank, classes 1–926 = the lines of `vi_dict.txt` in order, class 927 = space. Tall
crops (height / width ≥ 1.5) should be rotated 90° first, as `ocr_rk.py` does.

## Accuracy

Word accuracy on ground-truth word crops (the detector's errors are left out), scored with the benchmark's
own code: case-insensitive, outer punctuation stripped, diacritics must match. The stock model was run
through the same script.

| Test set | Words | Word accuracy: this / stock | CER: this / stock | Accented letters read right: this / stock |
|---|---|---|---|---|
| VinText test (300 photos) | 7,101 | **72.0** / 41.0 | **15.1** / 24.5 | **80.2** / 19.4 |
| VinText unseen test (500 photos) | 9,952 | **77.0** / 44.3 | **10.9** / 21.3 | **83.9** / 21.4 |
| Kaggle-200 (200 VinText train photos) | 4,615 | **75.5** / 41.8 | **12.3** / 23.5 | **81.9** / 20.0 |
| Words containing digits (all three sets) | 2,175 | 72.3 / **73.6** ¹ | | |

¹ The stock model through the same ONNX script; the benchmark's own PaddleOCR run of it gives 73.4.

On the same crops, VietOCR's vgg_transformer (a 152 MB CPU/GPU model) reads 56.6 / 63.8 / 61.6, and
PP-OCRv6 medium rec 40.8 / 43.5 / 41.0. On words with digits this model is slightly worse than the stock latin
model, and PP-OCRv6 medium is better than both (82.7).

**Full photos.** With the stock PP-OCRv5 mobile detector in front, end-to-end word accuracy on VinText test +
unseen (800 photos, strict matching) goes from 24.0 to **50.3**. Through the board pipeline (`ocr_rk.py`,
960 letterbox, run with the ONNX backend) it goes from 23.5 to **49.7**. Tolerant word accuracy (the word
appears in the line read over it) is 68.0 (stock: 33.7).

**Strict scoring** (`scripts/eval_rec.py`: exact string match, case and punctuation included, only `###`
skipped): 69.4% of 7,201 VinText test words and 73.1% of 10,067 unseen-test words (stock on the test set:
39.9%); CER 16.5% and 12.9%. Words with digits: 71.6% and 71.8%.

The model never saw VinText during training. While it was being built, the VinText train images outside
Kaggle-200 served as the development set, and one change (rotating tall crops, more digit data) was prompted
by an early checkpoint's VinText test results. Checkpoints were chosen on synthetic validation data only.

## Speed on an Orange Pi 5 (RK3588)

One call to the recogniser on NPU core 0 (median of 20, input/output conversion included):

| Width | 320 | 640 | 1280 |
|---|---|---|---|
| Time | 12.7 ms | 24.5 ms | 49.2 ms |

On 50 test crops the NPU and ONNX versions produced the same text for 48 (30 of 30 at width 320, 9 of 10 at
640, 9 of 10 at 1280). The detector takes 143.5 ms (960 x 960, NPU core 0) plus about 13 ms of pre- and
post-processing. A whole photo with this detector and the stock latin recogniser (same network, smaller
output layer) took 520 ms median over 12 photos (p90 821 ms, about 23 lines per photo); the same pipeline on
the board's CPU with ONNX Runtime took 1.57 s (a single run per photo). Details in the
[benchmark](https://huggingface.co/datasets/dekthedev/ViOCR-RK3588-Bench).

## Training

All training data was generated; no VinText or other real-photo labels were used.

| What | Source | Licence |
|---|---|---|
| Fonts | 130 families (616 files) from [Google Fonts](https://github.com/google/fonts) whose glyphs cover A–Z, a–z, 0–9 and all 134 accented Vietnamese letters | SIL OFL 1.1 (129), Apache-2.0 (1) |
| Text | Vietnamese Wikipedia (20231101.vi dump via [wikimedia/wikipedia](https://huggingface.co/datasets/wikimedia/wikipedia), 3.0 M de-duplicated sentences, spans of 1–22 words with a sampler that favours rare tone combinations) | CC BY-SA 4.0 |
| Text | Hand-written templates for signs, names, streets, addresses, phone numbers, prices, dates, medicine and product labels, notices and plates (~24% of lines; ~30% in capitals) | ours |
| Backgrounds | 300 [ambientCG](https://ambientcg.com/) textures plus solid colours, gradients and noise | CC0 1.0 |

Rendering adds stroke, shadow, letter spacing, uneven ink, bleed from neighbouring lines, perspective, shear,
rotation, tight or loose margins, blur, motion blur, noise, lighting, low contrast, greyscale, heights of
14–80 px and JPEG quality 30–95. Crops with height / width ≥ 1.5 are rotated 90°, as at inference.

1. Start from the stock `latin_PP-OCRv5_mobile_rec` weights; the output layer is widened from 838 to 928
   classes (stock rows kept, 90 new rows).
2. One epoch on a first render of 800,000 lines (`train/vi_PP-OCRv5_mobile_rec.yml`, learning rate 3e-4; the
   config allows 4 epochs, the run was stopped after the first).
3. Three epochs on 800,000 new lines (80% re-sampled each epoch) plus 150,000 short, tall and digit-heavy
   lines (`train/vi_rec_main2.yml`): Adam, learning rate 1e-4 with cosine decay, batches of 96 / 48 / 24 at
   widths 320 / 640 / 1280, CTC + NRTR heads (only the CTC branch is exported). PaddleOCR 3.2 release branch.
4. Batch-norm statistics recomputed over 800 training batches, then exported to Paddle inference and to
   ONNX with paddle2onnx (opset 11). Accuracy on 8,000 held-out synthetic lines: 87.0%.

**Conversion:** `scripts/convert.py` with RKNN-Toolkit2 2.5.0, target rk3588, fp16 (no quantisation),
`optimization_level=3`, one static input per width (1 x 3 x 48 x 320 / 640 / 1280). The rule
`fuse_exmatmul_add_mul_exsoftmax13_exmatmul_to_sdpa` is disabled because it fails on the SVTR neck in 2.5.0.
Normalisation stays in Python, identical for the ONNX and RKNN backends.

## Limitations

- Trained on printed, synthetic text. Handwriting, vertical text (except single tall characters) and
  documents were not measured.
- Words with digits: 72.3% versus 73.6% for the stock model and 82.7% for PP-OCRv6 medium.
- Accuracy was measured on VinText-style street photos; other domains were not measured.
- Width is limited to 1280 px at height 48; longer lines are squeezed and read worse.
- Speed was measured on one board; the whole-photo time above used the stock latin recogniser.

## License

Apache-2.0, same as the base model
[PaddlePaddle/latin_PP-OCRv5_mobile_rec](https://huggingface.co/PaddlePaddle/latin_PP-OCRv5_mobile_rec), the
detector [PaddlePaddle/PP-OCRv5_mobile_det](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det) and
[PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR). The training images were rendered from the sources in
the table above, under their own licences; Vietnamese Wikipedia text is © its contributors, CC BY-SA 4.0.
