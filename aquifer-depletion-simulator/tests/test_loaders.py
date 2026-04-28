from aquifer_sim.usgs_loader import OGALLALA_STATES
from aquifer_sim.compound_index import compute_cdi

def test_states(): assert len(OGALLALA_STATES) == 8
def test_cdi_baseline(): assert compute_cdi([0.0]*6) == 1.0
def test_cdi_stress(): assert compute_cdi([1.0]*6) > 1.0
