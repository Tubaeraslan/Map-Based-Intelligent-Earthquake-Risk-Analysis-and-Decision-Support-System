"""Guardrail tests; all numbers are artificial test fixtures, not data."""
import sys
from pathlib import Path
import pandas as pd
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from relative_priority_score_guarded import (
    validate_weights, calculate_verified_index, METRICS
)

def weights():
    return {
       "purpose": "relative_area_prioritisation_not_risk",
       "weight_justification": "Synthetic test weights; published scholarly basis required for real uses.",
       "weights": {k: 1/len(METRICS) for k in METRICS}
    }

def test_weights_refuse_undocumented_and_missing():
    with pytest.raises(ValueError):
        validate_weights({"weights": {k: 0.2 for k in METRICS}})
    x=weights()
    x["weights"].pop(METRICS[-1])
    with pytest.raises(ValueError):
        validate_weights(x)

def fixture():
    d={
       "id":[f"A:{i}" for i in range(21)]+[f"B:{i}" for i in range(33)],
       "ilce":["Kadıköy"]*21+["Üsküdar"]*33,
       "mahalle_adi":[f"Toy {i}" for i in range(54)],
       "afad_provenance":["AFAD_TDTH_COORDINATE_QUERY_VERIFIED"]*54,
    }
    for i,k in enumerate(METRICS):
        d[k]=[0.2+i*0.01+j*.001 for j in range(54)]
    return pd.DataFrame(d)

def test_hazard_absence_rejected():
    d=fixture().drop(columns=["afad_pga_g_coordinate_verified"])
    with pytest.raises(ValueError):
        calculate_verified_index(d,validate_weights(weights()))

def test_coarse_grid_provenance_rejected():
    d=fixture()
    d["afad_provenance"]="AFAD_NATIONAL_01_DEG_GRID_NEAREST"
    with pytest.raises(ValueError):
        calculate_verified_index(d,validate_weights(weights()))

def test_full_synthetic_input_computes_relative_index_only():
    d=fixture()
    x=calculate_verified_index(d,validate_weights(weights()))
    assert len(x)==54
    assert x.relative_area_priority_0_100.min()==0
    assert x.relative_area_priority_0_100.max()==100
    assert x.relative_rank.min()==1
