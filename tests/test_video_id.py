"""Tests for video_id integrity, validation, and fallback behavior."""

import ast
from pathlib import Path
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parent.parent / "app.py"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load_is_valid_video_id():
    source = APP_PATH.read_text(encoding="utf-8-sig")
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "is_valid_video_id":
            ns = {"pd": pd}
            exec(compile(ast.Module(body=[node], type_ignores=[]), str(APP_PATH), "exec"), ns)
            return ns["is_valid_video_id"]
    raise AssertionError("is_valid_video_id tidak ditemukan di app.py")


is_valid_video_id = _load_is_valid_video_id()


class TestIsValidVideoId:
    @pytest.mark.parametrize("val", [None, "", "   ", "\t", float("nan"), pd.NA, "nan", "NaN", "None", "<NA>"])
    def test_invalid_video_ids(self, val):
        assert is_valid_video_id(val) is False

    @pytest.mark.parametrize("val", ["dQw4w9WgXcQ", "Hm522ce4rBM", " abc123_- "])
    def test_valid_video_ids(self, val):
        assert is_valid_video_id(val) is True


class TestDatasetVideoIdIntegrity:
    def test_dataset_final_video_has_non_null_video_id(self):
        df_v = pd.read_csv(DATA_DIR / "dataset_final_video.csv")
        assert "video_id" in df_v.columns
        assert df_v["video_id"].isna().sum() == 0
        assert (df_v["video_id"].astype(str).str.strip() == "").sum() == 0

    def test_dataset_final_komentar_has_non_null_video_id(self):
        df_fk = pd.read_csv(DATA_DIR / "dataset_final_komentar.csv")
        assert "video_id" in df_fk.columns
        assert df_fk["video_id"].isna().sum() == 0

    def test_video_stats_match_hasil_prediksi_lengkap(self):
        df_v = pd.read_csv(DATA_DIR / "dataset_final_video.csv")
        df_k = pd.read_csv(DATA_DIR / "hasil_prediksi_lengkap.csv")
        counts = df_k.groupby("video_id").size().to_dict()
        for _, row in df_v.iterrows():
            expected = counts.get(row["video_id"], 0)
            assert int(row["total_komentar"]) == expected


class TestPagePencarianVideoId:
    def test_page_pencarian_renders_without_error(self):
        at = AppTest.from_file(str(APP_PATH)).run(timeout=30)
        at.sidebar.radio[0].set_value("🔍  Pencarian Penceramah").run(timeout=30)
        assert len(at.error) == 0
        assert len(at.exception) == 0
