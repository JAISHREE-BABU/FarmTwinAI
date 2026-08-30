"""LangGraph orchestration of the multi-agent workflow:

    Farm Data -> [Weather | Crop | Soil | Pest | Market] agents (parallel)
              -> Decision Agent -> Recommendation

Uses LangGraph's StateGraph when the `langgraph` package is installed. If
it isn't (or fails to import for any reason), falls back to plain
sequential Python calls with the exact same agent functions - the agents
themselves are framework-agnostic, so behavior is identical either way.
This keeps the app runnable even in constrained/offline environments.
"""
from __future__ import annotations

from typing import Any, TypedDict

from agents import crop_agent, decision_agent, market_agent, pest_agent, soil_agent, weather_agent
from data.market import get_market_data
from data.satellite import get_satellite_data
from data.weather import get_weather
from digital_twin.farm_model import FarmDigitalTwin


class GraphState(TypedDict, total=False):
    twin: FarmDigitalTwin
    weather_raw: dict
    satellite_raw: dict
    market_raw: dict
    has_crop_image: bool
    weather: dict
    crop: dict
    soil: dict
    pest: dict
    market: dict
    decision: dict


def _fetch_data_node(state: GraphState) -> GraphState:
    twin = state["twin"]
    state["weather_raw"] = get_weather(twin.farm_id, twin.location, twin.crop_stage)
    state["satellite_raw"] = get_satellite_data(twin.farm_id, twin.crop_stage)
    state["market_raw"] = get_market_data(twin.farm_id, twin.crop)
    return state


def _weather_node(state: GraphState) -> GraphState:
    state["weather"] = weather_agent.run(state["twin"], state["weather_raw"])
    return state


def _crop_node(state: GraphState) -> GraphState:
    state["crop"] = crop_agent.run(state["twin"], state["satellite_raw"])
    return state


def _soil_node(state: GraphState) -> GraphState:
    state["soil"] = soil_agent.run(state["twin"], state["weather_raw"])
    return state


def _pest_node(state: GraphState) -> GraphState:
    state["pest"] = pest_agent.run(state["twin"], state["weather_raw"], state.get("has_crop_image", False))
    return state


def _market_node(state: GraphState) -> GraphState:
    state["market"] = market_agent.run(state["twin"], state["market_raw"])
    return state


def _decision_node(state: GraphState) -> GraphState:
    outputs = {
        "weather": state["weather"], "crop": state["crop"], "soil": state["soil"],
        "pest": state["pest"], "market": state["market"],
    }
    decision = decision_agent.run(state["twin"], outputs)
    decision["all"] = decision_agent.apply_learning_weights(state["twin"].farm_id, decision["all"])
    decision["primary"] = decision["all"][0]
    state["decision"] = decision
    return state


def _build_langgraph():
    from langgraph.graph import StateGraph, END

    graph = StateGraph(GraphState)
    graph.add_node("fetch_data", _fetch_data_node)
    graph.add_node("weather_agent", _weather_node)
    graph.add_node("crop_agent", _crop_node)
    graph.add_node("soil_agent", _soil_node)
    graph.add_node("pest_agent", _pest_node)
    graph.add_node("market_agent", _market_node)
    graph.add_node("decision_agent", _decision_node)

    graph.set_entry_point("fetch_data")
    for node in ("weather_agent", "crop_agent", "soil_agent", "pest_agent", "market_agent"):
        graph.add_edge("fetch_data", node)
        graph.add_edge(node, "decision_agent")
    graph.add_edge("decision_agent", END)
    return graph.compile()


_compiled_graph: Any = None
_graph_available = True


def run_full_analysis(twin: FarmDigitalTwin, has_crop_image: bool = False) -> GraphState:
    """Runs the complete multi-agent pipeline for `twin` and returns the
    final state (all agent outputs + the decision)."""
    global _compiled_graph, _graph_available

    initial_state: GraphState = {"twin": twin, "has_crop_image": has_crop_image}

    if _graph_available:
        try:
            if _compiled_graph is None:
                _compiled_graph = _build_langgraph()
            return _compiled_graph.invoke(initial_state)
        except Exception:
            # LangGraph missing/broken -> fall back to sequential execution.
            _graph_available = False

    return _run_sequential(initial_state)


def _run_sequential(state: GraphState) -> GraphState:
    state = _fetch_data_node(state)
    state = _weather_node(state)
    state = _crop_node(state)
    state = _soil_node(state)
    state = _pest_node(state)
    state = _market_node(state)
    state = _decision_node(state)
    return state
