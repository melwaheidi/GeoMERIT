"""GeoMERIT: Geophysical Method Evaluation and Ranking by Investigation Target."""
from .selector import (CRITERIA, DEFAULT_KB_DIR, DEPTH_FLOOR, LOW_CONTRAST, OVERRIDE_KEYS, PERTURBATION, QUALITATIVE,
                       GeophysicalMethodSelector, KnowledgeBaseError)

__version__ = "2.0.0"
__all__ = ["GeophysicalMethodSelector", "KnowledgeBaseError", "CRITERIA", "QUALITATIVE",
           "PERTURBATION", "OVERRIDE_KEYS", "LOW_CONTRAST", "DEPTH_FLOOR", "DEFAULT_KB_DIR", "__version__"]
