"""Local presentation server for synthetic force replay and live EMG display."""

import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Lock
from time import monotonic
from urllib.parse import urlsplit

import numpy as np

from semg_vr.models.bundle import load_bundle
from semg_vr.models.prediction import ForcePredictor
from semg_vr.processing.dataset import build_dataset, load_emg, load_preprocessing
from semg_vr.processing.streaming_windows import HOP, RATE, WINDOW


ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(__file__).resolve().parent
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/demo.css": ("demo.css", "text/css; charset=utf-8"),
    "/demo.js": ("demo.js", "text/javascript; charset=utf-8"),
}
BATCH_WINDOWS = 4


def json_bytes(value):
    return json.dumps(value, allow_nan=False, separators=(",", ":")).encode()


class Replay:
    def __init__(self, run, cnn, preprocessing):
        session = run / "inference-session"
        metadata = json.loads((session / "metadata.json").read_text())
        training = json.loads((run / "training-session" / "metadata.json").read_text())
        if metadata["synthetic"] is not True or training["synthetic"] is not True:
            raise ValueError("Replay requires the two synthetic sessions from bundle_demo.")
        if metadata["seed"] == training["seed"]:
            raise ValueError("Replay and calibration must use separate synthetic inputs.")

        # Select a bundle only from the explicitly chosen, trusted demo run.
        report = json.loads((run / "demo-report.json").read_text())
        bundle_id = report["bundle_id"]
        if not isinstance(bundle_id, str) or Path(bundle_id).name != bundle_id:
            raise ValueError("Invalid bundle ID in the demo report.")
        bundle_path = (run / "bundles" / bundle_id).resolve()
        if bundle_path.parent != run / "bundles":
            raise ValueError("The replay bundle must be inside the demo run.")
        bundle = load_bundle(bundle_path)
        arrays, _ = build_dataset(session, preprocessing)
        self.windows = arrays["X"]
        if not len(self.windows):
            raise ValueError("The replay recording contains no usable windows.")
        reference = bundle.metadata["reference_N"]
        if float(arrays["reference_n"]) != reference or (
            float(arrays["zero_n"]) != bundle.metadata["zero_offset_N"]
        ):
            raise ValueError("Replay and calibration force scales differ.")
        self.reference_force = arrays["y_normalized"] * reference
        self.config = load_preprocessing(preprocessing)["config"]
        self.predictor = ForcePredictor(
            bundle, cnn, expected_participant_id="SYNTHETIC-DEMO-001"
        )
        # Load the CNN and warm up its execution before the presenter hits Play.
        self.predictor.predict(
            self.windows[:BATCH_WINDOWS], preprocessing_config=self.config,
            batch_size=BATCH_WINDOWS,
        )
        self.predict_lock = Lock()

        raw, sample_times, _ = load_emg(session, metadata)
        clip_start = float(arrays["window_start_s"][0])
        first = int(np.searchsorted(sample_times, clip_start - 1e-9))
        self.window_times = np.round(arrays["window_end_s"] - clip_start, 6)
        self.info = json_bytes({
            "rate_hz": RATE,
            "window_samples": WINDOW,
            "hop_samples": HOP,
            "batch_windows": BATCH_WINDOWS,
            "duration_s": round(float(sample_times[-1] + 1 / RATE - clip_start), 6),
            "raw_emg": np.round(raw[first:], 5).tolist(),
            "window_ends_s": self.window_times.tolist(),
            "training_windows": bundle.metadata["training_rows"],
            "validation_windows": bundle.metadata["validation_rows"],
            "reference_n": reference,
        })

    def predict(self, start, count):
        if (
            type(start) is not int or type(count) is not int
            or not 1 <= count <= BATCH_WINDOWS
            or not 0 <= start <= len(self.windows) - count
        ):
            raise ValueError("Prediction batch is out of range.")
        stop = start + count
        with self.predict_lock:
            prediction = self.predictor.predict(
                self.windows[start:stop], preprocessing_config=self.config,
                batch_size=BATCH_WINDOWS,
            )
        return {
            "start": start,
            "time_s": self.window_times[start:stop].tolist(),
            "estimate_n": prediction.zero_corrected_force_N.tolist(),
            "reference_n": self.reference_force[start:stop].tolist(),
        }


class Band:
    """Drain the SDK ring buffer on each browser poll, without writing recordings."""

    def __init__(self, ip):
        self.ip = ip
        self.lock = Lock()
        self.board = None

    def connect(self):
        from mindrove.board_shim import BoardIds, BoardShim, MindRoveInputParams

        with self.lock:
            if self.board is not None:
                return
            board_id = BoardIds.MINDROVE_WIFI_BOARD.value
            rate = BoardShim.get_sampling_rate(board_id)
            channels = BoardShim.get_emg_channels(board_id)
            if rate != RATE or len(channels) != 8:
                raise RuntimeError("The SDK must report eight EMG channels at 500 Hz.")
            timestamp_row = BoardShim.get_timestamp_channel(board_id)
            params = MindRoveInputParams()
            params.timeout = 5
            if self.ip:
                params.ip_address = self.ip
            board = BoardShim(board_id, params)
            board.prepare_session()
            try:
                board.start_stream(RATE * 4)
            except Exception:
                board.release_session()
                raise
            self.channels = channels
            self.timestamp_row = timestamp_row
            self.first_timestamp = None
            self.last_received = monotonic()
            self.board = board

    def read(self):
        with self.lock:
            if self.board is None:
                raise RuntimeError("Connect the armband first.")
            samples = self.board.get_board_data()
            rows = samples[self.channels].T
            timestamps = samples[self.timestamp_row]
            valid = np.isfinite(rows).all(axis=1) & np.isfinite(timestamps)
            rows, timestamps = rows[valid], timestamps[valid]
            now = monotonic()
            if len(rows):
                self.last_received = now
                if self.first_timestamp is None:
                    self.first_timestamp = float(timestamps[0])
                timestamps = timestamps - self.first_timestamp
            return {
                "time_s": np.round(timestamps, 6).tolist(),
                "emg_uv": np.round(rows, 3).tolist(),
                "stale": now - self.last_received > 2.0,
            }

    def disconnect(self):
        with self.lock:
            board, self.board = self.board, None
            if board is not None:
                try:
                    board.stop_stream()
                finally:
                    board.release_session()


def handler_for(replay, band, port):
    class Handler(BaseHTTPRequestHandler):
        def send(self, body, mime="application/json", status=HTTPStatus.OK):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def error(self, message, status):
            self.send(json_bytes({"error": message}), status=status)

        def local_request(self):
            if self.headers.get("Host") == f"127.0.0.1:{port}":
                return True
            self.error("Open the loopback address printed in the terminal.", HTTPStatus.FORBIDDEN)
            return False

        def do_GET(self):
            if not self.local_request():
                return
            path = urlsplit(self.path).path
            if path in STATIC_FILES:
                filename, mime = STATIC_FILES[path]
                self.send((ASSETS / filename).read_bytes(), mime)
            elif path == "/api/replay":
                self.send(replay.info)
            elif path == "/api/band":
                try:
                    self.send(json_bytes(band.read()))
                except Exception as error:
                    self.error(str(error), HTTPStatus.SERVICE_UNAVAILABLE)
            else:
                self.error("Page not found.", HTTPStatus.NOT_FOUND)

        def do_POST(self):
            if not self.local_request():
                return
            if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{port}"):
                self.error("Cross-origin request rejected.", HTTPStatus.FORBIDDEN)
                return
            if self.headers.get_content_type() != "application/json":
                self.error("Send JSON.", HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 1024:
                    raise ValueError("Invalid request body size.")
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("Expected a JSON object.")
            except ValueError as error:
                self.error(str(error), HTTPStatus.BAD_REQUEST)
                return

            try:
                if self.path == "/api/predict":
                    result = replay.predict(data.get("start"), data.get("count"))
                elif self.path == "/api/band/connect":
                    band.connect()
                    result = {"connected": True}
                elif self.path == "/api/band/disconnect":
                    band.disconnect()
                    result = {"connected": False}
                else:
                    self.error("Action not found.", HTTPStatus.NOT_FOUND)
                    return
            except ImportError:
                self.error("Install the MindRove SDK to use the live band.", HTTPStatus.SERVICE_UNAVAILABLE)
                return
            except ValueError as error:
                self.error(str(error), HTTPStatus.BAD_REQUEST)
                return
            except Exception as error:
                self.error(str(error), HTTPStatus.SERVICE_UNAVAILABLE)
                return
            self.send(json_bytes(result))

        def log_message(self, _format, *args):
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True, help="Trusted local bundle_demo output")
    parser.add_argument("--cnn", type=Path, default=ROOT / "models/checkpoints/og_fine_tune.h5")
    parser.add_argument("--preprocessing", type=Path,
                        default=ROOT / "tests/fixtures/baseline_preprocessing/metadata.json")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--band-ip", help="Use the SDK default unless your device uses another IP")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    print("Preparing synthetic replay and loading the CNN…", flush=True)
    replay = Replay(args.run.resolve(), args.cnn, args.preprocessing)
    band = Band(args.band_ip)
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(replay, band, args.port)) as server:
        print(f"Presentation demo ready at http://127.0.0.1:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            band.disconnect()


if __name__ == "__main__":
    main()
