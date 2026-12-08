# From muscle to force

A local presentation demo with two views. The browser and the model run on the same laptop. The app binds to `127.0.0.1` and needs no internet connection after setup.

- **Live band** shows eight MindRove EMG traces and the centered RMS amplitude over the last 200 ms, pooled across channels in µV. The bar uses a logarithmic display scale. This view does not require the dynamometer.
- **Model replay** plays a separate synthetic EMG recording. The server calls the real frozen CNN, scaler, and personal MLP as batches of up to four input windows become available. **Reveal reference** overlays the aligned synthetic force in zero-corrected newtons. The replay starts after the recording's filter warm-up. Synthetic output demonstrates the pipeline and does not establish accuracy on real contractions.

## Run on the presentation Mac

Run the commands from the repository root using the existing demo Conda environment. Set `DEMO_RUN` to the path of a trusted local run created by `bundle_demo`. The bundle loader uses pickle. Keep runs, recordings, and the checkpoint in ignored storage.

```bash
DEMO_RUN=results/presentation-demo
PYTHONPATH=src results/.conda-presentation-demo/bin/python -B \
  apps/presentation_demo/server.py --run "$DEMO_RUN"
```

When the terminal prints that the demo is ready, open [http://127.0.0.1:8765](http://127.0.0.1:8765) and select **Full screen**. Press Control+C in the terminal to stop the server. To use another port, pass `--port PORT` and open the address the server prints.

To prepare a fresh run, keep the same Python environment for training and serving. The environment used on the presentation Mac is Python 3.10 with `tensorflow-macos==2.12.0`, `scipy==1.14.1`, `scikit-learn==1.5.2`, and `threadpoolctl>=3.1,<4`. The checkpoint belongs at `models/checkpoints/og_fine_tune.h5`.

```bash
DEMO_RUN="results/presentation-demo-$(uuidgen)"
PYTHONPATH=src results/.conda-presentation-demo/bin/python -B \
  -m semg_vr.models.bundle_demo --output "$DEMO_RUN" \
  --cnn models/checkpoints/og_fine_tune.h5 \
  --preprocessing tests/fixtures/baseline_preprocessing/metadata.json
```

## Connect the band

The live view uses the optional `mindrove==5.3.0` SDK. If needed, install it in the demo environment while keeping the verified numerical dependencies:

```bash
results/.conda-presentation-demo/bin/python -m pip install \
  'mindrove==5.3.0' 'scipy==1.14.1' 'numpy==1.23.5'
```

Join the band’s Wi-Fi network. In the demo, choose **Live band** and press **Connect band**. Use `--band-ip` only if your device uses a non-default address. Open and close your hand and confirm that the eight channels respond. The displayed time is relative to the SDK's first sample timestamp. No live samples are saved to disk by the demo. Test the actual band on the presentation laptop before going onstage. [MindRove setup](https://docs.mindrove.com/main/GettingStarted.html) · [SDK units and timestamps](https://docs.mindrove.com/main/DataFormatDesc.html)

## Present it

1. Start with **Live band** and show how the EMG responds to a squeeze.
2. Switch to **Model replay**. Point to the calibration summary and explain that paired EMG and force were used to fit the MLP on top of the frozen CNN.
3. Press **Play replay**. Once the predicted curve is on screen, press **Reveal reference**. Pause on a section where the estimate and reference differ.

If the band is unavailable, start with **Model replay**. When the dynamometer arrives, the main pipeline can record its measurements through the [force source interface](../../src/semg_vr/acquisition/force_sources.py). A live force view will need a personal calibration from paired measurements and a separate evaluation recording. [Calibration plan](../../docs/planning/hand-dynamometer-pipeline-plan.md)
