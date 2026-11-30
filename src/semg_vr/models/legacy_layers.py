"""Inference compatibility layers from thesisForce's naviflame/utils.py.

Source: smartyklaver/thesisForce, local checkout HEAD
a60e3b62424ced158e58bf697f4e0d81d91e833a.
Citation: M. Berx, M. Klaver, J. Sameri, M. Torres Vega,
Enhancing Virtual Reality Experiences Using EMG-Based Force Prediction,
KU Leuven, 2026. Based on MindRove/NaviFlame.

These preserve the original inference implementation: both layers return
their input unchanged, including when the saved configuration specifies
nonzero augmentation parameters. They do not implement training augmentation.
See docs/third-party.md for reuse/redistribution status.
"""

import tensorflow as tf


class MyMagnWarping(tf.keras.layers.Layer):
    def __init__(self, sigma, divide, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.divide = 0.0
        self.sigma = 0.0

    def call(self, x):
        return x

    def get_config(self):
        config = super().get_config()
        config.update({"sigma": self.sigma, "divide": self.divide})
        return config


class MyScaling(tf.keras.layers.Layer):
    def __init__(self, sigma, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.sigma = 0.0

    def call(self, x):
        return x

    def get_config(self):
        config = super().get_config()
        config.update({"sigma": self.sigma})
        return config
