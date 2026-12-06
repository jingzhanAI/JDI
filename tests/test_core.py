import pytest
from ml.detection import historical_z
from pipeline.ingest import validate

def test_detection():
    assert historical_z(8500,[1200,1250,1180,1220,1190,1210]) > 3
    assert historical_z(1,[1]) is None

def test_validation():
    row=dict(county='Harris',month='2025-01',filed='12',disposed='10')
    assert validate([row])[0]['filed']==12
    with pytest.raises(ValueError): validate([row,row])
    with pytest.raises(ValueError): validate([dict(row,filed='-1')])
