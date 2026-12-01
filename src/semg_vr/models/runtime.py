"""Recorded dependency versions and the conservative bundle compatibility policy."""

from importlib.metadata import PackageNotFoundError, version
import platform


PACKAGES = ("numpy", "scipy", "scikit-learn", "threadpoolctl", "tensorflow")
COMPATIBILITY_POLICY = "python-major-minor-and-exact-packages-v1"


def dependency_versions() -> dict:
    result = {"python": platform.python_version()}
    for package in PACKAGES:
        try:
            result[package] = version(package)
        except PackageNotFoundError:
            result[package] = None
    return result


def check_dependencies(recorded: dict) -> None:
    """Reject differing package versions; permit Python patch differences only.

    No automatic migration or best-effort loading of sklearn estimators.
    TensorFlow may be absent only for feature-only training, in which case it
    must also be absent when reloading that bundle.
    """
    current = dependency_versions()
    if not isinstance(recorded, dict) or set(recorded) != set(current):
        raise ValueError("Missing or invalid dependency versions")
    for name, actual in current.items():
        saved = recorded[name]
        if name == "python":
            compatible = (
                isinstance(saved, str)
                and len(saved.split(".")) == 3
                and all(part.isdigit() for part in saved.split("."))
                and saved.split(".")[:2] == actual.split(".")[:2]
            )
        else:
            compatible = saved == actual and (
                isinstance(saved, str) or name == "tensorflow"
            )
        if not compatible:
            raise ValueError(
                f"Incompatible dependency {name}: bundle={saved!r}, runtime={actual!r}"
            )
