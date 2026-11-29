"""Display identity for the Model N 0.1 release label."""

import ncm_iwsp_gpt1


def test_version_stays_0_1_0():
    assert ncm_iwsp_gpt1.__version__ == "0.1.0"


def test_model_n_display_name():
    assert ncm_iwsp_gpt1.MODEL_NAME == "Model N 0.1"
