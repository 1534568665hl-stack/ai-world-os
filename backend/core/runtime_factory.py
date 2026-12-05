from backend.core.player_action import PlayerActionProcessor
from backend.core.player_runtime import PlayerRuntime
from backend.core.world_controller import WorldController
from backend.core.world_runtime import WorldRuntime


class RetrieverContextBuilder:
    """Resolve runtime defaults, retrieve entities, and build the final context."""

    def __init__(self, context_builder, retriever, world_state):
        self.context_builder = context_builder
        self.retriever = retriever
        self.world_state = world_state

    def build(self, user_context, retrieved_data):
        merged_context = dict(user_context)

        if not merged_context.get("current_location"):
            merged_context["current_location"] = self.world_state.get(
                "location",
                "",
            )

        if not merged_context.get("active_npc"):
            merged_context["active_npc"] = self.world_state.get(
                "active_npc",
                [],
            )

        retrieved = self.retriever.retrieve(merged_context)
        return self.context_builder.build(
            user_context=merged_context,
            retrieved_data=retrieved,
        )


def build_world_controller(
    retriever,
    context_builder,
    prompt_builder,
    state_manager,
    event_detector,
    relation_updater,
    time_manager,
    world_event_manager,
):
    """Build the single shared player → world → context → prompt pipeline."""
    world_state = state_manager.load()
    player_action = PlayerActionProcessor(event_detector=event_detector)

    world_runtime = WorldRuntime(
        npc_ids=world_state.get("active_npc", []),
        time_manager=time_manager,
        world_event_manager=world_event_manager,
    )

    player_runtime = PlayerRuntime(
        player_action_processor=player_action,
        relation_updater=relation_updater,
        world_runtime=world_runtime,
    )

    controller_context_builder = RetrieverContextBuilder(
        context_builder,
        retriever,
        world_state,
    )

    return WorldController(
        player_runtime=player_runtime,
        context_builder=controller_context_builder,
        prompt_builder=prompt_builder,
    )
