"""The image featurizer (resize, grayscale, seeded augmented copies), its handler and training a graph on its output."""

from __future__ import annotations

import copy
from pathlib import Path
from unittest.mock import AsyncMock

import numpy as np
import pytest
from PIL import Image

from backend.core.engines.ml.modalities.data import DataError
from backend.core.engines.ml.modalities.image.featurize import resize_images


def _folder(root: Path, per_class: int = 6, size: tuple[int, int] = (40, 30)) -> Path:
    rng = np.random.default_rng(3)
    for name, channel in (("red", 0), ("blue", 2)):
        (root / name).mkdir(parents=True)
        for i in range(per_class):
            arr = rng.integers(0, 60, size=(size[1], size[0], 3), dtype=np.uint8)
            arr[..., channel] = 220
            Image.fromarray(arr).save(root / name / f"{i}.{'jpg' if i % 2 else 'png'}")
    return root


def _pngs(root: Path) -> list[Path]:
    return sorted(root.rglob("*.png"))


def test_resizes_every_image_to_a_square_png_per_class(tmp_path: Path) -> None:
    result = resize_images(str(_folder(tmp_path / "raw")), tmp_path / "out", image_size=16)
    files = _pngs(tmp_path / "out")
    assert len(files) == 12 and {f.parent.name for f in files} == {"red", "blue"}
    for f in files:
        with Image.open(f) as img:
            assert img.size == (16, 16) and img.mode == "RGB"
    assert result["stats"]["images"] == 12 and result["stats"]["image_size"] == [3, 16, 16]
    assert result["output_path"] == str(tmp_path / "out")


def test_grayscale_writes_one_channel(tmp_path: Path) -> None:
    result = resize_images(str(_folder(tmp_path / "raw")), tmp_path / "out", image_size=12, grayscale=True)
    with Image.open(_pngs(tmp_path / "out")[0]) as img:
        assert img.mode == "L" and img.size == (12, 12)
    assert result["stats"]["image_size"] == [1, 12, 12]


def test_augmented_copies_are_deterministic_with_a_seed(tmp_path: Path) -> None:
    raw = _folder(tmp_path / "raw", per_class=3)

    def run(name: str, seed: int) -> dict[str, bytes]:
        resize_images(str(raw), tmp_path / name, image_size=16, augment_copies=2, rotate_degrees=30, seed=seed)
        return {
            f.relative_to(tmp_path / name).as_posix(): np.asarray(Image.open(f)).tobytes()
            for f in _pngs(tmp_path / name)
        }

    first, again, other = run("a", 7), run("b", 7), run("c", 8)
    assert len(first) == 6 * 3 and "red/0~aug2.png" in first
    assert first == again
    assert any(first[k] != other[k] for k in first if "~aug" in k)  # another seed, other copies
    assert all(first[k] == other[k] for k in first if "~aug" not in k)  # originals do not depend on the seed


def test_rejects_a_missing_or_empty_folder(tmp_path: Path) -> None:
    with pytest.raises(DataError, match="not found"):
        resize_images(str(tmp_path / "nope"), tmp_path / "out")
    (tmp_path / "empty" / "cls").mkdir(parents=True)
    with pytest.raises(DataError, match="No images"):
        resize_images(str(tmp_path / "empty"), tmp_path / "out")


def test_featurized_images_train_a_graph(tmp_path: Path) -> None:
    from backend.core.engines.model_studio.templates import get_template
    from backend.core.engines.model_studio.trainer import GraphTrainingParams, train_graph

    out = resize_images(str(_folder(tmp_path / "raw", per_class=8)), tmp_path / "f", image_size=32, augment_copies=1)
    template = get_template("small_resnet_cnn")
    assert template is not None
    package = copy.deepcopy(template["package"])
    head = next(n for n in package["definitions"]["Model"]["nodes"] if n["id"] == "head")
    head["params"]["out_features"] = 2
    result = train_graph(
        GraphTrainingParams(
            package=package, dataset_path=out["output_path"], output_dir=str(tmp_path / "model"), num_epochs=2
        )
    )
    assert result["data_kind"] == "image_folder" and result["classes"] == ["blue", "red"]


@pytest.mark.asyncio
async def test_featurize_handler_resizes_an_image_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.common.job_models import FeaturizeJob
    from backend.core.engines.ml.modalities.featurize_config import FeaturizeConfig
    from backend.core.features.stages.featurize import FeaturizeHandler
    from backend.core.pipeline.engine.handlers import base_handler
    from backend.core.platform.config import settings

    monkeypatch.setattr(settings, "DATA_STORAGE_PATH", tmp_path)
    monkeypatch.setattr(base_handler.manager, "broadcast_to_all_clients", AsyncMock())
    monkeypatch.setattr(base_handler.manager, "notify_job_update", AsyncMock())
    config = FeaturizeConfig(
        modality="image", dataset_path=str(_folder(tmp_path / "raw")), image_size=20, augment_copies=1
    )
    job = FeaturizeJob(config=config)
    result = await FeaturizeHandler().execute(job)
    assert Path(result["output_path"]).is_dir() and result["dataset_path"] == result["output_path"]
    assert len(_pngs(Path(result["output_path"]))) == 24
    assert job.status.value == "completed" and "12 images in 2 classes at 20 x 20" in result["summary"]


def test_catalog_shows_image_fields_for_the_image_modality() -> None:
    from backend.core.pipeline.engine.stage_catalog import stage_catalog

    stage = next(s for s in stage_catalog() if s["id"] == "featurize")
    modality = next(f for f in stage["fields"] if f["key"] == "modality")
    assert "image" in {o["value"] for o in modality["options"] if not o.get("disabled")}
    fields = {f["key"]: f for f in stage["fields"] + stage["advancedFields"]}
    for key in ("image_size", "grayscale", "augment_copies", "flip", "rotate_degrees", "seed"):
        assert fields[key]["showWhen"] == {"modality": ["image"]}
    assert fields["image_size"]["default"] == 64
