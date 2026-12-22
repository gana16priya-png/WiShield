# Synthetic model comparison

Reused the saved CNN and forest. Recreated Phase 4 split with seed 17 from runs/phase4/synthetic.jsonl. Only 288 training windows determined quantization ranges. Scored 96 correlated held-out windows including 12 positives from four fall-like clips. No retraining or threshold tuning. The original generator is shared across splits. Neither physical sensitivity nor event-level reliability can be inferred.

| Artifact | Bytes | Parameters or nodes | Correct | Macro P | Macro R | Macro F1 | Fall TP / FN | Median host ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Forest JSON | 22098 | 754 nodes | 88 | .9196 | .9167 | .9165 | 9 / 3 | 4.3290 |
| CNN JSON | 9085 | 432 | 91 | .9484 | .9479 | .9478 | 12 / 0 | .6017 |
| Half storage, Python math | 864 | 432 | 91 | .9484 | .9479 | .9478 | 12 / 0 | .8256 |
| Six filters | 1304 | 326 | 87 | .9125 | .9063 | .9058 | 12 / 0 | .5766 |
| One averaged channel | 1248 | 312 | 91 | .9632 | .9479 | .9456 | 12 / 0 | .4984 |
| Float32 Lite | 3788 | 432 | 91 | .9484 | .9479 | .9478 | 12 / 0 | .0590 |
| Float16 Lite | 3316 | 432 | 91 | .9484 | .9479 | .9478 | 12 / 0 | .0865 |
| INT8 Lite | 3320 | 432 | 90 | .9375 | .9375 | .9375 | 12 / 0 | .0877 |
| Portable C INT8 core | 476 | 432 | 90 | .9375 | .9375 | .9375 | 12 / 0 | .03365 |

Forest sensitivity was 75%. All CNN variants returned 100% on these twelve synthetic positive windows. Six-filter pruning dropped the two smallest kernel L1 norms and their matching head columns. The one-channel variant folds each tap across carriers and supplies mean amplitude. It loses spatial detail so retain four channels. QAT was deferred because PTQ retained every synthetic positive and no representative physical data exists. Revisit with independent deployment recordings before choosing a final model.

JSON and Lite sizes include metadata. Other sizes count numeric storage only. Half precision weights are decoded to float for computation. Portable C stores 400 int8 weights, 16 int32 biases and three float scales versus 1728 bytes of dense FP32 numbers. It uses trained symmetric ranges, int32 accumulation, float scaling and stable float softmax. It is not integer-only. The Lite export also quantizes logits and softmax. All 96 top classes agreed between Lite INT8 and portable C, but their maximum probability difference was .087842. Float Lite differed from Python by at most 5.51e-7. Review threshold crossings separately.

Lite conversion uses the generated schema to emit TFL3 directly. Feed pre-normalized NHWC [1,1,64,4] values, or round and saturate to the declared INT8 input scale. Conv2D with stride two, five taps and ReLU yields 30 positions. Split widths 7,8,7,8 preserve the Python pooling regions. ReduceMax and concatenation precede a reordered dense head. Float16 uses constant dequantization. LiteRT ran on Windows with one requested thread. Host numbers include different wrapper overheads and were measured during development under varying load. No cross-runtime speedup claim.
