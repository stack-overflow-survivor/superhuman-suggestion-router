"""Suggestion routing with preference memory and regression evaluation."""

from .agent import SuggestionAgent
from .dataset import build_dataset
from .router import route_case

__all__ = ["SuggestionAgent", "build_dataset", "route_case"]
__version__ = "0.1.0"
